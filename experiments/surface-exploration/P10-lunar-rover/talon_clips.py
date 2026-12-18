"""Re-simulate three paired cases and verify the motion before rendering RTX views."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import subprocess

from talon_study import HERE, ISAAC, ROOT, SOURCE, MODES, dest

EXAMPLES = (731,759,732)


def folder(mode,seed):
    return ROOT/"movies"/str(seed)/mode


def signature(path):
    h = hashlib.sha256()
    for name in ("run.json","contact.npy","drives.npy"):
        h.update((path/name).read_bytes())
    return h.hexdigest()


def record(app,trial,jobs):
    import numpy as np
    import omni.physx
    from pxr import Gf
    import collect
    from regolith_replay import Take
    from scoop_render import CLIPS

    frames = {f for start,end in CLIPS for f in range(start,end)}

    class Clip(trial):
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
            if len(self.rows)%6==0 and len(self.rows)//6 in frames:
                self.frame()

        def finish(self,status,peak,phase,summary=None):
            r = json.loads((self.path/"run.json").read_text())
            if ((status,peak,phase,len(self.rows))!=(r["status"],r["peak_N"],r["phase"],r["steps"]) or
                    (summary and summary["verified"]!=r["trace"]["verified"]) or
                    not np.array_equal(self.rows,np.load(self.path/"drives.npy")) or
                    not np.array_equal(self.samples,np.load(self.path/"contact.npy"))):
                raise ValueError("Video replay diverged from the scored trial")
            if status=="overload":
                self.frame()
            # Only the CUT excerpt is rendered for stops and the final counterexample.
            seed = self.meta["seed"]
            cut = status=="overload" or seed==EXAMPLES[-1]
            self.take.stage.SetEndTimeCode(CLIPS[1][1] if cut else 1305)
            path = folder(self.mode,seed)
            path.mkdir(parents=True,exist_ok=True)
            layer = self.take.stage.GetRootLayer()
            layer.customLayerData = dict(layer.customLayerData,surveyCut=cut,
                                         talonTrace=signature(self.path))
            if not layer.Export(str(path/"Excerpt.usdc")):
                raise IOError("Talon replay export failed")
            print("CLIP_OK",seed,self.mode,status,len(self.rows),flush=True)

    for job in jobs:
        mode,s = job.split("/")
        path = SOURCE/s/"talon"
        try:
            collect.main(app,False,trial=path,survey=Clip(path,mode,int(s)))
        finally:
            omni.physx.get_physx_simulation_interface().detach_stage()


def clips():
    from pxr import Usd
    from lunar_ground import textures
    from lunar_look import dress
    from scoop_render import study_camera

    def replay(mode):
        jobs = [f"{mode}/{s}" for s in EXAMPLES]
        subprocess.run([str(ISAAC),"-B",str(HERE/"survey_worker.py"),"--talon","clips",*jobs],check=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(replay,MODES))
    for seed in EXAMPLES:
        for mode in MODES:
            path = folder(mode,seed)
            take = Usd.Stage.Open(str(path/"Excerpt.usdc"))
            textures(path)
            dress(take)
            study_camera(take)
            if not take.GetRootLayer().Export(str(path/"Lunar-Open.usdc")):
                raise IOError("Talon movie scene export failed")
            subprocess.run([str(ISAAC),"-B",str(HERE/"lunar_view.py"),
                            "--study",str(path),"--video"],check=True)


def checked_movie(mode,seed):
    from pxr import Usd
    path = folder(mode,seed)
    movie = path/"Study.mp4"
    scene = path/"Lunar-Open.usdc"
    stage = Usd.Stage.Open(str(scene))
    layer = stage.GetRootLayer()
    if (layer.customLayerData["talonTrace"]!=signature(dest(mode,seed)) or
            movie.stat().st_mtime_ns<scene.stat().st_mtime_ns):
        raise ValueError("Render the matched Talon clips first")
    return movie
