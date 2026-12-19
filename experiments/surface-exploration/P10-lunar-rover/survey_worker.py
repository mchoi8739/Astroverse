"""Headless CPU PhysX survey. Run using Isaac Sim's python.bat."""
import hashlib
import json
import math
from pathlib import Path
import sys
import time


class Pose:
    """Cache one current PhysX transform per tick without writing all bodies to USD."""
    def __init__(self,sim,path):
        self.sim, self.path = sim, path

    def update(self):
        result = self.sim.get_rigidbody_transformation(self.path)
        if not result["ret_val"]:
            raise ValueError("No transform for "+self.path)
        x,y,z,w = result["rotation"]
        self.matrix = Gf.Matrix4d(1.).SetRotate(Gf.Quatd(w,x,y,z))
        self.matrix.SetTranslateOnly(Gf.Vec3d(*result["position"]))

    def GetLocalTransformation(self):
        return self.matrix


def angle(m):
    return math.degrees(math.atan2(m[2][0],m[0][0]))


class Capture:
    def __init__(self,path):
        self.path = path
        self.meta = json.loads((path/"input.json").read_text())
        if hashlib.sha256((path/"Regolith_check.usda").read_bytes()).hexdigest()!=self.meta["scene"]:
            raise ValueError("Scene changed")
        self.start = time.perf_counter()
        self.rows = []

    def bind(self,sim,rig,active,parts,radii):
        import omni.usd
        if not rig.reports.attach_stage(omni.usd.get_context().get_stage_id()):
            raise RuntimeError("Unable to attach USD stage to the PhysX solver")
        from sr_model import CHASSIS, BOOM, BUCKET, ROOT, WHEELS
        from regolith import GRAINS
        self.sim, self.active = sim, active
        self.base, self.arm, self.cup = (Pose(sim,p) for p in (CHASSIS,BOOM,BUCKET))
        rig.poses.update({CHASSIS:self.base,BOOM:self.arm,BUCKET:self.cup})
        active.cup, active.arm = self.cup, self.arm
        active.poses = [Pose(sim,s.body) for s in active.links]
        self.wheels = [Pose(sim,ROOT+"/"+w) for w in WHEELS]
        self.bodies = [self.base,self.arm,self.cup,*self.wheels,*active.poses]
        self.grains = {k:GRAINS+"/"+k for k in parts}
        self.radii = radii
        self.half = {k:np.array(rig.stage.GetPrimAtPath(self.grains[k]).GetAttribute("xformOp:scale").Get())*.5
                     for k in parts if k not in radii}
        self.heights = {}

    def sample(self,a,pitch,speed):
        for p in self.bodies:
            p.update()
        c = self.base.matrix.GetInverse()
        m = self.arm.matrix
        b = self.cup.matrix
        goals = self.active.goal
        if not isinstance(goals,tuple):
            goals = (goals,)
        self.rows.append([speed,*[angle(p.matrix*c) for p in self.wheels],
                          -a,angle(m*c),a-pitch,angle(b*m.GetInverse()),
                          *[v for d,p,q in zip(self.active.links,self.active.poses,goals)
                            for v in (d.target(q),angle(p.matrix*b.GetInverse()))]])

    def inspect(self,touched):
        from regolith import BIN_X, FLOOR, RIM, HALF
        from scoop_tools import captures
        floor = getattr(self,"floor",FLOOR)
        cup = self.cup.matrix.GetInverse()
        base = self.base.matrix.GetInverse()
        captured, inside = set(),set()
        for k in touched:
            pose = self.sim.get_rigidbody_transformation(self.grains[k])
            if not pose["ret_val"]:
                raise ValueError("Missing grain "+k)
            xyz = Gf.Vec3d(*pose["position"])
            self.heights[k] = xyz[2]
            if captures(self.path.name,*cup.Transform(xyz)):
                captured.add(k)
            if xyz[2]<.29:
                continue
            x,y,z = base.Transform(xyz)
            if k in self.radii:
                rx=ry=rz=self.radii[k]
            else:
                u,v,r,w = pose["rotation"]
                rel = Gf.Matrix4d(1.).SetRotate(Gf.Quatd(w,u,v,r))*base
                rx,ry,rz = self.half[k] @ abs(np.asarray(rel)[:3,:3])
            if (abs(x-BIN_X)+rx<=HALF+.0005 and abs(y)+ry<=HALF+.0005
                    and floor-.0005<=z+.42-rz and z+.42+rz<=RIM):
                inside.add(k)
        return captured,inside

    def finish(self,status,peak,phase,summary=None):
        seconds = time.perf_counter()-self.start
        record = dict(**self.meta,status=status,peak_N=peak,phase=phase,steps=len(self.rows),
                      wall_s=seconds,trace=summary)
        np.save(self.path/"drives.npy",np.array(self.rows))
        tmp = self.path/"pending.json"
        tmp.write_text(json.dumps(record))
        tmp.replace(self.path/"run.json")
        print("SURVEY_OK",self.meta["seed"],self.meta["tool"],status,round(peak,3),
              (summary or {}).get("verified_g"),round(seconds,3),flush=True)


class Repeat(Capture):
    """Re-simulate without changing the previous record or scoring a duplicate."""
    def finish(self,status,peak,phase,summary=None):
        ref = json.loads((self.path/"run.json").read_text())
        if ((ref["status"],ref["phase"],ref["peak_N"])!=(status,phase,peak) or
                not np.array_equal(self.rows,np.load(self.path/"drives.npy",allow_pickle=False)) or
                (summary and summary["verified"]!=ref["trace"]["verified"])):
            raise ValueError("Reference run did not reproduce")
        print("REPEAT_OK",self.meta["seed"],self.meta["tool"],len(self.rows),flush=True)


def run(app,jobs):
    import collect
    import omni.physx
    from survey import ROOT, SEEDS, TOOLS
    repeat = jobs[:1]==["--repeat"]
    if repeat:
        jobs = jobs[1:]
    for job in jobs:
        seed,tool = job.split("/")
        if tool not in TOOLS or seed not in map(str,SEEDS):
            raise ValueError("Unrecognized survey job")
        path = ROOT/seed/tool
        if not repeat and (path/"run.json").exists():
            continue
        try:
            collect.main(app,False,trial=path,survey=Repeat(path) if repeat else Capture(path))
        finally:
            omni.physx.get_physx_simulation_interface().detach_stage()


def physics_app():
    """Load the Kit USD and PhysX extensions without a renderer or viewport."""
    import os
    import carb
    import omni.kit.app
    kit = Path(os.environ["CARB_APP_PATH"])
    carb.get_framework().load_plugins(loaded_file_wildcards=["omni.kit.app.plugin"],
                                      search_paths=[str(kit/"kernel"/"plugins")])
    app = omni.kit.app.get_app()
    argv = [sys.argv[0],str(Path(__file__).with_name("survey.kit")),"--no-window",
            "--ext-folder",str(kit.parent/"extscache"),"--ext-folder",str(kit.parent/"exts"),
            "--/app/enableStdoutOutput=true","--/app/installSignalHandlers=0"]
    app.startup("AstroverseSurvey",str(kit),argv)
    for _ in range(3):
        app.update()
    return app


if __name__=="__main__":
    jobs = sys.argv[1:]
    sys.argv = sys.argv[:1]
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from isaacsim import SimulationApp
    app = physics_app()
    try:
        from pxr import Gf
        import numpy as np
        if jobs[:1]==["--mission"]:
            from sortie import worker
            worker(app,Capture,jobs[1:])
        elif jobs[:1]==["--talon"]:
            from talon_study import simulate
            simulate(app,Capture,jobs[1:])
        elif jobs==["--clips"]:
            from survey_clips import record
            record(app,Capture)
        else:
            run(app,jobs)
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        app.shutdown()
