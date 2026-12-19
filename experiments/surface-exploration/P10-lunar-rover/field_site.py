"""Persistent site beds. The scoop, every grain and the shutter stay in one PhysX scene."""
import math
import random
import numpy as np
from pxr import Gf, UsdGeom, UsdPhysics, UsdShade, Vt

import sr_model as sr
import regolith as reg
from collect import HZ, STEPS
from finger_tools import install
from talon_control import Controller
from sortie import ROOT,SITES,stamp,save
from drive_energy import signals

FLOOR = reg.RIM-.0005/(2*reg.HALF)**2
LID = sr.ROOT+"/SampleLid"
STROKE = .096
SLIDE = sr.ROOT+"/CloseSample"
LID_Z = .507
MAX_ATTEMPTS = 13
SEEDS = (940,941,942)


def material(seed):
    """Staggered loose material with a ragged perimeter across the working strip."""
    rng = random.Random(seed)
    for layer in range(4):
        for i in range(97):
            for j in range(-4,5):
                if abs(j)>3.45-layer*.25+rng.uniform(-.9,.9) or rng.random()<.08:
                    continue
                x = .919+i*.020+rng.uniform(-.0008,.0008)+.007*(layer%2)
                y = j*.020+rng.uniform(-.0008,.0008)+.008*math.sin(6*x)
                size = tuple(rng.uniform(.011,.0128) for _ in range(3)) if rng.random()<.16 else None
                radius = math.hypot(*size[:2])/2 if size else rng.uniform(.006,.008)
                yield x,y,layer,radius,size,rng.uniform(-180,180)


def prepare(site,directory):
    seed = SEEDS[SITES.index(site)]
    stage = sr.build()
    stage.GetRootLayer().customLayerData = dict(payloadKg=0.,seed=seed,vehicle="P10-SR")
    reg.sampling_hardware(stage)
    install(stage,"talon")
    grid = reg.ground(stage)
    # Extend the dense central mesh to the end of the traverse.
    grid[:,3:-2,0] = np.linspace(.36,3.22,grid.shape[1]-5)
    grid[:,-2,0] = 3.8
    x,y = grid[:,:,0],grid[:,:,1]
    # Flat wheel paths and a low central ridge. No containing walls or backing plate.
    grid[:,:,2] = (.035+.001*np.sin(13*x+32*y))*np.clip((.35-abs(y))/.20,0,1)*np.clip((x-.62)/.24,0,1)
    grid[:,-2:,2] = 0.
    obj = UsdGeom.Mesh.Get(stage,reg.GROUND)
    obj.GetPointsAttr().Set(Vt.Vec3fArray.FromNumpy(grid.reshape(-1,3).astype('f')))
    obj.GetExtentAttr().Set([(-5.,-5.,-.001),(5.,5.,.037)])
    reg.grains(stage,grid,seed,layout=material(seed))
    # Reserve capacity for the previously sealed stations at the design limit.
    hull = stage.GetPrimAtPath(sr.CHASSIS)
    mass = UsdPhysics.MassAPI(hull).GetMassAttr()
    mass.Set(mass.Get()-.022+SITES.index(site)/3.)
    def move(name,xyz):
        stage.GetPrimAtPath(sr.CHASSIS+"/"+name).GetAttribute("xformOp:translate").Set(Gf.Vec3d(*xyz))
    move("BinFloor",(reg.BIN_X,0.,FLOOR-.005-.42))
    for i in range(2):
        for s in ("EndGuide","SideGuide"):
            name = s+str(i)
            point = stage.GetPrimAtPath(sr.CHASSIS+"/"+name).GetAttribute("xformOp:translate").Get()
            move(name,(point[0],point[1],point[2]+.011))
    move("Upper0",(-.38,0,.053))
    stage.GetPrimAtPath(sr.CHASSIS+"/Upper0").GetAttribute("xformOp:scale").Set((.36,.83,.154))
    origin = Gf.Vec3d(reg.BIN_X-STROKE,0,LID_Z-.42)
    lid = UsdGeom.Xform.Define(stage,LID)
    lid.AddTranslateOp().Set(origin+Gf.Vec3d(0,0,.42+sr.START_OFFSET))
    lid.AddOrientOp().Set(Gf.Quatf(1))
    UsdPhysics.RigidBodyAPI.Apply(lid.GetPrim())
    UsdPhysics.MassAPI.Apply(lid.GetPrim()).CreateMassAttr(.022)
    reg.box(stage,LID+"/Plate",(0,0,0),(.094,.094,.004),sr.CYAN,
            UsdShade.Material.Get(stage,"/World/ScoopLiner"))
    joint = UsdPhysics.PrismaticJoint.Define(stage,SLIDE)
    joint.CreateBody0Rel().SetTargets([sr.CHASSIS])
    joint.CreateBody1Rel().SetTargets([LID])
    joint.CreateLocalPos0Attr(origin)
    joint.CreateAxisAttr("X")
    joint.CreateLowerLimitAttr(0.)
    joint.CreateUpperLimitAttr(STROKE)
    drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(),"linear")
    drive.CreateTypeAttr("force")
    drive.CreateTargetPositionAttr(0.)
    drive.CreateStiffnessAttr(1800.)
    drive.CreateDampingAttr(14.)
    drive.CreateMaxForceAttr(8.)
    stamp(directory,stage,seed)


def weigh(ids,mass):
    return [sum(mass[k] for k in sorted(ids) if k.startswith(prefix))*1000
            for prefix in ("Soil","Rock")]


def enough(grams):
    return grams[0]>=200 and grams[1]>=50


def run(app,capture,version,site):
    import collect
    path = ROOT/version/site/"talon"
    prepare(site,path)

    class Station(capture):
        floor = FLOOR

        def __init__(self):
            super().__init__(path)
            self.controller = Controller()
            self.history,self.stops,self.frames,self.loads,self.motion = [],[],[],[],[]
            self.arrivals = set()
            self.held = set()
            self.tripped = False

        def bind(self,sim,rig,active,parts,radii):
            super().bind(sim,rig,active,parts,radii)
            self.target = UsdPhysics.DriveAPI.Get(rig.stage.GetPrimAtPath(SLIDE),"linear").GetTargetPositionAttr()
            self.mass = {k:float(v[1]) for k,v in parts.items()}
            self.lid = []
            self.covered = 0
            self.snapshot_ticks = []

        def program(self):
            yield from STEPS[:3]
            for n in range(MAX_ATTEMPTS):
                self.pass_id = n+1
                self.controller.__init__()
                self.tripped = False
                self.start = len(self.rows)
                if n:
                    yield ("DEPLOY",11.4,0,0,0)
                    yield ("BACK",.95,0,0,-14)
                    yield ("STOP",.4,0,0,0)
                left = 1000./3-sum(weigh(self.inside,self.mass)) if self.history else 1000./3
                relief = .85 if left<75 else .4 if left<105 else 0.
                for phase,seconds,a,p,speed in STEPS[3:]:
                    if phase in ("ALIGN","CUT"):
                        a += relief
                    if phase=="BRAKE":
                        a += .55*relief
                    if phase=="CUT" and left<55:
                        speed *= min(.65,left/70)
                    yield phase,seconds,a,p,speed
                    if self.tripped:
                        yield ("WITHDRAW",4.,-45,5,0)
                        self.stops[-1]["exit_tick"] = len(self.rows)
                        if max(self.loads[-HZ:])>1.:
                            raise RuntimeError("Withdrawal did not clear the bed")
                        break
                if self.history:
                    measured = weigh(self.inside,self.mass)
                    if enough(measured) or sum(measured)>1000/3-8:
                        break
            if self.tripped:
                raise RuntimeError("Traverse ended on an overload")
            yield ("SEAL",2.,112,8,0)
            yield ("LOCK",3.,112,8,0)

        def interrupt(self,label,force,tick):
            self.tripped = True
            self.stops.append(dict(attempt=self.pass_id,tick=tick,phase=label,peak_N=force))
            print("STOP_LIMIT",site,self.stops[-1],flush=True)

        def actuate(self,label,t):
            self.label = label
            if label=="SEAL":
                self.target.Set(STROKE*t*t*(3-2*t))

        def lid_position(self):
            x = self.sim.get_rigidbody_transformation(LID)
            if not x["ret_val"]:
                raise ValueError("Missing shutter")
            q = self.base.matrix.GetInverse().Transform(Gf.Vec3d(*x["position"]))
            return q[0]-reg.BIN_X+STROKE,q[1],q[2]-LID_Z+.42

        def snapshot(self,tick):
            grain_state = []
            for k in self.grains:
                p = self.sim.get_rigidbody_transformation(self.grains[k])
                if not p["ret_val"]:
                    raise ValueError(k)
                grain_state.append([*p["position"],*p["rotation"]])
            self.frames.append(np.array(grain_state,dtype="f"))
            self.snapshot_ticks.append(tick)

        def observe(self,label,tick,force):
            self.controller.observe(label,force)
            self.loads.append(force)
            if tick==180 or (label in ("CUT","CURL","LIFT","POUR") and tick%60==0):
                self.snapshot(tick)
            if tick%6==0:
                self.motion.append([np.asarray(p.matrix).copy() for p in self.bodies])
            if label in ("SEAL","LOCK"):
                d,y,z = self.lid_position()
                self.lid.append(d)
                if abs(y)>.001 or abs(z)>.001 or not -.001<d<STROKE+.001:
                    raise RuntimeError("Shutter left its guides")
                if label=="LOCK":
                    if abs(d-STROKE)>.0005:
                        raise RuntimeError("Incomplete closure")
                    _,inside = self.inspect(self.inside)
                    if not self.inside<=inside:
                        raise RuntimeError("Lost material after closure")
                    self.covered += 1

        def checkpoint(self,guard,delivered,retained,tick):
            self.arrivals.update(delivered)
            verified = self.arrivals & retained
            if not self.held<=verified:
                raise RuntimeError("Previously retained material lost")
            self.held = verified
            _,self.inside = self.inspect(self.grains)
            self.history.append(dict(attempt=self.pass_id,start_tick=self.start,end_tick=tick,
                x_m=self.base.matrix[3][0],peak_N=max(self.loads[self.start:]),
                grams=weigh(verified,self.mass),ids=sorted(verified),wrist=guard))
            print("SITE_PASS",site,self.pass_id,self.history[-1]["x_m"],self.history[-1]["grams"],flush=True)

        def finish(self,status,peak,phase,summary=None):
            if status!="complete" or self.covered!=360:
                raise RuntimeError(f"Site incomplete at {phase} under {peak} N")
            self.snapshot(len(self.rows))
            _,all_inside = self.inspect(self.grains)
            if all_inside!=self.inside:
                raise ValueError("Payload changed while locking")
            data = np.array(self.rows)
            watts = signals("talon",data)[2]
            for stop in self.stops:
                stop["withdraw_J"] = float(watts[stop["tick"]:stop["exit_tick"]].sum()/HZ)
            np.savez(path/"measurements.npz",frames=np.array(self.frames),ticks=self.snapshot_ticks,
                     motion=np.array(self.motion),drives=data,forces=self.loads,lid=self.lid,
                     grains=list(self.grains))
            payload = weigh(all_inside,self.mass)
            result = dict(**self.meta,site=site,passes=self.history,stops=self.stops,steps=len(data),
                          peak_N=peak,final_x_m=self.base.matrix[3][0],lock_ticks=self.covered,
                          lock_error_m=float(max(abs(np.array(self.lid[-360:])-STROKE))),
                          motor_J=watts.sum()/HZ,peak_W=watts.sum(axis=1).max(),mass_kg=self.mass,
                          retained=sorted(all_inside),verified=sorted(self.held),physical_g=payload,
                          traced_g=weigh(self.held,self.mass),mechanism=self.active.report())
            save(path/"station.json",result)
            print("SITE_COMPLETE",site,result["traced_g"],payload,"extra",len(all_inside-self.held),flush=True)

    collect.main(app,False,trial=path,survey=Station())
