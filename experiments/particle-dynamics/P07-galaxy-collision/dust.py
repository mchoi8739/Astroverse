"""Project the gas run through depth-dependent dust, then apply the P07 optics."""
import os
import subprocess

import numpy as np
import warp as wp

from dynamics import DURATION, NB, ND
from film import Exposure, camera, encoder, light
from gas_physics import NG, MASS, FRACTION, SCALAR, VEC
from tracers import LIVE

SIGMA = 0.16
RADIUS = 3*SIGMA
# V band optical depth per solar mass/kpc² at the adopted dust abundance.
KAPPA = 0.4*np.log(10)*5.3e-22 * 1.98847e33/(3.08567758e21**2 * 1.4 * 1.67356e-24)
CLOUD = float(KAPPA*MASS/(2*np.pi*SIGMA**2))


@wp.kernel
def foreground(x: VEC, glow: VEC, born: SCALAR, shock: SCALAR,
               age: float, right: wp.vec3, up: wp.vec3, xy: VEC):
    i = wp.tid()
    p = x[i]
    if born[i] < 0. or born[i] > age:
        xy[i] = wp.vec3(wp.dot(p,right),wp.dot(p,up),0.)
        # Dissipation in the last Myr gives an illustrative line-emission map.
        shocklight = wp.min(1.,wp.sqrt(shock[i]*900.))
        glow[i] = wp.vec3(11.,1.25,2.65)*shocklight*shocklight
    else:
        # Exclude stellar populations from the foreground gas column.
        xy[i] = wp.vec3(10000.+float(i),10000.,0.)
        t = age-born[i]
        youth = wp.exp(-t/45.)
        nebula = wp.exp(-t/5.)
        glow[i] = (wp.vec3(5.,4.1,3.6) + wp.vec3(47.,85.,166.)*youth
                   + wp.vec3(225.,8.,32.)*nebula)


@wp.kernel
def extinction(grid: wp.uint64, xy: VEC, x: VEC, right: wp.vec3,
               up: wp.vec3, unlit: VEC, lit: VEC, depth: SCALAR, abundance: float):
    i = wp.tid()
    p = x[i]
    ray = wp.cross(right,up)
    point = wp.vec3(wp.dot(p,right),wp.dot(p,up),0.)
    tau = float(0.)
    for j in wp.hash_grid_query(grid,point,RADIUS):
        d = xy[j]-point
        b2 = wp.dot(d,d)
        if b2 < RADIUS*RADIUS:
            z = wp.dot(x[j]-p,ray)
            front = 0.5*(1.+wp.erf(z/(1.41421356*SIGMA)))
            tau += CLOUD*front*wp.exp(-b2/(2.*SIGMA*SIGMA))
    tau *= abundance
    depth[i] = tau
    intensity = unlit[i]
    lit[i] = wp.vec3(intensity[0]*wp.exp(-0.78*tau),
                     intensity[1]*wp.exp(-tau), intensity[2]*wp.exp(-1.33*tau))


class DustLens(Exposure):
    def __init__(self, root, device):
        def load(name):
            return np.load(root/(name+".npy"),mmap_mode="r")
        self.mass, self.clouds, self.stars = map(load,("mass","clouds","light"))
        if not self.stars[-1].any() or not self.mass[-1].any():
            raise ValueError("Finish the mass and tracer runs first")
        self.n = 2*NG
        self.birth = wp.array(load("birth"),dtype=float,device=device)
        self.heat = wp.empty(self.n,dtype=float,device=device)
        self.xy = wp.empty(self.n,dtype=wp.vec3,device=device)
        self.grid = wp.HashGrid(192,192,4,device=device)
        old = light(self.stars, self.mass[:1,self.n:])
        old[:-2*NB] *= 1.-FRACTION
        old[:-2*NB] *= [1.13,1.,0.84]
        colors = np.vstack((np.zeros((self.n,3)),old))
        super().__init__(colors,device)
        self.source = wp.clone(self.colors)
        self.tau = wp.empty(len(colors),dtype=float,device=device)

    def expose(self,t,dust=1.,view=None):
        width,right,up = camera(t) if view is None else view
        gas = self.mass[2*t,:self.n]
        bulge = self.mass[2*t,self.n:].reshape(2,LIVE,3)[:,ND:ND+NB]
        self.pos.assign(np.vstack((gas,self.stars[t],bulge.reshape(-1,3))))
        self.heat.assign(self.clouds[t,:,1].copy())
        basis = wp.vec3(*right),wp.vec3(*up)
        wp.launch(foreground,self.n,[self.pos,self.source,self.birth,self.heat,
                  float(t),*basis,self.xy],device=self.device)
        self.grid.build(self.xy,RADIUS)
        wp.launch(extinction,len(self.pos),[self.grid.id,self.xy,self.pos,*basis,
                  self.source,self.colors,self.tau,dust],device=self.device)
        self.project(width,right,up)
        return self.frame.numpy()


def render(root,device):
    lens = DustLens(root,device)
    command = encoder(root.parent)
    tmp = root/"P07.partial.mp4"
    args = command + ["-an","-c:v","libx264","-preset","fast","-crf","15",
                      "-threads","6","-pix_fmt","yuv420p","-movflags","+faststart",str(tmp)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as ff:
        for t in range(DURATION+1):
            frame = lens.expose(t)
            ff.stdin.write(frame)
            if t in (0,240,310,324,390,420,500,700,1200):
                subprocess.run(command+["-frames:v","1",str(root/f"frame-{t}.png")],
                               input=frame.tobytes(),check=True)
            if t%100==0:
                print("Rendered Myr",t,flush=True)
    if ff.returncode:
        raise RuntimeError("Film encoding failed")
    os.replace(tmp,root/"P07-Starburst.mp4")
