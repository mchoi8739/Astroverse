"""4K optical rendering from saved massive particles, with a foreground dust integral."""
import argparse
import json
import os
import subprocess

import numpy as np
import warp as wp

from deep import SIZES
from deep_audit import gas_counts
from dynamics import MD, ND, NB, DURATION, norm
from dust import KAPPA
from film import camera, background, encoder, RGB
from tree import V, F, P
from tree_bench import DEVICE, ROOT

WIDTH, HEIGHT = 3840,2160
NX,NY,NZ = 960,540,128
CUBE = wp.array3d(dtype=float)


@wp.func
def depth(z: float):
    # Order along every ray by height above the initial orbital plane.
    return 63.5 + wp.atan(z/1.8)*39.8


@wp.kernel
def clouds(x: V, channels: P, born: F, t: float, right: wp.vec3, up: wp.vec3,
           scale: float, area: float, volume: CUBE):
    i = wp.tid()
    if born[i]>=0. and born[i]<=t:
        return
    p = x[i]
    u = wp.dot(p,right)*scale+479.5
    v = 269.5-wp.dot(p,up)*scale
    # The finite pixel footprint keeps projected kernels sampled as the lens widens.
    w = wp.max(.62,wp.min(.6*channels[i][3]*scale,7.))
    radius = 3.*w
    z = depth(p[2])
    k = int(z)
    f = z-float(k)
    tau = area*channels[i][0]*scale*scale/(2.*wp.pi*w*w)
    for y in range(wp.max(0,int(v-radius)),wp.min(NY,int(v+radius)+1)):
        for xx in range(wp.max(0,int(u-radius)),wp.min(NX,int(u+radius)+1)):
            dx = float(xx)-u
            dy = float(y)-v
            opacity = tau*wp.exp(-.5*(dx*dx+dy*dy)/(w*w))
            wp.atomic_add(volume,k,y,xx,opacity*(1.-f))
            wp.atomic_add(volume,k+1,y,xx,opacity*f)


@wp.kernel
def columns(volume: CUBE):
    y,x = wp.tid()
    running = float(0.)
    for j in range(NZ):
        k = NZ-1-j
        amount = volume[k,y,x]
        volume[k,y,x] = running+.5*amount
        running += amount


@wp.func
def sample(volume: CUBE, z: int, x: int,y: int,s: float,t: float):
    return wp.lerp(wp.lerp(volume[z,y,x],volume[z,y,x+1],s),
                   wp.lerp(volume[z,y+1,x],volume[z,y+1,x+1],s),t)


@wp.kernel
def project(x: V, channels: P, born: F, t: float, colors: V,
            right: wp.vec3, up: wp.vec3,scale: float, gain: float, mass: float,
            volume: CUBE,screen: RGB):
    i = wp.tid()
    p = x[i]
    u = wp.dot(p,right)*scale + 1919.5
    v = 1079.5 - wp.dot(p,up)*scale
    if u<5. or v<5. or u>3834. or v>2154.:
        return
    xx = (u-1.5)*.25
    yy = (v-1.5)*.25
    z = depth(p[2])
    j = int(xx)
    k = int(yy)
    w = int(z)
    s = xx-float(j)
    f = yy-float(k)
    tau = wp.lerp(sample(volume,w,j,k,s,f),sample(volume,w+1,j,k,s,f),z-float(w))
    c = wp.vec3(0.)
    if i<born.shape[0]:
        if born[i]<0. or born[i]>t:
            shock = channels[i][2]
            power = wp.min(1.,shock*shock*1200.)
            c = wp.vec3(20.,2.8,5.1)*power*mass
        else:
            age = t-born[i]
            c = mass*(wp.vec3(5.,4.,3.)+wp.vec3(52.,107.,250.)*wp.exp(-age/46.)
                      +wp.vec3(340.,12.,50.)*wp.exp(-age/6.))
    else:
        c = colors[i-born.shape[0]]
    c = wp.cw_mul(c,wp.vec3(wp.exp(-.78*tau),wp.exp(-tau),wp.exp(-1.33*tau)))*gain
    for dy in range(-2,4):
        for dx in range(-2,4):
            rx = float(int(u)+dx)-u
            ry = float(int(v)+dy)-v
            wp.atomic_add(screen,int(v)+dy,int(u)+dx,c*wp.exp(-.83*(rx*rx+ry*ry)))


@wp.kernel
def blur(src: RGB,dy: int,dx: int,dst: RGB):
    y,x = wp.tid()
    value = wp.vec3(0.)
    for j in range(-6,7):
        yy = wp.clamp(y+j*dy,0,HEIGHT-1)
        xx = wp.clamp(x+j*dx,0,WIDTH-1)
        value += src[yy,xx]*wp.exp(-.08*float(j*j))
    dst[y,x] = value*.16137


@wp.kernel
def expose(sharp: RGB,fine: RGB,soft: RGB,glow: RGB,sky: RGB,
           output: wp.array3d(dtype=wp.uint8)):
    y,x = wp.tid()
    d = wp.vec2(float(x)/1920.-1.,float(y)/1080.-1.)
    color = sharp[y,x]*.20 + fine[y,x]*.41 + soft[y,x]*.30 + glow[y,x]*.15
    color = (color+sky[y,x])*(1.-.14*wp.dot(d,d))
    for c in range(3):
        val = color[c]
        output[y,x,c] = wp.uint8(255.*wp.pow(val/(1.+val),.53)+.5)


def luminous(folder,factor,companion=None,single=None,epoch=0):
    """Give each old stellar ID the same colour in isolation and after placement."""
    rng = np.random.default_rng(10102)
    n = ND*factor
    b = NB*factor
    pair = []
    for side in range(2):
        # Advance both random streams even if the other disk is off screen.
        scatter = rng.normal(0,.25,n)
        brightness = np.minimum(rng.lognormal(-.84,1.3,n),45.)[:,None]
        if single is not None and single!=side:
            continue
        source = folder.parent/f"disk-{side}" if epoch else folder
        key = "stellar0" if epoch or single is not None else f"stellar{side}"
        with np.load(source/"frames"/"0000.npz") as initial:
            p = initial[key]
        center = np.median(p[n:],axis=0)
        model = companion if side==1 and companion else {}
        old = (model.get("disk_msun",MD)-model.get("gas_mass_msun",.2*MD))/MD
        bulge = model.get("bulge_msun",1.e10)/1.e10
        r = norm(p[:n]-center)/model.get("length_ratio",1.)
        blue = np.clip((r-1.)/8+scatter,0.,1.)[:,None]
        disk = ((1.-blue)*[1.7,.78,.28]+blue*[.24,.50,1.28])*brightness
        pair.append(np.vstack((disk*(old*131072/n),
                               np.tile([6.,3.3,1.65],(b,1))*bulge/factor)))
    return np.vstack(pair).astype("f")


class Camera:
    def __init__(self,folder,birth=None):
        self.folder = folder
        cfg = json.loads((folder/"config.json").read_text())
        self.epoch = cfg.get("epoch_myr",0)
        single = cfg["single"]
        self.sides = 2 if single is None else 1
        self.companion = cfg.get("companion",{})
        factor,ng,_ = cfg["model"]
        if birth is None:
            birth = np.load(folder/"birth.npy")
        self.born = wp.array(birth,dtype=float,device=DEVICE)
        if birth.size!=sum(gas_counts(cfg)):
            raise ValueError("Gas population does not match the archive")
        self.xyz = wp.empty(birth.size+self.sides*(ND+NB)*factor,dtype=wp.vec3,device=DEVICE)
        self.c = wp.empty(birth.size,dtype=wp.vec4,device=DEVICE)
        self.dust = wp.empty((NZ,NY,NX),dtype=float,device=DEVICE)
        colors = luminous(folder,factor,self.companion,single,self.epoch)
        self.colors = wp.array(colors,dtype=wp.vec3,device=DEVICE)
        self.layers = [wp.empty((HEIGHT,WIDTH),dtype=wp.vec3,device=DEVICE) for _ in range(5)]
        sky = background(np.random.default_rng(730))
        self.sky = wp.array(sky.repeat(2,0).repeat(2,1),dtype=wp.vec3,device=DEVICE)
        self.frame = wp.empty((HEIGHT,WIDTH,3),dtype=wp.uint8,device=DEVICE)
        self.mass = 8.e9/ng

    def load(self,t):
        with np.load(self.folder/"frames"/f"{t:04d}.npz") as data:
            stars = [data[f"stellar{i}"] for i in range(self.sides)]
            self.xyz.assign(np.vstack([data["gas"],*stars]))
            self.c.assign(data["fields"].astype("f"))

    def capture(self,t,zoom=1.):
        self.load(t)
        width,r,u = camera(t)
        return self.draw(t+self.epoch,width/zoom,r,u)

    def draw(self,t,width,r,u):
        scale = WIDTH/width
        self.dust.zero_()
        basis = wp.vec3(*r),wp.vec3(*u)
        wp.launch(clouds,len(self.born),[self.xyz,self.c,self.born,float(t),*basis,
                  scale/4,float(KAPPA*self.mass),self.dust],device=DEVICE)
        wp.launch(columns,(NY,NX),[self.dust],device=DEVICE)
        sharp,fine,soft,glow,tmp = self.layers
        sharp.zero_()
        gain = .56*(scale/32)**.88
        wp.launch(project,len(self.xyz),[self.xyz,self.c,self.born,float(t),self.colors,
                  *basis,scale,gain,self.mass/976562.5,self.dust,sharp],device=DEVICE)
        for src,dst,k in ((sharp,fine,1),(fine,soft,4),(soft,glow,16)):
            wp.launch(blur,(HEIGHT,WIDTH),[src,0,k,tmp],device=DEVICE)
            wp.launch(blur,(HEIGHT,WIDTH),[tmp,k,0,dst],device=DEVICE)
        wp.launch(expose,(HEIGHT,WIDTH),[sharp,fine,soft,glow,self.sky,self.frame],device=DEVICE)
        return self.frame.numpy()


def command():
    args = encoder(ROOT.parent)
    args[args.index("-s")+1] = f"{WIDTH}x{HEIGHT}"
    return args


def proof(folder):
    cam = Camera(folder)
    frames = (0,320,420,510,690,1200)
    subprocess.run(command()+["-vf","scale=640:360,tile=2x3","-frames:v","1","-update","1",
                              str(folder/"proof.png")],
                   input=b"".join(cam.capture(t).tobytes() for t in frames),check=True)


def movie(folder):
    cam = Camera(folder)
    target = folder/"P07-Deep-4K.mp4"
    tmp = target.with_suffix(".partial.mp4")
    args = command()+["-an","-c:v","libx264","-crf","15","-threads","8","-preset","fast",
                      "-pix_fmt","yuv420p","-movflags","+faststart",str(tmp)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as ff:
        for t in range(DURATION+1):
            frame = cam.capture(t)
            ff.stdin.write(frame)
            if t in (0,280,320,365,420,510,620,720,950,1200):
                subprocess.run(command()+["-frames:v","1","-update","1",str(folder/f"deep-{t}.png")],
                               input=frame.tobytes(),check=True)
            if t%100==0:
                print("Rendered",t,flush=True)
    if ff.returncode:
        raise RuntimeError("Film encoding failed")
    os.replace(tmp,target)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size",choices=SIZES)
    parser.add_argument("--thermal", action="store_true")
    parser.add_argument("--proof", action="store_true")
    args = parser.parse_args()
    folder = ROOT/(args.size+"-pair"+("-thermal" if args.thermal else ""))
    (proof if args.proof else movie)(folder)
