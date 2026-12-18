"""One open triangle surface and a finite scatter of loose particles, in metres."""
import math
import random

import numpy as np

GROUND = "/World/OpenGround"


def profile(x, y):
    """A low, weathered rise with a long shoulder running obliquely across the cut."""
    u = x-1.14+.22*y
    v = y+.025-.19*(x-1.14)
    rise = .036*np.exp(-(u/.42)**2-(v/.285)**2)
    rise += .012*np.exp(-((u-.22)/.25)**2-((v-.18)/.22)**2)
    ripple = (.0016*np.sin(29*x+21*y) + .0011*np.sin(71*y-46*x)
              + .0008*np.cos(86*x+51*y) + .00045*np.sin(136*x-185*y))
    d = np.hypot((x-1.18)/.74,y/.65)
    t = np.clip((1-d)*3.,0,1)
    return (rise+ripple)*t*t*(3-2*t)


def ground_grid():
    # Coarse planar outskirts under the wheels, 8 mm sampling across the rise.
    xs = np.r_[-5.,0.,.3, np.arange(211)*.008+.36,2.5,5.]
    ys = np.r_[-5.,-1., np.arange(-90,91)*.008,1.,5.]
    x,y = np.meshgrid(xs,ys)
    z = profile(x,y)
    n = len(xs)
    k = np.arange(x.size).reshape(x.shape)[:-1,:-1].flatten()
    faces = np.stack([k,k+1,k+n,k+1,k+n+1,k+n],axis=-1)
    return np.stack([x,y,z],axis=2),faces


def elevation(points, x, y):
    """Barycentric height on exactly the triangles used for rigid contact."""
    xs,ys = points[0,:,0],points[:,0,1]
    i = np.clip(np.searchsorted(xs,x)-1,0,len(xs)-2)
    j = np.clip(np.searchsorted(ys,y)-1,0,len(ys)-2)
    a = np.clip((x-xs[i])/(xs[i+1]-xs[i]),0,1)
    b = np.clip((y-ys[j])/(ys[j+1]-ys[j]),0,1)
    z = points[:,:,2]
    return (z[j,i]*np.maximum(0,1-a-b) + z[j+1,i+1]*np.maximum(0,a+b-1)
            + z[j,i+1]*np.minimum(a,1-b) + z[j+1,i]*np.minimum(1-a,b))


def scatter(seed):
    """Seed a ragged group of overlapping lobes, then let gravity sort the material."""
    rng = random.Random(seed)
    for layer in range(5):
        placed = {}
        for _ in range(1500):
            lobe = rng.random()
            if lobe < .67:
                cx,cy,rx,ry = 1.061,-.008,.155,.122
            elif lobe < .91:
                cx,cy,rx,ry = 1.155,.085,.151,.091
            else:
                cx,cy,rx,ry = 1.098,-.124,.097,.09
            theta = rng.random()*math.tau
            r = (1-layer*.14)*math.sqrt(rng.random())
            if layer==0 and rng.random()<.11:
                r *= 1.85
            x = cx+r*rx*math.cos(theta)
            y = cy+r*ry*math.sin(theta)+.33*(x-cx)
            if rng.random() < r**4*.65:
                continue
            # Exclusion based on each footprint, including chips at arbitrary yaw.
            rock = rng.random()<.22
            if rock:
                dims = tuple(rng.uniform(.011,.016) for _ in range(3))
                radius = math.hypot(*dims[:2])*.5
            else:
                radius = rng.uniform(.0055,.0085)
                dims = None
            i,j = math.floor(x/.024),math.floor(y/.024)
            if any((x-a)**2+(y-b)**2 < (radius+rad+.0004)**2
                   for u in range(i-1,i+2) for v in range(j-1,j+2)
                   for a,b,rad in placed.get((u,v),())):
                continue
            placed.setdefault((i,j),[]).append((x,y,radius))
            yield x,y,layer,radius,dims,rng.uniform(-180,180)
