"""Run the dissipative P07 experiment without replacing collisionless outputs."""
import argparse
import csv

import numpy as np
import warp as wp

from dynamics import DT, DURATION, EPS, G, advance, field, norm
from galaxy import OUT, measure
from gas_physics import GasRun, MASS, NG, SUBSTEPS, setup
from tracers import COUNT

ROOT = OUT / "starburst"


def solve(device, single=None, substeps=SUBSTEPS, end=DURATION):
    ROOT.mkdir(exist_ok=True, parents=True)
    tag = "pair" if single is None else "isolated-"+str(single)
    refine = substeps != SUBSTEPS
    if refine:
        tag += "-refined"
    run = GasRun(device,single)
    sim = run.sim
    e0,l0,c0 = sim.invariants()
    save = single is None and not refine
    if save:
        history = np.lib.format.open_memmap(ROOT/"mass.npy","w+",np.float32,
                                            (round(end/DT)+1,sim.n,3))
        gas = np.lib.format.open_memmap(ROOT/"clouds.npy","w+",np.float32,
                                        (end+1,run.n,2))
    rows = []
    prev = 0
    print(tag,flush=True)
    for step in range(round(end/DT)+1):
        t = step*DT
        if step:
            run.step(t,substeps)
        if save:
            history[step] = sim.p.numpy()
        if t%1:
            continue
        rho = run.rho.numpy()
        heat = run.heat.numpy()
        if save:
            gas[int(t),:,0] = rho
            gas[int(t),:,1] = heat
        born = run.born.numpy()
        formed = int((born>=0).sum())
        energy, angular, com = sim.invariants()
        centres, _ = measure(sim.p.numpy()[run.n:].astype(float),run.n//NG,1)
        row = dict(myr=int(t),separation_kpc=norm(centres[-1]-centres[0]),
                   gas_msun=(run.n-formed)*MASS, new_stars_msun=formed*MASS,
                   sfr_msun_yr=(formed-prev)*MASS/1e6,
                   max_density=rho.max(), loss=heat.sum(dtype=float)*MASS,
                   cross_loss=run.cross.numpy().sum(dtype=float)*MASS,
                   mechanical_change=(energy-e0)/abs(e0),
                   angular_error=norm(angular-l0)/norm(l0), drift_kpc=norm(com-c0))
        if (not np.isfinite(list(row.values())).all() or formed < prev or
                row["angular_error"]>0.005 or row["drift_kpc"]>0.03 or
                row["cross_loss"]>row["loss"]*1.0001 or row["loss"]<0):
            raise ValueError(row)
        rows.append(row)
        if t%100==0:
            print(int(t),formed,row["loss"],row["angular_error"],row["drift_kpc"],flush=True)
        prev = formed
        run.heat.zero_()
        run.cross.zero_()
    if save:
        history.flush()
        gas.flush()
        np.save(ROOT/"birth.npy",born)
    with (ROOT/f"{tag}.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def trace(device):
    history = np.load(ROOT/"mass.npy",mmap_mode="r")
    (p,_,m), (x,v) = setup(samples=COUNT)
    if (history.shape != (round(DURATION/DT)+1,len(m),3)
            or not np.array_equal(history[0],p.astype(np.float32)) or not history[-1].any()):
        raise ValueError("Run the complete gas study before tracing light")
    positions = wp.array(x,dtype=wp.vec3,device=device)
    vel = wp.array(v,dtype=wp.vec3,device=device)
    acc = wp.empty_like(positions)
    phi = wp.empty(len(x),dtype=float,device=device)
    sources = wp.empty(len(m),dtype=wp.vec3,device=device)
    gm = wp.array(G*m,dtype=float,device=device)
    stars = np.lib.format.open_memmap(ROOT/"light.npy","w+",np.float32,
                                      (DURATION+1,len(x),3))
    for i, sample in enumerate(history):
        sources.assign(sample)
        if i%2 == 0:
            stars[i//2] = positions.numpy()
            if not np.isfinite(stars[i//2]).all():
                raise ValueError("Invalid light sample")
        if i%200==0:
            print("Tracer Myr",int(i*DT),flush=True)
        if i == len(history)-1:
            break
        wp.launch(field,len(x),[positions,sources,gm,EPS**2,acc,phi],device=device)
        wp.launch(advance,len(x),[positions,vel,acc,DT if i else DT/2,DT],device=device)
    stars.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",choices=["pair","controls","stars","film","compare","audit","all"],default="all")
    args = parser.parse_args()
    device = "cuda:0"
    if args.stage in ("pair","all"):
        solve(device)
    if args.stage in ("controls","all"):
        for side in (0,1):
            solve(device,side)
        solve(device,substeps=2*SUBSTEPS,end=500)
    if args.stage in ("stars","all"):
        trace(device)
    if args.stage in ("film","all"):
        from dust import render
        render(ROOT,device)
    if args.stage in ("compare","all"):
        from gas_comparison import compare
        compare(ROOT,device)
    if args.stage in ("audit","all"):
        from gas_audit import audit
        audit(ROOT)
