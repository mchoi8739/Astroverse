"""Replay the earlier gas disks without their companion and save light-tracer controls."""
import csv
import os

import numpy as np
import warp as wp

from disk_modes import ROOT, bulge_center, fourier, samples
from dynamics import DT, EPS, ND, NB, advance, field
from gas_physics import NG, GasRun, setup
from tracers import COUNT
from tree_bench import DEVICE


TIMES = (0,50,100,150,200,250)
PAIR = ROOT/"starburst"
FOLDER = PAIR/"early-controls"


def control(side):
    """Follow exactly the isolated GasRun initial draw and the starburst.trace kick order."""
    _,(x,u) = setup(single=side,samples=COUNT)
    run = GasRun(DEVICE,single=side)
    sim = run.sim
    p,v = [wp.array(a,dtype=wp.vec3,device=DEVICE) for a in (x,u)]
    acc = wp.empty_like(p)
    phi = wp.empty(COUNT,dtype=float,device=DEVICE)
    _,l0,c0 = sim.invariants()
    for step in range(round(max(TIMES)/DT)+1):
        t = step*DT
        if step:
            run.step(t)
        if t in TIMES:
            _,l,c = sim.invariants()
            if np.linalg.norm(l-l0)/np.linalg.norm(l0)>.005 or np.linalg.norm(c-c0)>.03:
                raise ValueError("Isolated control drift")
            bulge = sim.p[NG+ND:NG+ND+NB].numpy()
            light = p.numpy().copy()
            if not np.isfinite(light).all():
                raise ValueError("Nonfinite light positions")
            yield int(t),bulge_center(bulge),light
        if t<max(TIMES):
            wp.launch(field,len(x),[p,sim.p,sim.gm,EPS**2,acc,phi],device=DEVICE)
            wp.launch(advance,len(x),[p,v,acc,DT if step else DT/2,DT],device=DEVICE)
        run.heat.zero_()
        run.cross.zero_()


def main():
    FOLDER.mkdir(exist_ok=True)
    lights = np.load(PAIR/"light.npy",mmap_mode="r")
    tmp = FOLDER/"early.part"
    with tmp.open("w",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["myr","side","case","m","strength"])
        for side in (0,1):
            for t,c,isolated in control(side):
                center = next(mid for i,pop,mid,_ in samples(PAIR,t)
                              if i==side and pop=="old_disk")
                original = lights[t,side*COUNT:(side+1)*COUNT]
                if t==0:
                    np.testing.assert_allclose(original-center,isolated-c,rtol=0,atol=1.e-5)
                np.savez(FOLDER/f"disk-{side}-{t:04d}.npz",isolated=isolated-c,pair=original-center)
                for label,xy in (("isolated",isolated-c),("pair",original-center)):
                    modes = list(fourier(xy,np.zeros(3)))
                    for m in range(1,7):
                        values = [(n,power) for _,order,n,_,power in modes if order==m]
                        n,power = np.array(values).T
                        strength = np.sqrt(max(0.,np.average(power,weights=n)))
                        writer.writerow([t,side,label,m,strength])
                print("Control",side,t,flush=True)
    os.replace(tmp,FOLDER/"strength.csv")


if __name__=="__main__":
    main()
