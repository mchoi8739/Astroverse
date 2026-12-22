"""Compare the outskirts in the earlier paired and isolated histories at fixed disk radii."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from disk_modes import ROOT, bulge_center, fourier, initial_plane
from isolation_plot import BACKGROUND, color, density_ratio, write_plot


RINGS = np.linspace(3.,5.,5)
CASES = (("Collisionless","+250 Myr"),("Early gas","+250 Myr"),
         ("Early gas alone","250 Myr"),("New disk alone","250 Myr"),
         ("New disk alone","500 Myr"),("New encounter","+250 Myr"))


def positions(root,side):
    # Earlier optical archives contain unweighted massless tracers for each disk.
    live = np.load(ROOT/"aligned.npy",mmap_mode="r")[500].reshape(2,16384,3)[side]
    light = np.load(ROOT/"stars.npy",mmap_mode="r")[250].reshape(2,-1,3)[side]
    yield (light-bulge_center(live[5120:6144]))/3.6
    with np.load(ROOT/"starburst"/"early-controls"/f"disk-{side}-0250.npz") as data:
        yield data["pair"]/3.6
        yield data["isolated"]/3.6
    # New histories use the original massive disk stars. Exclude the bulge and new stars.
    for pair,t in ((False,250),(False,500),(True,250)):
        folder = root/("pair" if pair else f"disk-{side}")
        cfg = json.loads((folder/"config.json").read_text())
        b = cfg.get("companion",{}) if side else {}
        n = 5120*cfg["model"][0]
        with np.load(folder/"frames"/f"{t:04d}.npz") as frame:
            stars = frame[f"stellar{side if pair else 0}"]
        p = stars[:n]-bulge_center(stars[n:])
        if pair and side:
            p = initial_plane(p,b.get("inclination_deg",0.))
        yield p/(3.6*b.get("length_ratio",1.))


def map_disk(x):
    # One scale length spans 30 pixels. Use sigma = 1/6 of the scale length.
    radius,ratio = density_ratio(3*x,np.zeros(3))
    rgb = color((ratio-.65)/.70)
    rgb[radius>15.] = BACKGROUND
    rgb[abs(radius-9.)<.045] = [142,167,187]
    return rgb[50:350,50:350]


def compare(root):
    image = np.full((1040,1950,3),BACKGROUND,dtype="u1")
    labels = [("P07    /    Structure in the outer stellar disk",34,22,37,"f3f8fc",1),
              ("Face-on    /    Density relative to the mean at each radius",1220,35,24,"bed3e0",0)]
    with (root/"outer-disks.csv").open("w",newline="") as stream:
        out = csv.writer(stream)
        out.writerow(["side","model","time","inner_scale_lengths","n","amplitude_m2",
                      "orientation_deg_mod_180","corrected_power","outer_rms_m2"])
        for side,name in enumerate("AB"):
            y = 184+side*360
            for j,((title,when),x) in enumerate(zip(CASES,positions(root,side),strict=True)):
                left = 24+320*j
                if side==0:
                    labels.extend([(title,left+12,98,25,"e7eef6",1),
                                   (when,left+12,134,22,"ffdda0" if "+" in when else "9fd9ee",0)])
                modes = [(r,n,z,p) for r,m,n,z,p in fourier(x,np.zeros(3),RINGS) if m==2]
                rms = np.sqrt(max(0.,sum(n*p for _,n,_,p in modes)/sum(n for _,n,_,_ in modes)))
                for r,n,z,power in modes:
                    out.writerow([name,title,when,r,n,abs(z),np.angle(z,deg=True)/2,power,rms])
                image[y:y+300,left:left+300] = map_disk(x)
                labels.extend([(name,left+4,y+3,26,"edf4fb",1),
                               (f"Outer m = 2     {100*rms:.2f}%",left+36,y+308,22,"d4e6f3",1)])
    labels.extend([
        ("The outer disk spans 3 to 5 initial scale lengths, from the thin circle to the edge.",34,923,25,"dae6f2",0),
        ("Earlier views use light tracers. New views use the original disk stars. A plus sign marks time after placement.",34,971,21,"9db4cf",0)])
    image[929:949,1495:1895] = color(np.linspace(0,1,400))
    labels.extend((s,x,962,20,"ccdaee",0) for s,x in [("0.65x",1489),("1.0x",1676),("1.35x",1852)])
    write_plot(image,root/"P07-Outer-Disks.png",labels)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    compare(parser.parse_args().folder)
