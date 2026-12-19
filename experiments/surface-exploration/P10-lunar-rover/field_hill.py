"""Full payload, pad coordinates. Rotating gravity is equivalent to tilting the track."""
import math
import numpy as np

from sortie import ROOT,save
from collect import HZ
from sr_model import build,CHASSIS,WHEELS,ROOT as VEHICLE,WHEEL_SPEED
from rover import set_motors
from sizing import G,RADIUS,masses
from regolith import sampling_hardware,BIAS
from finger_tools import install

PHASES = (("stow",12,0),("park",3,0),("restart",4,1),("climb",7,1),
          ("brake",4,0),("hold",3,0),("reverse",4,-1),("descend",7,-1),
          ("stop",4,0),("finish",3,0))


def metrics(rows):
    labels = np.repeat([p[0] for p in PHASES],[p[1]*HZ for p in PHASES])
    a = np.asarray(rows)
    if len(labels)!=len(a) or not np.isfinite(a).all():
        raise ValueError("Incomplete traverse")
    d = a[:,1]
    wheel = np.unwrap(np.radians(a[:,2:6]),axis=0).mean(axis=1)*RADIUS
    spans = {name: np.flatnonzero(labels==name) for name,_,_ in PHASES}
    def segment(name):
        i,j = spans[name][HZ],spans[name][-1]
        v = (d[j]-d[i])*HZ/(j-i)
        return dict(speed_m_s=v, slip=1-(d[j]-d[i])/(wheel[j]-wheel[i]),
                    metre_s=(np.argmax(abs(d[i:j]-d[i])>=1))/HZ)
    def delta(name):
        v = d[spans[name]]
        return float(v[-1]-v[0])
    start = d[spans["restart"]]
    return dict(up=segment("climb"),down=segment("descend"),
                brake_up_m=delta("brake"),brake_down_m=-delta("stop"),
                drift_m=max(abs(delta(p)) for p in ("park","hold","finish")),
                rollback_m=float(start[0]-start.min()),
                lost_ticks=int(np.count_nonzero(a[HZ:,6]<4)),max_cross_m=float(max(abs(a[:,7]))),
                stow_error_deg=float(max(abs(a[15*HZ:,8]-112))))


def run(app,version,name):
    import omni.physx
    import omni.usd
    from pxr import UsdPhysics,PhysxSchema,Gf
    from sr_drive import Rig
    folder = ROOT/version
    folder.mkdir(exist_ok=True)
    path = folder/(name+".usda")
    grade = 10 if name=="grade" else 0
    scene = build(1.)
    sampling_hardware(scene)
    install(scene,"talon")
    t = math.radians(grade)
    phys = UsdPhysics.Scene.Get(scene,"/World/Physics")
    phys.GetGravityDirectionAttr().Set((-math.sin(t),0.,-math.cos(t)))
    if not scene.GetRootLayer().Export(str(path)):
        raise IOError(path)
    ctx = omni.usd.get_context()
    if not ctx.open_stage(str(path)):
        raise IOError(path)
    for _ in range(6):
        app.update()
    stage = ctx.get_stage()
    stage.SetEditTarget(stage.GetSessionLayer())
    settings = PhysxSchema.PhysxSceneAPI.Apply(stage.GetPrimAtPath("/World/Physics"))
    settings.CreateTimeStepsPerSecondAttr(HZ)
    settings.CreateEnableGPUDynamicsAttr(False)
    settings.CreateBroadphaseTypeAttr("MBP")
    rig = Rig(stage)
    if not rig.reports.attach_stage(ctx.get_stage_id()):
        raise RuntimeError("Stage not attached")
    wheels = [VEHICLE+"/"+k for k in WHEELS]
    damper = UsdPhysics.DriveAPI.Get(stage.GetPrimAtPath(VEHICLE+"/AxleFrontLeft"),
                                    "angular").GetDampingAttr().Get()
    bias = masses()[1]*G*math.sin(t)*RADIUS/(4*damper)
    sim = omni.physx.get_physx_interface()

    def pose(path):
        p = sim.get_rigidbody_transformation(path)
        if not p["ret_val"]:
            raise RuntimeError(path)
        x,y,z,w = p["rotation"]
        return Gf.Matrix4d(1.).SetRotate(Gf.Quatd(w,x,y,z)).SetTranslateOnly(Gf.Vec3d(*p["position"]))

    def angle(path,inv):
        m = pose(path)*inv
        return math.degrees(math.atan2(m[2][0],m[0][0]))

    rows = []
    last = 0.
    sim.start_simulation()
    try:
        for phase,duration,speed in PHASES:
            for i in range(duration*HZ):
                u = (i+1)/(duration*HZ)
                stow = u if phase=="stow" else 1.
                rig.write(112*stow,BIAS-104*stow)
                target = bias+WHEEL_SPEED*(last+(speed-last)*u)
                set_motors(stage,(target,target))
                sim.update_simulation(1/HZ,len(rows)/HZ)
                sim.update_transformations(False,False,False,False)
                rig.contacts(1/HZ)
                if (rig.touching-rig.wheels):
                    raise RuntimeError("Unintended contact with the pad")
                m = pose(CHASSIS)
                inv = m.GetInverse()
                rows.append([target,m[3][0],*[angle(p,inv) for p in wheels],
                             len(rig.touching),m[3][1],-angle(rig.boom,inv)])
            last = speed
    finally:
        sim.reset_simulation()
    result = dict(grade_deg=grade,ballast_kg=rig.payload,bias_deg_s=bias,**metrics(rows))
    np.save(folder/(name+".npy"),rows)
    save(folder/(name+".json"),result)
    print("HILL_OK",result,flush=True)
