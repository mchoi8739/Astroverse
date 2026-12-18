"""Regression tests for the two-drive Talon + Sweep sampler."""
import unittest

import numpy as np
from pxr import Gf, Usd, UsdGeom, UsdPhysics

import finger_tools as ft
import scoop_tools as st
import sr_model as sr
from finger_control import Bounds, engagement
from test_fingers import nominal
from scoops import audit_hybrid, compare


class HybridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = ft.build("hybrid",733)
        cls.specs = ft.DRIVES["hybrid"]

    def test_independent_range(self):
        # A blocked brush can coexist with a fully closed claw or vice versa.
        a,b = [Bounds(self.scene,s.body) for s in self.specs]
        cup = Bounds(self.scene,sr.BUCKET)
        claw,brush = [[nominal(s,t) for t in np.linspace(0,1,101)] for s in self.specs]
        self.assertGreater(min(a.gap(cup,m) for m in claw),.002)
        self.assertGreater(min(b.gap(cup,m) for m in brush),.004)
        inverse = [m.GetInverse() for m in brush]
        self.assertGreater(min(a.gap(b,m*n) for m in claw for n in inverse),.001)
        self.assertLess(engagement("hybrid",[claw[0],brush[-1]]),0)
        self.assertGreater(engagement("hybrid",[claw[-1],brush[0]]),3.5)
        p = Gf.Vec3d(0,0,-ft.BRUSH_LENGTH)
        self.assertAlmostEqual(1000*(brush[0].Transform(p)-brush[-1].Transform(p))[0],59.37,delta=.05)

    def test_hardware_budget(self):
        self.assertEqual(len(self.specs),2)
        for d,effort in zip(self.specs,(.115,.130)):
            body = self.scene.GetPrimAtPath(d.body)
            mass = UsdPhysics.MassAPI(body)
            self.assertAlmostEqual(mass.GetMassAttr().Get(),.030)
            self.assertGreater(min(mass.GetDiagonalInertiaAttr().Get()),0.)
            joint = UsdPhysics.Joint.Get(self.scene,d.joint)
            self.assertTrue(joint.GetCollisionEnabledAttr().Get())
            self.assertEqual(str(joint.GetBody0Rel().GetTargets()[0]),sr.BUCKET)
            self.assertEqual(str(joint.GetBody1Rel().GetTargets()[0]),d.body)
            drive = UsdPhysics.DriveAPI.Get(joint.GetPrim(),d.kind)
            self.assertAlmostEqual(drive.GetMaxForceAttr().Get(),effort)
        tips = [p for p in self.scene.GetPrimAtPath(self.specs[1].body).GetChildren()
                if p.GetName().startswith("Bristle")]
        self.assertEqual(len(tips),10)
        self.assertTrue(all(p.HasAPI(UsdPhysics.CollisionAPI) for p in tips))

    def test_sequence_and_controls(self):
        for phase,t,expected in [
                ("CUT",.89,(0,0)),("CUT",.945,(0,.5)),("CUT",1,(0,1)),
                ("BRAKE",0,(0,1)),("BRAKE",.5,(.5,1)),("BRAKE",1,(1,1)),
                ("LIFT",.5,(1,1)),("FOLD",1,(1,1)),("HOLD",.45,(0,1)),
                ("HOLD",.725,(0,.5)),("HOLD",1,(0,0)),("POUR",.5,(0,0))]:
            for disable,target in [(None,expected),("talon",(0,expected[1])),
                                   ("sweep",(expected[0],0)),("both",(0,0))]:
                np.testing.assert_allclose(ft.hybrid_targets(phase,t,disable),target,atol=1e-9)

    def test_separate_studies(self):
        paths = [st.folder("hybrid",733,disable=k) for k in (None,"talon","sweep","both")]
        self.assertEqual(len(set(paths)),4)
        self.assertTrue(all(p.is_relative_to(ft.HYBRID_ROOT) for p in paths))
        self.assertFalse(any(p.is_relative_to(ft.ROOT) or p.is_relative_to(st.ROOT) for p in paths))
        self.assertEqual(len(st.TOOLS+ft.TOOLS),9)
        with self.assertRaises(ValueError):
            st.folder("talon",733,disable="sweep")
        with self.assertRaises(ValueError):
            st.folder("hybrid",733,disable="other")
        with self.assertRaises(ValueError):
            compare([733,733],hybrid=True)

    def test_replay_and_targets(self):
        stage = Usd.Stage.CreateInMemory()
        stage.SetTimeCodesPerSecond(20)
        UsdGeom.Xform.Define(stage,sr.BUCKET)
        for spec in self.specs:
            UsdGeom.Xform.Define(stage,spec.body).AddTransformOp().Set(nominal(spec,0))
        phases = {key:dict(time_s=0,target_close=ft.hybrid_targets(key,1.),actual_close=[0.,0.])
                  for key in ("CUT","BRAKE","LIFT","FOLD","HOLD")}
        audit_hybrid(stage,phases,None)
        with self.assertRaisesRegex(ValueError,"command mismatch"):
            audit_hybrid(stage,phases,"talon")
        phases["FOLD"]["actual_close"][1] = .9
        with self.assertRaisesRegex(ValueError,"replay mismatch"):
            audit_hybrid(stage,phases,None)


if __name__=="__main__":
    unittest.main()
