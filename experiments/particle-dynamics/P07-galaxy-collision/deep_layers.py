"""Matched views of optical light, dust, gas dissipation and recently formed stars."""
import argparse
import csv
import os
from pathlib import Path
import subprocess

import numpy as np
import warp as wp

from deep_film import Camera, CUBE, DEVICE, ROOT, SIZES, HEIGHT, WIDTH, RGB, blur, camera, command
from tree import F, V, P

START, STOP = 250, 850
IMAGE = wp.array3d(dtype=wp.uint8)


@wp.kernel
def gas_maps(x: V, data: P, births: F, t: float, right: wp.vec3, up: wp.vec3,
             scale: float, gain: float, gas: RGB, young: RGB, hot_mode: int):
    i = wp.tid()
    u = wp.dot(x[i],right)*scale+1919.5
    v = 1079.5-wp.dot(x[i],up)*scale
    age = t-births[i]
    star = births[i]>=0. and age>=0.
    if star and age>=50.:
        return
    if star:
        color = wp.vec3(13.,78.,240.)*wp.exp(-age/32.)+wp.vec3(290.,8.,92.)*wp.exp(-age/5.)
    else:
        shock = data[i][2]
        hot = wp.clamp(data[i][1]-5.,0.,2.5) if hot_mode!=0 else 0.
        if hot_mode>=2 and hot>0.:
            # Normalized 2D Wendland C2, with support 2h in either display mode.
            h = wp.max(1.5,scale*data[i][3])
            # Fixed exposure for the wider hot map, independent of the epoch.
            exposure = 3.5 if hot_mode==3 else 1.
            coeff = exposure*gain*hot*7./(4.*.28*h*h)
            for py in range(wp.max(0,int(v-2.*h)),wp.min(2160,int(v+2.*h)+1)):
                for px in range(wp.max(0,int(u-2.*h)),wp.min(3840,int(u+2.*h)+1)):
                    dx = float(px)-u
                    dy = float(py)-v
                    q = wp.sqrt(dx*dx+dy*dy)/h
                    if q<2.:
                        a = 1.-.5*q
                        flux = wp.vec3(69.,125.,410.)*(coeff*a*a*a*a*(1.+2.*q))
                        wp.atomic_add(gas,py,px,flux)
            hot = 0.
        color = (wp.vec3(18.,2.2,.24)*wp.min(4.,shock*shock*1500.)
                 +wp.vec3(69.,125.,410.)*hot)
    if u<5. or v<5. or u>3834. or v>2154.:
        return
    for j in range(-3,5):
        for k in range(-3,5):
            dx = float(int(u)+k)-u
            dy = float(int(v)+j)-v
            flux = gain*color*wp.exp(-.28*(dx*dx+dy*dy))
            if star:
                wp.atomic_add(young,int(v)+j,int(u)+k,flux)
            else:
                wp.atomic_add(gas,int(v)+j,int(u)+k,flux)


@wp.func
def tone(value: float):
    return wp.uint8(.5+255.*wp.pow(value/(value+1.),.49))


@wp.kernel
def combine(rgb: IMAGE, dust: CUBE, gas: RGB, young: RGB, warm: RGB, blue: RGB,
            bar_length: int, panels: IMAGE):
    y,x = wp.tid()
    # The first slice contains the integrated column, except half its local contribution.
    d = wp.log(1.+dust[0,y//2,x//2])
    opacity = wp.vec3(.72,.16,.044)*d+wp.vec3(.31,.51,.34)*d*d
    a = wp.vec3(0.)
    b = wp.vec3(0.)
    c = wp.vec3(0.)
    for j in range(2):
        for k in range(2):
            v = 2*y+j
            u = 2*x+k
            a += wp.vec3(float(rgb[v,u,0]),float(rgb[v,u,1]),float(rgb[v,u,2]))
            b += .42*gas[v,u]+.58*warm[v,u]
            c += .42*young[v,u]+.58*blue[v,u]
    # A shared 5 kpc scale, measured after the two-to-one downsampling.
    dx = x-60
    dy = wp.abs(y-1016)
    edge = wp.min(wp.abs(dx),wp.abs(dx-bar_length))
    if (dy<=5 and dx>=-5 and dx<=bar_length+5) or (dy<=14 and edge<=5):
        a *= .16
    if (dy<=2 and dx>=0 and dx<=bar_length) or (dy<=11 and edge<=2):
        a = wp.vec3(960.)
    for i in range(3):
        panels[y,x,i] = wp.uint8(a[i]*.25+.5)
        panels[y,x+1920,i] = tone(opacity[i]+.00035)
        panels[y+1080,x,i] = tone(.25*b[i]+.00035)
        panels[y+1080,x+1920,i] = tone(.25*c[i]+.00035)


def labels(start=START,hot=True):
    fonts = Path(os.environ["WINDIR"])/"Fonts"
    font = (fonts/"segoeuib.ttf").as_posix().replace(":",r"\:")
    items = ["drawbox=x=1919:y=0:w=2:h=ih:c=0x273142:t=fill",
             "drawbox=x=0:y=1079:w=iw:h=2:c=0x273142:t=fill"]
    for x,y,label,rgb in [(58,43,"Optical light","f5e7d6"),
                          (1978,43,"Dust optical depth","fac094"),
                          (58,1123,"Gas dissipation","ffb184"),
                          (428,1123,"Hot gas","98c8ff"),
                          (1978,1123,"Stars younger than 50 Myr","98d7ff")]:
        if label=="Hot gas" and not hot:
            continue
        items.append(f"drawtext=fontfile='{font}':text='{label}':x={x}:y={y}:"
                     f"fontsize=43:fontcolor=0x{rgb}:box=1:boxcolor=black@0.6:boxborderw=12")
    items.append(f"drawtext=fontfile='{font}':text='%{{eif\\:n+{start}\\:d}} Myr':"
                 "x=1650:y=43:fontsize=43:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=12")
    items.append(f"drawtext=fontfile='{font}':text='5 kpc':x=58:y=944:fontsize=35:"
                 "fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=9")
    return ",".join(items)


def adaptive_widths(projected,h,neighbours=16):
    """Use the projected hot sample only. Preserve native h as a lower bound."""
    if len(h)<2:
        return h.copy()
    k = min(neighbours,len(h)-1)
    dist2 = sum((coord[:,None]-coord[None,:])**2 for coord in projected.T)
    # Include the parcel itself at distance zero. The Wendland kernel ends at 2h.
    support = np.sqrt(np.partition(dist2,k,axis=1)[:,k])
    return np.maximum(h,np.minimum(1.5,.5*support))


class Layers(Camera):
    def __init__(self,folder):
        self.times = np.load(folder/"birth.npy")
        super().__init__(folder,self.times)
        self.mosaic = wp.empty_like(self.frame)
        if self.companion:
            separation = np.genfromtxt(folder/"series.csv",delimiter=",",
                                       names=True)["separation"]
            # For the unequal encounter allow room for the two bulges and their
            # offset from the system barycentre. Smooth aperture changes over 21 Myr.
            aperture = 2.15*separation+12.
            self.minimum_span = np.convolve(np.pad(aperture,10,mode="edge"),
                                            np.ones(21)/21.,mode="valid")

    def capture_layers(self,t,hot_mode=1):
        width,r,u = camera(t)
        # Gradual close-up for the second approach and central remnant.
        f = np.clip((t-505)/195.,0.,1.)
        span = 62.-43.*f*f*(3.-2.*f)
        if self.companion:
            span = max(span,self.minimum_span[t])
        self.capture(t,zoom=width/span)
        gas,young,warm,blue,tmp = self.layers
        gas.zero_()
        young.zero_()
        scale = WIDTH/span
        gain = .19*(scale/32.)**.88*self.mass/976562.5
        age_time = self.epoch+t
        if hot_mode==3:
            # Only the blue map uses the display width. The optical and dust
            # passes above have already consumed h. load() refreshes it each frame.
            fields = self.c.numpy()
            hot = ((self.times<0)|(self.times>age_time))&(fields[:,1]>5.)
            xy = self.xyz[:len(self.times)].numpy()[hot]@np.stack((r,u)).T
            fields[hot,3] = adaptive_widths(xy,fields[hot,3])
            self.c.assign(fields)
        wp.launch(gas_maps,len(self.born),[self.xyz,self.c,self.born,float(age_time),wp.vec3(*r),
                  wp.vec3(*u),scale,gain,gas,young,hot_mode],device=DEVICE)
        for src,dst in [(gas,warm),(young,blue)]:
            wp.launch(blur,(HEIGHT,WIDTH),[src,0,2,tmp],device=DEVICE)
            wp.launch(blur,(HEIGHT,WIDTH),[tmp,2,0,dst],device=DEVICE)
        wp.launch(combine,(1080,1920),[self.frame,self.dust,gas,young,warm,blue,
                  round(5.*1920/span),self.mosaic],
                  device=DEVICE)
        n = np.count_nonzero((self.times>=0)&(self.times<=age_time)&(self.times>age_time-50))
        return self.mosaic.numpy(),(t,span,n)


def render(folder,proof=False,hot_mode=1):
    lens = Layers(folder)
    suffix = ("-Dissipation","","-Diffuse")[hot_mode]
    overlay = labels(hot=hot_mode!=0)
    if proof:
        frame,_ = lens.capture_layers(START,hot_mode)
        subprocess.run(command()+["-vf",overlay+",scale=1280:720","-frames:v","1",
                       "-update","1",str(folder/f"layers-proof{suffix}.png")],
                       input=frame.tobytes(),check=True)
        return
    target = folder/f"P07-Deep-Layers{suffix}.mp4"
    tmp = target.with_suffix(".partial.mp4")
    args = command()+["-vf",overlay,"-an","-c:v","libx264","-crf","15","-threads","8",
                      "-preset","fast","-pix_fmt","yuv420p","-movflags","+faststart",str(tmp)]
    with (folder/f"panels{suffix}.csv").open("w",newline="") as file, subprocess.Popen(
            args,stdin=subprocess.PIPE) as ff:
        writer = csv.writer(file)
        writer.writerow(["myr","width_kpc","young_populations_all_space"])
        for t in range(START,STOP):
            frame,info = lens.capture_layers(t,hot_mode)
            writer.writerow(info)
            ff.stdin.write(frame)
            if t%100==0:
                print("Layers",t,flush=True)
    if ff.returncode:
        raise RuntimeError("Layer encoding failed")
    os.replace(tmp,target)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size",choices=SIZES)
    parser.add_argument("--proof",action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--diffuse",action="store_true")
    mode.add_argument("--no-hot",action="store_true")
    args = parser.parse_args()
    render(ROOT/(args.size+"-pair-thermal"),args.proof,0 if args.no_hot else 2 if args.diffuse else 1)
