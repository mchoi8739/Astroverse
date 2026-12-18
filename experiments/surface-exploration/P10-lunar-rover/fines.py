"""Resolve fine material and coarse inclusions against the measured Talon motion."""
import argparse
import json
import subprocess

import numpy as np

from talon_study import HERE, ISAAC, ROOT as TALON, SOURCE, dest

ROOT = TALON.parent/"fines"
BED = ROOT/"matched"
SEED = 731


def bodies():
    from sr_model import CHASSIS, BOOM, BUCKET, WHEELS, ROOT as rover
    from finger_tools import DRIVES
    return [BUCKET,DRIVES["talon"][0].body,CHASSIS,BOOM,*[rover+"/"+w for w in WHEELS]]


def motion(app,trial):
    import collect
    import omni.physx
    from pxr import UsdGeom

    class Recording(trial):
        def bind(self,sim,rig,active,parts,radii):
            super().bind(sim,rig,active,parts,radii)
            self.frames = [[np.array(UsdGeom.Xformable(rig.stage.GetPrimAtPath(path)).
                                    GetLocalTransformation()) for path in bodies()]]

        def sample(self,a,pitch,speed):
            super().sample(a,pitch,speed)
            poses = (self.cup,self.active.poses[0],self.base,self.arm,*self.wheels)
            self.frames.append([np.asarray(p.matrix).copy() for p in poses])

        def finish(self,status,peak,phase,summary=None):
            path = dest("adaptive",SEED)
            saved = json.loads((path/"run.json").read_text())
            if (status!="complete" or peak!=saved["peak_N"] or
                    summary["verified"]!=saved["trace"]["verified"] or
                    not np.array_equal(self.samples,np.load(path/"contact.npy")) or
                    not np.array_equal(self.rows,np.load(path/"drives.npy"))):
                raise ValueError("Adaptive Talon motion changed")
            frames = np.array(self.frames)
            if frames.shape!=(7831,8,4,4) or not np.isfinite(frames).all():
                raise ValueError("Incomplete recording")
            np.save(ROOT/"motion.npy",frames)
            print("MOTION_OK",frames.shape,flush=True)

    source = SOURCE/str(SEED)/"talon"
    try:
        collect.main(app,False,trial=source,survey=Recording(source,"adaptive",SEED))
    finally:
        omni.physx.get_physx_simulation_interface().detach_stage()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for action in ("motion","solve","control","audit","render","movie"):
        group.add_argument("--"+action,action="store_true")
    args = parser.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    if args.motion:
        subprocess.run([str(ISAAC),"-B",str(HERE/"survey_worker.py"),"--talon","fines"],check=True)
    elif args.solve or args.control:
        from fines_solver import solve
        solve(args.control)
    elif args.audit:
        from fines_audit import audit
        audit()
    elif args.render:
        from fines_view import render
        render()
    else:
        from fines_view import movie
        movie()


if __name__=="__main__":
    main()
