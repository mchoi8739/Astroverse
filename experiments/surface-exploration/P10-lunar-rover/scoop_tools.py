"""Interchangeable physical tools for P10-SR. Dimensions in metres."""

from pxr import Gf, UsdGeom, UsdPhysics, UsdShade

import regolith as reg
import sr_model as sr
from lunar_ground import mesh

TOOLS = ("original", "excavator", "rake", "hood", "gate")
ROOT = sr.OUT / "scoops"
GATE = sr.ROOT + "/Shutter"
SLIDE = sr.ROOT + "/ShutterDrive"
S = sr.BUCKET + "/"


def folder(tool, seed, relief=False, held_open=False, disable=None):
    if disable and tool!="hybrid":
        raise ValueError("Only hybrid trials support separate drive controls")
    if tool=="hybrid":
        from finger_tools import HYBRID_ROOT
        if relief or held_open or disable not in (None,"talon","sweep","both"):
            raise ValueError("Invalid hybrid trial profile")
        base = HYBRID_ROOT/("disable-"+disable) if disable else HYBRID_ROOT
        return base/str(int(seed))/tool
    if held_open and (relief or tool in TOOLS):
        raise ValueError("Use the open control only with standard powered tools")
    if tool not in TOOLS:
        import finger_tools
        if tool not in finger_tools.TOOLS:
            raise ValueError(tool)
        base = finger_tools.ROOT
    else:
        base = ROOT
    if held_open:
        base = base/"open"
    return (base/"relief" if relief else base) / str(int(seed)) / tool


def section(stage, liner, name, outline, y0, y1, color=sr.METAL):
    """Extrude a convex, counterclockwise X-Z profile into a solid collision hull."""
    points = [(x, y, z) for y in (y0, y1) for x, z in outline]
    n = len(outline)
    faces = []
    for i in range(1, n-1):
        faces.extend([(0, i, i+1), (n, n+i+1, n+i)])
    for i in range(n):
        j = (i+1) % n
        faces.extend([(i, i+n, j+n), (i, j+n, j)])
    prim = mesh(stage, S+name, points, faces, [(x*10, (y+z)*10) for x,y,z in points])
    UsdGeom.Mesh(prim).CreateDisplayColorAttr([color])
    UsdPhysics.CollisionAPI.Apply(prim)
    UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr("convexHull")
    reg.bind(prim, liner)


def excavator(stage, liner):
    # Faceted rolled bucket back. The separate facets leave the cavity open.
    for name in ("Blade", "Lip", "Left", "Right", "Heel"):
        stage.RemovePrim(S+name)
    back = [(.013,.041), (.013,.004), (.018,-.012), (.030,-.023),
            (.045,-.0275), (.080,-.0275)]
    inner = [(.019,.041), (.019,.005), (.024,-.008), (.034,-.0165),
             (.046,-.0205), (.080,-.0205)]
    for i in range(len(back)-1):
        section(stage, liner, f"Heel{i}", [back[i],back[i+1],inner[i+1],inner[i]],
                -.054, .054)
    cheek = back + [(.084,-.012), (.078,.008), (.045,.041)]
    for name, y in (("Left", .054), ("Right", -.060)):
        section(stage, liner, name, cheek, y, y+.006, sr.GOLD)
    # Keep the tooth roots flush with the inner floor. A raised tooth shoulder
    # caught chips at the transition even at the full downward pour angle.
    for i in range(5):
        y = (i-2)*.023
        section(stage, liner, f"Tooth{i}", [(.080,-.0275),(.100,-.0275),
                (.100,-.026),(.080,-.0205)], y-.007,y+.007, sr.WHITE)
    for i in range(4):
        y = (i-1.5)*.023
        section(stage, liner, f"Lip{i}", [(.080,-.0275),(.086,-.0275),
                (.086,-.025),(.080,-.0205)], y-.0045,y+.0045)


def rake(stage, liner):
    # Six 7 mm rails separated by through-slots. No floor under the tines.
    for name in ("Blade", "Lip"):
        stage.RemovePrim(S+name)
    for i in range(6):
        y = (i-2.5)*.0202
        section(stage, liner, f"Tine{i}", [(.029,-.0275),(.100,-.0275),
                (.100,-.026),(.078,-.0205),(.029,-.0205)], y-.0035, y+.0035)
    reg.box(stage, S+"HeelBrace", (.035,0,-.024), (.013,.113,.007), sr.GOLD, liner)


def hood(stage, liner):
    # Extend the cavity towards the wrist and cover the rear half.
    for name in ("Blade", "Heel", "Left", "Right"):
        stage.RemovePrim(S+name)
    reg.box(stage, S+"Blade", (.044,0,-.024), (.072,.12,.007), sr.METAL, liner)
    reg.box(stage, S+"Heel", (.011,0,.009), (.006,.12,.062), sr.METAL, liner)
    reg.box(stage, S+"PanelHood", (.036,0,.041), (.056,.12,.005), sr.WHITE, liner)
    for name, y in (("Left", .054), ("Right", -.060)):
        section(stage, liner, name, [(.008,-.021),(.100,-.021),(.100,.011),
                (.064,.040),(.008,.040)], y, y+.006, sr.GOLD)
    for i in range(3):
        reg.box(stage, S+f"Band{i}", (.036,(i-1)*.036,.044),
                (.056,.007,.003), sr.GOLD, liner)


def build(tool, seed=reg.SEED):
    if tool not in TOOLS:
        import finger_tools
        if tool not in finger_tools.DRIVES:
            raise ValueError(tool)
        return finger_tools.build(tool, seed)
    stage = reg.build(seed)
    if tool != "original":
        liner = UsdShade.Material.Get(stage, "/World/ScoopLiner")
        {"excavator": excavator, "rake": rake, "hood": hood, "gate": gate}[tool](stage, liner)
    return stage


def captures(tool, u, v, w):
    """Diagnostic centre envelope in the moving tool frame. Final scoring uses the bin."""
    if tool == "hood":
        return .014 < u < .100 and abs(v) < .054 and -.021 < w < .039
    if tool == "excavator":
        return .019 < u < .100 and abs(v) < .054 and -.021 < w < .041
    return .031 < u < .100 and abs(v) < .054 and -.021 < w < .026


def generate(tool, seed, relief=False, held_open=False, disable=None):
    path = folder(tool, seed, relief, held_open, disable)
    path.mkdir(parents=True, exist_ok=True)
    stage = build(tool, seed)
    if relief:
        layer = stage.GetRootLayer()
        layer.customLayerData = dict(layer.customLayerData, shallowCut=True)
    if not stage.GetRootLayer().Export(str(path/"Regolith_check.usda")):
        raise RuntimeError("Could not export comparison scene")
    print(f"Built {tool} seed {seed}", flush=True)


STROKE = .046
ANCHOR = Gf.Vec3d(.092, 0, .048)
DOOR_SIZE = (.003, .098, .045)


def gate(stage, liner):
    """A real prismatic drive: the shutter can stall on material in its path."""
    for sign, label in ((-1, "R"), (1, "L")):
        reg.box(stage, S+"Rail"+label, (.092, sign*.052, .028),
                (.012,.004,.090), sr.WHITE, liner)
        reg.box(stage, S+"BandMotor"+label, (.092, sign*.052, .073),
                (.013,.014,.008), sr.GOLD, liner)
    reg.box(stage, S+"CrossBar", (.092, 0, .075), (.012,.105,.004), sr.METAL, liner)
    shutter = UsdGeom.Xform.Define(stage, GATE)
    origin = stage.GetPrimAtPath(sr.BUCKET).GetAttribute("xformOp:translate").Get()
    shutter.AddTranslateOp().Set(origin+ANCHOR)
    shutter.AddOrientOp().Set(Gf.Quatf(1))
    UsdPhysics.RigidBodyAPI.Apply(shutter.GetPrim())
    reg.box(stage, GATE+"/BandShutter", (0,0,0), DOOR_SIZE, sr.GOLD, liner)
    mass = .036
    a,b,c = DOOR_SIZE
    api = UsdPhysics.MassAPI.Apply(shutter.GetPrim())
    api.CreateMassAttr(mass)
    api.CreateCenterOfMassAttr((0,0,0))
    api.CreateDiagonalInertiaAttr(Gf.Vec3f(b*b+c*c, a*a+c*c, a*a+b*b)*(mass/12))
    api.CreatePrincipalAxesAttr(Gf.Quatf(1))
    joint = UsdPhysics.PrismaticJoint.Define(stage, SLIDE)
    joint.CreateBody0Rel().SetTargets([sr.BUCKET])
    joint.CreateBody1Rel().SetTargets([GATE])
    joint.CreateAxisAttr("Z")
    joint.CreateLocalPos0Attr(Gf.Vec3f(ANCHOR))
    joint.CreateLocalPos1Attr((0,0,0))
    joint.CreateLowerLimitAttr(-STROKE)
    joint.CreateUpperLimitAttr(0.)
    # Sliding guides are represented by the joint. Contact stays on for all other bodies.
    joint.CreateCollisionEnabledAttr(False)
    drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "linear")
    drive.CreateTypeAttr("force")
    drive.CreateTargetPositionAttr(0.)
    drive.CreateTargetVelocityAttr(0.)
    drive.CreateStiffnessAttr(1600.)
    drive.CreateDampingAttr(14.)
    drive.CreateMaxForceAttr(2.)


def shutter_target(phase, fraction):
    if phase == "CURL":
        return -STROKE * fraction
    if phase in ("LIFT", "TRANSFER", "FOLD"):
        return -STROKE
    if phase == "HOLD":
        return -STROKE * (1-fraction)
    return 0.
