"""Measure the two P07 progenitors and the final distribution of encounter-born stars."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from deep_audit import gas_counts
from disk_modes import bulge_center
from dynamics import MD, MB, MH, ND, NB, NH
from gas_physics import FRACTION


def profile(cfg,p,born,radii):
    """Use 3D spheres about the bulge. Include gas descendants exactly once."""
    if cfg["single"] not in (0,1):
        raise ValueError("Use a single progenitor before launch")
    body = cfg.get("companion",{})
    factor = cfg["model"][0]
    ng, = gas_counts(cfg)
    nd,nb,nh = ND*factor,NB*factor,NH*factor
    if p.shape!=(ng+nd+nb+nh,3) or born.shape!=(ng,):
        raise ValueError("Inconsistent checkpoint dimensions")
    mg = body.get("gas_mass_msun",MD*FRACTION)
    masses = (mg,body.get("disk_msun",MD)-mg,body.get("bulge_msun",MB),
              body.get("halo_msun",MH))
    center = bulge_center(p[ng+nd:ng+nd+nb])
    d = p-center
    r2 = np.einsum("ij,ij->i",d,d)
    gas,disk,bulge,halo = np.split(r2,[ng,ng+nd,ng+nd+nb])
    populations = (gas[born<0],gas[born>=0],disk,bulge,halo)
    weights = (mg/ng,mg/ng,masses[1]/nd,masses[2]/nb,masses[3]/nh)
    for radius in radii:
        g,new,old,b,h = [w*np.count_nonzero(r<=radius**2)
                         for r,w in zip(populations,weights,strict=True)]
        baryons = g+new+old+b
        yield radius,g,new,old,b,h,baryons,h/baryons


def measure(root):
    with (root/"mass-profile.csv").open("w",newline="") as f:
        out = csv.writer(f)
        out.writerow(["disk","isolation_myr","radius_kpc","gas_msun","new_stars_msun",
                      "old_disk_msun","bulge_msun","dark_msun","baryons_msun","dark_to_baryons"])
        for side in (0,1):
            folder = root/f"disk-{side}"
            cfg = json.loads((folder/"config.json").read_text())
            for t in sorted({0,cfg["end"]}):
                with np.load(folder/"states"/f"{t:04d}.npz") as state:
                    for row in profile(cfg,state["p"],state["born"],(2,5,10,20,40,60,75,np.inf)):
                        out.writerow(["AB"[side],t,*row])


def remnant_profile(root):
    """Measure final 3D radii in kpc about the first progenitor's bulge centre."""
    folder = root/"pair"
    cfg = json.loads((folder/"config.json").read_text())
    factor,ng,epsilon = cfg["model"]
    start = sum(gas_counts(cfg))+ND*factor
    with np.load(folder/"states"/f"{cfg['end']:04d}.npz") as state:
        x,born = state["p"],state["born"]
        centre = bulge_center(x[start:start+NB*factor])
        radii = np.linalg.norm(x[:len(born)][born>cfg["epoch_myr"]]-centre,axis=1)
    if not len(radii):
        raise ValueError("No encounter births")
    # The order follows the positive post-launch subset of pair/birth.npy.
    np.save(folder/"new-star-radii-kpc.npy",radii)
    mass = MD*FRACTION/ng
    with (folder/"new-star-profile.csv").open("w",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["radius_kpc","populations","mass_msun","fraction"])
        for radius in sorted({epsilon,.1,.25,.5,1.,2.,5.,10.,np.inf}):
            count = np.count_nonzero(radii<radius)
            writer.writerow([radius,count,count*mass,count/len(radii)])
    print("Half-mass radius (kpc)",np.median(radii))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--remnant",action="store_true",help="Include the final paired checkpoint")
    args = parser.parse_args()
    measure(args.folder)
    if args.remnant:
        remnant_profile(args.folder)
