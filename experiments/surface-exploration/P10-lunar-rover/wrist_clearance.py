"""Independent geometric interlock for the P10-SR collection wrist."""
import math

import numpy as np
from pxr import UsdGeom, UsdPhysics

from sr_model import BOOM, BUCKET, WRIST_J


def _solids(stage, root):
    """Enclose every collision shape, plus the visual cutting lip, in link coordinates."""
    centers, halves = [], []
    for child in stage.GetPrimAtPath(root).GetChildren():
        if not child.HasAPI(UsdPhysics.CollisionAPI) and child.GetName() != "Lip":
            continue
        extent = UsdGeom.Boundable.ComputeExtentFromPlugins(UsdGeom.Boundable(child), 0)
        if extent is None:
            raise ValueError(f"No bounds for {child.GetPath()}")
        lo, hi = np.asarray(extent, dtype=float)
        m = np.asarray(UsdGeom.Xformable(child).GetLocalTransformation())
        centers.append((hi+lo)*.5 @ m[:3,:3] + m[3,:3])
        halves.append((hi-lo)*.5 @ abs(m[:3,:3]))
    if not centers:
        raise ValueError(f"No collision solids on {root}")
    return np.array(centers), np.array(halves)


class WristGuard:
    """Lower bound on separation using link-local boxes, independent of contact filtering."""

    def __init__(self, stage):
        joint = UsdPhysics.RevoluteJoint.Get(stage, WRIST_J)
        if not joint.GetCollisionEnabledAttr().Get():
            raise ValueError("Wrist joint must allow scoop-to-boom contacts")
        self.arm, self.arm_half = _solids(stage, BOOM)
        self.cup, self.cup_half = _solids(stage, BUCKET)
        self.minimum = math.inf
        self.steps = 0
        self.pour = []

    def gap(self, relative):
        m = np.asarray(relative)
        centers = self.cup @ m[:3,:3] + m[3,:3]
        half = self.cup_half @ abs(m[:3,:3])
        distances = abs(centers[:,None,:]-self.arm) - half[:,None,:] - self.arm_half
        # One separating axis per pair suffices. A negative value is inconclusive,
        # so fail closed instead of accepting possible interference.
        return float(distances.max(axis=2).min())

    def check(self, relative, phase):
        gap = self.gap(relative)
        self.steps += 1
        self.minimum = min(self.minimum,gap)
        if not math.isfinite(gap) or gap < .005:
            raise RuntimeError(f"Wrist clearance below 5 mm at {phase} step {self.steps}: {gap:.6f} m")
        if phase == "POUR":
            pitch = math.degrees(math.atan2(relative[0][2],relative[0][0]))
            # The cutting edge crosses -180 degrees as it passes between the forks.
            if pitch > 0:
                pitch -= 360
            if not -250 <= pitch <= -145 or (self.pour and pitch > self.pour[-1]+.5):
                raise RuntimeError(f"Invalid downward tip at step {self.steps}: {pitch:.2f} deg")
            self.pour.append(pitch)

    def report(self):
        if not self.pour or self.pour[0]-self.pour[-1] < 78:
            raise RuntimeError("Incomplete downward pour")
        return dict(steps=self.steps, min_gap_mm=self.minimum*1000,
                    pour_start_deg=self.pour[0], pour_end_deg=self.pour[-1])
