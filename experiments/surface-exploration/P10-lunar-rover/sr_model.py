"""Build P10-SR without changing the original P10. Local link axes at zero pitch."""
import math
from pathlib import Path

import numpy as np
from pxr import Gf, UsdGeom, UsdPhysics

import rover
from rover import ROOT, CHASSIS, WHEELS
from stability import Layout, State, elements, SHOULDER, PACK, INDEX_R, TRAY_Z
import sizing as spec

DESIGN = Layout((.39, -.10, .38), .04)
BOOM, BUCKET = ROOT + "/Boom", ROOT + "/Scoop"
SHOULDER_J, WRIST_J = ROOT + "/ShoulderPitch", ROOT + "/WristPitch"
OUT = Path(__file__).resolve().parents[3] / "out"
ORIGINS = {CHASSIS: np.array([0., 0., .42]), BOOM: SHOULDER,
           BUCKET: SHOULDER + [spec.REACH, 0, 0],
           **{ROOT+"/"+key: np.array([x, y, spec.RADIUS]) for key, (x, y) in WHEELS.items()}}
WHEEL_LIMIT = spec.drive(spec.masses()[2])["wheel"] * spec.TORQUE_FACTOR
SHOULDER_LIMIT, WRIST_LIMIT = (t * spec.TORQUE_FACTOR for t in spec.sampler())
# The rigid pad does not impose the design study's 20% soil slip.
WHEEL_SPEED = spec.drive(spec.masses()[2], slip=0)["rpm"] * 6
START_OFFSET = .005
WHITE, METAL, DARK = (.78, .83, .86), (.19, .245, .29), (.022, .034, .05)
GOLD, CYAN, GLASS = (.96, .32, .034), (.02, .52, .48), (.006, .05, .105)


def groups(payload):
    # Shoulder motor housing stays on chassis. Wrist drive moves with the boom.
    grouped = {path: [] for path in ORIGINS}
    for row in elements(DESIGN, State(0, (payload/3,)*3)):
        key, _, pos, _ = row
        path = CHASSIS
        if key in ("Wheel drums", "Wheel webs", "Hubs and cleats"):
            path = next(ROOT+"/"+k for k, xy in WHEELS.items() if tuple(pos[:2]) == xy)
        elif key in ("Arm link", "Wrist bracket") or (
                key.startswith("Shoulder and wrist") and pos[0] > SHOULDER[0]+.1):
            path = BOOM
        elif key == "Scoop and cutting edge":
            path = BUCKET
        grouped[path].append(row)
    return grouped


def author_mass(prim, origin, items):
    mass = sum(m for _, m, _, _ in items)
    centre = sum(m*p for _, m, p, _ in items) / mass
    inertia = np.zeros((3, 3))
    for _, m, p, local in items:
        r = p-centre
        inertia += local + m*((r@r)*np.eye(3)-np.outer(r, r))
    values, axes = np.linalg.eigh(inertia)
    if np.linalg.det(axes) < 0:
        axes[:, 0] *= -1
    # Gf matrices rotate row vectors. Eigenvectors are columns in NumPy.
    q = Gf.Matrix3d(*axes.T.flatten().tolist()).ExtractRotation().GetQuat()
    api = UsdPhysics.MassAPI.Apply(prim)
    api.CreateMassAttr().Set(float(mass))
    api.CreateCenterOfMassAttr(Gf.Vec3f(*(centre-origin).tolist()))
    api.CreateDiagonalInertiaAttr(Gf.Vec3f(*values.tolist()))
    api.CreatePrincipalAxesAttr(Gf.Quatf(q))


def build(payload=0.):
    if not 0 <= payload <= spec.PAYLOAD:
        raise ValueError("Payload must be between 0 and 1 kg")
    stage = rover.build()
    hull = stage.GetPrimAtPath(CHASSIS)
    for child in list(hull.GetChildren()):
        stage.RemovePrim(child.GetPath())
    stage.GetRootLayer().customLayerData = {"payloadKg": float(payload), "vehicle": "P10-SR"}
    for path, items in groups(payload).items():
        obj = UsdGeom.Xform.Define(stage, path)
        origin = ORIGINS[path]
        pos = Gf.Vec3d(*(origin+[0, 0, START_OFFSET]).tolist())
        if path in (BOOM, BUCKET):
            obj.AddTranslateOp().Set(pos)
            obj.AddOrientOp().Set(Gf.Quatf(1))
            UsdPhysics.RigidBodyAPI.Apply(obj.GetPrim())
        else:
            obj.GetPrim().GetAttribute("xformOp:translate").Set(pos)
        author_mass(obj.GetPrim(), origin, items)

    def shape(parent, name, xyz, dims, colour, axis=None, solid=False, hidden=False):
        path = parent+"/"+name
        if axis:
            obj = UsdGeom.Cylinder.Define(stage, path)
            obj.CreateAxisAttr(axis)
            obj.CreateRadiusAttr(float(dims[0]))
            obj.CreateHeightAttr(float(dims[1]))
        else:
            obj = UsdGeom.Cube.Define(stage, path)
            obj.CreateSizeAttr(1)
        obj.AddTranslateOp().Set(Gf.Vec3d(*map(float, xyz)))
        if not axis:
            obj.AddScaleOp().Set(Gf.Vec3f(*map(float, dims)))
        obj.CreateDisplayColorAttr([colour])
        if hidden:
            obj.CreateVisibilityAttr("invisible")
        if solid:
            UsdPhysics.CollisionAPI.Apply(obj.GetPrim())
        return obj

    # Coordinates for chassis fixtures are expressed from the ground datum.
    def fixed(name, xyz, *args, **kw):
        return shape(CHASSIS, name, np.array(xyz)-ORIGINS[CHASSIS], *args, **kw)

    fixed("HullCollider", (0,0,.425), (1.12,.83,.25), WHITE, solid=True, hidden=True)
    fixed("Belly", (0,0,.306), (1.12,.83,.025), METAL)
    for i in (-1, 1):
        side = "Port" if i == 1 else "Starboard"
        fixed(side+"Rail", (0,i*.4,.526), (1.12,.036,.046), WHITE)
        fixed(side+"Side", (0,i*.402,.407), (1.07,.025,.163), WHITE)
        fixed(side+"Stripe", (0,i*.417,.46), (1.07,.006,.016), GOLD)
        fixed(side+"Wing", (0,i*.306,.535), (1.10,.17,.029), WHITE)
        fixed(side+"AftLight", (-.563,i*.327,.436), (.018,.07,.032), (.92,.04,.016))
        fixed(side+"Lamp", (.566,i*.334,.48), (.024,.095,.039), CYAN)
        for j in range(8):
            fixed(f"{side}Vent{j}", (-.107+j*.03,i*.417,.388), (.013,.009,.075), METAL)
        # Two elevated sensor pods leave a clear centre plane for the boom.
        y = i*.29
        fixed(side+"Foot", (.23,y,.572), (.119,.11,.05), GOLD)
        fixed(side+"Post", (.23,y,.786), (.021,.405), METAL, "Z", solid=True)
        fixed(side+"Head", (.23,y,1.009), (.12,.105,.092), WHITE, solid=True)
        fixed(side+"Bezel", (.303,y,1.009), (.04,.047), DARK, "X")
        fixed(side+"Optic", (.329,y,1.009), (.03,.01), GLASS, "X")
        fixed(side+"Visor", (.255,y,1.06), (.175,.118,.012), DARK)

    for end, x in (("Front", .55), ("Aft", -.55)):
        fixed(end+"Edge", (x,0,.425), (.029,.774,.22), METAL)
        fixed(end+"Strip", (x*1.03,0,.371), (.008,.76,.032), GOLD)
    fixed("AftDeck", (-.353,0,.535), (.393,.437,.03), WHITE)
    for i in range(9):
        fixed(f"ThermalFin{i}", (-.517+i*.04,0,.557), (.018,.335,.014), METAL)
    fixed("Antenna", (-.4,.31,.606), (.055,.105), DARK, "Z")
    fixed("AntennaCap", (-.4,.31,.66), (.055,.013), CYAN, "Z")

    # Sectional deck around the battery and tray. The pack and bins are fixed fixtures.
    fixed("EquipmentBay", (-.33,0,.415), (.43,.77,.18), DARK)
    for side, y in (("Left", .305), ("Right", -.305)):
        fixed(side+"Avionics", (.215,y,.415), (.65,.16,.18), METAL)
    fixed("ForwardPanel", (.365,.121,.535), (.366,.192,.03), WHITE)
    fixed("PackCradle", (.39,-.10,.319), (.25,.174,.01), METAL)
    fixed("Battery", DESIGN.battery, PACK, GOLD)
    for j in range(3):
        fixed(f"PackBand{j}", (.32+j*.07,-.10,.438), (.014,.143,.008), DARK)
    fixed("Tray", (DESIGN.tray_x,0,TRAY_Z-.06), (.14,.03), METAL, "Z")
    fixed("TrayAxle", (DESIGN.tray_x,0,.351), (.035,.05), DARK, "Z")
    for i, colour in enumerate((GOLD, CYAN, WHITE)):
        a = math.pi + i*2*math.pi/3
        x, y = DESIGN.tray_x+INDEX_R*math.cos(a), INDEX_R*math.sin(a)
        fixed(f"Bin{i+1}", (x,y,.455), (.044,.11), WHITE, "Z")
        fixed(f"Band{i+1}", (x,y,.499), (.045,.022), colour, "Z")
        fixed(f"Opening{i+1}", (x,y,.511), (.037,.003), DARK, "Z")
        if payload:
            fixed(f"Seal{i+1}", (x,y,.515), (.044,.007), colour, "Z")

    for key, (x, y) in WHEELS.items():
        sign = 1 if y > 0 else -1
        fixed(key+"Support", (x,sign*.374,.293), (.103,.072,.161), METAL)
        fixed(key+"Drive", (x,sign*.355,.24), (.053,.208), DARK, "Y")
        fixed(key+"Gear", (x,sign*.395,.24), (.061,.065), GOLD, "Y")
        for j in range(6):
            ang = j*math.pi/3
            shape(ROOT+"/"+key, f"Bolt{j}", (.112*math.sin(ang), sign*.104, .112*math.cos(ang)),
                  (.010,.009), WHITE, "Y")
        joint = stage.GetPrimAtPath(ROOT+"/Axle"+key)
        UsdPhysics.DriveAPI.Get(joint, "angular").GetMaxForceAttr().Set(WHEEL_LIMIT)

    fixed("ShoulderBase", (.527,0,.575), (.129,.17,.135), METAL)
    fixed("ShoulderHousing", SHOULDER, (.069,.192), DARK, "Y")
    for i in (-1, 1):
        suffix = "L" if i > 0 else "R"
        fixed("ArmMount"+suffix, (.566,i*.073,.61), (.096,.029,.148), WHITE)
        fixed("ShoulderCap"+suffix, (.59,i*.098,.68), (.055,.014), GOLD, "Y")
        fixed("Pivot"+suffix, (.59,i*.106,.68), (.022,.008), METAL, "Y")
        shape(BOOM, "WristCap"+suffix, (.65,i*.064,0), (.028,.012), GOLD, "Y")
    shape(BOOM, "Beam", (.325,0,0), (.65,.04,.04), WHITE, solid=True)
    shape(BOOM, "Conduit", (.33,0,.024), (.54,.017,.009), GOLD)
    for j, x in enumerate((.088,.565)):
        shape(BOOM, f"Collar{j}", (x,0,0), (.044,.054,.06), METAL)
    shape(BOOM, "Wrist", (.65,0,0), (.036,.12), METAL, "Y", solid=True)
    # Open bucket, heel and two cheeks. The cutting edge ends 100 mm from the wrist.
    shape(BUCKET, "Blade", (.064,0,-.024), (.072,.12,.007), GOLD, solid=True)
    shape(BUCKET, "Heel", (.031,0,0), (.009,.12,.052), METAL, solid=True)
    for side, y in (("Left",.057), ("Right",-.057)):
        shape(BUCKET, side, (.064,y,0), (.072,.006,.05), GOLD, solid=True)
    shape(BUCKET, "Lip", (.095,0,-.02), (.010,.12,.012), WHITE)

    def hinge(path, a, b, anchor, bias, limits, stiffness, damping, torque):
        joint = UsdPhysics.RevoluteJoint.Define(stage, path)
        joint.CreateBody0Rel().SetTargets([a])
        joint.CreateBody1Rel().SetTargets([b])
        joint.CreateAxisAttr("Y")
        joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, anchor)))
        joint.CreateLocalPos1Attr((0,0,0))
        # A 60 degree bias keeps the 245 degree sweep away from the angle wrap.
        joint.CreateLocalRot0Attr(Gf.Quatf(Gf.Rotation(Gf.Vec3d.YAxis(), -bias).GetQuat()))
        joint.CreateLocalRot1Attr(Gf.Quatf(1))
        joint.CreateLowerLimitAttr(limits[0])
        joint.CreateUpperLimitAttr(limits[1])
        drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "angular")
        drive.CreateTypeAttr("force")
        drive.CreateTargetPositionAttr(bias)
        drive.CreateTargetVelocityAttr(0)
        drive.CreateStiffnessAttr(stiffness)
        drive.CreateDampingAttr(damping)
        drive.CreateMaxForceAttr(torque)

    hinge(SHOULDER_J, CHASSIS, BOOM, SHOULDER-ORIGINS[CHASSIS], 60, (-121,127), 12., .80, SHOULDER_LIMIT)
    hinge(WRIST_J, BOOM, BUCKET, (spec.REACH,0,0), 0, (-96,96), 2., .023, WRIST_LIMIT)
    camera = UsdGeom.Camera.Get(stage, "/World/StartView")
    camera.GetFocalLengthAttr().Set(27)
    camera.GetPrim().GetAttribute("xformOp:transform").Set(Gf.Matrix4d().SetLookAt(
        Gf.Vec3d(2.48,-3.17,2.39), Gf.Vec3d(.24,0,.56), Gf.Vec3d(0,0,1)).GetInverse())
    return stage


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--payload", type=float, default=0)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    target = OUT / ("P10_SR_check.usda" if args.check else "P10_SR.usda")
    scene = build(args.payload)
    if not scene.GetRootLayer().Export(str(target)):
        raise RuntimeError("P10-SR export failed")
    print(target)
