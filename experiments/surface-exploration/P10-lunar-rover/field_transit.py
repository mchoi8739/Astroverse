"""Run four flat legs in CPU PhysX, with separate closed bins and free sample bodies."""
import json
import math
import numpy as np
from pxr import Gf, UsdGeom, UsdPhysics, UsdShade

from sortie import ROOT, SITES, save
import sr_model as sr
import regolith as reg
from field_site import FLOOR, LID_Z, material
from finger_tools import install,DRIVES
from collect import HZ
from rover import set_motors

MARKS = (6.,14.,22.,0.)
LANDER_X = -3.25
LANDER_R = 1.65
ENVELOPE = .85   # conservative aft projection at the handoff
BODIES = [*sr.ORIGINS,DRIVES["talon"][0].body]


def centre(i):
    theta = math.pi+i*2*math.pi/3
    return sr.DESIGN.tray_x+sr.INDEX_R*math.cos(theta),sr.INDEX_R*math.sin(theta)


def matrix(values):
    x,y,z,a,b,c,d = values
    return Gf.Matrix4d(1.).SetRotate(Gf.Quatd(d,a,b,c)).SetTranslateOnly(Gf.Vec3d(x,y,z))


def pickup(path,site,manifest):
    """Re-express each sealed ID in its storage slot. Preserve all relative poses."""
    data = np.load(path/"measurements.npz")
    end = data["frames"][-1]
    ids = data["grains"].tolist()
    if data["ticks"][-1]!=manifest["steps"]:
        raise ValueError("Missing final sample observation")
    inv = Gf.Matrix4d(data["motion"][-1,0].tolist()).GetInverse()
    samples = list(material(manifest["seed"]))
    x,y = centre(SITES.index(site))
    cargo = {}
    for key in manifest["retained"]:
        _,_,_,r,dims,_ = samples[int(key[4:])]
        m = matrix(end[ids.index(key)].astype(float))*inv
        m.SetTranslateOnly(m.ExtractTranslation()+Gf.Vec3d(x-reg.BIN_X,y,0))
        cargo[site+"_"+key] = [m,r,dims,manifest["mass_kg"][key]]
    return cargo


def stage_for(cargo):
    stage = sr.build()
    reg.sampling_hardware(stage)
    install(stage,"talon")
    hull = stage.GetPrimAtPath(sr.CHASSIS)
    for p in list(hull.GetChildren()):
        if p.GetName().startswith(("Upper","Side0","Side1","Bin","Band","Opening",
                                  "EndWall","SideWall","EndGuide","SideGuide","Fence","RearFence","Backstop")):
            stage.RemovePrim(p.GetPath())
    stage.RemovePrim("/World/Pad")
    pad = UsdGeom.Plane.Define(stage,"/World/Pad")
    pad.CreateAxisAttr("Z")
    UsdPhysics.CollisionAPI.Apply(pad.GetPrim())
    reg.bind(pad.GetPrim(),UsdShade.Material.Get(stage,"/World/Traction"))
    liner = UsdShade.Material.Get(stage,"/World/ScoopLiner")
    for i,site in enumerate(SITES):
        x,y = centre(i)
        def fixed(label,dx,dy,z,size,tint=sr.METAL):
            reg.box(stage,sr.CHASSIS+"/Vault"+site+label,(x+dx,y+dy,z-.42),size,tint,liner)
        fixed("Base",0,0,FLOOR-.005,(.094,.094,.010))
        for j,s in enumerate((-1.,1.)):
            fixed("End"+str(j),s*.044,0,.454,(.006,.094,.10))
            fixed("Side"+str(j),0,s*.044,.454,(.082,.006,.10))
        fixed("Cap",0,0,LID_Z,(.094,.094,.004),(sr.GOLD,sr.CYAN,sr.WHITE)[i])
    mat = reg.material(stage,"Granular",.65,.48)
    for name,(m,r,dims,kg) in cargo.items():
        path = "/World/Return/"+name
        if dims:
            p = UsdGeom.Cube.Define(stage,path)
            p.CreateSizeAttr(1.)
        else:
            p = UsdGeom.Sphere.Define(stage,path)
            p.CreateRadiusAttr(r)
        p.AddTranslateOp().Set(m.ExtractTranslation()+Gf.Vec3d(0,0,.42+sr.START_OFFSET))
        p.AddOrientOp().Set(Gf.Quatf(m.ExtractRotationQuat().GetNormalized()))
        if dims:
            p.AddScaleOp().Set(dims)
        prim = p.GetPrim()
        UsdPhysics.RigidBodyAPI.Apply(prim)
        UsdPhysics.CollisionAPI.Apply(prim)
        UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(kg)
        reg.bind(prim,mat)
    return stage


def inspect(cargo,pose,base):
    inv = base.GetInverse()
    worst = 0.
    for key,spec in cargo.items():
        m = pose("/World/Return/"+key)*inv
        _,r,dims,_ = spec
        x,y,z = m.ExtractTranslation()
        a,b = centre(SITES.index(key[0]))
        dx,dy,dz = .5*np.asarray(dims)@abs(np.asarray(m)[:3,:3]) if dims else (r,r,r)
        error = max(abs(x-a)+dx-reg.HALF,abs(y-b)+dy-reg.HALF,
                    FLOOR-(z+.42-dz),z+.42+dz-(LID_Z-.002))
        if not np.isfinite(error) or error>.0005:
            raise ValueError(f"Bin containment {key} error {error:.7f} m")
        worst = max(worst,error)
        spec[0] = m
    return worst


def leg(app,folder,index,start,goal,cargo):
    import omni.physx
    import omni.usd
    from pxr import PhysxSchema
    from sr_drive import Rig
    path = folder/f"leg{index}.usda"
    source = stage_for(cargo)
    if not source.GetRootLayer().Export(str(path)):
        raise IOError(path)
    ctx = omni.usd.get_context()
    if not ctx.open_stage(str(path)):
        raise RuntimeError(path)
    for _ in range(6):
        app.update()
    stage = ctx.get_stage()
    stage.SetEditTarget(stage.GetSessionLayer())
    settings = PhysxSchema.PhysxSceneAPI.Apply(stage.GetPrimAtPath("/World/Physics"))
    settings.CreateTimeStepsPerSecondAttr(HZ)
    settings.CreateEnableGPUDynamicsAttr(False)
    settings.CreateBroadphaseTypeAttr("MBP")
    rig = Rig(stage)
    for p in stage.Traverse():
        if p.HasAPI(UsdPhysics.CollisionAPI) and (
                p.GetName().startswith("Vault") or str(p.GetPath()).startswith("/World/Return/")):
            PhysxSchema.PhysxCollisionAPI.Apply(p).GetContactOffsetAttr().Set(.00065)
        if p.GetName()[1:6]=="_Soil":
            PhysxSchema.PhysxRigidBodyAPI.Apply(p).CreateAngularDampingAttr(24.)
    if not rig.reports.attach_stage(ctx.get_stage_id()):
        raise RuntimeError("Stage not attached")
    sim = omni.physx.get_physx_interface()

    def pose(path):
        p = sim.get_rigidbody_transformation(path)
        if not p["ret_val"]:
            raise RuntimeError(path)
        return matrix([*p["position"],*p["rotation"]])

    direction = 1. if goal>start else -1.
    trace,motion = [],[]
    x = start
    speed = worst = trim = 0.
    stopped = checks = unsupported = gap_ticks = longest_gap = 0
    sim.start_simulation()
    try:
        for tick in range(200*HZ):
            t = (tick+1)/HZ
            stow = min(1.,t/12)
            rig.write(112*stow,reg.BIAS-104*stow)
            rem = max(0.,direction*(goal-x))
            command = min(.20,math.sqrt(.1*rem)) if t>14 else 0.
            speed += np.clip(command-speed,-.05/HZ,.05/HZ)
            feed = direction*sr.WHEEL_SPEED*speed/.2
            steer = trim*min(1.,speed/.05)
            set_motors(stage,(feed-steer,feed+steer))
            sim.update_simulation(1/HZ,tick/HZ)
            sim.update_transformations(False,False,False,False)
            rig.contacts(1/HZ)
            if rig.touching-rig.wheels:
                raise ValueError("Chassis or arm struck the ground")
            if t>1 and rig.touching!=rig.wheels:
                unsupported += 1
                gap_ticks += 1
                longest_gap = max(longest_gap,gap_ticks)
            else:
                gap_ticks = 0
            if gap_ticks>6:
                raise ValueError(f"Sustained wheel contact loss at {t}: {rig.wheels-rig.touching}")
            base = pose(sr.CHASSIS)
            yaw = math.atan2(base[0][1],base[0][0])
            trim = np.clip(-200.*yaw-85.*direction*base[3][1],-8.,8.)
            x = start+base[3][0]
            if x-ENVELOPE<LANDER_X+LANDER_R or abs(base[3][1])>.05:
                raise ValueError(f"Corridor violation at {t}, {base[3]}, heading {base[0]}")
            if t>14 and speed<.0001 and rem<.001:
                stopped += 1
            else:
                stopped = 0
            trace.append([t,x,base[3][1],direction*speed])
            if (tick+1)%6==0:
                motion.append([np.asarray(pose(p)).copy() for p in BODIES])
            if cargo and ((tick+1)%60==0 or stopped>=3*HZ):
                worst = max(worst,inspect(cargo,pose,base))
                checks += 1
            if stopped>=3*HZ:
                break
        else:
            raise RuntimeError(f"Failed to reach {goal}, x={x}")
    finally:
        sim.reset_simulation()
        rig.reports.detach_stage()
    a = np.array(trace)
    np.savez(folder/f"leg{index}.npz",trace=a,motion=motion)
    result = dict(index=index,start_m=start,target_m=goal,end_m=x,steps=len(trace),
                  unsupported=unsupported,longest_gap=longest_gap,checks=checks,
                  max_error_m=float(worst),grams=sum(v[3] for v in cargo.values())*1000,
                  ids=sorted(cargo),clearance_m=float(a[:,1].min()-ENVELOPE-LANDER_X-LANDER_R))
    print("LEG_OK",index,len(cargo),x,t,checks,unsupported,longest_gap,flush=True)
    return result


def run(app,version):
    folder = ROOT/version
    start = 0.
    cargo = {}
    legs = []
    for i,goal in enumerate(MARKS):
        row = leg(app,folder,i,start,goal,cargo)
        legs.append(row)
        if i<len(SITES):
            site = SITES[i]
            path = folder/site/"talon"
            station = json.loads((path/"station.json").read_text())
            if station["site"]!=site or station["lock_ticks"]!=360:
                raise ValueError("Missing closed bin")
            cargo.update(pickup(path,site,station))
            start = row["end_m"]+station["final_x_m"]
    save(folder/"transit.json",legs)
    print("TRANSIT_OK",flush=True)
