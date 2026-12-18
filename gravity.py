"""Generate a time-sampled OpenUSD gravity comparison with NVIDIA Warp."""
import argparse
import math
from pathlib import Path

import numpy as np
import warp as wp
from pxr import Gf, Usd, UsdGeom, UsdLux, UsdPhysics

OUT = Path(__file__).resolve().parent / "out"
BODIES = {"Earth": 9.81, "Mars": 3.71, "Moon": 1.62}
COLORS = [(0.04, 0.55, 0.9), (0.98, 0.24, 0.07), (0.86, 0.9, 1.0)]
FPS = 60
HEIGHT = 4.0
RADIUS = 0.18
FRAMES = 181


@wp.kernel
def fall(g: wp.array(dtype=float), height: float, fps: float,
         clearance: wp.array2d(dtype=float)):
    i, frame = wp.tid()
    t = float(frame) / fps
    clearance[i, frame] = wp.max(0.0, height - 0.5 * g[i] * t * t)


def sample(device):
    gravities = wp.array(list(BODIES.values()), dtype=float, device=device)
    result = wp.empty((len(BODIES), FRAMES), dtype=float, device=device)
    wp.launch(fall, dim=result.shape, inputs=[gravities, HEIGHT, float(FPS)],
              outputs=[result], device=device)
    return result.numpy()


def scene(name):
    stage = Usd.Stage.CreateInMemory()
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, "/World").GetPrim())
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    stage.SetTimeCodesPerSecond(FPS)
    stage.SetFramesPerSecond(FPS)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(FRAMES - 1)
    UsdLux.DomeLight.Define(stage, "/World/Sky").CreateIntensityAttr(500)
    sun = UsdLux.DistantLight.Define(stage, "/World/Sun")
    sun.CreateIntensityAttr(2000)
    sun.AddRotateXYZOp().Set((30, -35, 0))
    camera = UsdGeom.Camera.Define(stage, "/World/Overview")
    camera.CreateFocalLengthAttr(32)
    camera.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(
        Gf.Vec3d(0, -11, 3.4), Gf.Vec3d(0, 0, 2.1), Gf.Vec3d(0, 0, 1)
    ).GetInverse())
    base = UsdGeom.Cube.Define(stage, "/World/Pad")
    base.CreateSizeAttr(1)
    base.AddTranslateOp().Set((0, 0, -0.1))
    base.AddScaleOp().Set((7, 3, 0.2))
    base.CreateDisplayColorAttr([(0.06, 0.09, 0.14)])
    if name == "Moon":
        physics = UsdPhysics.Scene.Define(stage, "/World/Physics")
        physics.CreateGravityDirectionAttr((0, 0, -1))
        physics.CreateGravityMagnitudeAttr(BODIES[name])
        UsdPhysics.CollisionAPI.Apply(base.GetPrim())
    return stage


def export(samples):
    OUT.mkdir(exist_ok=True)
    for mode in ("Comparison", "Moon"):
        stage = scene(mode)
        for i, name in enumerate(BODIES):
            if mode == "Moon" and name != mode:
                continue
            ball = UsdGeom.Sphere.Define(stage, "/World/" + name)
            ball.CreateRadiusAttr(RADIUS)
            ball.CreateDisplayColorAttr([COLORS[i]])
            move = ball.AddTranslateOp()
            if mode == "Moon":
                move.Set((0, 0, HEIGHT + RADIUS))
                UsdPhysics.CollisionAPI.Apply(ball.GetPrim())
                UsdPhysics.RigidBodyAPI.Apply(ball.GetPrim())
                UsdPhysics.MassAPI.Apply(ball.GetPrim()).CreateMassAttr(1.0)
            else:
                x = (i - 1) * 2.2
                move.Set((x, 0, HEIGHT + RADIUS))
                for frame, z in enumerate(samples[i]):
                    move.Set((x, 0, float(z) + RADIUS), frame)
        path = OUT / (mode + ".usda")
        stage.GetRootLayer().Export(str(path))
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", default="cuda:0" if wp.is_cuda_available() else "cpu")
    samples = sample(parser.parse_args().device)
    for row, (name, g) in zip(samples, BODIES.items()):
        t = math.sqrt(2 * HEIGHT / g)
        observed = np.flatnonzero(row == 0)[0] / FPS
        print(f"{name:6}  impact {t:.4f} s  first grounded frame {observed:.4f} s")
    export(samples)
