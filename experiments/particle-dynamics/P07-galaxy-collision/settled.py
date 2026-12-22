"""Evolve two isolated P07 galaxies, then start a live encounter from both states."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np

from campaign import FIELDS, trial, write_json
from deep import SIZES
from deep_audit import audit
from dynamics import CASES, COMPONENTS, DURATION, G, MD, OUTER
from gas_physics import FRACTION, setup
from tree_bench import ROOT


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def offsets(masses):
    """Match the original orbit but remove each isolated system's residual drift."""
    a,b = masses
    total = a+b
    case = CASES[0]
    speed2 = case.speed**2 * 2.*G*total/OUTER
    transverse = np.sqrt(2.*G*total*case.peri)/OUTER
    relative = np.array([[OUTER,0.,0.],[-np.sqrt(speed2-transverse**2),transverse,0.]])
    return np.stack((-b/total*relative,a/total*relative))


def rotate(x,degrees):
    """A rigid right-handed rotation about the orbital x-axis."""
    if degrees:
        c,s = np.cos(np.radians(degrees)),np.sin(np.radians(degrees))
        y,z = x[:,1].copy(),x[:,2].copy()
        x[:,1],x[:,2] = c*y-s*z,s*y+c*z
    return x


def stitch(files,mass,ng,epoch,inclination=0.):
    """Preserve ID order [gas A, gas B, live A, live B] and all feedback clocks."""
    first,second = ng
    total = first+second
    live = (len(mass)-total)//2
    slices = [(slice(0,first),slice(total,total+live)),
              (slice(first,total),slice(total+live,None))]
    weights = [np.r_[mass[g],mass[l]] for g,l in slices]
    targets = offsets([w.sum() for w in weights])
    out = {key:np.empty((len(mass),3),dtype="f") for key in ("p","v")}
    out.update({key:np.empty(total,dtype="f") for key in FIELDS})
    for side,(path,(g,l),w,target) in enumerate(zip(files,slices,weights,targets,strict=True)):
        with np.load(path) as data:
            if int(data["t"])!=epoch:
                raise ValueError("Isolation epoch mismatch")
            for key,origin in zip(("p","v"),target):
                x = data[key]
                if x.shape!=(len(w),3) or not np.isfinite(x).all():
                    raise ValueError(f"Bad isolated {key}")
                x = x.astype(float)
                if side==1:
                    rotate(x,inclination)
                x += origin - w@x/w.sum()
                out[key][g],out[key][l] = x[:ng[side]],x[ng[side]:]
                actual = (mass[g]@out[key][g]+mass[l]@out[key][l])/w.sum()
                # At 42 kpc one float32 ULP is 3.81e-6 kpc.
                if not np.allclose(actual,origin,rtol=0,atol=4.e-6 if key=="p" else 1.e-6):
                    raise ValueError(f"Error in launch {key}")
            for key in FIELDS:
                value = data[key]
                if value.shape!=(ng[side],) or not np.isfinite(value).all():
                    raise ValueError(f"Bad isolated {key}")
                out[key][g] = value
    return out


@dataclass
class Sequence:
    root: Path
    prep: int
    compact: bool = False

    def companion(self):
        if not self.compact:
            return {}
        return dict(mass_ratio=.70,length_ratio=.80,inclination_deg=25.,
                    gas_mass_msun=5.e9,disk_msun=2.e10,bulge_msun=5.e9,halo_msun=1.5e11)

    def initialize(self,side,*,factor,gas_count):
        if not self.compact or side==0:
            return setup(side,factor=factor,gas_count=gas_count)
        b = self.companion()
        ng_b = round(gas_count*b["gas_mass_msun"]/(MD*FRACTION))
        components = (b["disk_msun"],b["bulge_msun"],b["halo_msun"])
        p,v,mass = setup(1,factor=factor,gas_count=ng_b,components=components,
                         fraction=b["gas_mass_msun"]/b["disk_msun"])
        # Ring and Jeans estimates already include B's own component masses.
        # A common scale change R -> l R requires velocities v -> v / sqrt(l).
        p *= b["length_ratio"]
        v /= np.sqrt(b["length_ratio"])
        if side==1:
            return p,v,mass
        x,u,w = setup(0,factor=factor,gas_count=gas_count)
        targets = offsets([w.sum(),mass.sum()])
        for k,(a,r) in enumerate(((x,p),(u,v))):
            a += targets[0,k]
            r += targets[1,k]
        return tuple(np.concatenate((a[:gas_count],r[:ng_b],a[gas_count:],r[ng_b:]))
                     for a,r in ((x,p),(u,v),(w,mass)))

    def folder(self,side):
        return self.root/("pair" if side is None else f"disk-{side}")

    def paused(self):
        return (self.root/"pause").exists()

    def inputs(self):
        return [self.folder(i)/"checkpoint.npz" for i in (0,1)]

    def metadata(self,side):
        config = dict(history="isolated-disks-v1",prep_myr=self.prep)
        if self.compact and side!=0:
            config["companion"] = self.companion()
        if side is None:
            parents = [json.loads((self.folder(i)/"complete.json").read_text())["config"]
                       for i in (0,1)]
            expected = dict(parents[0],single=1)
            if self.compact:
                expected["companion"] = self.companion()
            if (parents[0]["single"]!=0 or expected!=parents[1] or
                    parents[0]["end"]!=self.prep):
                raise ValueError("Inconsistent progenitors")
            config.update(parent_sha256=[digest(p) for p in self.inputs()],
                          orbit_kpc=OUTER,orbit_speed=CASES[0].speed,orbit_peri=CASES[0].peri)
        return config

    def place(self,s):
        tilt = self.companion().get("inclination_deg",0.)
        counts = [np.load(self.folder(i)/"birth.npy",mmap_mode="r").size for i in (0,1)]
        if sum(counts)!=s.ng:
            raise ValueError("Inconsistent gas count at launch")
        # Check the assembled mass budget independently of the orbital transformation.
        b = self.companion()
        masses = [sum(COMPONENTS),sum(COMPONENTS)*b.get("mass_ratio",1.)]
        gas = [MD*FRACTION,b.get("gas_mass_msun",MD*FRACTION)]
        np.testing.assert_allclose(s.mass[0]*np.array(counts),gas,rtol=1.e-12)
        live = np.split(s.mass[s.ng:],2)
        np.testing.assert_allclose([m.sum()+g for m,g in zip(live,gas)],masses,rtol=1.e-12)
        state = stitch(self.inputs(),s.mass,counts,self.prep,tilt)
        s.p.assign(state["p"])
        s.v.assign(state["v"])
        for key in FIELDS:
            getattr(s.gas,key).assign(state[key])
        s.gravity()
        orbit = offsets(masses)
        delta_v = orbit[1,1]-orbit[0,1]
        write_json(self.folder(None)/"launch.json",dict(
            epoch_myr=self.prep,total_msun=masses,gas_ids=counts,initial_gas_msun=gas,
            gas_msun=[float(np.count_nonzero(ids<0)*s.mass[0])
                      for ids in np.split(state["born"],[counts[0]])],
            inclination_deg=tilt,centres_kpc=orbit[:,0].tolist(),
            bulk_velocities_kpc_myr=orbit[:,1].tolist(),
            relative_km_s=float(np.linalg.norm(delta_v)*3.08567758e16/3.15576e13)))

    def archive(self,folder,source,t):
        # checkpoint() always replaces its file, leaving previous hard links intact.
        target = folder/"states"/f"{t:04d}.npz"
        target.parent.mkdir(exist_ok=True)
        if target.exists():
            if not target.samefile(source) and digest(target)!=digest(source):
                raise ValueError(f"Refusing to overwrite {target}")
            return
        try:
            os.link(source,target)
        except OSError:
            tmp = target.with_suffix(".part")
            shutil.copyfile(source,tmp)
            os.replace(tmp,target)

    def verify(self,side,end):
        folder = self.folder(side)
        for t in sorted({*range(0,end+1,50),end}):
            with np.load(folder/"states"/f"{t:04d}.npz") as a:
                if int(a["t"])!=t or not {"p","v",*FIELDS}.issubset(a.files):
                    raise ValueError("Invalid state archive")
        audit(folder,scan=True)
        if side is None:
            with np.load(folder/"states/0000.npz") as launch:
                pos = 0
                for path in self.inputs():
                    with np.load(path) as parent:
                        stop = pos+parent["born"].size
                        for field in FIELDS:
                            np.testing.assert_array_equal(launch[field][pos:stop],parent[field])
                        pos = stop
                if pos!=launch["born"].size:
                    raise ValueError("Incomplete launch history")

    def run(self,size,end):
        self.root.mkdir(parents=True,exist_ok=True)
        for side in (0,1,None):
            if self.paused():
                raise SystemExit("Paused before next stage")
            length = self.prep if side is not None else end
            trial(size,side,save=True,end=length,thermal=.40,sequence=self)
            self.verify(side,length)
            print("Verified",self.folder(side),flush=True)
        write_json(self.root/"verified.json",dict(prep=self.prep,encounter=end,size=size,
                   companion=self.companion(),parents=self.metadata(None)["parent_sha256"]))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size",choices=SIZES)
    parser.add_argument("--prep",type=int,default=500)
    parser.add_argument("--end",type=int,default=DURATION)
    parser.add_argument("--films",action="store_true",help="Render after all three audits pass")
    parser.add_argument("--compact",action="store_true",help="Lower-mass, inclined companion")
    args = parser.parse_args()
    if min(args.prep,args.end)<1:
        parser.error("Both durations must be positive")
    folder = ROOT/f"settled-{args.size}-{args.prep}-{args.end}"
    Sequence(folder,args.prep,args.compact).run(args.size,args.end)
    if args.films:
        subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("settled_film.py")),
                        str(folder)],check=True)
