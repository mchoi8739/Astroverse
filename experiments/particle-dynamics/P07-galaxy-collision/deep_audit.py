"""Validate one completed P07 run against its time series and checkpoint. CPU only."""
import argparse
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[3]/"out"/"galaxy"/"deep"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def gas_counts(cfg):
    """Gas populations in archive order, including IDs that later form stars."""
    ng = cfg["model"][1]
    secondary = cfg.get("companion",{}).get("gas_mass_msun",8.e9)
    sizes = (ng,round(ng*secondary/8.e9))
    return sizes if cfg["single"] is None else (sizes[cfg["single"]],)


def audit(folder, scan=False):
    complete = json.loads((folder/"complete.json").read_text())
    cfg = complete["config"]
    require(cfg==json.loads((folder/"config.json").read_text()), "Manifest mismatch")
    end = cfg["end"]
    series = np.genfromtxt(folder/"series.csv",delimiter=",",names=True)
    require(np.array_equal(series["myr"],np.arange(end+1)), "Missing samples")
    for key in series.dtype.names:
        require(np.isfinite(series[key]).all() and series[key][-1]==complete["final"][key],
                f"Invalid column {key}")
    factor,ng,eps = cfg["model"]
    sides = 2 if cfg["single"] is None else 1
    n = sum(gas_counts(cfg))
    mass = 8.e9/ng
    born = np.load(folder/"birth.npy")
    epoch = cfg.get("epoch_myr",0)
    absolute = series["myr"] + epoch
    require(born.shape==(n,) and np.all((born==-1)|((born>0)&(born<=epoch+end))), "Birth range")
    times = np.sort(born[born>0])
    formed = np.searchsorted(times,absolute,side="right")
    require(np.array_equal(formed,series["formed"]), "Formation history")
    require(np.all(formed+series["gas"]==n) and np.all(formed*mass==series["stars_msun"]),
            "Gas to star mass transfer")
    # Events fire at the beginning of a step. The final state ends before the next kick.
    due = np.searchsorted(times,absolute-8.,side="left")
    require(np.all(series["events"]+series["missed"]==due), "Delay accounting")
    require(np.all((series["dust"]>=0)&(series["dust"]<=1)), "Dust range")
    require(np.all(series["min_h"]>=.4999*eps) and np.all(series["mean_h"]<=4.001*eps),
            "Smoothing length")
    with np.load(folder/"checkpoint.npz") as last:
        require(int(last["t"])==end and np.array_equal(born,last["born"]), "Checkpoint")
        for key in last.files:
            require(np.isfinite(last[key]).all(), f"Invalid checkpoint {key}")
        require(last["p"].shape==last["v"].shape==(n+sides*factor*16384,3), "Particle count")
        if cfg.get("thermal"):
            require(int(last["heated"].sum())==series["pulses"][-1] and
                    np.all(series["pulses"]<=series["events"]), "Pulse accounting")
    checks = json.loads((folder/"checks.json").read_text())
    require(len(checks)==complete["checks"] and [c["myr"] for c in checks]==
            sorted({*range(0,end+1,10),end}), "Missing GPU samples")
    tests = [r for r in checks if "force" in r]
    require([r["myr"] for r in tests]==sorted({*range(0,end+1,50),end}), "Missing force tests")
    errors = np.array([r["force"] for r in tests])
    worst = errors.max(axis=0)
    drift = max(r["drift"] for r in tests)
    ang = max(r["angular"] for r in tests)
    require(np.isfinite(errors).all() and worst[1]<=.005 and worst[2]<=.01, "Gravity error")
    require(drift<=.1 and ang<=.01, "Bulk drift")
    result = dict(run=folder.name,n=n+sides*factor*16384,gas_initial=n,gas_mass_msun=mass,
                  formed=int(formed[-1]),new_msun=float(times.size*mass),
                  hot_max=int(series["hot"].max()),peak_K=float(series["max_kelvin"].max()),
                  dust_min=float(series["dust"].min()),min_h_pc=1000.*float(series["min_h"].min()),
                  missed=int(series["missed"][-1]),events=int(series["events"][-1]),
                  hydro_steps=int(series["hydro_steps"].sum()),gravity_steps=int(end/cfg["dt"]),
                  seconds=float(series["seconds"][-1]),max_force_quantiles=worst.tolist(),
                  max_drift_kpc=drift,max_angular=ang,
                  median_gpu=float(np.median([r["gpu_percent"] for r in checks[1:]])),
                  max_MiB=max(r["device_MiB"] for r in checks),
                  max_pool_bytes=max(r["pool_high"] for r in checks),
                  max_C=max(r["celsius"] for r in checks),max_W=max(r["watts"] for r in checks))
    if cfg.get("thermal"):
        result.update(heated=int(series["pulses"][-1]))
    if epoch:
        result.update(epoch_myr=epoch,already_formed=int(formed[0]),
                      formed_during_pair_msun=float((formed[-1]-formed[0])*mass))
    if end>=20:
        sfr = (formed[20:]-formed[:-20])*mass/2.e7
        result.update(peak_20Myr_msun_per_year=float(sfr.max()),peak_window_end=int(sfr.argmax()+20))
    if sides==2 and end>=420:
        r = series["separation"]
        passage = int(r[:421].argmin())
        result.update(first_myr=passage,first_kpc=float(r[passage]),final_kpc=float(r[-1]))
    if cfg["save"]:
        files = [folder/"frames"/f"{i:04d}.npz" for i in range(end+1)]
        result["frame_bytes"] = sum(f.stat().st_size for f in files)
        require(len({f.stat().st_size for f in files})==1, "Frame length mismatch")
        for f in (files if scan else files[::100]+[files[-1]]):
            with np.load(f) as snap:
                for key,shape in [("fields",(n,4)),("gas",(n,3))]+[
                        (f"stellar{i}",(6144*factor,3)) for i in range(sides)]:
                    a = snap[key]
                    require(a.shape==shape and np.isfinite(a).all(), f"Invalid {key} in {f}")
        result["all_frames_scanned"] = scan
    print(json.dumps(result,indent=2,allow_nan=False),flush=True)
    (folder/"audit.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf8")
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs",nargs="+")
    parser.add_argument("--scan",action="store_true")
    args = parser.parse_args()
    for name in args.runs:
        audit(ROOT/name,args.scan)
