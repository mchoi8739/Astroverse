"""P10-SR field verification and sample-return mission."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import zipfile

from talon_study import HERE, ISAAC, ROOT as TALON

ROOT = TALON.parent/"sortie"
FRESH = tuple(range(831,843))
LOSSES = (746,750,764,774,777,782,805,817,823)
MODES = ("fixed","boom","jaw","both")
SITES = ("A","B","C")


def stamp(folder,stage,seed):
    from scoops import packing
    folder.mkdir(exist_ok=True,parents=True)
    path = folder/"Regolith_check.usda"
    if not stage.GetRootLayer().Export(str(path)):
        raise IOError("Scene export failed")
    meta = dict(seed=seed,tool="talon",scene=hashlib.sha256(path.read_bytes()).hexdigest(),
                packing=packing(folder).hex())
    (folder/"input.json").write_text(json.dumps(meta))
    return meta


def save(path,record):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record,indent=2))
    tmp.replace(path)


def worker(app,capture,jobs):
    import omni.physx
    for name in jobs:
        kind,*params = name.split("/")
        try:
            if kind=="control":
                from field_trials import run
                run(app,capture,int(params[0]),params[1])
            elif kind=="site":
                from field_site import run
                run(app,capture,*params)
            elif kind=="transit":
                from field_transit import run
                run(app,*params)
            elif kind=="hill":
                from field_hill import run
                run(app,*params)
            else:
                raise ValueError(name)
        finally:
            omni.physx.get_physx_simulation_interface().detach_stage()


def parallel(jobs,workers):
    folder = ROOT/"workers"
    folder.mkdir(parents=True,exist_ok=True)
    def run(chunk):
        name = chunk[0].replace("/","-")
        log = folder/(name+".log")
        with log.open("w") as f:
            result = subprocess.run([str(ISAAC),"-B",str(HERE/"survey_worker.py"),
                                     "--mission",*chunk],stdout=f,stderr=subprocess.STDOUT,
                                     env=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1"))
        print(name,result.returncode,flush=True)
        return name if result.returncode else None
    with ThreadPoolExecutor(max_workers=workers) as pool:
        errors = list(filter(None,pool.map(run,jobs)))
    if errors:
        raise RuntimeError(f"Inspect worker logs for {errors}")


def controls(workers):
    from finger_tools import build
    from field_trials import folder
    for seed in FRESH+LOSSES:
        path = folder(seed)
        if not (path/"input.json").exists():
            stamp(path,build("talon",seed),seed)
    pairs = [(s,m) for m in MODES for s in FRESH+LOSSES
             if s in FRESH or m in ("boom","jaw")]
    jobs = [f"control/{s}/{m}" for s,m in pairs if not (folder(s)/m/"run.json").exists()]
    parallel([jobs[i:i+3] for i in range(0,len(jobs),3)],workers)


def archive():
    """Collect allowlisted mission evidence only. Leave Kit logs and caches local."""
    from field_view import OUTPUT,viewer
    from field_trials import folder
    viewer()
    files = [ROOT/f"{site}-{shot}.png" for site in SITES for shot in ("before","after")]
    files.extend(ROOT/n for n in ("images.json","factors.csv","feedback.json","prescribed.csv",
                                 "compliant.csv"))
    for label in ("primary","replay"):
        for path in (ROOT/label).rglob("*"):
            if path.suffix in (".csv",".json",".npy",".npz",".usda"):
                files.append(path)
    for s in FRESH+LOSSES:
        path = folder(s)
        files.extend([path/"input.json",path/"Regolith_check.usda"])
        for mode in MODES:
            old = s in LOSSES and mode in ("fixed","both")
            source = (TALON/("fixed" if mode=="fixed" else "adaptive")/str(s)/"talon"
                      if old else path/mode)
            files.extend([source/"run.json",source/"drives.npy",source/("contact.npy" if old else "load.npy")])
    target = ROOT/"P10-SR-Flight-Data.zip"
    temp = target.with_suffix(".partial.zip")
    with zipfile.ZipFile(temp,"w",zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        sums = []
        for p in sorted(files):
            name = p.relative_to(ROOT.parent).as_posix()
            z.write(p,name)
            sums.append(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+name)
        z.writestr("SHA256SUMS.txt","\n".join(sums)+"\n")
    with zipfile.ZipFile(temp) as z:
        if z.testzip() is not None or len(z.namelist())!=len(set(z.namelist())):
            raise IOError("Invalid archive")
    temp.replace(target)
    print("ARCHIVE_OK",len(sums),target.name,OUTPUT.name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["controls","sites","hill","transit","report","render",
                                     "check","feedback","bundle"])
    p.add_argument("--workers",type=int,default=5,choices=range(1,9))
    p.add_argument("--site",choices=SITES)
    p.add_argument("--run",default="primary",choices=("primary","replay"))
    a = p.parse_args()
    ROOT.mkdir(exist_ok=True)
    if a.action=="controls":
        controls(a.workers)
    elif a.action=="sites":
        parallel([[f"site/{a.run}/{s}"] for s in SITES if not a.site or s==a.site],a.workers)
    elif a.action=="transit":
        parallel([[f"transit/{a.run}"]],1)
    elif a.action=="hill":
        parallel([[f"hill/{a.run}/{q}"] for q in ("level","grade")],a.workers)
    elif a.action=="feedback":
        from field_feedback import experiment
        experiment()
    elif a.action=="render":
        from field_view import render
        render()
    else:
        from field_route import report
        report(a.run,check=a.action in ("check","bundle"))
        if a.action=="bundle":
            archive()


if __name__=="__main__":
    main()
