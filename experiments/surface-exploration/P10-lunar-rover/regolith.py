"""P10-SR granular experiment. Author the terrain and free grains at t=0 only."""
import math
import numpy as np

from open_ground import GROUND, ground_grid, elevation, scatter
from lunar_ground import mesh

from pxr import Gf, UsdGeom, UsdLux, UsdPhysics, UsdShade

import sr_model as sr
from sr_model import CHASSIS, BUCKET

GRAINS = "/World/Grains"
BIN_X = sr.DESIGN.tray_x - sr.INDEX_R
HALF = .041
FLOOR, RIM = .404, .504
BIAS = 80.
WRIST_LIMIT = 172.
FORK_Y = .081
SEED = 731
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


def cutting_edge(stage, liner):
    # A 20 mm bevel ends at the original 100 mm reach. The collision hull
    # follows the same ramp as the visible edge, down to the 1 mm toe.
    stage.RemovePrim(BUCKET+"/Lip")
    stage.RemovePrim(BUCKET+"/Blade")
    box(stage,BUCKET+"/Blade",(.054,0,-.024),(.052,.12,.007),sr.METAL,liner)
    section = [(.080,-.0275),(.100,-.0275),(.100,-.0265),(.080,-.0205)]
    points = [(x,y,z) for y in (-.060,.060) for x,z in section]
    triangles = [(0,1,2),(0,2,3),(4,6,5),(4,7,6)]
    for i in range(4):
        j = (i+1)%4
        triangles.extend([(i,i+4,j+4),(i,j+4,j)])
    lip = mesh(stage,BUCKET+"/Lip",points,triangles,
               [(10*x,10*(y+z)) for x,y,z in points])
    UsdGeom.Mesh(lip).CreateDisplayColorAttr([sr.WHITE])
    UsdPhysics.CollisionAPI.Apply(lip)
    UsdPhysics.MeshCollisionAPI.Apply(lip).CreateApproximationAttr("convexHull")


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
        fixture(f"Fence{i}",BIN_X+.038,sign*.103,.595,(.26,.006,.088),sr.METAL)
    # The cutting edge tips down through the fork. The front guide returns
    # particles with forward velocity to the first bin.
    fixture("Backstop",BIN_X+.129,0,.590,(.006,.202,.105),sr.GOLD,(0,45,0))
    fixture("RearFence",BIN_X-.094,0,.59,(.006,.202,.073),sr.METAL)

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

    cutting_edge(stage,liner)
    for child in stage.GetPrimAtPath(BUCKET).GetChildren():
        if child.HasAPI(UsdPhysics.CollisionAPI):
            bind(child, liner)
    joint = UsdPhysics.RevoluteJoint.Get(stage, sr.WRIST_J)
    joint.GetLocalRot0Attr().Set(Gf.Quatf(Gf.Rotation(Gf.Vec3d.YAxis(),BIAS).GetQuat()))
    joint.CreateCollisionEnabledAttr(True)
    joint.GetLowerLimitAttr().Set(-WRIST_LIMIT)
    joint.GetUpperLimitAttr().Set(WRIST_LIMIT)
    UsdPhysics.DriveAPI.Get(joint.GetPrim(), "angular").GetTargetPositionAttr().Set(-BIAS)


def ground(stage):
    for name in ("Pad","Markings","Sky"):
        stage.RemovePrim("/World/"+name)
    points, faces = ground_grid()
    surface = mesh(stage,GROUND,points,faces)
    UsdGeom.Mesh(surface).CreateDisplayColorAttr([(.142,.136,.13)])
    UsdPhysics.CollisionAPI.Apply(surface)
    UsdPhysics.MeshCollisionAPI.Apply(surface).CreateApproximationAttr("none")
    bind(surface,UsdShade.Material.Get(stage,"/World/Traction"))
    sun = UsdLux.DistantLight.Get(stage, "/World/Sun")
    sun.GetIntensityAttr().Set(1420)
    fill = UsdLux.DistantLight.Define(stage,"/World/Bounce")
    fill.CreateIntensityAttr(460.)
    fill.AddRotateXYZOp().Set((-28,38,0))
    top = UsdLux.DistantLight.Define(stage, "/World/InspectionLight")
    top.CreateIntensityAttr(650.)
    top.CreateAngleAttr(8.)

    return points


def grains(stage, points, seed=SEED, *, layout=None):
    mat = material(stage, "Granular", .65, .48)
    UsdGeom.Xform.Define(stage, GRAINS)
    samples = list(scatter(seed) if layout is None else layout)
    xy = np.array([item[:2] for item in samples])
    surface = elevation(points,*xy.T)
    for index,(x,y,layer,radius,size,yaw) in enumerate(samples):
        path = GRAINS + ("/Rock" if size else "/Soil") + f"{index:04d}"
        if size:
            obj = UsdGeom.Cube.Define(stage, path)
            obj.CreateSizeAttr(1.)
            mass = math.prod(size)*ROCK_RHO
            colour = (.29,.23,.18)
        else:
            obj = UsdGeom.Sphere.Define(stage, path)
            obj.CreateRadiusAttr(radius)
            mass = 4*math.pi*radius**3*DUST_RHO/3
            grey = .21 + (radius-.0055)*38
            colour = (grey,grey*.98,grey*.94)
        # Leave space for the rough substrate and for inter-layer height differences.
        z = float(surface[index])+.012+layer*.023
        obj.AddTranslateOp().Set((x,y,z))
        obj.AddOrientOp().Set(Gf.Quatf(Gf.Rotation(Gf.Vec3d.ZAxis(),yaw).GetQuat()))
        if size:
            obj.AddScaleOp().Set(size)
        obj.CreateDisplayColorAttr([colour])
        prim = obj.GetPrim()
        UsdPhysics.RigidBodyAPI.Apply(prim)
        UsdPhysics.CollisionAPI.Apply(prim)
        UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(mass)
        bind(prim, mat)


def build(seed=SEED):
    stage = sr.build(0.)
    stage.GetRootLayer().customLayerData = {"payloadKg":0.0,"seed":seed,"vehicle":"P10-SR"}
    sampling_hardware(stage)
    grains(stage,ground(stage),seed)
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
