"""Compare fixed and adaptive Talon on the original 100 unmodified survey scenes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

from survey import ROOT as SOURCE, SEEDS

ROOT = SOURCE.parent/"talon"
MODES = ("fixed","adaptive")
HERE = Path(__file__).resolve().parent
ISAAC = Path(os.environ.get("ISAACSIM_PATH",r"C:\isaacsim"))/"python.bat"


def dest(mode,seed):
    if mode not in MODES or seed not in SEEDS:
        raise ValueError("Unknown trial")
    return ROOT/mode/str(seed)/"talon"


def simulate(app,capture,jobs):
    import numpy as np
    import collect
    import omni.physx

    class Trial(capture):
        def __init__(self,source,mode,seed):
            super().__init__(source)
            self.path = dest(mode,seed)
            self.mode = mode
            self.samples = []
            self.controller = None
            if mode=="adaptive":
                from talon_control import Controller
                self.controller = Controller()

        def observe(self,label,tick,force):
            height = self.cup.matrix.Transform((.100,0.,-.0275))[2]
            self.samples.append((force,height,self.active.positions[0]))
            if self.controller:
                self.controller.observe(label,force)

        def finish(self,status,peak,phase,summary=None):
            if len(self.samples)!=len(self.rows):
                raise RuntimeError("Lost force samples")
            if self.mode=="fixed":
                ref = SOURCE/str(self.meta["seed"])/"talon"
                if (ref/"run.json").is_file():
                    prior = json.loads((ref/"run.json").read_text())
                    if ((prior["status"],prior["peak_N"])!=(status,peak) or
                        (summary and summary["verified"]!=prior["trace"]["verified"]) or
                        not np.array_equal(self.rows,np.load(ref/"drives.npy",allow_pickle=False))):
                        raise RuntimeError("Fixed controller did not reproduce the survey")
            self.path.mkdir(exist_ok=True,parents=True)
            self.meta["mode"] = self.mode
            np.save(self.path/"contact.npy",np.asarray(self.samples))
            super().finish(status,peak,phase,summary)

    if jobs==["fines"]:
        from fines import motion
        motion(app,Trial)
        return
    if jobs[:1]==["clips"]:
        from talon_clips import record
        record(app,Trial,jobs[1:])
        return
    for job in jobs:
        mode,s = job.split("/")
        seed = int(s)
        dest(mode,seed)
        source = SOURCE/s/"talon"
        if (dest(mode,seed)/"run.json").is_file():
            continue
        try:
            collect.main(app,False,trial=source,survey=Trial(source,mode,seed))
        finally:
            omni.physx.get_physx_simulation_interface().detach_stage()


def missing(modes,seeds):
    return [f"{m}/{s}" for s in seeds for m in modes if not (dest(m,s)/"run.json").is_file()]


def solve(modes,seeds,workers):
    jobs = missing(modes,seeds)
    if not jobs:
        return
    for s in seeds:
        if not (SOURCE/str(s)/"talon"/"input.json").exists():
            raise ValueError("Run Survey --prepare first")
    directory = ROOT/datetime.now().strftime("workers-%Y%m%d-%H%M%S")
    directory.mkdir(parents=True)
    env = dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")

    def batch(i):
        # Stride across seeds to get a mix of stops and completed cycles in each batch.
        chunk = jobs[i::n]
        with (directory/f"run-{i:02d}.log").open("w",encoding="utf-8") as log:
            code = subprocess.run([str(ISAAC),"-B",str(HERE/"survey_worker.py"),"--talon",*chunk],
                                  env=env,stdout=log,stderr=subprocess.STDOUT).returncode
        if code:
            print("Review batch",i,"exit code",code,flush=True)
        print("Remaining",len(missing(modes,seeds)),flush=True)
    n = max(min(workers,len(jobs)),(len(jobs)+3)//4)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(batch,range(n)))
    unexpected = missing(modes,seeds)
    if unexpected:
        raise RuntimeError(f"Check worker logs for {unexpected} and resume")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    for name in ("run","report","status","clips","movie"):
        mode.add_argument("--"+name,action="store_true")
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--mode",choices=MODES)
    p.add_argument("--seeds",type=int,nargs="+",default=SEEDS)
    # launch.cmd forwards %* so an arbitrary-length seed list survives cmd.exe.
    offset = 2 if sys.argv[1:2] and sys.argv[1].lower()=="talon" else 1
    args = p.parse_args(sys.argv[offset:])
    modes = (args.mode,) if args.mode else MODES
    seeds = args.seeds
    if not 1<=args.workers<=12 or len(set(seeds))!=len(seeds) or not set(seeds)<=set(SEEDS):
        p.error("Use unique seeds in 731 to 830 and 1 to 12 workers")
    if args.run:
        solve(modes,seeds,args.workers)
    elif args.status:
        for m in modes:
            data = [json.loads((dest(m,s)/"run.json").read_text()) for s in seeds
                    if (dest(m,s)/"run.json").exists()]
            print(m,len(data),"of",len(seeds),"recorded,",sum(x["status"]=="overload" for x in data),"load stops")
    elif args.clips:
        from talon_clips import clips
        clips()
    else:
        from talon_report import report
        report(args.movie)


if __name__=="__main__":
    main()
