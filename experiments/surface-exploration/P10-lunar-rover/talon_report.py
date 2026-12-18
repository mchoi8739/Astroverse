"""Replay the controller against measured contacts and score paired Talon trials."""
import json
import numpy as np

from collect import HZ, STEPS
from finger_tools import DRIVES, closure
from survey_report import paired, per_motor, read_run, summarize, write
from talon_control import Controller
from talon_study import ROOT, SOURCE, MODES, SEEDS, dest, missing


def schedule():
    old_a = old_p = 0.
    for phase,duration,a,p,speed in STEPS:
        count = round(duration*HZ)
        for i in range(1,count+1):
            t = i/count
            yield phase,t,old_a+(a-old_a)*t,old_p+(p-old_p)*t,speed
        old_a,old_p = a,p


PROGRAM = tuple(schedule())


def check_trace(mode,run,d,c):
    n = run["steps"]
    if (mode not in MODES or run["mode"]!=mode or not 0<n<=len(PROGRAM) or
            c.shape!=(n,3) or d.shape!=(n,11) or not np.isfinite(c).all() or
            not np.isfinite(d).all() or np.any(c[:,0]<0.) or run["peak_N"]!=max(c[:,0]) or
            run["phase"]!=PROGRAM[n-1][0] or not np.allclose(c[:,2],(d[:,10]+48)/48,rtol=0,atol=1e-9)):
        raise ValueError("Invalid contact or joint record")
    trips = np.flatnonzero(c[:,0]>15.).tolist()
    if not ((run["status"]=="overload" and trips==[n-1]) or
            (run["status"]=="complete" and n==len(PROGRAM) and not trips)):
        raise ValueError("Raw cutoff mismatch")
    ctrl = Controller() if mode=="adaptive" else None
    expected = np.empty((n,4))
    relief = lag = 0.
    for i,force in enumerate(c[:,0]):
        phase,t,boom,pitch,speed = PROGRAM[i]
        nominal = closure("talon",phase,t)
        if ctrl:
            a,q = ctrl.command(phase,t,boom)
            ctrl.observe(phase,force)
            relief = max(relief,a-boom)
            lag = max(lag,nominal-q)
        else:
            a,q = boom,nominal
        expected[i] = speed,-a,a-pitch,DRIVES["talon"][0].target(q)
    if not np.allclose(d[:,[0,5,7,9]],expected,rtol=0,atol=1e-9):
        raise ValueError("Motion commands cannot be reproduced from prior loads")
    return dict(max_relief_deg=relief,max_claw_lag_pct=100*lag)


def read(mode,seed):
    path = dest(mode,seed)
    run = json.loads((path/"run.json").read_text())
    row = read_run(seed,"talon",check_scene=mode=="fixed",output=path)
    d = np.load(path/"drives.npy",allow_pickle=False)
    c = np.load(path/"contact.npy",allow_pickle=False)
    source = SOURCE/str(seed)/"talon"
    baseline = False
    if mode=="fixed" and (source/"run.json").is_file():
        previous = json.loads((source/"run.json").read_text())
        if (any(previous[k]!=run[k] for k in ("scene","packing","status","phase","steps","peak_N","trace"))
                or not np.array_equal(np.load(source/"drives.npy",allow_pickle=False),d)):
            raise ValueError(f"Fixed replay differs from prior survey at {seed}")
        baseline = True
    return dict(mode=mode,**row,scene_sha256=run["scene"],matched_prior=int(baseline),
                **check_trace(mode,run,d,c))


def comparison(groups,seeds=SEEDS):
    seen = set()
    if any(len(groups[m])!=len(seeds) for m in MODES):
        raise ValueError("Incomplete study")
    for seed,f,a in zip(seeds,groups["fixed"],groups["adaptive"]):
        key = f["packing_sha256"]
        if (key in seen or key!=a["packing_sha256"] or f["scene_sha256"]!=a["scene_sha256"]
                or (f["seed"],a["seed"])!=(seed,seed) or (f["mode"],a["mode"])!=MODES):
            raise ValueError("Unmatched or duplicate trial")
        seen.add(key)
        yield dict(seed=seed,fixed=f["status"],adaptive=a["status"],
                   fixed_mixed=f["mixed"],adaptive_mixed=a["mixed"],
                   fixed_g=f["total_g"],adaptive_g=a["total_g"],delta_g=a["total_g"]-f["total_g"],
                   delta_J=a["energy_J"]-f["energy_J"],fixed_peak_N=f["peak_N"],adaptive_peak_N=a["peak_N"],
                   max_relief_deg=a["max_relief_deg"],max_claw_lag_pct=a["max_claw_lag_pct"],
                   packing_sha256=key)


def report(movie=False):
    jobs = missing(MODES,SEEDS)
    if jobs:
        raise RuntimeError(f"Missing {len(jobs)} trials. Resume with Talon --run")
    groups = {m:[read(m,s) for s in SEEDS] for m in MODES}
    changes = list(comparison(groups))
    results = [dict(mode=m,**summarize(rows)) for m,rows in groups.items()]
    intervals = list(paired({m:groups[m] for m in reversed(MODES)},include_stops=True))
    motors = [dict(mode=m,**row) for m,rows in groups.items() for row in per_motor(rows,root=ROOT/m)]
    write("trials.csv",[row for pair in zip(*groups.values()) for row in pair],root=ROOT)
    write("motors.csv",motors,root=ROOT)
    write("paired.csv",intervals,root=ROOT)
    write("summary.csv",results,root=ROOT)
    write("changes.csv",changes,root=ROOT)
    for r in results:
        print(r["mode"],f"{r['mixed']} mixed, {r['overloads']} stops, {r['mean_g']:.2f} g, "
              f"{r['motor_W']:.3f} W, {r['J_per_attempt']:.2f} J, {r['g_per_J']:.4f} g/J")
    if movie:
        from talon_movie import render
        render(groups,results)
