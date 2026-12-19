"""Run the two-size-grid granular calculation on the local GPU."""
import time
import numpy as np
from pxr import Usd

from fines import ROOT, BED, SOURCE, SEED
from fines_bed import deposit, fixtures, poses
from open_ground import ground_grid

BEGIN = 11*120
HANDOFF = 23*120
END = 7830
STEPS = 32


def solve(control=False):
    import warp as wp
    import fines_kernels as fk
    wp.init()
    wp.set_device("cuda:0")
    wp.load_module(module=fk,device="cuda:0")
    start = time.perf_counter()
    scene = Usd.Stage.Open(str(SOURCE/str(SEED)/"talon"/"Regolith_check.usda"))
    transforms,extent,slopes,offsets = fixtures(scene)
    grid = ground_grid()[0][2:-2,3:-2,2]
    assert grid.shape==(181,211)
    motion = np.load(ROOT/"motion.npy")
    static = [wp.array(val,dtype=dtype) for val,dtype in
              [(grid,wp.float32),(poses(motion[:,:4]),wp.transform),(transforms,wp.transform),
               (extent,wp.vec3),(slopes,wp.float32),(offsets,wp.int32)]]
    x,r,m,kind = deposit()
    output = ROOT/"control" if control else BED
    output.mkdir(exist_ok=True)
    ids = np.arange(len(x))
    v = np.zeros_like(x)
    hits = np.zeros(len(x),np.int32)
    np.savez(output/"initial.npz",pos=x,r=r,m=m,kind=kind)

    def segment(begin,end,idx,x,v,hits,tag):
        count = len(idx)
        n = int((kind[idx]!=2).sum())
        assert (kind[idx[n:]]==2).all() and count>0
        p = wp.array(x,dtype=wp.vec3)
        w = wp.array(v,dtype=wp.vec3)
        radius = wp.array(r[idx],dtype=float)
        mass = wp.array(m[idx],dtype=float)
        touched = wp.array(hits,dtype=int)
        acc = wp.zeros(count,dtype=wp.vec3)
        disabled = wp.empty(0,dtype=float)
        tick = wp.array([begin],dtype=int)
        small = wp.HashGrid(128,128,16) if count>100000 else wp.HashGrid(48,48,16)
        big = wp.HashGrid(20,20,8)
        stones = p[n:] if count>n else p[:1]
        small.reserve(count)
        big.reserve(max(1,count-n))
        print(tag,"particles",count,"steps",STEPS,"per tick",flush=True)
        def integrate():
            for step in range(STEPS):
                small.build(p,.0021)
                big.build(stones,.021)
                wp.launch(fk.grains,count,[small.id,big.id,n,p,w,radius,mass,acc,0. if control else 8.])
                wp.launch(fk.boundaries,count,[p,w,radius,acc,*static,touched,tick,step,STEPS,
                                              mass,disabled])
            wp.launch(fk.advance,1,[tick])
        folder = output/tag
        folder.mkdir(exist_ok=True)
        np.save(folder/"ids.npy",idx)
        for t in range(begin,end+1):
            if t>begin:
                integrate()
                if t==BEGIN+1:
                    first = p.numpy()
                    distance = 1.62*(STEPS+1)/(2*STEPS*120*120)
                    error = abs(x[:,2]-first[:,2]-distance)
                    if error.max()>5.e-7 or not np.isfinite(error).all():
                        raise ValueError(f"Free fall failed on {sum(error>5.e-7)} particles, max {error.max()}")
                    print("FALL_OK",len(first),float(error.max()),flush=True)
            if t%6==0 or t>END-360:
                xyz = p.numpy()
                if not np.isfinite(xyz).all() or xyz[:,2].min()<-.01:
                    raise ValueError(f"Invalid trajectory at {t}")
                np.save(folder/f"{t:04d}.npy",xyz)
                if t%120==0 or t in (2142,end):
                    assert tick.numpy()[0]==t
                    mat = motion[t,0]
                    u,y,z = ((xyz-mat[3,:3])@mat[:3,:3].T).T
                    inside = (.031<u)&(u<.10)&(abs(y)<.054)&(-.021<z)&(z<.026)
                    print("STEP",t,round(time.perf_counter()-start,1),"s",
                          "cup",np.bincount(kind[idx][inside],minlength=3),
                          "g",round(m[idx][inside].sum()*1000,4),
                          "max speed",round(float(np.linalg.norm(w.numpy(),axis=1).max()),3),flush=True)
        np.save(folder/"touched.npy",touched.numpy())
        return p.numpy(),w.numpy(),touched.numpy()

    x,v,hits = segment(BEGIN,HANDOFF,ids,x,v,hits,"cut")
    # No further scoop-ground interaction. Remove the settled bed from the active set.
    # Preserve each airborne ID in original order.
    keep = x[:,2]>.115
    segment(HANDOFF,END,ids[keep],x[keep],v[keep],hits[keep],"carry")
    print("FINES_OK",round(time.perf_counter()-start,2),flush=True)
