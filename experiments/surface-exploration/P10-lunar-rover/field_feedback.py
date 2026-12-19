"""CUDA cut with compliant shoulder perturbations around the measured Talon trajectory."""
import math
import numpy as np

from fines import SEED, SOURCE, ROOT as PREVIOUS
from fines_bed import deposit, fixtures, poses
from fines_solver import BEGIN, STEPS
from open_ground import ground_grid
from sortie import ROOT,save
from survey_report import write

END = 23*120


def distribution():
    p,r,m,k = deposit()
    # Retain the full bed. Refine a fraction of the sand without creating overlaps.
    rng = np.random.default_rng(119)
    medium = (k==1)&(rng.random(len(k))<.14)
    radii = rng.uniform(.00035,.00075,sum(medium))
    m[medium] *= (radii/r[medium])**3
    r[medium] = radii
    return p,r,m,k


def flex(angle,rate,torque,dt=1/120):
    # Implicit spring and damper. SI angular units. A positive torque lifts the tip.
    inertia = .72
    k,c = np.degrees([12.,.80])
    rate = (inertia*rate+dt*(torque-k*angle))/(inertia+dt*c+k*dt**2)
    return angle+dt*rate,rate


def displaced(frame,delta):
    # Pitch the boom in XZ and compensate with the wrist, leaving tool pitch unchanged.
    out = frame.copy()
    c,s = math.cos(delta),math.sin(delta)
    m = np.array([[c,0,s],[0,1,0],[-s,0,c]])
    out[3,:3,:3] = frame[3,:3,:3]@m
    link = frame[0,3,:3]-frame[3,3,:3]
    out[:2,3,:3] += link@m-link
    return out


def experiment():
    from pxr import Usd
    import warp as wp
    import fines_kernels as fk
    wp.init()
    wp.set_device("cuda:0")
    wp.load_module(module=fk,device="cuda:0")
    scene = Usd.Stage.Open(str(SOURCE/str(SEED)/"talon"/"Regolith_check.usda"))
    tr,dims,slopes,offsets = fixtures(scene)
    grid = ground_grid()[0][2:-2,3:-2,2]
    wall = [wp.array(a,dtype=t) for a,t in ((tr,wp.transform),(dims,wp.vec3),
                                           (slopes,float),(offsets,int))]
    ground = wp.array(grid,dtype=float)
    motion = np.load(PREVIOUS/"motion.npy")[BEGIN:END+1,:4]
    x,r,m,k = distribution()
    n,count = int((k!=2).sum()),len(x)
    if not 0<n<count or not np.all(k[n:]==2):
        raise ValueError("Missing or unordered coarse group")
    result = {}
    for mode in ("prescribed","compliant"):
        p = wp.array(x,dtype=wp.vec3)
        v = wp.zeros(count,dtype=wp.vec3)
        radius = wp.array(r,dtype=float)
        mass = wp.array(m,dtype=float)
        acc = wp.zeros(count,dtype=wp.vec3)
        hits = wp.zeros(count,dtype=int)
        tick = wp.zeros(1,dtype=int)
        forces = wp.zeros(4,dtype=float)
        small = wp.HashGrid(128,128,16)
        big = wp.HashGrid(20,20,8)
        stones = p[n:]
        small.reserve(count)
        big.reserve(count-n)
        delta = rate = torque = 0.
        rows = []
        current = motion[0]
        frames = wp.empty((2,4),dtype=wp.transform)
        print("GRAINS",count,mode,flush=True)
        for i,target in enumerate(motion[1:],BEGIN+1):
            delta,rate = flex(delta,rate,torque if mode=="compliant" else 0.)
            nxt = displaced(target,delta)
            frames.assign(poses(np.stack([current,nxt])))
            current = nxt
            forces.zero_()
            for j in range(STEPS):
                small.build(p,.0021)
                big.build(stones,.021)
                wp.launch(fk.grains,count,[small.id,big.id,n,p,v,radius,mass,acc,8.])
                wp.launch(fk.boundaries,count,[p,v,radius,acc,ground,frames,*wall,hits,tick,j,
                                               STEPS,mass,forces])
            fx,fz,torque,load = map(float,forces.numpy())
            if not np.isfinite([fx,fz,torque,load,delta]).all() or load>15.:
                raise ValueError(f"Bad load at tick {i}: {load}")
            rows.append(dict(tick=i,tool_x_N=fx,tool_z_N=fz,shoulder_Nm=torque,
                             load_N=load,deflection_deg=math.degrees(delta),
                             rise_mm=1000*(nxt[0,3,2]-target[0,3,2])))
            if i%120==0:
                print("FEEDBACK",mode,i,round(load,4),flush=True)
        xyz = p.numpy()
        if not np.isfinite(xyz).all() or xyz[:,2].min()<-.01:
            raise ValueError("Escaped terrain")
        write(mode+".csv",rows,root=ROOT)
        touched = hits.numpy().astype(bool)
        if not touched.any():
            raise ValueError("Missed cut")
        result[mode] = dict(count=count,counts=np.bincount(k).tolist(),
                            finer_sand=int(((k==1)&(r<=.00075)).sum()),
                            contacts=np.bincount(k[touched],minlength=3).tolist(),
                            peak_N=max(a["load_N"] for a in rows),
                            peak_offset_mm=max(abs(a["rise_mm"]) for a in rows),
                            elevated_g=(np.bincount(k[xyz[:,2]>.115],m[xyz[:,2]>.115],
                                                    minlength=3)*1000).tolist())
        print("FEEDBACK_OK",mode,result[mode],flush=True)
    save(ROOT/"feedback.json",result)
