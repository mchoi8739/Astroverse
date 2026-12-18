"""P10-SR paired survey. Author the same 100 packings for three collectors."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess

ROOT = Path(__file__).resolve().parents[3]/"out"/"survey"
SEEDS = tuple(range(731,831))
TOOLS = ("talon","sweep","hybrid")


def prepare(seeds):
    from finger_tools import build
    from scoops import packing
    for seed in seeds:
        reference = None
        for tool in TOOLS:
            path = ROOT/str(seed)/tool
            path.mkdir(exist_ok=True,parents=True)
            scene = path/"Regolith_check.usda"
            if not scene.exists():
                stage = build(tool,seed)
                partial = path/"part.usda"
                if not stage.GetRootLayer().Export(str(partial)):
                    raise IOError("Survey stage export failed")
                partial.replace(scene)
            key = packing(path).hex()
            if reference is not None and reference!=key:
                raise ValueError(f"Packing mismatch at {seed}, {tool}")
            reference = key
            stamp = path/"input.json"
            meta = dict(seed=seed,tool=tool,packing=key,scene=hashlib.sha256(scene.read_bytes()).hexdigest())
            if stamp.exists() and json.loads(stamp.read_text())!=meta:
                raise ValueError(f"Changed input at {seed}, {tool}")
            stamp.write_text(json.dumps(meta))
        print("Prepared",seed,flush=True)


def remaining(seeds):
    return [f"{s}/{t}" for s in seeds for t in TOOLS if not (ROOT/str(s)/t/"run.json").is_file()]


def solve(seeds,workers):
    """Split independent trials between isolated Kit processes. Resume at trial boundaries."""
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime
    kit = Path(os.environ.get("ISAACSIM_PATH",r"C:\isaacsim"))/"python.bat"
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    run_dir = ROOT/datetime.now().strftime("workers-%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True)
    jobs = remaining(seeds)
    for job in jobs:
        if not (ROOT/job/"input.json").exists():
            raise ValueError("Run --prepare before --run")

    def work(i):
        queue = jobs[i::workers]
        # Recreate the process periodically to release USD and physics caches.
        for j in range(0,len(queue),12):
            batch = queue[j:j+12]
            log = run_dir/f"worker-{i}-{j}.log"
            with log.open("w",encoding="utf8") as out:
                code = subprocess.run([str(kit),"-B",str(Path(__file__).with_name("survey_worker.py")),
                                       *batch],env=env,stdout=out,stderr=subprocess.STDOUT).returncode
            pending = [job for job in batch if not (ROOT/job/"run.json").exists()]
            if pending or code:
                print("Worker stopped",log,code,pending,flush=True)
            print("Completed",len(seeds)*len(TOOLS)-len(remaining(seeds)),flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(work,range(workers)))
    if remaining(seeds):
        raise RuntimeError("Missing runs. Review worker logs and resume using --run")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for action in ("prepare","run","status","report","movie","clips","check-pilot"):
        mode.add_argument("--"+action,action="store_true")
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--seeds",type=int,nargs="+",default=SEEDS)
    args = parser.parse_args()
    if not 1<=args.workers<=12 or len(set(args.seeds))!=len(args.seeds) or not set(args.seeds)<=set(SEEDS):
        parser.error("Expected 1 to 12 workers and unique seeds in 731 to 830")
    if args.prepare:
        prepare(args.seeds)
    elif args.run:
        solve(args.seeds,args.workers)
    elif args.status:
        missing = set(remaining(args.seeds))
        count = len(args.seeds)*len(TOOLS)
        paired = sum(all(f"{seed}/{t}" not in missing for t in TOOLS) for seed in args.seeds)
        print(count-len(missing),"of",count,"recorded,",paired,"complete triplets")
        for tool in TOOLS:
            runs = [json.loads((ROOT/str(seed)/tool/"run.json").read_text())
                    for seed in args.seeds if f"{seed}/{tool}" not in missing]
            print(tool,len(runs),"recorded,",sum(r["status"]=="overload" for r in runs),"load stops")
    elif args.clips:
        from survey_clips import render
        render()
    elif args.check_pilot:
        from survey_clips import check_pilot
        checks = [check_pilot(s,t) for s in (731,732,733) for t in TOOLS]
        print(sum(n for n,_ in checks),"angles, largest difference in degrees",max(e for _,e in checks))
    else:
        from survey_report import report
        report(args.movie)


if __name__=="__main__":
    main()
