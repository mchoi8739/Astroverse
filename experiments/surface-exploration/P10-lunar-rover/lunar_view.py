"""Play a measured USD take or capture stills and video with the Isaac Sim RTX renderer."""
import argparse
import ctypes
import os
from pathlib import Path
import shutil
import subprocess
import sys

from isaacsim import SimulationApp

OUT = Path(__file__).resolve().parents[3]/"out"


def movie(app, vp, timeline, stage, study=None):
    from omni.kit.viewport.utility import capture_viewport_to_buffer

    ffmpeg = os.environ.get("FFMPEG_EXE") or shutil.which("ffmpeg")
    if not ffmpeg:
        ffmpeg = next((OUT/"video-tools/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"),None)
    if not ffmpeg:
        raise RuntimeError("Set FFMPEG_EXE or install the optional local encoder described in regolith.md")
    fps = int(stage.GetTimeCodesPerSecond())
    first = int(stage.GetStartTimeCode())
    count = int(stage.GetEndTimeCode())-first
    frames = range(first, first+count)
    cuts = {first,197,424,880,1060,1200}
    output = OUT/"P10-SR-Lunar.mp4"
    if study:
        from scoop_render import CLIPS, STUDY_CAM
        vp.camera_path = STUDY_CAM
        clips = ((0,100),) if stage.GetRootLayer().customLayerData.get("bench") else CLIPS
        if stage.GetRootLayer().customLayerData.get("surveyCut"):
            clips = (CLIPS[1],)
        if stage.GetRootLayer().customLayerData.get("resolvedGrains"):
            from fines_view import SHOTS
            clips = [(start,end) for start,end,_ in SHOTS]
        if "sortieCuts" in stage.GetRootLayer().customLayerData:
            marks = list(map(int,stage.GetRootLayer().customLayerData["sortieCuts"].split()))
            clips = list(zip(marks,marks[1:]))
        frames = [f for a,b in clips for f in range(a,b)]
        cuts = {a for a,b in clips}
        count = len(frames)
        output = study/"Study.mp4"
    temp = output.with_suffix(".partial.mp4")
    timeline.pause()
    vp.set_texture_resolution((1920,1080))
    pointer = ctypes.pythonapi.PyCapsule_GetPointer
    pointer.argtypes = [ctypes.py_object,ctypes.c_char_p]
    pointer.restype = ctypes.c_void_p
    captured = []

    def receive(buffer, size, width, height, fmt):
        if (width,height,size)!=(1920,1080,1920*1080*4):
            captured.append((None,fmt))
            return
        # Copy while Kit owns the RGBA buffer. The callback can run off the main thread.
        captured.append((ctypes.string_at(pointer(buffer,None),size),fmt))

    encoder = None
    try:
        # End is the loop boundary. Avoid duplicating it as an extra video frame.
        for index,frame in enumerate(frames):
            timeline.set_current_time(frame/fps)
            for _ in range(32 if frame in cuts else 2):
                app.update()
            request = capture_viewport_to_buffer(vp,receive)
            for _ in range(120):
                app.update()
                if captured:
                    break
            if not captured:
                raise RuntimeError(f"No framebuffer for frame {frame}")
            rgba, fmt = captured.pop()
            if rgba is None:
                raise RuntimeError(f"Expected a 1080p RGBA buffer, received {fmt}")
            if encoder is None:
                layout = "bgra" if "BGRA" in str(fmt).upper() else "rgba"
                print("Video source",fmt,layout,count,fps,flush=True)
                encoder = subprocess.Popen([
                    str(ffmpeg),"-v","error","-y","-f","rawvideo","-pix_fmt",layout,
                    "-s","1920x1080","-r",str(fps),"-i","pipe:0","-an",
                    "-c:v","libx264","-preset","fast","-crf","16","-pix_fmt","yuv420p",
                    "-movflags","+faststart",str(temp)],stdin=subprocess.PIPE)
            encoder.stdin.write(rgba)
            if index%100==0:
                print(f"Video frame {index}/{count}",flush=True)
    finally:
        if encoder:
            encoder.stdin.close()
            encoder.wait()
    if not encoder or encoder.returncode:
        raise RuntimeError("MP4 encoding failed")
    temp.replace(output)
    print("LUNAR_VIDEO_OK",output.name,count,fps,flush=True)


def run(app, stills, video, study=None):
    import carb
    import omni.timeline
    import omni.usd
    from omni.kit.viewport.utility import get_active_viewport, capture_viewport_to_file

    output = study or OUT
    if not omni.usd.get_context().open_stage(str(output/"Lunar-Open.usdc")):
        raise RuntimeError("Cannot open the lunar take")
    for _ in range(12):
        app.update()
    carb.settings.get_settings().set("/app/viewport/grid/enabled", False)
    carb.settings.get_settings().set("/rtx/post/dof/enabled", True)
    vp = get_active_viewport()
    vp.camera_path = "/World/StudyCam" if study and video else "/World/FilmCam"
    vp.set_texture_resolution((1600,900))
    timeline = omni.timeline.get_timeline_interface()
    timeline.set_looping(True)
    if video:
        movie(app,vp,timeline,omni.usd.get_context().get_stage(),study)
    elif stills:
        timeline.pause()
        shots = ((2.2,"Rover"), (11.5,"Approach"), (18.95,"Cut"),
                 (20.95,"Lift"), (45.5,"Hold"), (48.65,"Pour"),
                 (51.,"Drain"), (64.8,"Sample"))
        if study:
            from scoop_render import STUDY_CAM, SHOTS
            vp.camera_path = STUDY_CAM
            shots = SHOTS
        for t, name in shots:
            timeline.set_current_time(t)
            for _ in range(54):
                app.update()
            path = output/("Lunar-"+name+".png")
            before = path.stat().st_mtime_ns if path.exists() else None
            capture = capture_viewport_to_file(vp, str(path))
            for _ in range(180):
                app.update()
                if path.exists() and path.stat().st_mtime_ns != before and path.stat().st_size:
                    break
            else:
                raise RuntimeError("No capture for "+name)
            for _ in range(8):
                app.update()
            print("Rendered", path.name, timeline.get_current_time(), flush=True)
    else:
        timeline.play()
        print("LUNAR_PLAYING",flush=True)
        while app.is_running():
            app.update()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--stills", action="store_true")
    modes.add_argument("--video", action="store_true")
    parser.add_argument("--study", type=Path)
    args = parser.parse_args()
    sys.argv = sys.argv[:1]
    app = SimulationApp({"headless":args.stills or args.video, "hide_ui":True,
                         "width":1920 if args.video else 1600, "height":1080 if args.video else 900,
                         "window_width":1600, "window_height":900, "display_options":0,
                         "renderer":"RealTimePathTracing", "anti_aliasing":3})
    try:
        run(app, args.stills, args.video, args.study)
    except Exception:
        import traceback
        traceback.print_exc()
        app.close(wait_for_replicator=False, exit_code=1)
        raise
    else:
        app.close()
