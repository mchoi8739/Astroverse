"""P10-SR granular experiment. Author the terrain and free grains at t=0 only."""
import math
import random

from pxr import Gf, UsdGeom, UsdLux, UsdPhysics, UsdShade

import sr_model as sr
from sr_model import CHASSIS, BUCKET

BED = "/World/Bed"
GRAINS = "/World/Grains"
BIN_X = sr.DESIGN.tray_x - sr.INDEX_R
HALF = .041
FLOOR, RIM = .404, .504
BIAS = 36.
WRIST_LIMIT = 130.
FORK_Y = .081
DEPTH = .050
SEED = 731
DUST_R = .008
DUST_RHO, ROCK_RHO = 2700., 3000.


def material(stage, name, friction, dynamic):
    mat = UsdShade.Material.Define(stage, "/World/" + name)
    api = UsdPhysics.MaterialAPI.Apply(mat.GetPrim())
    api.CreateStaticFrictionAttr(friction)
    api.CreateDynamicFrictionAttr(dynamic)
    api.CreateRestitutionAttr(0.)
    return mat


def bind(prim, mat):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat, materialPurpose="physics")


def box(stage, path, xyz, size, color, mat, rotate=None, hidden=False):
    obj = UsdGeom.Cube.Define(stage, path)
    obj.CreateSizeAttr(1.)
    obj.AddTranslateOp().Set(xyz)
    if rotate:
        obj.AddRotateXYZOp().Set(rotate)
    obj.AddScaleOp().Set(size)
    obj.CreateDisplayColorAttr([color])
    if hidden:
        obj.CreateVisibilityAttr("invisible")
    UsdPhysics.CollisionAPI.Apply(obj.GetPrim())
    bind(obj.GetPrim(), mat)
    return obj


def sampling_hardware(stage):
    liner = material(stage, "ScoopLiner", .32, .22)
    # The mass model is unchanged. Split the original solid collision proxy around the well.
    for name in ("HullCollider", "Bin1", "Band1", "Opening1"):
        stage.RemovePrim(CHASSIS + "/" + name)

    def fixture(name, x, y, z, size, color=sr.METAL, rotation=None, hidden=False):
        box(stage, CHASSIS+"/"+name, (x,y,z-.42), size, color, liner, rotation, hidden)

    fixture("LowerHull", 0,0,.347, (1.12,.83,.094), hidden=True)
    for i, (lo, hi) in enumerate(((-.56, BIN_X-.103), (BIN_X+.103, .56))):
        fixture("Upper"+str(i), (lo+hi)/2,0,.473, (hi-lo,.83,.154), hidden=True)
    for i, sign in enumerate((-1,1)):
        fixture("Side"+str(i), BIN_X, sign*.26, .473, (.206,.31,.154), hidden=True)
    fixture("BinFloor", BIN_X,0,FLOOR-.005, (.10,.10,.010), sr.DARK)
    for i, sign in enumerate((-1,1)):
        fixture(f"EndWall{i}", BIN_X+sign*(HALF+.003), 0, .454, (.006,.094,.10), sr.GOLD)
        fixture(f"SideWall{i}", BIN_X,sign*(HALF+.003),.454, (.082,.006,.10), sr.GOLD)
        # Four sloped walls guide particles from a wide lip into the open box.
        fixture(f"EndGuide{i}", BIN_X+sign*.068,0,.529,(.005,.19,.076),
                sr.GOLD, (0,sign*45,0))
        fixture(f"SideGuide{i}", BIN_X,sign*.068,.529,(.19,.005,.076),
                sr.METAL, (-sign*45,0,0))
        fixture(f"Fence{i}", BIN_X-.025, sign*.103, .595,(.39,.006,.088),sr.METAL)
        fixture(f"AftGuard{i}", BIN_X-.163, sign*.102, .715,(.15,.006,.156),sr.METAL)
    fixture("Backstop",BIN_X+.129,0,.590,(.006,.192,.105),sr.GOLD,(0,45,0))
    # The scoop rotates up and over the heel. Widen the aft mouth for the returning stream.
    fixture("RearRamp",BIN_X-.163,0,.672,(.006,.202,.274),sr.METAL,(0,-31,0))
    fixture("RearFence",BIN_X-.233,0,.823,(.006,.202,.072),sr.METAL)

    # A clevis carries the scoop on two side journals. No central shaft crosses
    # the cup. The final 140 mm of the old beam lay in the folded scoop's sweep.
    for name in ("Beam","Collar1","Conduit","Wrist","WristCapL","WristCapR"):
        stage.RemovePrim(sr.BOOM+"/"+name)
    def arm(name, pos, dims, color=sr.METAL):
        box(stage,sr.BOOM+"/"+name,pos,dims,color,liner)

    arm("Beam",(.247,0,0),(.494,.04,.04),sr.WHITE)
    arm("Crosshead",(.49,0,0),(.036,.18,.044))
    for sign, tag in ((1,"L"),(-1,"R")):
        arm("Fork"+tag,(.57,sign*FORK_Y,0),(.16,.018,.034),sr.WHITE)
        cap = UsdGeom.Cylinder.Define(stage,sr.BOOM+"/WristCap"+tag)
        cap.CreateAxisAttr("Y")
        cap.CreateRadiusAttr(.026)
        cap.CreateHeightAttr(.020)
        cap.AddTranslateOp().Set((.65,sign*FORK_Y,0))
        cap.CreateDisplayColorAttr([sr.GOLD])
        UsdPhysics.CollisionAPI.Apply(cap.GetPrim())
        bind(cap.GetPrim(),liner)
        box(stage,BUCKET+"/Lug"+tag,(.013,sign*.057,0),(.044,.006,.022),sr.METAL,liner)
        # The pin is coaxial with the joint, fixed to the scoop, with its outer
        # end seated in the bearing. Only the external solids are colliders.
        pin = UsdGeom.Cylinder.Define(stage,BUCKET+"/Pin"+tag)
        pin.CreateAxisAttr("Y")
        pin.CreateRadiusAttr(.008)
        pin.CreateHeightAttr(.036)
        pin.AddTranslateOp().Set((0,sign*.075,0))
        pin.CreateDisplayColorAttr([sr.METAL])

    for child in stage.GetPrimAtPath(BUCKET).GetChildren():
        if child.HasAPI(UsdPhysics.CollisionAPI):
            bind(child, liner)
    joint = UsdPhysics.RevoluteJoint.Get(stage, sr.WRIST_J)
    joint.GetLocalRot0Attr().Set(Gf.Quatf(Gf.Rotation(Gf.Vec3d.YAxis(),BIAS).GetQuat()))
    joint.CreateCollisionEnabledAttr(True)
    joint.GetLowerLimitAttr().Set(-WRIST_LIMIT)
    joint.GetUpperLimitAttr().Set(WRIST_LIMIT)
    UsdPhysics.DriveAPI.Get(joint.GetPrim(), "angular").GetTargetPositionAttr().Set(-BIAS)


def bed(stage):
    soil = material(stage, "Compacted", .90, .75)
    UsdGeom.Xform.Define(stage, BED)
    # Finite volume of loose overburden above a compacted shelf.
    basalt = (.142,.136,.13)
    box(stage,BED+"/Shelf",(1.065,0,DEPTH/2),(.43,.36,DEPTH),basalt,soil)
    box(stage,BED+"/EdgeLip",(.962,0,.051),(.009,.21,.003),basalt,soil)
    box(stage,BED+"/Back",(1.146,0,.085),(.026,.27,.07),basalt,soil)
    for i, sign in enumerate((-1,1)):
        box(stage,BED+f"/Edge{i}",(1.045,sign*.114,.074),(.20,.025,.048),basalt,soil)
    stage.RemovePrim("/World/Markings")
    stage.RemovePrim("/World/Sky")
    pad = UsdGeom.Cube.Get(stage, "/World/Pad")
    pad.GetDisplayColorAttr().Set([(.14,.135,.128)])
    sun = UsdLux.DistantLight.Get(stage, "/World/Sun")
    sun.GetIntensityAttr().Set(1420)
    fill = UsdLux.DistantLight.Define(stage,"/World/Bounce")
    fill.CreateIntensityAttr(460.)
    fill.AddRotateXYZOp().Set((-28,38,0))
    top = UsdLux.DistantLight.Define(stage, "/World/InspectionLight")
    top.CreateIntensityAttr(650.)
    top.CreateAngleAttr(8.)

    # Visual-only apron. Physics uses the level pad and the compacted shelf.
    rng = random.Random(21)
    terrain = UsdGeom.Mesh.Define(stage, "/World/Apron")
    vertices, triangles, colors = [], [], []
    n = 151
    craters = [(rng.uniform(-3,4), rng.uniform(-3,3), rng.uniform(.12,.49))
               for _ in range(28)]
    for i in range(n):
        for j in range(n):
            x,y = (i-70)*.0625, (j-75)*.0625
            r = max(abs(y)-.70, abs(x-.4)-1.1, 0.)
            height = (.063*math.sin(x*3+y*2) + .017*math.sin(x*8-y*7)
                      + .11*math.cos(y*2-x) + rng.uniform(-.008,.008))
            for cx,cy,rad in craters:
                d = math.hypot(x-cx, y-cy) / rad
                if d < 1.3:
                    height += rad*(.10*math.exp(-((d-1)/.17)**2)-.28*max(0,1-d*d))
            z = -.006 + min(r,1.)*(.19 + height)
            vertices.append((x,y,z))
            if i and j:
                k = i*n+j
                triangles.extend([k-n-1,k-1,k,k-n-1,k,k-n])
                shade = rng.uniform(.12,.15)
                colors.extend([(shade,shade*.97,shade*.94)]*2)
    terrain.CreatePointsAttr(vertices)
    terrain.CreateFaceVertexIndicesAttr(triangles)
    terrain.CreateFaceVertexCountsAttr([3]*(len(triangles)//3))
    terrain.CreateSubdivisionSchemeAttr("none")
    terrain.CreateDisplayColorPrimvar(UsdGeom.Tokens.uniform).Set(colors)


def grains(stage, seed=SEED):
    rng = random.Random(seed)
    mat = material(stage, "Granular", .65, .48)
    UsdGeom.Xform.Define(stage, GRAINS)
    pitch = .0175
    count = 0
    for k in range(3):
        for j in range(-5,6):
            for i in range(9):
                if k == 2 and (abs(j)>4 or i<3):
                    continue
                x = .987 + i*pitch + rng.uniform(-.0004,.0004)
                y = j*pitch + rng.uniform(-.0004,.0004)
                z = DEPTH + .010 + k*pitch
                # Angular chips are separate dynamic convex objects, not reclassified soil.
                rock = k in (1,2) and (2*i+3*j+k)%4==0
                path = GRAINS + ("/Rock" if rock else "/Soil") + f"{count:04d}"
                if rock:
                    obj = UsdGeom.Cube.Define(stage, path)
                    obj.CreateSizeAttr(1.)
                    size = tuple(rng.uniform(.0125,.016) for _ in range(3))
                    mass = math.prod(size)*ROCK_RHO
                    colour = (.41,.24,.11)
                else:
                    obj = UsdGeom.Sphere.Define(stage, path)
                    obj.CreateRadiusAttr(DUST_R)
                    mass = 4*math.pi*DUST_R**3*DUST_RHO/3
                    grey = rng.uniform(.22,.40)
                    colour = (grey,grey*.98,grey*.94)
                obj.AddTranslateOp().Set((x,y,z))
                obj.AddOrientOp().Set(Gf.Quatf(1))
                if rock:
                    obj.AddScaleOp().Set(size)
                obj.CreateDisplayColorAttr([colour])
                prim = obj.GetPrim()
                UsdPhysics.RigidBodyAPI.Apply(prim)
                UsdPhysics.CollisionAPI.Apply(prim)
                UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(mass)
                bind(prim, mat)
                count += 1


def build(seed=SEED):
    stage = sr.build(0.)
    stage.GetRootLayer().customLayerData = {"payloadKg":0.0,"seed":seed,"vehicle":"P10-SR"}
    sampling_hardware(stage)
    bed(stage)
    grains(stage, seed)
    for name, eye, centre, lens in [
            ("DigView",(1.52,-.85,.64),(1.045,0,.125),33),
            ("BinView",(-.23,-.47,1.31),(.075,0,.587),31),
            ("AuditView",(.070,-.035,.92),(.070,0,.48),24),
            ("Profile",(.50,-3.30,1.10),(.38,0,.68),23)]:
        cam = UsdGeom.Camera.Define(stage,"/World/"+name)
        cam.CreateFocalLengthAttr(lens)
        cam.CreateClippingRangeAttr((.003, 100.))
        cam.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(
            Gf.Vec3d(*eye),Gf.Vec3d(*centre),Gf.Vec3d(0,0,1)).GetInverse())
    return stage


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    sr.OUT.mkdir(exist_ok=True)
    scene = build(args.seed)
    filename = "Regolith_check.usda" if args.check else "Regolith.usda"
    if not scene.GetRootLayer().Export(str(sr.OUT / filename)):
        raise RuntimeError("Stage export failed")
    print(filename, len(scene.GetPrimAtPath(GRAINS).GetChildren()), "particles")
