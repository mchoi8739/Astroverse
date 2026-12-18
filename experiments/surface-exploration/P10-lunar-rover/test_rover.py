"""Run from the project directory with the generator environment."""
import itertools
from pathlib import Path
import tempfile
import unittest

from pxr import Usd, UsdGeom, UsdPhysics

from rover import CHASSIS, ROOT, WHEELS, build, command, set_motors


class RoverTests(unittest.TestCase):
    def test_keyboard_mixing(self):
        self.assertEqual(command("W"), (250, 250))
        self.assertEqual(command("S"), (-250, -250))
        self.assertEqual(command("A"), (-135, 135))
        self.assertEqual(command("D"), (135, -135))
        for keys in ("", "WS", "AD", "WASD"):
            self.assertEqual(command(keys), (0, 0))
        self.assertEqual(command("WA"), (25, 295))
        self.assertEqual(command("WD"), (295, 25))
        for n in range(5):
            for keys in itertools.combinations("WASD", n):
                self.assertLessEqual(max(map(abs, command(keys))), 295)

    def test_scene_round_trip(self):
        scene = build()
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "test.usda")
            scene.GetRootLayer().Export(path)
            stage = Usd.Stage.Open(path)
            self.assertEqual(UsdGeom.GetStageUpAxis(stage), "Z")
            self.assertEqual(UsdGeom.GetStageMetersPerUnit(stage), 1)
            physics = UsdPhysics.Scene.Get(stage, "/World/Physics")
            self.assertAlmostEqual(physics.GetGravityMagnitudeAttr().Get(), 1.62)
            self.assertEqual(tuple(physics.GetGravityDirectionAttr().Get()), (0, 0, -1))
            self.assertEqual(sum(p.HasAPI(UsdPhysics.CollisionAPI) for p in stage.Traverse()), 6)
            self.assertEqual(sum(p.HasAPI(UsdPhysics.RigidBodyAPI) for p in stage.Traverse()), 5)
            for line, x in (("Start", 0), ("Finish", 10)):
                prim = stage.GetPrimAtPath("/World/Markings/" + line)
                self.assertEqual(prim.GetAttribute("xformOp:translate").Get()[0], x)
                self.assertFalse(prim.HasAPI(UsdPhysics.CollisionAPI))
            for camera in ("StartView", "Overview"):
                self.assertTrue(stage.GetPrimAtPath("/World/" + camera).IsA(UsdGeom.Camera))
            set_motors(stage, command("A"))
            for name, (_, y) in WHEELS.items():
                joint = UsdPhysics.RevoluteJoint.Get(stage, ROOT + "/Axle" + name)
                self.assertEqual(joint.GetAxisAttr().Get(), "Y")
                self.assertEqual(str(joint.GetBody0Rel().GetTargets()[0]), CHASSIS)
                self.assertEqual(str(joint.GetBody1Rel().GetTargets()[0]), ROOT + "/" + name)
                drive = UsdPhysics.DriveAPI.Get(joint.GetPrim(), "angular")
                self.assertEqual(drive.GetTargetVelocityAttr().Get(), -135 if y > 0 else 135)
                self.assertGreater(drive.GetMaxForceAttr().Get(), 0)
            del stage


if __name__ == "__main__":
    unittest.main()
