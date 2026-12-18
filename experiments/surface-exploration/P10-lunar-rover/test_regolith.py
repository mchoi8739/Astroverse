"""USD-only regression tests for the collection scene and the recorded take."""
import math
from pathlib import Path
import tempfile
import unittest

from pxr import Gf, Usd, UsdGeom, UsdPhysics, UsdShade

import lunar_look
import regolith as reg
from regolith_replay import Take
import sr_model as sr


class Collection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = reg.build()

    def test_seed_and_mass(self):
        grains = list(self.scene.GetPrimAtPath(reg.GRAINS).GetChildren())
        self.assertEqual(len(grains),252)
        self.assertEqual(sum(g.IsA(UsdGeom.Cube) for g in grains),42)
        for g in grains:
            self.assertTrue(g.HasAPI(UsdPhysics.RigidBodyAPI))
            self.assertTrue(g.HasAPI(UsdPhysics.CollisionAPI))
            mass = UsdPhysics.MassAPI(g).GetMassAttr().Get()
            if g.GetName().startswith("Rock"):
                expected = math.prod(g.GetAttribute("xformOp:scale").Get())*3000
            else:
                expected = 4*math.pi*.008**3/3*2700
            self.assertAlmostEqual(mass,expected,places=8)
        self.assertAlmostEqual(self.scene.GetPrimAtPath("/World/Physics").GetAttribute(
            "physics:gravityMagnitude").Get(),1.62)

    def test_clearance_and_travel(self):
        self.assertFalse(self.scene.GetPrimAtPath(sr.CHASSIS+"/HullCollider"))
        for name in ("BinFloor","SideWall0","EndWall1","Backstop"):
            prim = self.scene.GetPrimAtPath(sr.CHASSIS+"/"+name)
            self.assertTrue(prim.HasAPI(UsdPhysics.CollisionAPI))
        wrist = UsdPhysics.RevoluteJoint.Get(self.scene,sr.WRIST_J)
        for target in (0,57,86,-158,-242):
            self.assertLessEqual(wrist.GetLowerLimitAttr().Get(),-target-reg.BIAS)
            self.assertGreaterEqual(wrist.GetUpperLimitAttr().Get(),-target-reg.BIAS)
        with self.assertRaises(ValueError):
            lunar_look.dress(self.scene)

    def test_take_preserves_samples(self):
        scene = reg.build()
        take = Take(scene,20)
        path = reg.GRAINS+"/Soil0000"
        moved = Gf.Vec3d(1.,2.,3.)
        scene.GetPrimAtPath(path).GetAttribute("xformOp:translate").Set(moved)
        take.sample()
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/"take.usdc"
            take.save(file)
            read = Usd.Stage.Open(str(file))
            track = read.GetPrimAtPath(path).GetAttribute("xformOp:translate")
            self.assertNotEqual(track.Get(0),moved)
            self.assertEqual(track.Get(1),moved)
            self.assertEqual(read.GetEndTimeCode(),1)
            self.assertFalse(any(p.HasAPI(UsdPhysics.RigidBodyAPI) or
                                 p.HasAPI(UsdPhysics.CollisionAPI) or p.IsA(UsdPhysics.Joint)
                                 for p in read.Traverse()))
            del track, read

    def test_mesh_preparation(self):
        take = Take(self.scene,20).stage
        take.SetEndTimeCode(1305)
        camera = lunar_look.camera(take)
        self.assertAlmostEqual(camera.GetFocalLengthAttr().Get(0),.40)
        self.assertAlmostEqual(camera.GetFocalLengthAttr().Get(1305),.56)
        materials = lunar_look.palette(take)
        material = materials["Mare"]
        self.assertTrue(material.GetSurfaceOutput().HasConnectedSource())
        lunar_look.hardware(take,materials)
        for path in (sr.BUCKET+"/Blade",sr.ROOT+"/FrontLeft/Tyre"):
            part = UsdGeom.Mesh.Get(take,path)
            self.assertTrue(part)
            self.assertLess(max(part.GetFaceVertexIndicesAttr().Get()),len(part.GetPointsAttr().Get()))
            self.assertTrue(UsdShade.MaterialBindingAPI(part.GetPrim()).GetDirectBindingRel().GetTargets())


if __name__ == "__main__":
    unittest.main()
