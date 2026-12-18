"""Follow individual particles from the cut to the first bin."""
import csv
import json
import numpy as np
from fines import BED, ROOT
from fines_solver import BEGIN, HANDOFF, END
from regolith import BIN_X, HALF, FLOOR, RIM

LABELS = ("fines","sand","rock")


def relative(x,frame):
    return (x-frame[3,:3])@frame[:3,:3].T


def cup(x,frame):
    a,b,c = relative(x,frame).T
    return (.031<a)&(a<.100)&(abs(b)<.054)&(-.021<c)&(c<.026)


def inside(x,frame,r):
    a,b,c = relative(x,frame).T
    return ((abs(a-BIN_X)+r<=HALF+.0005)&(abs(b)+r<=HALF+.0005)&
            (c+.42-r>=FLOOR-.0005)&(c+.42+r<=RIM))


def trial(folder):
    motion = np.load(ROOT/"motion.npy")
    base = np.load(folder/"initial.npz")
    r,m,k = base["r"],base["m"],base["kind"]
    n = len(k)
    if not np.allclose(m,4*np.pi*r**3/3*np.where(k==2,3000.,2700.),rtol=1e-8,atol=0):
        raise ValueError("Particle mass mismatch")
    cut = folder/"cut"
    carry = folder/"carry"
    ids = np.load(carry/"ids.npy")
    contact = np.load(cut/"touched.npy").astype(bool)

    def xyz(t,part=None):
        path = part or (cut if t<=HANDOFF else carry)
        x = np.load(path/f"{t:04d}.npy")
        if x.shape!=(n if path==cut else len(ids),3) or not np.isfinite(x).all():
            raise ValueError(f"Bad positions at {t}")
        return x

    if (not np.array_equal(xyz(BEGIN),base["pos"].astype(np.float32)) or
            not np.array_equal(np.load(cut/"ids.npy"),np.arange(n)) or
            not np.array_equal(ids,np.flatnonzero(xyz(HANDOFF)[:,2]>.115)) or
            not np.array_equal(xyz(HANDOFF)[ids],xyz(HANDOFF,carry))):
        raise ValueError("Particle identities changed")
    if not np.all(xyz(BEGIN+6)[:,2]<xyz(BEGIN)[:,2]):
        raise ValueError("Gravity did not act on all particles")

    def quantities(indices):
        return {key:dict(count=int((k[indices]==j).sum()),
                         grams=round(float(m[indices[k[indices]==j]].sum()*1000),9))
                for j,key in enumerate(LABELS)}

    def scoop(t):
        in_cup = np.flatnonzero(cup(xyz(t),motion[t,0]))
        return in_cup if t<=HANDOFF else ids[in_cup]

    # Bulk grains can ride on neighbors without ever touching the metal.
    cut_end = scoop(2142)
    curl = scoop(2382)
    lifted = scoop(3174)
    transported = np.intersect1d(lifted,scoop(4374))
    above = np.intersect1d(transported,scoop(5358))
    retained = np.ones(len(ids),bool)
    for t in range(END-359,END+1):
        retained &= inside(xyz(t),motion[t,2],r[ids])
    delivered = np.intersect1d(above,ids[retained])
    verified = delivered[contact[delivered]]
    low = np.flatnonzero(xyz(HANDOFF)[:,2]<=.115)
    stages = dict(initial=np.arange(n),contact=np.flatnonzero(contact),cut_end=cut_end,
                  low_after_cut=np.intersect1d(cut_end,low),curl_end=curl,
                  low_after_curl=np.intersect1d(curl,low),lift=lifted,
                  transfer=transported,over_bin=above,retained=ids[retained],
                  delivered=delivered,verified=verified)
    metrics = {name:quantities(group) for name,group in stages.items()}
    np.savez_compressed(folder/"audit-ids.npz",**stages)
    (folder/"audit.json").write_text(json.dumps(metrics,indent=2)+"\n")
    return metrics


def audit():
    first = np.load(BED/"initial.npz")
    other = np.load(ROOT/"control"/"initial.npz")
    if any(not np.array_equal(first[key],other[key]) for key in first.files):
        raise ValueError("Starting beds differ")
    rows = []
    for variant,path in (("attraction",BED),("control",ROOT/"control")):
        results = trial(path)
        for stage,groups in results.items():
            for name,data in groups.items():
                rows.append(dict(variant=variant,stage=stage,material=name,**data))
        print(variant,results["verified"])
    with (ROOT/"measurements.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
