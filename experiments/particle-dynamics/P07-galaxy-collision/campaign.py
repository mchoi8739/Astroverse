"""Resumable P07 convergence and feedback experiments, one GPU at a time."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import numpy as np
import warp as wp

from deep import System, SIZES, DT, THETA
from dynamics import NB, ND, DURATION
from plasma import KELVIN, SN, HEAT
from tracers import LIVE
from tree_bench import DEVICE, ROOT

FIELDS = ("born","clock","feedback","events","shock","cooled","u","dust","h","heated")
SCHEMA = 1


def write_json(file, data):
    temporary = file.with_suffix(".part")
    temporary.write_text(json.dumps(data,indent=2,allow_nan=False),encoding="utf8")
    os.replace(temporary,file)


def gpu():
    args = ["nvidia-smi","--query-gpu=utilization.gpu,memory.used,power.draw,temperature.gpu",
            "--format=csv,noheader,nounits","-i","0"]
    values = subprocess.check_output(args,text=True,timeout=10).strip().split(",")
    return dict(zip(("gpu_percent","device_MiB","watts","celsius"),map(float,values)))


def checkpoint(system,path,t):
    tmp = path.with_suffix(".part")
    fields = {k:getattr(system.gas,k).numpy() for k in FIELDS}
    with tmp.open("wb") as f:
        np.savez(f,t=t,p=system.p.numpy(),v=system.v.numpy(),**fields)
    os.replace(tmp,path)


def restore(system,path):
    with np.load(path) as state:
        system.p.assign(state["p"])
        system.v.assign(state["v"])
        for field in FIELDS:
            if field=="heated" and field not in state and not system.gas.thermal:
                continue
            getattr(system.gas,field).assign(state[field])
        system.gravity()
        return int(state["t"])


def invariants(s):
    p = s.p.numpy().astype(float)
    v = s.v.numpy().astype(float)
    m = s.mass
    c = m@p/m.sum()
    # Chunk angular momentum to avoid several full-size temporary arrays.
    ang = np.zeros(3)
    for i in range(0,s.n,131072):
        a = slice(i,i+131072)
        ang += m[a]@np.cross(p[a],v[a])
    return c,ang


def orbits(s):
    centres = []
    for j in range(s.ng,s.n,s.factor*LIVE):
        a = j+s.factor*ND
        p = s.p[a:a+s.factor*NB].numpy()
        c = np.median(p,axis=0)
        for r in (6.,3.,1.5,.75):
            inner = p[np.linalg.norm(p-c,axis=1)<r]
            if len(inner)>32:
                c = inner.mean(axis=0,dtype=float)
        centres.append(c)
    return float(np.linalg.norm(centres[-1]-centres[0]))


def record(s,folder,t,steps,wall,save):
    g = s.gas
    born = g.born.numpy()
    gas = born<0
    nstar = int(np.count_nonzero(~gas))
    u = g.u.numpy()
    feedback = g.feedback.numpy()
    dust = g.dust.numpy()
    shocks = g.shock.numpy()
    loss = g.cooled.numpy()
    events = g.events.numpy()
    pulses = int(g.heated.numpy().sum())
    h = g.h.numpy()
    if not (np.isfinite([u,feedback,dust,shocks,loss,h,born]).all()
            and dust.min()>=0 and dust.max()<=1 and gas.any()):
        raise ValueError(f"Invalid gas at {t} Myr")
    row = dict(myr=t,separation=orbits(s),formed=nstar,gas=int(gas.sum()),
               stars_msun=nstar*g.mass,events=int((events>0).sum()),
               missed=int((events<0).sum()),max_kelvin=float(u[gas].max()*KELVIN),
               hot=int(((u*KELVIN>1.e5)&gas).sum()),dust=float(dust[gas].mean()),
               min_h=float(h[gas].min()),mean_h=float(h[gas].mean()),
               shock=float(shocks.sum(dtype=float)*g.mass),
               radiated=float(loss.sum(dtype=float)*g.mass),
               coupled=float((events>0).sum()*g.eff*SN*g.mass),
               hydro_steps=steps,seconds=wall)
    if g.thermal:
        row.update(pulses=pulses,thermal_injected=pulses*HEAT*g.mass)
    if save:
        f = folder/"frames"/f"{t:04d}.npz"
        # Preserve positions in float32. Only thermodynamic display channels use half precision.
        gas_data = np.stack((dust,np.log10(u*KELVIN),np.sqrt(np.maximum(shocks,0.)),
                             h),axis=1).astype(np.float16)
        with f.with_suffix(".part").open("wb") as stream:
            np.savez(stream,gas=s.p[:s.ng].numpy(),fields=gas_data,
                     **{f"stellar{i}":s.p[j:j+s.factor*(ND+NB)].numpy()
                        for i,j in enumerate(range(s.ng,s.n,s.factor*LIVE))})
        os.replace(f.with_suffix(".part"),f)
    g.shock.zero_()
    g.cooled.zero_()
    return row


def trial(size,side=None,eff=.1,save=False,end=DURATION,half=False,thermal=0.,
          *, sequence=None):
    base_dt,theta = (.125,.48) if size=="full" else (DT,THETA)
    dt = base_dt/2 if half else base_dt
    name = size+("-pair" if side is None else f"-iso{side}")
    if eff==0:
        name += "-noSN"
    if thermal:
        name += "-thermal"
    if half:
        name += "-half"
    folder = ROOT/name if sequence is None else sequence.folder(side)
    if sequence is not None:
        name = folder.name
    epoch = sequence.prep if sequence is not None and side is None else 0
    folder.mkdir(exist_ok=True,parents=True)
    config = dict(schema=SCHEMA,size=size,single=side,eff=eff,save=save,dt=dt,
                  theta=theta,model=list(SIZES[size]),end=end)
    if sequence is not None:
        config.update(sequence.metadata(side),epoch_myr=epoch)
    if thermal:
        config.update(thermal=thermal)
    # Preserve the pilot control series with its original explicit work update.
    compatible = size!="pilot"
    if compatible:
        config.update(compatible=True)
    manifest = folder/"config.json"
    if manifest.exists() and json.loads(manifest.read_text())!=config:
        raise ValueError("Run settings differ from the saved manifest")
    if (folder/"complete.json").exists():
        print(name,"already complete",flush=True)
        return
    write_json(manifest,config)
    if save:
        (folder/"frames").mkdir(exist_ok=True)
    initialize = sequence.initialize if sequence is not None else None
    s = System(size,side,eff,thermal,theta,compatible,initialize)
    if sequence is not None and side is None:
        sequence.place(s)
    print(name,"n",s.n,"gas",s.ng,"eps",s.eps,flush=True)
    c0,l0 = invariants(s)
    start = 0
    previous = 0.
    source = folder/"checkpoint.npz"
    report = folder/"series.csv"
    log = folder/"checks.json"
    checks = []
    if source.exists():
        start = restore(s,source)
        with report.open() as f:
            reader = csv.DictReader(f)
            old = [r for r in reader if int(r["myr"])<=start]
        if len(old)!=start+1:
            raise ValueError("Incomplete prior measurements")
        previous = float(old[-1]["seconds"])
        temporary = report.with_suffix(".part")
        with temporary.open("w",newline="") as f:
            writer = csv.DictWriter(f,old[0].keys())
            writer.writeheader()
            writer.writerows(old)
        os.replace(temporary,report)
        # A pause or interruption can occur after the last checkpoint.
        row = {k:float(v) for k,v in old[-1].items()}
        checks = [r for r in json.loads(log.read_text()) if r["myr"]<=start]
        print("Resuming",start,flush=True)
    if save:
        required = (end-start+1)*(s.ng*20+(s.n-s.ng)//LIVE*(ND+NB)*12)
        if sequence is not None:
            required += (2+(end-start)//50)*(s.n*24+s.ng*4*len(FIELDS))
        if shutil.disk_usage(folder).free < required+8_000_000_000:
            raise OSError("Insufficient free storage for this run")
    t0 = time.perf_counter()
    with report.open("a" if source.exists() else "w",newline="") as f:
        writer = None
        for t in range(start+int(source.exists()),end+1):
            steps = 0
            if t:
                for j in range(round(1./dt)):
                    steps += s.step(epoch+t-1+j*dt,dt)
            row = record(s,folder,t,steps,previous+time.perf_counter()-t0,save)
            if writer is None:
                writer = csv.DictWriter(f,row.keys())
                if t==0:
                    writer.writeheader()
            writer.writerow(row)
            f.flush()
            if t%10==0 or t==end:
                status = gpu()
                status.update(myr=t,run=name,formed=row["formed"],hydro_steps=steps,
                              elapsed=row["seconds"],pool_high=wp.get_mempool_used_mem_high(DEVICE))
                if t%50==0 or t==end:
                    c,l = invariants(s)
                    status.update(drift=float(np.linalg.norm(c-c0)),
                                  angular=float(np.linalg.norm(l-l0)/np.linalg.norm(l0)),
                                  force=s.test())
                    if status["drift"]>0.1 or status["angular"]>0.01:
                        raise ValueError(status)
                checks.append(status)
                write_json(log,checks)
                print(status,flush=True)
                if (t%50==0 and (t>0 or sequence is not None)) or t==end:
                    checkpoint(s,source,t)
                    if sequence is not None:
                        sequence.archive(folder,source,t)
                if (folder/"pause").exists() or (sequence is not None and sequence.paused()):
                    checkpoint(s,source,t)
                    raise SystemExit("Paused after checkpoint")
    if sequence is not None:
        sequence.archive(folder,source,end)
    np.save(folder/"birth.npy",s.gas.born.numpy())
    write_json(folder/"complete.json",dict(config=config,final=row,checks=len(checks)))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size",choices=SIZES)
    parser.add_argument("--side",type=int,choices=[0,1])
    parser.add_argument("--end",type=int,default=DURATION)
    parser.add_argument("--save",action="store_true")
    parser.add_argument("--no-feedback",action="store_true")
    parser.add_argument("--half",action="store_true")
    parser.add_argument("--thermal",action="store_true")
    args = parser.parse_args()
    ROOT.mkdir(exist_ok=True,parents=True)
    trial(args.size,args.side,0. if args.no_feedback else .1,args.save,args.end,
          args.half,.40 if args.thermal and not args.no_feedback else 0.)
