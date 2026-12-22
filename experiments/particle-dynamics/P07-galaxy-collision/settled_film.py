"""Render the archived isolation and encounter histories without reintegration."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess

import numpy as np

from campaign import write_json
from deep_film import Camera, WIDTH, camera, command
from deep_layers import Layers, START, STOP, labels
from disk_modes import measure
from settled import rotate


def preparation(lens,root,t,length):
    """Move two independent views into the launch framing in the last 80 Myr."""
    q = max(0.,1.-(length-t)/min(length,80))
    fade = q*q*(3.-2.*q)
    width,right,up = camera(0)
    angle = np.arctan2(right[1],right[0])*fade
    tilt = np.arcsin(up[2])*fade
    c,s = np.cos(angle),np.sin(angle)
    r = np.array([c,s,0.])
    u = np.array([-s*np.cos(tilt),c*np.cos(tilt),np.sin(tilt)])
    gas,fields,stars = [],[],[]
    ratio = lens.companion.get("mass_ratio",1.)
    targets = (-84.*ratio/(1.+ratio),84./(1.+ratio))
    for side in (0,1):
        # Display-only offsets. Neither system feels the other's field here.
        x = (2*side-1)*23.*(1.-fade)+targets[side]*fade
        offset = np.array([x,0.,0.],dtype="f")
        tilt = side*lens.companion.get("inclination_deg",0.)
        with np.load(root/f"disk-{side}"/"frames"/f"{t:04d}.npz") as frame:
            gas.append(rotate(frame["gas"],tilt)+offset)
            fields.append(frame["fields"])
            stars.append(rotate(frame["stellar0"],tilt)+offset)
    lens.xyz.assign(np.vstack(gas+stars))
    lens.c.assign(np.vstack(fields).astype("f"))
    return lens.draw(t,92.+(width-92.)*fade,r,u)


def titles(prep):
    font = (Path(os.environ["WINDIR"])/"Fonts"/"segoeuib.ttf").as_posix().replace(":",r"\:")
    style = f"drawtext=fontfile='{font}':x=62:y=55:fontsize=43:fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=14"
    return (style+f":text='Isolated disks    /    %{{eif\\:n\\:d}} Myr':enable='lt(n,{prep})',"
            +style+f":text='Encounter    /    +%{{eif\\:n-{prep}\\:d}} Myr':enable='gte(n,{prep})'")


ISOLATION_WIDTH = 72.  # kpc. A fixed 40.5 kpc vertical field covers both disks.


def isolation_titles(side):
    fonts = Path(os.environ["WINDIR"])/"Fonts"
    font = (fonts/"segoeuib.ttf").as_posix().replace(":",r"\:")
    text = f"drawtext=fontfile='{font}':x=72:box=1:boxcolor=black@0.5:boxborderw=12"
    length = round(5.*WIDTH/ISOLATION_WIDTH)
    return ",".join([
        text+f":y=64:fontsize=43:fontcolor=white:text='Galaxy {side}    /    %{{eif\\:n\\:d}} Myr'",
        text+":y=2015:fontsize=35:fontcolor=white:text='5 kpc'",
        f"drawbox=x=72:y=2080:w={length}:h=5:c=white:t=fill",
        "drawbox=x=70:y=2071:w=5:h=23:c=white:t=fill",
        f"drawbox=x={70+length}:y=2071:w=5:h=23:c=white:t=fill"])


def validate(path,expected):
    check = subprocess.run([command()[0],"-nostdin","-v","error","-xerror","-threads","4",
                            "-i",str(path),"-progress","pipe:1","-f","null","-"],
                           check=True,capture_output=True,text=True)
    counts = [int(line[6:]) for line in check.stdout.splitlines() if line.startswith("frame=")]
    if not counts or counts[-1]!=expected:
        raise ValueError(f"Frame count mismatch in {path}")


def encode(root,name,filters,frames,count):
    target = root/(name+".mp4")
    if target.exists():
        validate(target,count)
        return
    tmp = target.with_suffix(".partial.mp4")
    args = command()+["-vf",filters,"-an","-c:v","libx264","-crf","15","-threads","8",
                      "-preset","fast","-pix_fmt","yuv420p","-movflags","+faststart",str(tmp)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as ff:
        for index,image in enumerate(frames):
            if (root/"pause").exists():
                raise SystemExit("Paused during rendering")
            ff.stdin.write(image)
            if index%100==0:
                print(name,index,"of",count,flush=True)
    if ff.returncode:
        raise RuntimeError("Film encoding failed")
    validate(tmp,count)
    os.replace(tmp,target)


def isolated_frames(lens,count):
    for t in range(count):
        lens.load(t)
        yield lens.draw(t,ISOLATION_WIDTH,(1.,0.,0.),(0.,1.,0.))


def isolation(root):
    """Render each progenitor on its own, including the last pre-launch frame."""
    counts = {}
    for i,side in enumerate("AB"):
        folder = root/f"disk-{i}"
        cfg = json.loads((folder/"config.json").read_text())
        report = json.loads((folder/"audit.json").read_text())
        if cfg["single"]!=i or cfg["epoch_myr"]!=0 or not report["all_frames_scanned"]:
            raise ValueError(f"Unverified isolation history for {side}")
        count = cfg["end"]+1
        lens = Camera(folder)
        encode(root,f"P07-Isolation-{side}-4K",isolation_titles(side),
               isolated_frames(lens,count),count)
        counts[side] = count
        del lens
    write_json(root/"isolation-films.json",dict(frames=counts,fps=30,decoded=True,
               width_kpc=ISOLATION_WIDTH,face_on=True))


def films(root,native_hot=False):
    cfg = json.loads((root/"verified.json").read_text())
    prep,end = cfg["prep"],cfg["encounter"]
    lens = Layers(root/"pair")
    if lens.epoch!=prep:
        raise ValueError("Invalid launch age")

    def wide():
        for t in range(prep):
            yield preparation(lens,root,t,prep)
        for t in range(end+1):
            yield lens.capture(t)

    first,last = (START,min(end+1,STOP)) if end>=START else (0,end+1)
    suffix = "" if native_hot else "-Diffuse"
    panel_csv = root/f"panels{suffix}.csv"
    temporary = panel_csv.with_suffix(".partial.csv")

    def layers():
        with temporary.open("w",newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["encounter_myr","width_kpc","young_populations_all_space"])
            for t in range(first,last):
                image,row = lens.capture_layers(t,hot_mode=2 if native_hot else 3)
                writer.writerow(row)
                yield image

    encode(root,"P07-Settled-4K",titles(prep),wide(),prep+end+1)
    encode(root,"P07-Settled-Layers"+suffix,labels(first),layers(),last-first)
    if temporary.exists():
        os.replace(temporary,panel_csv)
    rows = np.genfromtxt(panel_csv,delimiter=",",skip_header=1,ndmin=2)
    birth = np.sort(lens.times[lens.times>=0])
    age = np.arange(first,last)+prep
    wanted = np.searchsorted(birth,age,side="right")-np.searchsorted(birth,age-50,side="right")
    if not (np.array_equal(rows[:,0],age-prep) and np.array_equal(rows[:,2],wanted)):
        raise ValueError("Panel times or stellar ages are inconsistent")
    write_json(root/f"films{suffix}.json",dict(wide_frames=prep+end+1,layer_frames=last-first,
               fps=30,encounter_start_frame=prep,first_panel_myr=first,
               diffuse_hot_gas=True,adaptive_width=not native_hot,decoded=True))
    for stage,length in (("disk-0",prep),("disk-1",prep),("pair",end)):
        print(measure(root/stage,sorted({*range(0,length+1,10),length})),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--isolation-only",action="store_true",
                        help="Only the two individual disks. No encounter archive is needed.")
    parser.add_argument("--native-hot",action="store_true",
                        help="Use the archived smoothing lengths directly for the blue map.")
    args = parser.parse_args()
    isolation(args.folder)
    if not args.isolation_only:
        films(args.folder,args.native_hot)
