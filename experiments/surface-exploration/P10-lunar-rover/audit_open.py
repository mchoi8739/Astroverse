"""Measure lateral scatter and check hopper clearances on a successful open-ground take."""
import json

import numpy as np
from pxr import Usd, UsdGeom

from sr_model import BOOM, BUCKET, CHASSIS, OUT
from regolith import GRAINS, GROUND
from wrist_clearance import _solids


def audit(scene, take, report):
    if not take.GetPrimAtPath(GROUND) or not all(report["verified_g"]):
        raise ValueError("Record a passing open-ground experiment first")
    fps = take.GetTimeCodesPerSecond()
    phases = {p["phase"]:round(p["time_s"]*fps) for p in report["phases"]}
    if take.GetEndTimeCode()!=phases["VERIFY"]:
        raise ValueError("Timeline mismatch")
    grains = take.GetPrimAtPath(GRAINS).GetChildren()
    if {p.GetName() for p in grains}!=set(report["mass_kg"]):
        raise ValueError("Particle inventory mismatch")
    tracks = [p.GetAttribute("xformOp:translate") for p in grains]
    before = np.array([t.Get(phases["ALIGN"]) for t in tracks])
    after = np.array([t.Get(phases["LIFT"]) for t in tracks])
    delta = after-before
    near = after[:,2]<.20
    result = {
        "near_ground_after_lift": int(near.sum()),
        "horizontal_motion_20mm": int(np.sum(near & (np.linalg.norm(delta[:,:2],axis=1)>=.02))),
        "lateral_motion_20mm": int(np.sum(near & (abs(delta[:,1])>=.02))),
    }

    # Independent replay check against the box bounds of every chassis collider.
    base = UsdGeom.Xformable(take.GetPrimAtPath(CHASSIS))
    body,half = _solids(scene,CHASSIS)
    for name,link in (("scoop",BUCKET),("fork",BOOM)):
        obj = UsdGeom.Xformable(take.GetPrimAtPath(link))
        centres,sizes = _solids(scene,link)
        if link==BOOM:
            distal = centres[:,0]>.4
            centres,sizes = centres[distal],sizes[distal]
        minimum = float("inf")
        for frame in range(phases["FOLD"],phases["CLEAR"]+1):
            matrix = np.asarray(obj.GetLocalTransformation(frame)*base.GetLocalTransformation(frame).GetInverse())
            c = centres@matrix[:3,:3]+matrix[3,:3]
            h = sizes@abs(matrix[:3,:3])
            axes = abs(c[:,None,:]-body)-h[:,None,:]-half
            minimum = min(minimum,float(axes.max(axis=2).min()))
        if minimum<=0:
            raise RuntimeError(f"Cannot establish chassis clearance for {name}")
        result[name+"_chassis_gap_mm"] = round(minimum*1000,3)
    return result


if __name__ == "__main__":
    scene = Usd.Stage.Open(str(OUT/"Regolith_check.usda"))
    take = Usd.Stage.Open(str(OUT/"Regolith-replay.usdc"))
    report = json.loads((OUT/"Regolith-check.json").read_text(encoding="utf-8"))
    print(json.dumps(audit(scene,take,report),indent=2))
