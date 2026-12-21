"""Time the complete GPU tree build and walk against sampled direct sums."""
import argparse
import json
import time

import numpy as np
import warp as wp

from dynamics import CASES, G, initial
from galaxy import OUT
from tree import Tree

DEVICE = "cuda:0"
ROOT = OUT/"deep"


@wp.kernel
def reference(ids: wp.array(dtype=int), x: wp.array(dtype=wp.vec3),
              gm: wp.array(dtype=float), eps2: float, a: wp.array2d(dtype=wp.vec3d)):
    i,k = wp.tid()
    value = wp.vec3d(0.)
    p = wp.vec3d(x[ids[i]])
    for j in range(k,gm.shape[0],a.shape[1]):
        d = wp.vec3d(x[j])-p
        u = wp.float64(1.)/wp.sqrt(wp.dot(d,d)+wp.float64(eps2))
        value += d*(wp.float64(gm[j])*u*u*u)
    a[i,k] = value


def check(x,gm,a,eps,count=512):
    ids = np.random.default_rng(701).choice(len(x),size=min(count,len(x)),replace=False)
    samples = wp.array(ids,dtype=int,device=DEVICE)
    exact = wp.empty((len(ids),1024),dtype=wp.vec3d,device=DEVICE)
    wp.launch(reference,exact.shape,[samples,x,gm,eps**2,exact],device=DEVICE)
    baseline = exact.numpy().sum(axis=1)
    error = np.linalg.norm(baseline-a.numpy()[ids],axis=1)/np.linalg.norm(baseline,axis=1)
    return np.percentile(error,[50,95,99,100]).tolist()


def benchmark(factor):
    n = factor*32768
    p,_,m = initial(CASES[0],factor=factor)
    x = wp.array(p,dtype=wp.vec3,device=DEVICE)
    gm = wp.array(G*m,dtype=float,device=DEVICE)
    a = wp.empty_like(x)
    tree = Tree(n,DEVICE)
    eps = .36/factor**(1/3)
    print("Benchmark",n,flush=True)
    for theta in (.55,.40):
        total = tree.force(x,gm,a,eps,theta)
        wp.synchronize_device(DEVICE)
        start = time.perf_counter()
        for _ in range(3):
            tree.force(x,gm,a,eps,theta)
        wp.synchronize_device(DEVICE)
        seconds = (time.perf_counter()-start)/3
        error = check(x,gm,a,eps)
        result = dict(n=n,slots=total,theta=theta,eps=eps,seconds=seconds,errors=error,
                      peak_pool=wp.get_mempool_used_mem_high(DEVICE))
        print(result,flush=True)
        (ROOT/f"benchmark-{n}-{theta}.json").write_text(json.dumps(result,indent=2))
        if error[1]>.05 or not np.isfinite(error).all():
            raise ValueError("Bad force approximation")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factors",nargs="+",type=int)
    ROOT.mkdir(parents=True,exist_ok=True)
    for f in parser.parse_args().factors:
        benchmark(f)
