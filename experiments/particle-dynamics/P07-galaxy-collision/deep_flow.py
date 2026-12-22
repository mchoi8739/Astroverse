"""Measure gas motions around the merged stellar bulge from P07 archives. CPU only."""
from pathlib import Path
import json

import numpy as np


FOLDER = Path(__file__).resolve().parents[3]/"out"/"galaxy"/"deep"/"full-pair-thermal"
KMS = 3.08567758e16/3.15576e13
KELVIN = (2./3.)*0.61*1.67262e-24*(KMS*1.e5)**2/1.380649e-16


def centre(x):
    c = np.median(x,axis=0)
    for r in [6.,3.,1.5,.75]:
        members = np.sum((x-c)**2,axis=1)<r*r
        c = x[members].mean(axis=0,dtype=float)
    return c,members


def analyse(folder=FOLDER):
    cfg = json.loads((folder/"config.json").read_text())
    factor,ng,_ = cfg["model"]
    n = 2*ng
    mass = 8.e9/ng
    disk,stars,live = 5120*factor,6144*factor,16384*factor
    with np.load(folder/"checkpoint.npz") as state:
        end = int(state["t"])
        if end<750:
            raise ValueError("This diagnostic requires a single remnant")
        p,v = state["p"],state["v"]
        born = state["born"]
        u,feedback = state["u"],state["feedback"]
        def bulge(array):
            return np.vstack([array[j+disk:j+stars] for j in [n,n+live]])
        c,inner = centre(bulge(p))
        bulk = bulge(v)[inner].mean(0,dtype=float)
        d = p[:n]-c
        r = np.linalg.norm(d,axis=1)
        vr = np.sum(d*(v[:n]-bulk),axis=1)*KMS/np.maximum(r,1.e-8)
        gas = born<0
        within = gas&(r<1.)
        total = int(within.sum())
        fast = int(np.count_nonzero(within&(vr>100.)))
        output = dict(myr=end,parcel_msun=mass,within_kpc=total,
                      centre_kpc=c.tolist(),inside_gas_fraction=total/int(gas.sum()),
                      outward=int(np.count_nonzero(within&(vr>0.))),outward_gt_100_kms=fast,
                      hot_gt_1e5K=int(np.count_nonzero(within&(u*KELVIN>1.e5))),
                      reservoir_gt_thermal=int(np.count_nonzero(within&(feedback>u))),
                      radial_kms_p10_p50_p90=np.percentile(vr[within],[10,50,90]).tolist())
        shell = gas&(r>=.9)&(r<1.1)
        # Instantaneous crossing-rate estimator in a 0.2 kpc shell.
        weight = mass/(KMS*.2*1.e6)
        output["out_Msun_yr"] = float(vr[shell&(vr>0)].sum()*weight)
        output["in_Msun_yr"] = float(-vr[shell&(vr<0)].sum()*weight)
        del p,v
    # Track individual IDs at both endpoints. Converted IDs remain in the saved gas array.
    def aperture(t):
        with np.load(folder/"frames"/f"{t:04d}.npz") as frame:
            b = np.vstack([frame[f"stellar{side}"][disk:] for side in [0,1]])
            x = frame["gas"]
        mid,_ = centre(b)
        return np.sum((x-mid)**2,axis=1)<1.
    budgets = []
    for t in sorted({749,849,950,end-50}):
        if t+50>end:
            continue
        at_start = (born<0)|(born>t)
        at_finish = (born<0)|(born>t+50)
        start = aperture(t)&at_start
        finish = aperture(t+50)&at_finish
        left = int((start&~finish&at_finish).sum())
        entered = int((finish&~start).sum())
        converted = int((start&~at_finish).sum())
        if start.sum()-left-converted+entered!=finish.sum():
            raise ValueError("Aperture accounting failed")
        budgets.append(dict(start_myr=t,end_myr=t+50,start=int(start.sum()),left_as_gas=left,
                            converted=converted,entered_as_gas=entered,end=int(finish.sum())))
    output["counts_1kpc"] = budgets
    return output


if __name__=="__main__":
    data = analyse()
    result = json.dumps(data,indent=2,allow_nan=False)
    print(result)
    (FOLDER/f"flow-{data['myr']}.json").write_text(result,encoding="utf8")
