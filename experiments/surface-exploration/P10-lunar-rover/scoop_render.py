"""Build a separate RTX study from a recorded P10 trial, never from live physics."""
from pathlib import Path
import subprocess

from pxr import Gf, Usd, UsdGeom

import lunar_look as look
import sr_model as sr
from lunar_ground import textures
from regolith import BIN_X

STUDY_CAM = "/World/StudyCam"
SHOTS = ((2.20, "Tool"), (17.85, "Cut"), (26.45, "Lift"), (48.65, "Pour"), (64.80, "Bin"))
# Five real-time excerpts. Skip the gaps without speeding up the recorded motion.
CLIPS = ((40,80), (290,410), (500,540), (896,1016), (1258,1298))


def study_camera(stage):
    """Match the lens and viewing offsets across trials while following measured drift."""
    cam = UsdGeom.Camera.Define(stage, STUDY_CAM)
    cam.CreateHorizontalApertureAttr(.36)
    cam.CreateVerticalApertureAttr(.2025)
    cam.CreateClippingRangeAttr((.003, 500.))
    cam.CreateFStopAttr(24.)
    focus = cam.CreateFocusDistanceAttr()
    lens = cam.CreateFocalLengthAttr()
    pose = cam.AddTransformOp()
    offsets = {
        "Tool": ((.208,-.156,.183), 36),
        "Cut": ((.214,-.290,.206), 39),
        "Lift": ((.170,-.168,.290), 39),
        "Pour": ((.145,-.240,.490), 52),
        "Bin": ((.026,-.035,.337), 48),
    }
    powered = stage.GetRootLayer().customLayerData.get("activeTool")
    if powered:
        # Raise the view over the moving jaws and show the throat during the cut.
        offsets["Tool"] = ((.241,-.183,.203), 36)
        offsets["Cut"] = ((.266,-.193,.260), 41)
        offsets["Lift"] = ((.235,-.158,.253), 40)
    bucket = UsdGeom.Xformable(stage.GetPrimAtPath(sr.BUCKET))
    chassis = UsdGeom.Xformable(stage.GetPrimAtPath(sr.CHASSIS))
    for (_, name), (start,end) in zip(SHOTS,CLIPS):
        delta, mm = offsets[name]
        for f in range(start,end):
            if name in ("Tool", "Cut", "Lift"):
                local = (.064,0,.022) if powered else (.052,0,.003)
                target = bucket.GetLocalTransformation(f).Transform(Gf.Vec3d(*local))
                if name == "Cut":
                    target += Gf.Vec3d(.016,0,-.012) if powered else Gf.Vec3d(.024,0,-.004)
            else:
                z = .628 if name=="Pour" else .475
                target = chassis.GetLocalTransformation(f).Transform(Gf.Vec3d(BIN_X,0,z-.42))
            eye = target+Gf.Vec3d(*delta)
            if name == "Tool":
                eye += Gf.Vec3d(0, .032-.064*(f-start)/(end-start-1), .012)
            pose.Set(Gf.Matrix4d(1).SetLookAt(eye, target, Gf.Vec3d.ZAxis()).GetInverse(), f)
            lens.Set(mm/100, f)
            focus.Set((eye-target).GetLength(), f)


def prepare(path):
    take = Usd.Stage.Open(str(path/"Regolith-replay.usdc"))
    if not take or take.GetEndTimeCode()!=1305:
        raise ValueError("No complete transfer recording")
    textures(path)
    look.dress(take)
    look.camera(take)
    study_camera(take)
    take.SetStartTimeCode(30)
    if not take.GetRootLayer().Export(str(path/"Lunar-Open.usdc")):
        raise RuntimeError("Could not export the trial replay")
    print("Prepared", path.name, flush=True)


def render(path, isaac, stills, video):
    prepare(path)
    cmd = [str(isaac), "-B", str(Path(__file__).with_name("lunar_view.py")), "--study", str(path)]
    if stills:
        cmd.append("--stills")
    if video:
        cmd.append("--video")
    subprocess.run(cmd, check=True)
