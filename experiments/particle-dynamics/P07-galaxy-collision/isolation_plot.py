"""Plot relative density from the two 500 Myr histories without loading Warp."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np

from disk_modes import ROOT, samples


PALETTE = [[6,12,24],[11,23,42],[50,76,100],[94,196,215],[255,234,174]]
BACKGROUND = [8,15,27]


def color(values):
    knots = np.linspace(0,1,len(PALETTE))
    return np.stack([np.interp(values,knots,c) for c in zip(*PALETTE)],axis=-1)


def density_ratio(xy,center):
    """Compare a smoothed face-on histogram to its interpolated annular mean."""
    n = 400
    limit = 20.
    step = 2*limit/n
    counts = np.histogram2d(center[1]-xy[:,1],xy[:,0]-center[0],
                            bins=n,range=[(-limit,limit)]*2)[0]
    # Retain 8 kpc of padding beyond the plot to keep the FFT wrap outside it.
    k2 = np.fft.fftfreq(n,d=step)**2
    smooth = np.exp(-2*np.pi**2*.5**2*(k2[:,None]+k2))
    density = np.fft.ifft2(np.fft.fft2(counts)*smooth).real
    r = (np.arange(n)-n*.5+.5)*2.*limit/n
    radius = np.hypot(r[:,None],r)
    ring = (radius*10).astype(int).ravel()
    count = np.bincount(ring)
    active = count>0
    def mean(a):
        return np.bincount(ring,weights=a.ravel())[active]/count[active]
    profile = np.interp(radius,mean(radius),mean(density))
    return radius,density/np.maximum(profile,1.e-10)


def panel(xy,center):
    radius,ratio = density_ratio(xy,center)
    heat = color((ratio-1.+.35)/.70)
    heat[radius>11.99] = BACKGROUND
    # Sample the central 24 kpc at the centres of the 300 output bins.
    pts = np.arange(300)*.8+79.9
    f = pts%1
    k = pts.astype(int)
    tmp = heat[:,k]*(1-f[None,:,None])+heat[:,k+1]*f[None,:,None]
    return tmp[k]*(1-f[:,None,None])+tmp[k+1]*f[:,None,None]


def write_plot(mat,path,labels):
    ff = os.environ.get("FFMPEG_EXE") or shutil.which("ffmpeg")
    if not ff:
        ff = next((ROOT.parent/"video-tools/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"))
    fonts = Path(os.environ["WINDIR"])/"Fonts"
    filters = []
    for text,x,y,sz,clr,bold in labels:
        font = (fonts/("segoeuib.ttf" if bold else "segoeui.ttf")).as_posix().replace(":",r"\:")
        filters.append(f"drawtext=fontfile='{font}':expansion=none:text='{text}':fontsize={sz}:"
                       f"fontcolor=0x{clr}:x={x}:y={y}")
    subprocess.run([str(ff),"-nostdin","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24",
                    "-s",f"{mat.shape[1]}x{mat.shape[0]}","-i","-","-vf",",".join(filters),
                    "-frames:v","1","-update","1",str(path)],input=mat.tobytes(),check=True)


def plot(folder):
    mat = np.full((1536,1580,3),BACKGROUND,dtype="u1")
    labels = [("P07    /    Two isolated galaxies",35,18,32,"f2f7fa",1),
              ("Face-on    /    24 kpc across    /    No companion gravity",967,26,21,"a7bdcf",0)]
    for j,t in enumerate((0,100,200,350,500)):
        x = 24+307*j
        labels.append((f"{t} Myr",x+101,84,22,"bcd5ec" if j<4 else "ffe3a3",1))
        for side in (0,1):
            for _,pop,c,xy in samples(folder/f"disk-{side}",t):
                stars = pop=="old_disk"
                y = 126+side*662+(0 if stars else 316)
                mat[y:y+300,x:x+300] = panel(xy,c)
                tag = "AB"[side]+("   Stars" if stars else "   Gas")
                labels.append((tag,x+2,y+4,17,"bcdbed" if stars else "ffd599",1))
    labels.extend([
        ("Density relative to the mean at each radius    /    Gaussian smoothing 0.5 kpc",
         32,1450,20,"d1e0ea",0),
        ("Stars include the initial disk only. Gas excludes particles converted to stars.",
         32,1490,18,"96b4cd",0)])
    mat[1454:1469,1140:1540] = color(np.linspace(0,1,400))
    labels.extend((s,x,1482,18,"c9dfef",0) for x,s in
                  [(1134,"0.65x"),(1324,"1.0x"),(1506,"1.35x")])
    write_plot(mat,folder/"P07-Isolation-Structure.png",labels)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    plot(parser.parse_args().folder)
