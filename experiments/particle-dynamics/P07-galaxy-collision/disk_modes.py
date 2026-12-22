"""Compare azimuthal structure of the old stellar disk and surviving disk gas on CPU."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from deep_audit import gas_counts


ROOT = Path(__file__).resolve().parents[3]/"out"/"galaxy"
RINGS = np.arange(2.,13.)  # kpc. Exclude the central bulge and outer tidal tails.
ORDERS = (1,2,3,4,5,6)


def bulge_center(x):
    center = np.median(x,axis=0)
    for r in (6.,3.,1.5,.75):
        inner = x[np.sum((x-center)**2,axis=1)<r*r]
        if len(inner)>32:
            center = inner.mean(axis=0,dtype=float)
    return center


def fourier(x,center,rings=RINGS):
    """Return particle counts, complex coefficients and pair-corrected power by ring."""
    d = x[:,:2]-center[:2]
    r2 = np.sum(d*d,axis=1)
    keep = (r2>=rings[0]**2)&(r2<rings[-1]**2)
    r = np.sqrt(r2[keep])
    direction = (d[keep,0]+1j*d[keep,1])/r
    bin_id = np.searchsorted(rings,r,side="right")-1
    def sums(a):
        return np.bincount(bin_id,weights=a,minlength=len(rings)-1)
    n = sums(None)
    unit = np.ones(len(r),dtype=complex)
    for order in ORDERS:
        unit *= direction
        z = sums(unit.real)+1j*sums(unit.imag)
        for j in np.flatnonzero(n>1):
            count = int(n[j])
            # Remove diagonal self-pairs. Sparse rings can have negative estimates.
            power = (abs(z[j])**2-count)/(count*(count-1))
            yield rings[j],order,count,z[j]/count,power


def initial_plane(x,angle):
    """Remove the launch inclination while retaining subsequent warps."""
    phi = np.radians(angle)
    s,c = np.sin(phi),np.cos(phi)
    return x@np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])


def samples(folder,t):
    born = np.load(folder/"birth.npy")
    if (folder/"mass.npy").exists():
        old = np.load(folder/"mass.npy",mmap_mode="r")[2*t]
        gas = old[:len(born)]
        disks = [old[len(born)+i*16384:len(born)+i*16384+6144] for i in (0,1)]
        cfg = dict(model=[1,8192,.36],single=None)
    else:
        cfg = json.loads((folder/"config.json").read_text())
        sides = 2 if cfg["single"] is None else 1
        with np.load(folder/"frames"/f"{t:04d}.npz") as snapshot:
            gas = snapshot["gas"]
            disks = [snapshot[f"stellar{i}"] for i in range(sides)]
    factor = cfg["model"][0]
    edges = np.cumsum((0,*gas_counts(cfg)))
    time = cfg.get("epoch_myr",0)+t
    for i,stars in enumerate(disks):
        side = i if cfg["single"] is None else cfg["single"]
        center = bulge_center(stars[5120*factor:])
        indices = slice(edges[i],edges[i+1])
        age = born[indices]
        old = stars[:5120*factor]
        live = gas[indices][(age<0)|(age>time)]
        if cfg["single"] is None and side==1 and cfg.get("companion"):
            angle = cfg["companion"]["inclination_deg"]
            old,live = initial_plane(old-center,angle),initial_plane(live-center,angle)
            center = np.zeros(3)
        yield side,"old_disk",center,old
        yield side,"gas",center,live


def measure(folder,times):
    times = list(times)
    target = folder/"disk-modes.csv"
    temp = target.with_suffix(".part")
    with temp.open("w",newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["stage_myr","disk","population","inner_kpc","m","n",
                         "amplitude","phase_rad","pair_power"])
        for t in times:
            for side,component,center,x in samples(folder,t):
                for r,m,n,z,power in fourier(x,center):
                    writer.writerow([t,side,component,r,m,n,abs(z),np.angle(z)/m,power])
    temp.replace(target)
    with target.open() as f:
        rows = list(csv.DictReader(f))
    with (folder/"disk-strength.csv").open("w",newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["stage_myr","population","m","pair_power","amplitude"])
        groups = {}
        for row in rows:
            key = (int(row["stage_myr"]),row["population"],int(row["m"]))
            num,denom = groups.get(key,(0.,0))
            n = int(row["n"])
            groups[key] = (num+n*float(row["pair_power"]),denom+n)
        for key,(num,denom) in sorted(groups.items()):
            writer.writerow([*key,num/denom,np.sqrt(max(0.,num/denom))])
    return target


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("--end",type=int,default=500)
    parser.add_argument("--step",type=int,default=10)
    args = parser.parse_args()
    if args.end<0 or args.step<1:
        parser.error("Specify a nonnegative end time and positive cadence")
    print(measure(args.run,sorted({*range(0,args.end+1,args.step),args.end})))
