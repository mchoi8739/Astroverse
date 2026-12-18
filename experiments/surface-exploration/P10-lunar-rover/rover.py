"""P10: a four-wheel skid-steer rover. Dimensions in metres, velocities in degrees/s."""
import math
from pathlib import Path

from pxr import Gf, UsdGeom, UsdPhysics, UsdShade

from build_track import build as build_track

OUTPUT = Path(__file__).resolve().parents[3] / "out" / "P10_Rover.usda"
ROOT = "/World/Rover"
CHASSIS = ROOT + "/Chassis"
RADIUS = 0.24
WHEELS = {"FrontLeft": (0.42, 0.55), "FrontRight": (0.42, -0.55),
          "RearLeft": (-0.42, 0.55), "RearRight": (-0.42, -0.55)}
WHITE = (0.84, 0.86, 0.83)
STEEL = (0.22, 0.28, 0.32)
CARBON = (0.028, 0.043, 0.06)
AMBER = (0.98, 0.39, 0.045)
BLUE = (0.03, 0.14, 0.33)


def command(keys):
    """Mix forward and yaw commands. Positive Y rotation rolls toward +X."""
    forward = int("W" in keys) - int("S" in keys)
    turn = int("A" in keys) - int("D" in keys)
    speed = 250 if not turn else 160
    return forward * speed - turn * 135, forward * speed + turn * 135


def set_motors(stage, targets):
    for name, (_, y) in WHEELS.items():
        joint = stage.GetPrimAtPath(f"{ROOT}/Axle{name}")
        drive = UsdPhysics.DriveAPI.Get(joint, "angular")
        drive.GetTargetVelocityAttr().Set(targets[0 if y > 0 else 1])


def build():
    stage = build_track()
    stage.SetEndTimeCode(60 * 3600)
    UsdGeom.Xform.Define(stage, ROOT)
    material = UsdShade.Material.Define(stage, "/World/Traction")
    surface = UsdPhysics.MaterialAPI.Apply(material.GetPrim())
    surface.CreateStaticFrictionAttr(1.0)
    surface.CreateDynamicFrictionAttr(0.85)
    surface.CreateRestitutionAttr(0.0)

    def bind(prim):
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(material, materialPurpose="physics")

    bind(stage.GetPrimAtPath("/World/Pad"))

    def body(path, pos, mass):
        obj = UsdGeom.Xform.Define(stage, path)
        obj.AddTranslateOp().Set(pos)
        obj.AddOrientOp().Set(Gf.Quatf(1))
        UsdPhysics.RigidBodyAPI.Apply(obj.GetPrim())
        UsdPhysics.MassAPI.Apply(obj.GetPrim()).CreateMassAttr(mass)

    def part(path, pos, size, rgb, *, axis=None, angle=0, collision=False):
        if axis:
            obj = UsdGeom.Cylinder.Define(stage, path)
            obj.CreateAxisAttr(axis)
            obj.CreateRadiusAttr(size[0])
            obj.CreateHeightAttr(size[1])
        else:
            obj = UsdGeom.Cube.Define(stage, path)
            obj.CreateSizeAttr(1)
        obj.AddTranslateOp().Set(pos)
        if angle:
            obj.AddRotateYOp().Set(angle)
        if not axis:
            obj.AddScaleOp().Set(size)
        obj.CreateDisplayColorAttr([rgb])
        if collision:
            UsdPhysics.CollisionAPI.Apply(obj.GetPrim())
            bind(obj.GetPrim())

    # One collision box. Instrumentation and trim are visual children.
    body(CHASSIS, (0, 0, 0.445), 32.0)
    def deck(name, *args, **kwargs):
        part(CHASSIS + "/" + name, *args, **kwargs)

    deck("Hull", (0, 0, 0), (1.12, 0.83, 0.27), WHITE, collision=True)
    deck("Belly", (0, 0, -0.14), (0.94, 0.73, 0.08), CARBON)
    deck("Rim", (0, 0, 0.145), (1.18, 0.87, 0.045), STEEL)
    deck("Nose", (0.575, 0, 0.02), (0.05, 0.80, 0.17), AMBER)
    deck("Battery", (-0.16, 0, 0.214), (0.72, 0.70, 0.09), CARBON)
    for i in range(6):
        for j in range(4):
            deck(f"Solar_{i}_{j}", (-0.45+i*0.116, -0.246+j*0.164, 0.264),
                 (0.107, 0.155, 0.012), BLUE)
    deck("Pedestal", (0.33, 0, 0.22), (0.19, 0.25, 0.11), AMBER)
    deck("Mast", (0.33, 0, 0.45), (0.043, 0.40), STEEL, axis="Z")
    deck("Head", (0.33, 0, 0.67), (0.15, 0.39, 0.13), WHITE)
    for side, sign in (("Left", 1), ("Right", -1)):
        deck(side+"Eye", (0.423, sign*0.115, 0.67), (0.052, 0.065), CARBON, axis="X")
        deck(side+"Lens", (0.457, sign*0.115, 0.67), (0.034, 0.005), BLUE, axis="X")
        deck(side+"Stripe", (0, sign*0.418, 0.055), (1.10, 0.015, 0.05), AMBER)
        deck(side+"Tail", (-0.57, sign*0.28, 0.04), (0.024, 0.14, 0.07), (0.9, 0.03, 0.01))
    for name, (x, y) in WHEELS.items():
        path = ROOT + "/" + name
        sign = 1 if y > 0 else -1
        body(path, (x, y, 0.265), 3.0)
        deck(name+"Arm", (x, sign*0.405, -0.135), (0.10, 0.085, 0.23), STEEL)
        deck(name+"Shaft", (x, sign*0.47, -0.18), (0.051, 0.16), CARBON, axis="Y")
        part(path+"/Tyre", (0, 0, 0), (RADIUS, 0.18), CARBON, axis="Y", collision=True)
        part(path+"/Rim", (0, sign*0.092, 0), (0.159, 0.018), STEEL, axis="Y")
        part(path+"/Hub", (0, sign*0.105, 0), (0.085, 0.028), AMBER, axis="Y")
        part(path+"/Index", (0, sign*0.106, 0.12), (0.022, 0.012, 0.065), WHITE)
        for i in range(20):
            a = i * math.pi / 10
            part(f"{path}/Tread{i}", (0.236*math.sin(a), 0, 0.236*math.cos(a)),
                 (0.033, 0.184, 0.012), (0.08, 0.10, 0.12), angle=i*18)
        joint = UsdPhysics.RevoluteJoint.Define(stage, ROOT + "/Axle" + name)
        joint.CreateAxisAttr("Y")
        joint.CreateBody0Rel().SetTargets([CHASSIS])
        joint.CreateBody1Rel().SetTargets([path])
        joint.CreateLocalPos0Attr((x, y, -0.18))
        joint.CreateLocalPos1Attr((0, 0, 0))
        drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "angular")
        drive.CreateTypeAttr("force")
        drive.CreateTargetVelocityAttr(0)
        drive.CreateStiffnessAttr(0)
        drive.CreateDampingAttr(0.5)
        drive.CreateMaxForceAttr(2.5)

    # Include both run-off areas in the wide view and all four wheels at spawn.
    UsdGeom.Camera.Get(stage, "/World/Overview").GetFocalLengthAttr().Set(19)
    camera = UsdGeom.Camera.Define(stage, "/World/StartView")
    camera.CreateFocalLengthAttr(24)
    camera.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(
        Gf.Vec3d(2.5, -3.1, 2.15), Gf.Vec3d(0.12, 0, 0.52), Gf.Vec3d(0, 0, 1)
    ).GetInverse())
    return stage


if __name__ == "__main__":
    OUTPUT.parent.mkdir(exist_ok=True)
    scene = build()
    if not scene.GetRootLayer().Export(str(OUTPUT)):
        raise RuntimeError("Rover export failed")
    print(OUTPUT)
