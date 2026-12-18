"""Command force-limited links and check measured motion on every PhysX step."""
import math
import numpy as np
from pxr import UsdGeom, UsdPhysics

from finger_tools import BRUSH_LENGTH, DRIVES, closure, hybrid_targets
from sr_model import BOOM, BUCKET
from wrist_clearance import _solids
from audit_open import _boxes, _oriented_gap


class Bounds:
    def __init__(self,stage,root):
        self.c,self.h = _solids(stage,root)
        self.original = _boxes(stage,root)

    def gap(self, other, relative):
        """One-sided separation bound. Refine overlapping envelopes in both frames."""
        m = np.asarray(relative)
        centers = self.c @ m[:3,:3]+m[3,:3]
        halves = self.h @ abs(m[:3,:3])
        gaps = (abs(centers[:,None]-other.c) - halves[:,None]-other.h).max(axis=2)
        for i,j in np.argwhere(gaps < .001):
            gaps[i,j] = max(gaps[i,j],_oriented_gap(self.original[i],other.original[j],m))
        return float(gaps.min())


def link_state(spec, matrix):
    m = np.asarray(matrix)
    if spec.axis=="Z":
        pos = m[3,2]-spec.origin[2]
    elif spec.axis=="X":
        pos = math.degrees(math.atan2(m[1,2],m[1,1]))
    else:
        pos = math.degrees(math.atan2(m[2,0],m[0,0]))
    return float((pos-spec.opened)/(spec.closed-spec.opened))


def engagement(tool, matrices):
    """Signed comb interpenetration in free slots, or broom tip X, in mm."""
    if tool=="weave":
        a,b = matrices
        return 1000*(b.Transform((0,.060,-.0195))[1]-a.Transform((0,-.060,-.0195))[1])
    if tool=="sweep":
        return 1000*matrices[0].Transform((0,0,-.058))[0]
    tip = (.055,0,-.0625) if tool in ("talon","hybrid") else (0,0,-.0535)
    x,_,z = matrices[0].Transform(tip)
    return 1000*min(.100-x,x-.080,-.0205-.275*(x-.080)-z)


class FingerControl:
    def __init__(self,stage,tool):
        from pxr import PhysxSchema, PhysicsSchemaTools
        self.tool = tool
        self.goal = 0.
        self.links = DRIVES[tool]
        self.ids = set()
        self.targets, self.poses, self.bounds = [], [], []
        self.cup = UsdGeom.Xformable(stage.GetPrimAtPath(BUCKET))
        self.arm = UsdGeom.Xformable(stage.GetPrimAtPath(BOOM))
        self.fixed = Bounds(stage,BUCKET)
        self.fork = Bounds(stage,BOOM)
        self.stats = {"steps":0, "min_gap_mm":math.inf, "min_fork_mm":math.inf,
                      "max_close":0., "carry_steps":0, "engaged_steps":0}
        for d in self.links:
            body = stage.GetPrimAtPath(d.body)
            PhysxSchema.PhysxContactReportAPI.Apply(body).CreateThresholdAttr(0)
            api = PhysxSchema.PhysxRigidBodyAPI.Apply(body)
            api.CreateSolverPositionIterationCountAttr(24)
            api.CreateSolverVelocityIterationCountAttr(4)
            api.CreateSleepThresholdAttr(0.)
            self.ids.add(PhysicsSchemaTools.sdfPathToInt(d.body))
            joint = stage.GetPrimAtPath(d.joint)
            if not UsdPhysics.Joint(joint).GetCollisionEnabledAttr().Get():
                raise ValueError("Jaw contacts must be active")
            self.targets.append(UsdPhysics.DriveAPI.Get(joint,d.kind).GetTargetPositionAttr())
            self.poses.append(UsdGeom.Xformable(body))
            self.bounds.append(Bounds(stage,d.body))

    def command(self,phase,t,disable=None):
        if self.tool=="hybrid":
            self.goal = hybrid_targets(phase,t,disable)
            for attr,spec,q in zip(self.targets,self.links,self.goal):
                attr.Set(spec.target(q))
            return
        self.goal = closure(self.tool,phase,t)
        for attr,spec in zip(self.targets,self.links):
            attr.Set(spec.target(self.goal))

    def measure(self,phase):
        bodies = [p.GetLocalTransformation() for p in self.poses]
        cup = self.cup.GetLocalTransformation().GetInverse()
        arm = self.arm.GetLocalTransformation().GetInverse()
        relative = [m*cup for m in bodies]
        self.positions = [link_state(d,m) for d,m in zip(self.links,relative)]
        self.metric = engagement(self.tool,relative)
        if self.tool=="hybrid":
            self.brush_x = 1000*relative[1].Transform((0,0,-BRUSH_LENGTH))[0]
        s = self.stats
        s["steps"] += 1
        s["max_close"] = max(s["max_close"],min(self.positions))
        if phase in ("LIFT","TRANSFER","FOLD"):
            s["carry_steps"] += 1
            if self.tool!="sweep" and self.metric>0:
                s["engaged_steps"] += 1
        for i,box in enumerate(self.bounds):
            gap = box.gap(self.fixed,relative[i])
            for j in range(i):
                gap = min(gap,box.gap(self.bounds[j],bodies[i]*bodies[j].GetInverse()))
            fork = box.gap(self.fork,bodies[i]*arm)
            if not math.isfinite(gap+fork) or gap<=0 or fork<.005:
                raise RuntimeError(f"Moving link interference at {phase} step {s['steps']}: "
                                   f"gap={gap:.6f}, fork={fork:.6f}")
            s["min_gap_mm"] = min(s["min_gap_mm"],1000*gap)
            s["min_fork_mm"] = min(s["min_fork_mm"],1000*fork)

    def snapshot(self):
        if self.tool=="hybrid":
            return {"target_close":self.goal, "actual_close":self.positions,
                    "engagement_mm":self.metric, "broom_x_mm":self.brush_x}
        field = "broom_x_mm" if self.tool=="sweep" else "engagement_mm"
        return {"target_close":self.goal, "actual_close":self.positions,field:self.metric}

    def report(self):
        return self.stats
