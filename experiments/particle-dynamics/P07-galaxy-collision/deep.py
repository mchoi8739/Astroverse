"""Coupled tree gravity and gas benchmarks and integration."""
import argparse
import time

import numpy as np
import warp as wp

from dynamics import G, advance
from gas_physics import setup
from plasma import Plasma, KELVIN
from tracers import LIVE
from tree_bench import DEVICE, ROOT, Tree, check

# Massive collisionless multiplier, gas parcels per disk, softening in kpc.
SIZES = {"pilot":(4,16384,.18), "medium":(32,65536,.12),
         "large":(112,262144,.08), "full":(288,524288,.06)}
DT = 0.25
THETA = .55


class System:
    def __init__(self,size,single=None,eff=.10,thermal=0.,theta=THETA,compatible=True,
                 initialize=None):
        self.theta = theta
        factor,ng,self.eps = SIZES[size]
        self.factor = factor
        build = setup if initialize is None else initialize
        p,v,self.mass = build(single,factor=factor,gas_count=ng)
        n = self.n = len(p)
        self.ng = n-(1 if single is not None else 2)*LIVE*factor
        if not np.all(self.mass[:self.ng]==self.mass[0]):
            raise ValueError("The gas solver requires equal parcel masses")
        self.p,self.v = (wp.array(a,dtype=wp.vec3,device=DEVICE) for a in (p,v))
        self.gm = wp.array(self.mass*G,dtype=float,device=DEVICE)
        self.a = wp.empty_like(self.p)
        self.tree = Tree(n,DEVICE)
        offset = ng if single==1 else 0
        clocks = np.random.default_rng(1707).exponential(size=offset+self.ng)
        self.gas = Plasma(self.p[:self.ng],self.v[:self.ng],self.mass[0],self.eps,
                          clocks[offset:],eff,thermal,single==1,compatible,random_offset=offset)
        self.gas.density(6)
        self.gravity()

    def gravity(self):
        self.tree.force(self.p,self.gm,self.a,self.eps,self.theta)

    def test(self):
        error = check(self.p,self.gm,self.a,self.eps)
        print("Gravity errors",error,flush=True)
        if error[1]>.005 or error[2]>.01 or not np.isfinite(error).all():
            raise ValueError("Force check failed")
        return error

    def step(self,t,dt=DT):
        wp.launch(advance,self.n,[self.p,self.v,self.a,dt/2,0.],device=DEVICE)
        count = self.gas.step(t,dt)
        j = self.ng
        wp.launch(advance,self.n-j,[self.p[j:],self.v[j:],self.a[j:],0.,dt],device=DEVICE)
        self.gravity()
        wp.launch(advance,self.n,[self.p,self.v,self.a,dt/2,0.],device=DEVICE)
        return count


def bench(size):
    s = System(size)
    print(size,s.n,flush=True)
    s.test()
    s.step(0.)
    wp.synchronize_device(DEVICE)
    start = time.perf_counter()
    steps = [s.step(i*DT) for i in range(1,6)]
    wp.synchronize_device(DEVICE)
    print("seconds per step",(time.perf_counter()-start)/5,steps,flush=True)
    print("h (kpc)",np.percentile(s.gas.h.numpy(),[1,50,99]),"peak T",
          s.gas.u.numpy().max()*KELVIN,"bytes",wp.get_mempool_used_mem_high(DEVICE),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sizes",choices=SIZES,nargs="+")
    for size in parser.parse_args().sizes:
        bench(size)
