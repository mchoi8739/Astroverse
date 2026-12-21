"""Four synchronized projections of one encounter, with identical camera optics."""
import csv
import os
from pathlib import Path
import subprocess

import numpy as np
import warp as wp

from dust import DustLens
from film import camera, encoder

START, END = 250, 849


def view(t):
    _, right, up = camera(t)
    f = np.clip((t-510)/190,0.,1.)
    width = 56.-39.*f*f*(3.-2.*f)
    return width,right,up


class Comparison(DustLens):
    def __init__(self,root,device):
        super().__init__(root,device)
        self.canvas = np.empty((1080,1920,3),np.uint8)
        self.blank = wp.zeros_like(self.sky)
        self.birth_times = self.birth.numpy()
        self.component = np.zeros((len(self.pos),3),np.float32)

    def panel(self,row,col,frame):
        # Box filter before downsampling to preserve unresolved point sources.
        p = frame.reshape(540,2,960,2,3)
        total = p[:,0,:,0].astype(np.uint16)
        total += p[:,0,:,1]
        total += p[:,1,:,0]
        total += p[:,1,:,1]
        self.canvas[row*540:(row+1)*540,col*960:(col+1)*960] = (total+2)//4

    def panels(self,t):
        cam = view(t)
        self.panel(0,0,self.expose(t,view=cam))
        lit = self.colors.numpy().astype(float)
        src = self.source.numpy()
        transmission = lit.sum(0)/src.sum(0,dtype=float)
        if not np.all((transmission>0)&(transmission<=1.00001)):
            raise ValueError("Invalid transmission")
        wp.copy(self.colors,self.source)
        self.project(*cam)
        self.panel(0,1,self.frame.numpy())
        self.sky,self.blank = self.blank,self.sky
        # Lower panels isolate intrinsic emission and suppress background stars.
        self.component[:self.n] = 0
        losses = self.clouds[t,:,1]
        self.component[:self.n] = (np.minimum(losses*1800.,4.)[:,None]
                                    *np.array([25.,4.,1.1]))
        self.colors.assign(self.component)
        self.project(*cam)
        self.panel(1,0,self.frame.numpy())
        age = t-self.birth_times
        young = (self.birth_times>=0)&(age>=0)&(age<50)
        self.component[:self.n] = (np.where(young,1.-age/50.,0.)[:,None]
                                    *np.array([22.,102.,210.]))
        self.colors.assign(self.component)
        self.project(*cam)
        self.panel(1,1,self.frame.numpy())
        self.sky,self.blank = self.blank,self.sky
        return [t,cam[0],*transmission,int(young.sum())]


def filters():
    font = (Path(os.environ["WINDIR"])/"Fonts"/"segoeuib.ttf").as_posix().replace(":",r"\:")
    items = ["drawbox=x=959:y=0:w=2:h=ih:c=0x273142:t=fill",
             "drawbox=x=0:y=539:w=iw:h=2:c=0x273142:t=fill"]
    for x,y,title,color in [(32,24,"Starlight through dust","f1e6d9"),
                            (992,24,"Same view without dust","f1e6d9"),
                            (32,564,"Gas dissipation","ffad83"),
                            (992,564,"Stars younger than 50 Myr","90ceff")]:
        items.append(f"drawtext=fontfile='{font}':text='{title}':x={x}:y={y}:"
                     f"fontsize=26:fontcolor=0x{color}:box=1:boxcolor=black@0.6:boxborderw=8")
    items.append(f"drawtext=fontfile='{font}':text='%{{eif\\:n+{START}\\:d}} Myr':"
                 "x=810:y=26:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=8")
    return ",".join(items)


def compare(root,device):
    lens = Comparison(root,device)
    tmp = root/"layers.partial.mp4"
    args = encoder(root.parent)+["-vf",filters(),"-an","-c:v","libx264","-preset","fast",
                                "-crf","15","-threads","6","-pix_fmt","yuv420p",
                                "-movflags","+faststart",str(tmp)]
    with (root/"transmission.csv").open("w",newline="") as f, subprocess.Popen(
            args,stdin=subprocess.PIPE) as ff:
        writer = csv.writer(f)
        writer.writerow(["myr","width_kpc","red","green","blue","young_populations"])
        for t in range(START,END+1):
            writer.writerow(lens.panels(t))
            ff.stdin.write(lens.canvas)
            if t%100==0:
                print("Comparison Myr",t,flush=True)
    if ff.returncode:
        raise RuntimeError("Comparison encoding failed")
    os.replace(tmp,root/"P07-Layers.mp4")
