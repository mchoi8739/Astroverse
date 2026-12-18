"""Regression checks for the P10 powered comparison. No Isaac Sim required."""
import unittest

import numpy as np
from pxr import Gf, UsdPhysics

from finger_control import Bounds, engagement, link_state
import finger_tools as ft
from regolith_replay import Take
import regolith as reg
import sr_model as sr
import scoop_tools as passive


def nominal(spec, close):
    pose = Gf.Matrix4d(1.)
    anchor = Gf.Vec3d(*spec.origin)
    q = float(spec.target(close))
    if spec.kind=="linear":
        anchor += Gf.Vec3d(0,0,q)
    else:
        axis = Gf.Vec3d.XAxis() if spec.axis=="X" else Gf.Vec3d.YAxis()
        pose.SetRotate(Gf.Rotation(axis,q))
    return pose.SetTranslateOnly(anchor)


class ActiveTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenes = {t:ft.build(t,733) for t in ft.TOOLS}

    def test_no_replacement(self):
        self.assertEqual(passive.TOOLS,("original","excavator","rake","hood","gate"))
        self.assertEqual(len(ft.TOOLS),4)
        paths = [passive.folder(t,733,held_open=held) for t in ft.TOOLS for held in (True,False)]
        self.assertEqual(len(set(paths)),8)
        self.assertTrue(all(p.is_relative_to(ft.ROOT) for p in paths))
        self.assertTrue(all(not p.is_relative_to(passive.ROOT) for p in paths))
        for kwargs in (dict(tool="original",held_open=True),dict(tool="weave",relief=True,held_open=True)):
            with self.assertRaises(ValueError):
                passive.folder(seed=733,**kwargs)

    def test_population(self):
        def inventory(stage):
            return [(p.GetName(),p.GetAttribute("xformOp:translate").Get(),
                     p.GetAttribute("physics:mass").Get()) for p in stage.GetPrimAtPath(reg.GRAINS).GetChildren()]
        baseline = inventory(reg.build(733))
        for scene in self.scenes.values():
            self.assertEqual(baseline,inventory(scene))
            self.assertEqual(scene.GetRootLayer().customLayerData["seed"],733)

    def test_drives(self):
        for name,scene in self.scenes.items():
            total = 0.
            take = Take(scene,20)
            take.sample()
            for d in ft.DRIVES[name]:
                body = scene.GetPrimAtPath(d.body)
                self.assertTrue(body.HasAPI(UsdPhysics.RigidBodyAPI))
                mass = UsdPhysics.MassAPI(body)
                total += mass.GetMassAttr().Get()
                self.assertGreater(min(mass.GetDiagonalInertiaAttr().Get()),0.)
                joint = UsdPhysics.Joint.Get(scene,d.joint)
                self.assertTrue(joint.GetCollisionEnabledAttr().Get())
                self.assertEqual(str(joint.GetBody0Rel().GetTargets()[0]),sr.BUCKET)
                self.assertEqual(str(joint.GetBody1Rel().GetTargets()[0]),d.body)
                api = UsdPhysics.DriveAPI.Get(joint.GetPrim(),d.kind)
                self.assertAlmostEqual(api.GetMaxForceAttr().Get(),d.effort)
                self.assertAlmostEqual(api.GetTargetPositionAttr().Get(),d.opened)
                self.assertFalse(take.stage.GetPrimAtPath(d.joint))
                attr = take.stage.GetPrimAtPath(d.body).GetAttribute("xformOp:orient")
                self.assertEqual(attr.GetTimeSamples(),[0.,1.])
            self.assertAlmostEqual(total,.060)

    def test_motion_and_overlap(self):
        for name,scene in self.scenes.items():
            cup = Bounds(scene,sr.BUCKET)
            specs = ft.DRIVES[name]
            bounds = [Bounds(scene,d.body) for d in specs]
            for q in np.linspace(0,1,101):
                poses = [nominal(spec,q) for spec in specs]
                for i,matrix in enumerate(poses):
                    self.assertAlmostEqual(link_state(specs[i],matrix),q)
                    self.assertGreater(bounds[i].gap(cup,matrix),.0013)
                    if i:
                        self.assertGreater(bounds[i].gap(bounds[0],matrix*poses[0].GetInverse()),.003)
            start = engagement(name,[nominal(d,0.) for d in specs])
            end = engagement(name,[nominal(d,1.) for d in specs])
            if name=="sweep":
                self.assertGreater(start-end,60)
            else:
                self.assertLess(start,0.)
                self.assertGreater(end,3.)

    def test_opposing_hands_can_move_independently(self):
        left,right = ft.DRIVES["weave"]
        scene = self.scenes["weave"]
        a,b = Bounds(scene,left.body),Bounds(scene,right.body)
        for q in np.linspace(0,1,17):
            for p in np.linspace(0,1,17):
                gap = a.gap(b,nominal(left,q)*nominal(right,p).GetInverse())
                self.assertGreater(gap,.003)
        # A duplicate jaw at the same hinge must fail separation.
        self.assertLess(a.gap(a,Gf.Matrix4d(1)),0.)

    def test_control_sequence(self):
        phases = ["ALIGN","CUT","BRAKE","CURL","LIFT","TRANSFER","FOLD","HOLD","POUR"]
        for tool in ft.TOOLS:
            last = 0.
            for phase in phases:
                self.assertAlmostEqual(ft.closure(tool,phase,0),last)
                last = ft.closure(tool,phase,1)
                self.assertAlmostEqual(last,{"ALIGN":0.,"CUT":.4,"HOLD":0.,"POUR":0.}.get(phase,1.))
        self.assertGreater(ft.closure("sweep","CUT",.92),ft.closure("weave","CUT",.92))


if __name__=="__main__":
    unittest.main()
