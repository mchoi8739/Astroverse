"""Synchronized four-camera study, with a slow replay of the commanded closing stroke."""
import os
from pathlib import Path
import subprocess
import json

from finger_tools import ROOT, TOOLS
from scoop_render import CLIPS

NAMES = ("Pivoting claw", "Opposing hands", "Vertical comb", "Sweeper and pan")
INK, DIM, LIT, BASE, BACK = "f1f6fa", "aec1ca", "70dac4", "14222e", "09121b"


def bench(isaac, hybrid=False):
    import sr_model as sr
    import regolith as reg
    import finger_tools as ft
    from lunar_ground import textures
    for tool in (("hybrid",) if hybrid else TOOLS):
        path = (ft.HYBRID_ROOT if hybrid else ROOT)/"bench"/tool
        path.mkdir(parents=True,exist_ok=True)
        textures(path)
        stage = sr.build(0.)
        reg.sampling_hardware(stage)
        ft.install(stage,tool)
        layer = stage.GetRootLayer()
        layer.customLayerData = dict(layer.customLayerData,bench=True)
        if not layer.Export(str(path/"Fixture.usda")):
            raise RuntimeError("Bench stage export failed")
    command = [str(isaac),"-B",str(Path(__file__).with_name("finger_bench.py"))]
    subprocess.run(command+(["--hybrid"] if hybrid else []),check=True)
    if hybrid:
        return
    inputs, measured = [],[]
    encoder = os.environ.get("FFMPEG_EXE")
    if not encoder:
        import shutil
        encoder = shutil.which("ffmpeg") or next((sr.OUT/"video-tools/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"))
    for tool in TOOLS:
        path = ROOT/"bench"/tool
        inputs.extend(["-i",str(path/"Study.mp4")])
        measured.append(json.loads((path/"results.json").read_text(encoding="utf-8")))
    grid(encoder,inputs,measured,None)


def grid(encoder,inputs,rows,seed):
    if tuple(r["tool"] for r in rows)!=TOOLS:
        raise ValueError("Missing or reordered active tool")
    # Indices refer to the same recorded source frames in all four views.
    frames = [n for a,b in CLIPS for n in range(a,b)]
    first, last = frames.index(344),frames.index(368)
    dry = seed is None
    if dry:
        frames = list(range(100))
        first,last = 10,40
    fontroot = (Path(os.environ["WINDIR"])/"Fonts").as_posix().replace(":",r"\:")
    filters = [f"color=0x{BACK}:s=1920x1080:r=20:d={len(frames)/20}[v0]"]
    styles = []

    def label(text,x,y,size,color=INK,font="segoeuib",when=""):
        styles.append(f"drawtext=fontfile='{fontroot}/{font}.ttf':text='{text}':"
                      f"x={x}:y={y}:fontsize={size}:fontcolor=0x{color}{when}")

    def box(x,y,w,h,color,when=""):
        styles.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=0x{color}:t=fill{when}")

    label("ASTROVERSE    /    P10-SR",32,36,25,LIT,"consolab")
    label("Unloaded motion" if dry else "Lunar sample collection",405,24,43)
    prefix = "BENCH" if dry else f"SEED {seed}"
    label(prefix+"    /    1.62 m/s²    /    120 Hz","1888-text_w",36,23,DIM,"consola")
    for i,(name,row) in enumerate(zip(NAMES,rows)):
        x,y = 32+768*(i%2),96+486*(i//2)
        filters.extend([f"[{i}:v]scale=752:422:flags=lanczos,setsar=1[t{i}]",
                        f"[v{i}][t{i}]overlay={x}:{y}:shortest=1[v{i+1}]"])
        box(x,y+422,752,50,BASE)
        label(f"0{i+1}",x+15,y+437,23,LIT,"consolab")
        label(name,x+62,y+432,26)
        metric = f"Gap  {row['guard']['min_gap_mm']:.2f} mm" if dry else f"{row['total_g']:.2f} g"
        label(metric,f"{x+734}-text_w",y+432,26)
    box(1570,96,318,958,BASE)
    label("PHASE",1597,134,23,LIT,"consolab")
    phases = ((0,"Inspect","1x"),(40,"Advance","1x"),(first,"Close","0.25x"),
              (last,"Curl","1x"),(160,"Lift","1x"),(200,"Release","1x"),(320,"Bin","1x"))
    if dry:
        phases = ((0,"Open","1x"),(first,"Close","0.25x"),(last,"Hold","1x"),(60,"Release","1x"))
    for i,(start,name,rate) in enumerate(phases):
        end = phases[i+1][0] if i+1<len(phases) else len(frames)
        when = f":enable='between(n,{start},{end-1})'"
        label(name,1594,180,45,INK,"segoeuib",when)
        label(f"{frames[start]/20:.2f} - {(frames[end-1]+1)/20:.2f} s",1597,248,23,DIM,"consola",when)
        label(f"{rate} playback",1597,289,22,LIT,"consolab",when)
        box(1597+i*38,345,32,6,"475a65")
        box(1597+i*38,345,32,6,LIT,when)
    label("DRIVE TRAVEL" if dry else "FINAL BIN MASS",1597,415,23,LIT,"consolab")
    label("At full close" if dry else "Soil / rock  (g)",1597,454,23,DIM,"segoeui")
    max_g = 1. if dry else max(1.,max(r["total_g"] for r in rows))
    for i,r in enumerate(rows):
        y = 521+i*116
        label(f"0{i+1}",1597,y,23,LIT,"consolab")
        if dry:
            stroke = min(r["poses"]["FOLD"]["actual_close"])
            label(f"{100*stroke:.1f} pct",1643,y,23,INK,"consola")
        else:
            stroke = r["total_g"]/max_g
            label(f"{r['soil_g']:.2f} / {r['rock_g']:.2f}",1643,y,23,INK,"consola")
        box(1597,y+45,264,8,"384e5d")
        if stroke>0:
            box(1597,y+45,round(264*min(1.,stroke)),8,LIT)
    label("No soil or rocks" if dry else "ID-traced samples",1597,1000,22,DIM,"segoeui")
    # Hold each measured frame four times in the 1.2 s closure window.
    timing = f"setpts='(N+3*clip(N-{first},0,{last-first}))/20/TB',fps=20"
    filters.append("[v4]"+",".join(styles)+","+timing+",format=yuv420p[final]")
    target = ROOT/("P10-SR-Bench.mp4" if dry else f"P10-SR-Fingers-{seed}.mp4")
    temp = target.with_suffix(".partial.mp4")
    subprocess.run([str(encoder),"-y","-v","error",*inputs,"-filter_complex",
                    ";".join(filters),"-map","[final]","-an","-c:v","libx264",
                    "-threads","6","-crf","16","-preset","fast","-movflags","+faststart",
                    str(temp)],check=True)
    temp.replace(target)
    print("Exported",target)
