"""Record a matched overload example for the 100-packing comparison."""
import json
from pathlib import Path
import subprocess

from survey import ROOT, TOOLS

EXAMPLE = 736
MOVIES = ROOT/"cuts"/str(EXAMPLE)


def check_pilot(seed,tool):
    """Compare the direct angles against raw 20 Hz USD orientation samples."""
    import numpy as np
    from pxr import Gf,Usd
    from scoop_tools import folder
    from finger_tools import DRIVES
    import sr_model as sr
    path = ROOT/str(seed)/tool
    reference = folder(tool,seed)
    before = json.loads((reference/"Regolith-check.json").read_text())
    after = json.loads((path/"run.json").read_text())
    if (before["verified"]!=after["trace"]["verified"] or
            before["verified_g"]!=after["trace"]["verified_g"] or
            abs(before["phases"][-1]["peak_N"]-after["peak_N"])>1e-5):
        raise ValueError("Pilot sample IDs, masses or peak load differ")
    if (reference/"Regolith_check.usda").read_bytes()!=(path/"Regolith_check.usda").read_bytes():
        raise ValueError("Pilot inputs differ")
    take = Usd.Stage.Open(str(reference/"Regolith-replay.usdc"))
    if take.GetTimeCodesPerSecond()!=20 or take.GetEndTimeCode()!=1305:
        raise ValueError("Incomplete pilot recording")
    bodies = [sr.CHASSIS,sr.BOOM,sr.BUCKET]+[sr.ROOT+"/"+w for w in sr.WHEELS]
    bodies.extend(d.body for d in DRIVES[tool])
    attrs = [take.GetPrimAtPath(p).GetAttribute("xformOp:orient") for p in bodies]
    # Avoid the small-angle rounding in USD's composed transform near identity.
    rotations = np.array([[np.asarray(Gf.Matrix4d(1.).SetRotate(Gf.Quatd(attr.Get(f))))[:3,:3]
                           for attr in attrs] for f in range(1,1306)])
    parent = [0,0,0,0,0,1]+[2]*len(DRIVES[tool])
    child = [3,4,5,6,1,2]+list(range(7,len(bodies)))
    rel = rotations[:,child] @ np.linalg.inv(rotations[:,parent])
    q = np.rad2deg(np.arctan2(rel[:,:,2,0],rel[:,:,0,0]))
    d = np.load(path/"drives.npy",allow_pickle=False)
    angles = np.column_stack((d[5::6,1:5],d[5::6,6::2]))
    error = abs((angles-q+180.)%360.-180.)
    if not np.isfinite(error).all() or error.max()>.001:
        raise ValueError("Pilot motion did not reproduce")
    return error.size,float(error.max())


def record(app, capture):
    import numpy as np
    import omni.physx
    from pxr import Gf
    import collect
    from regolith_replay import Take
    from scoop_render import CLIPS

    start, end = CLIPS[1]

    class ExcerptComplete(Exception):
        pass

    class Cut(capture):
        def bind(self,sim,rig,active,parts,radii):
            super().bind(sim,rig,active,parts,radii)
            self.take = Take(rig.stage,20)
            self.tracks = [(str(a.GetPrim().GetPath()),b,d) for (a,b),(_,d) in
                           zip(self.take.tracks[::2],self.take.tracks[1::2])]

        def frame(self):
            for path,position,orientation in self.tracks:
                state = self.sim.get_rigidbody_transformation(path)
                if not state["ret_val"]:
                    raise ValueError("Missing body "+path)
                x,y,z,w = state["rotation"]
                f = len(self.rows)/6
                position.Set(Gf.Vec3d(*state["position"]),f)
                orientation.Set(Gf.Quatf(w,x,y,z),f)

        def sample(self,a,pitch,speed):
            super().sample(a,pitch,speed)
            if len(self.rows)>=start*6 and len(self.rows)%6==0:
                self.frame()
            if len(self.rows)==end*6:
                self.finish("excerpt",None,"CURL")

        def finish(self,status,peak,phase,summary=None):
            reference = json.loads((self.path/"run.json").read_text())
            expected = np.load(self.path/"drives.npy")
            if not np.array_equal(self.rows,expected[:len(self.rows)]):
                raise ValueError("Motor traces diverged in the independent cut replay")
            if status=="overload":
                if reference["status"]!="overload" or len(self.rows)!=reference["steps"] or peak!=reference["peak_N"]:
                    raise ValueError("Cutoff did not reproduce")
                # The last measured pose is held for the remainder of the excerpt.
                self.frame()
            self.take.stage.SetEndTimeCode(end)
            path = MOVIES/self.path.name
            path.mkdir(parents=True,exist_ok=True)
            layer = self.take.stage.GetRootLayer()
            layer.customLayerData = dict(layer.customLayerData,surveyCut=True)
            if not layer.Export(str(path/"Cut.usdc")):
                raise IOError("Cut export failed")
            print("CUT_OK",self.path.name,status,len(self.rows),flush=True)
            raise ExcerptComplete

    for tool in TOOLS:
        path = ROOT/str(EXAMPLE)/tool
        try:
            collect.main(app,False,trial=path,survey=Cut(path))
        except ExcerptComplete:
            pass
        finally:
            omni.physx.get_physx_simulation_interface().detach_stage()


def render():
    from pxr import Usd
    from lunar_ground import textures
    from lunar_look import dress
    from scoop_render import study_camera
    from scoops import ISAAC
    subprocess.run([str(ISAAC),"-B",str(Path(__file__).with_name("survey_worker.py")),"--clips"],check=True)
    for tool in TOOLS:
        path = MOVIES/tool
        take = Usd.Stage.Open(str(path/"Cut.usdc"))
        textures(path)
        dress(take)
        study_camera(take)
        if not take.GetRootLayer().Export(str(path/"Lunar-Open.usdc")):
            raise IOError("Cut scene export failed")
        subprocess.run([str(ISAAC),"-B",str(Path(__file__).with_name("lunar_view.py")),
                        "--study",str(path),"--video"],check=True)
