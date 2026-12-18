"""Measure lateral scatter and check hopper clearances on a successful open-ground take."""
import json

import numpy as np
from pxr import Usd, UsdGeom

from sr_model import BOOM, BUCKET, CHASSIS, OUT
from regolith import GRAINS, GROUND
from wrist_clearance import _solids


def _boxes(stage, root):
    """Conservative local bounds with each collider's rotation preserved."""
    from pxr import UsdPhysics
    result = []
    for prim in stage.GetPrimAtPath(root).GetChildren():
        if not prim.HasAPI(UsdPhysics.CollisionAPI):
            continue
        extent = np.asarray(UsdGeom.Boundable.ComputeExtentFromPlugins(
            UsdGeom.Boundable(prim), 0), dtype=float)
        matrix = np.asarray(UsdGeom.Xformable(prim).GetLocalTransformation())
        result.append((extent.mean(axis=0) @ matrix[:3,:3]+matrix[3,:3],
                       (extent[1]-extent[0])[:,None]*.5*matrix[:3,:3]))
    return result


def _oriented_gap(a, b, transform):
    """Separating-axis lower bound for two rigid boxes, in metres."""
    center, axes = a
    target, other = b
    delta = center @ transform[:3,:3]+transform[3,:3]-target
    axes = axes @ transform[:3,:3]
    directions = np.vstack((axes, other, np.cross(axes[:,None],other).reshape(-1,3)))
    lengths = np.linalg.norm(directions,axis=1)
    valid = lengths > 1e-12
    unit = (directions[valid]/lengths[valid,None]).T
    return float((abs(delta @ unit) - abs(axes @ unit).sum(axis=0)
                  - abs(other @ unit).sum(axis=0)).max())


def audit(scene, take, report, *, comparison=False):
    if not take.GetPrimAtPath(GROUND) or (not comparison and not all(report["verified_g"])):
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
    chassis_boxes = _boxes(scene,CHASSIS)
    links = [("scoop",BUCKET),("fork",BOOM)]
    if report.get("tool") == "gate":
        from scoop_tools import GATE
        links.append(("gate",GATE))
    if "mechanism" in report:
        from finger_tools import DRIVES
        links.extend((d.name,d.body) for d in DRIVES[report["tool"]])
    for name,link in links:
        obj = UsdGeom.Xformable(take.GetPrimAtPath(link))
        centres,sizes = _solids(scene,link)
        boxes = _boxes(scene,link)
        if link==BOOM:
            distal = centres[:,0]>.4
            centres,sizes = centres[distal],sizes[distal]
            boxes = [box for box,keep in zip(boxes,distal) if keep]
        minimum = float("inf")
        for frame in range(phases["FOLD"],phases["CLEAR"]+1):
            matrix = np.asarray(obj.GetLocalTransformation(frame)*base.GetLocalTransformation(frame).GetInverse())
            c = centres@matrix[:3,:3]+matrix[3,:3]
            h = sizes@abs(matrix[:3,:3])
            axes = abs(c[:,None,:]-body)-h[:,None,:]-half
            gaps = axes.max(axis=2)
            # Tall guide rails can overlap the bounding box of a sloped funnel
            # while clearing its actual surface. Test the original oriented boxes.
            for i,j in np.argwhere(gaps < (.010 if comparison else 0.)):
                gaps[i,j] = max(gaps[i,j],_oriented_gap(boxes[i],chassis_boxes[j],matrix))
            minimum = min(minimum,float(gaps.min()))
        if minimum<=0:
            raise RuntimeError(f"Cannot establish chassis clearance for {name}")
        result[name+"_chassis_gap_mm"] = round(minimum*1000,3)
    return result


if __name__ == "__main__":
    scene = Usd.Stage.Open(str(OUT/"Regolith_check.usda"))
    take = Usd.Stage.Open(str(OUT/"Regolith-replay.usdc"))
    report = json.loads((OUT/"Regolith-check.json").read_text(encoding="utf-8"))
    print(json.dumps(audit(scene,take,report),indent=2))
