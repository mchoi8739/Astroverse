"""Geometry, control and audit invariants for the P10 tool swap."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from pxr import Gf, UsdGeom, UsdPhysics

import regolith as reg
import scoop_tools as tools
import scoops
import sr_model as sr
from audit_open import _oriented_gap
from regolith_replay import Take
from wrist_clearance import WristGuard


class ToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tools = {tool: tools.build(tool) for tool in tools.TOOLS}

    def test_reference_and_separation(self):
        ref = reg.build()
        self.assertEqual(self.tools["original"].GetRootLayer().ExportToString(),
                         ref.GetRootLayer().ExportToString())
        paths = {tools.folder(name,seed,relief) for name in tools.TOOLS
                 for seed in (731,732) for relief in (True,False)}
        self.assertEqual(len(paths),20)
        self.assertTrue(all(p.is_relative_to(sr.OUT/"scoops") for p in paths))
        with self.assertRaises(ValueError):
            tools.folder("../",731)

    def test_same_material_and_vehicle(self):
        def inventory(stage):
            return [(p.GetName(),p.GetAttribute("xformOp:translate").Get(),
                     UsdPhysics.MassAPI(p).GetMassAttr().Get())
                    for p in stage.GetPrimAtPath(reg.GRAINS).GetChildren()]
        baseline = self.tools["original"]
        for stage in self.tools.values():
            self.assertEqual(inventory(stage), inventory(baseline))
            for path in (sr.CHASSIS,sr.BOOM,sr.BUCKET):
                self.assertEqual(UsdPhysics.MassAPI(stage.GetPrimAtPath(path)).GetMassAttr().Get(),
                                 UsdPhysics.MassAPI(baseline.GetPrimAtPath(path)).GetMassAttr().Get())
            np.testing.assert_array_equal(UsdGeom.Mesh.Get(stage,reg.GROUND).GetPointsAttr().Get(),
                                          UsdGeom.Mesh.Get(baseline,reg.GROUND).GetPointsAttr().Get())

    def test_distinct_collision_shapes(self):
        for name,prefix,count in (("excavator","Tooth",5),("rake","Tine",6),
                                  ("hood","PanelHood",1),("gate","Rail",2)):
            stage = self.tools[name]
            parts = [p for p in stage.GetPrimAtPath(sr.BUCKET).GetChildren()
                     if p.GetName().startswith(prefix)]
            self.assertEqual(len(parts),count)
            self.assertTrue(all(p.HasAPI(UsdPhysics.CollisionAPI) for p in parts))
        rake = self.tools["rake"]
        self.assertFalse(rake.GetPrimAtPath(tools.S+"Blade"))
        slots = [np.asarray(UsdGeom.Mesh.Get(rake,tools.S+f"Tine{i}").GetPointsAttr().Get())[:,1]
                 for i in range(6)]
        for a,b in zip(slots,slots[1:]):
            self.assertAlmostEqual(b.min()-a.max(),.0132)
        for i in range(5):
            prim = self.tools["excavator"].GetPrimAtPath(tools.S+f"Tooth{i}")
            points = np.asarray(UsdGeom.Mesh(prim).GetPointsAttr().Get())
            self.assertAlmostEqual(points[:,0].max(),.100)
            self.assertAlmostEqual(points[:,2].max(),-.0205)

    def test_all_wrist_sweeps(self):
        for stage in self.tools.values():
            guard = WristGuard(stage)
            for i in range(-2520,921):
                pose = Gf.Matrix4d(1).SetRotate(Gf.Rotation(Gf.Vec3d.YAxis(),-i/10))
                self.assertGreater(guard.gap(pose.SetTranslateOnly((.65,0,0))),.0109)

    def test_gate_is_independent_and_recorded(self):
        stage = self.tools["gate"]
        door = stage.GetPrimAtPath(tools.GATE)
        self.assertTrue(door.HasAPI(UsdPhysics.RigidBodyAPI))
        joint = UsdPhysics.PrismaticJoint.Get(stage,tools.SLIDE)
        self.assertEqual(joint.GetAxisAttr().Get(),"Z")
        self.assertAlmostEqual(joint.GetLowerLimitAttr().Get(),-.046)
        drive = UsdPhysics.DriveAPI.Get(joint.GetPrim(),"linear")
        self.assertEqual(drive.GetMaxForceAttr().Get(),2.)
        for phase, start, end in (("CUT",0,0),("CURL",0,-.046),("LIFT",-.046,-.046),
                                   ("FOLD",-.046,-.046),("HOLD",-.046,0),("POUR",0,0)):
            self.assertAlmostEqual(tools.shutter_target(phase,0),start)
            self.assertAlmostEqual(tools.shutter_target(phase,1),end)
        replay = Take(stage,20).stage
        self.assertFalse(replay.GetPrimAtPath(tools.SLIDE))
        self.assertEqual(replay.GetPrimAtPath(tools.GATE).GetAttribute(
            "xformOp:translate").GetTimeSamples(),[0.0])

    def test_box_separation(self):
        a = (np.zeros(3), np.diag([1.,.1,.1]))
        rot = np.asarray(Gf.Matrix4d(1).SetRotate(Gf.Rotation(Gf.Vec3d.ZAxis(),45)))
        self.assertLess(_oriented_gap(a,a,rot),0.)
        # Both long bars touch. A small block at the same centre lies outside
        # the rotated bar despite overlapping its axis-aligned bounding box.
        other = np.array([-.55,.55,0])
        self.assertLess(_oriented_gap(a,(other,a[1]),rot),0.)
        self.assertGreater(_oriented_gap(a,(other,.1*np.eye(3)),rot),.50)

    def test_stop_is_unscored_even_if_a_previous_report_exists(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(tools,"ROOT",Path(temp)):
            path = tools.folder("rake",731)
            path.mkdir(parents=True)
            (path/"Regolith-check.json").write_text('{"verified_g":[1,2]}')
            log = path/"trial.log"
            log.write_text("Tool overload at CUT 17.250s: 16.36 N")
            result = scoops.summarize("rake",731)
            self.assertEqual(result["status"],"overload")
            self.assertNotIn("total_g",result)
            log.write_text("incomplete run")
            with self.assertRaises(RuntimeError):
                scoops.summarize("rake",731)


if __name__ == "__main__":
    unittest.main()
