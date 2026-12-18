"""Build the P10 flat test course in metres, with +X pointing down the track."""
from pathlib import Path

from pxr import Gf, Usd, UsdGeom, UsdLux, UsdPhysics


def build():
    stage = Usd.Stage.CreateInMemory()
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, "/World").GetPrim())
    UsdGeom.SetStageMetersPerUnit(stage, 1)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdPhysics.SetStageKilogramsPerUnit(stage, 1)
    stage.SetTimeCodesPerSecond(60)
    stage.SetFramesPerSecond(60)
    stage.SetEndTimeCode(1800)
    physics = UsdPhysics.Scene.Define(stage, "/World/Physics")
    physics.CreateGravityDirectionAttr((0, 0, -1))
    physics.CreateGravityMagnitudeAttr(1.62)
    UsdLux.DomeLight.Define(stage, "/World/Sky").CreateIntensityAttr(450)
    sun = UsdLux.DistantLight.Define(stage, "/World/Sun")
    sun.CreateIntensityAttr(2200)
    sun.AddRotateXYZOp().Set((30, -50, 0))

    def box(name, position, dimensions, colour):
        shape = UsdGeom.Cube.Define(stage, "/World/" + name)
        shape.CreateSizeAttr(1)
        shape.AddTranslateOp().Set(position)
        shape.AddScaleOp().Set(dimensions)
        shape.CreateDisplayColorAttr([colour])
        return shape.GetPrim()

    # Only the pad collides. Painted markings must never perturb wheel contact.
    pad = box("Pad", (6, 0, -0.1), (16, 5, 0.2), (0.105, 0.115, 0.13))
    UsdPhysics.CollisionAPI.Apply(pad)
    UsdGeom.Xform.Define(stage, "/World/Markings")
    box("Markings/Start", (0, 0, 0.002), (0.12, 3.6, 0.002), (0.04, 0.85, 0.58))
    box("Markings/Finish", (10, 0, 0.002), (0.12, 3.6, 0.002), (1, 0.35, 0.03))
    for side, sign in (("Left", 1), ("Right", -1)):
        for x in range(11):
            length = 0.5 if x % 5 == 0 else 0.22
            box(f"Markings/{side}_{x}", (x, sign * 2.1, 0.002),
                (0.055, length, 0.002), (0.8, 0.84, 0.88))

    camera = UsdGeom.Camera.Define(stage, "/World/Overview")
    camera.CreateFocalLengthAttr(30)
    camera.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(
        Gf.Vec3d(6, -11, 13), Gf.Vec3d(6, 0, 0), Gf.Vec3d(0, 0, 1)
    ).GetInverse())
    return stage


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[3] / "out" / "P10_Track.usda"
    path.parent.mkdir(exist_ok=True)
    stage = build()
    if not stage.GetRootLayer().Export(str(path)):
        raise RuntimeError(f"Could not export {path}")
    print(path)
