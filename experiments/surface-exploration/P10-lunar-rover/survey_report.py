"""Audit the paired design, integrate each electrical trace and quantify uncertainty."""
import csv
import hashlib
import itertools
import json
import math
from statistics import NormalDist

import numpy as np

from drive_energy import HZ, budget, names, signals, validate_drives
from survey import ROOT, SEEDS, TOOLS, remaining


def wilson(misses,n):
    if not 0<=misses<=n or n<=0:
        raise ValueError("Invalid binomial count")
    z = NormalDist().inv_cdf(.975)
    p = misses/n
    scale = 1+z*z/n
    center = (p+z*z/(2*n))/scale
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/scale
    return max(0.,center-half),min(1.,center+half)


def read_run(seed,tool,check_scene=True,*,output=None):
    path = ROOT/str(seed)/tool
    output = output or path
    r = json.loads((output/"run.json").read_text())
    meta = json.loads((path/"input.json").read_text())
    if (r["tool"],r["seed"])!=(tool,seed) or any(meta[k]!=r[k] for k in meta):
        raise ValueError(f"Wrong trial identity for {seed} {tool}")
    if check_scene:
        from pxr import Usd
        from scoops import packing
        scene = path/"Regolith_check.usda"
        if hashlib.sha256(scene.read_bytes()).hexdigest()!=r["scene"] or packing(path).hex()!=r["packing"]:
            raise ValueError("Altered terrain, particles or tool")
        stage = Usd.Stage.Open(str(scene))
        validate_drives(stage,tool)
        layer = stage.GetRootLayer().customLayerData
        if (layer["seed"],layer["activeTool"])!=(seed,tool):
            raise ValueError("Wrong scene header")
    data = np.load(output/"drives.npy",allow_pickle=False)
    if len(data)!=r["steps"] or not 0<len(data)<=7830 or not math.isfinite(r["peak_N"]):
        raise ValueError("Incomplete survey telemetry")
    soil = rock = 0.
    if r["status"]=="complete":
        tr = r["trace"]
        if ((tr["tool"],tr["seed"],tr["hz"])!=(tool,seed,HZ) or len(data)!=7830 or
                tr["wrist"]["steps"]!=7830 or tr["wrist"]["min_gap_mm"]<5 or
                tr["mechanism"]["steps"]!=7830 or tr["mechanism"]["min_gap_mm"]<=0 or
                tr["mechanism"]["min_fork_mm"]<5 or tr["mechanism"]["carry_steps"]!=2976 or
                tr["phases"][-1]["phase"]!="VERIFY" or r["peak_N"]>15):
            raise ValueError("Incomplete collection or failed clearance guard")
        verified = set(tr["verified"])
        expected = set.intersection(*(set(tr[key]) for key in
                                      ("touched","lifted","carried","over_bin","retained")))
        if verified!=expected:
            raise ValueError("Particle verification mismatch")
        soil,rock = tr["verified_g"]
        for kind,g in (("Soil",soil),("Rock",rock)):
            measured = sum(tr["mass_kg"][p] for p in verified if p.startswith(kind))*1000
            if abs(measured-g)>.005001:
                raise ValueError("Mass mismatch")
    elif r["status"]!="overload" or r["peak_N"]<=15 or r["trace"] is not None:
        raise ValueError("A simulator error cannot be scored as a failed collection")
    return dict(seed=seed,tool=tool,status=r["status"],phase=r["phase"],steps=r["steps"],
                seconds=len(data)/HZ,peak_N=r["peak_N"],soil_g=soil,rock_g=rock,
                total_g=round(soil+rock,2),mixed=int(soil>0 and rock>0),
                empty=int(soil+rock==0),site_target=int(soil>=200 and rock>=50),
                **budget(tool,data),packing_sha256=r["packing"])


def matrix(rows,seeds=SEEDS):
    groups = {t:{} for t in TOOLS}
    keys = {}
    for r in rows:
        t,s = r["tool"],r["seed"]
        if s in groups[t] or keys.setdefault(s,r["packing_sha256"])!=r["packing_sha256"]:
            raise ValueError(f"Duplicate or unmatched seed {s}")
        groups[t][s] = r
    if len(set(keys.values()))!=len(seeds) or any(set(g)!=set(seeds) for g in groups.values()):
        raise ValueError("Incomplete or repeated packings")
    return {t:[group[s] for s in seeds] for t,group in groups.items()}


def per_motor(rows,*,root=ROOT):
    """Report each motor separately, including both actuators on the hybrid."""
    for row in rows:
        t,s = row["tool"],row["seed"]
        data = np.load(root/str(s)/t/"drives.npy",allow_pickle=False)
        tau,omega,power,margin = signals(t,data)
        if not math.isclose(power.sum()/HZ,row["energy_J"],rel_tol=1e-9):
            raise ValueError("Drive energy did not reconcile")
        for i,motor in enumerate(names(t)):
            watts = power[:,i]
            yield dict(seed=s,tool=t,motor=motor,seconds=len(data)/HZ,
                       mean_W=watts.mean(),peak_W=watts.max(),energy_J=watts.sum()/HZ,
                       peak_abs_Nm=abs(tau[:,i]).max(),peak_abs_rad_s=abs(omega[:,i]).max(),
                       voltage_flags=int((margin[:,i]<0).sum()))


def values(rows,key):
    return np.array([r[key] for r in rows],dtype=float)


def summarize(rows):
    n = len(rows)
    def v(key):
        return values(rows,key)
    failed = n-sum(r["mixed"] for r in rows)
    lower,upper = wilson(failed,n)
    mass = v("total_g")
    power = v("energy_J")
    complete = [r for r in rows if r["status"]=="complete"]
    if not complete or power.min()<=0:
        raise ValueError("No full cycles or invalid energy")
    out = dict(tool=rows[0]["tool"],n=n,completed=len(complete),overloads=n-len(complete),
               empty=int(sum(v("empty"))),one_material=failed-int(sum(v("empty"))),
               overload_pct=100*(n-len(complete))/n,empty_pct=100*v("empty").mean(),
               mixed=n-failed,mixed_fail_pct=100*failed/n,low_pct=lower*100,high_pct=upper*100,
               site_passes=int(sum(v("site_target"))),mean_g=mass.mean(),soil_g=v("soil_g").mean(),
               rock_g=v("rock_g").mean(),median_g=np.median(mass),sd_g=mass.std(ddof=1),
               completed_mean_g=values(complete,"total_g").mean(),
               mean_s=v("seconds").mean(),motor_W=power.sum()/v("seconds").sum(),
               max_W=v("peak_W").max(),J_per_attempt=power.mean(),
               J_per_full_cycle=values(complete,"energy_J").mean(),
               g_per_J=mass.sum()/power.sum(),rock_g_per_J=v("rock_g").sum()/power.sum(),
               full_g_per_J=mass.sum()/values(complete,"energy_J").sum(),
               mixed_per_kJ=(n-failed)*1000/power.sum(),
               tool_W=v("tool_J").sum()/v("seconds").sum(),tool_g_per_J=mass.sum()/v("tool_J").sum())
    for key in ("wheel_J","shoulder_J","wrist_J","tool_J","positive_mechanical_J"):
        out[key] = v(key).mean()
    for key in ("aux_voltage_flags","main_voltage_flags","aux_power_flags"):
        out[key] = int(v(key).sum())
    for eta in (45,75):
        out[f"g_per_J_eta{eta}"] = mass.sum()/v(f"energy_eta{eta}_J").sum()
    return out


def paired(groups,draws=20000,*,include_stops=False):
    """Bootstrap whole matched packings, retaining stops and covariance."""
    n = len(next(iter(groups.values())))
    sample = np.random.default_rng(731).integers(0,n,(draws,n))
    scores = {}
    for t,rows in groups.items():
        g = values(rows,"total_g")[sample]
        j = values(rows,"energy_J")[sample]
        mixed = values(rows,"mixed")[sample]
        scores[t] = dict(mean_g=g.mean(axis=1),g_per_J=g.sum(axis=1)/j.sum(axis=1),
                         mixed_fail_pct=100*(1-mixed.mean(axis=1)))
        if include_stops:
            scores[t]["overload_pct"] = 100*np.array([r["status"]=="overload" for r in rows])[sample].mean(axis=1)
            scores[t]["J_per_attempt"] = j.mean(axis=1)
            scores[t]["motor_W"] = j.sum(axis=1)/values(rows,"seconds")[sample].sum(axis=1)
    avg = {t:summarize(r) for t,r in groups.items()}
    for a,b in itertools.combinations(groups,2):
        for k in scores[a]:
            low,high = np.quantile(scores[a][k]-scores[b][k],[.025,.975])
            yield dict(first=a,second=b,metric=k,delta=avg[a][k]-avg[b][k],low=low,high=high)


def write(name,rows,*,root=ROOT):
    temp = root/(name+".tmp")
    with temp.open("w",newline="",encoding="utf-8") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(float(x),8) if isinstance(x,(float,np.floating)) else x
                             for k,x in row.items()})
    temp.replace(root/name)


def report(movie=False):
    missing = remaining(SEEDS)
    if missing:
        raise RuntimeError(f"{len(missing)} trials missing. Use Survey --run to resume.")
    rows = [read_run(s,t) for s in SEEDS for t in TOOLS]
    groups = matrix(rows)
    summaries = [summarize(group) for group in groups.values()]
    contrasts = list(paired(groups))
    write("trials.csv",rows)
    write("summary.csv",summaries)
    write("paired.csv",contrasts)
    write("motors.csv",list(per_motor(rows)))
    for r in summaries:
        print(r["tool"],f"{r['mean_g']:.2f} g, {r['motor_W']:.3f} W, {r['J_per_attempt']:.2f} J, "
              f"{r['g_per_J']:.4f} g/J, {r['mixed_fail_pct']:.0f}% missed mixed collections")
    if movie:
        from survey_movie import render
        render(groups,summaries)
