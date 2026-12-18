"""USD-only regression tests for the collection scene and the recorded take."""
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np
from pxr import Gf, Usd, UsdGeom, UsdPhysics, UsdShade

import lunar_look
import regolith as reg
from regolith_replay import Take
from wrist_clearance import WristGuard
from open_ground import ground_grid, elevation, scatter
import sr_model as sr


class Collection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = reg.build()

    def test_seed_and_mass(self):
        grains = list(self.scene.GetPrimAtPath(reg.GRAINS).GetChildren())
        self.assertEqual(len(grains),727)
        self.assertEqual(sum(g.IsA(UsdGeom.Cube) for g in grains),103)
        samples = list(scatter(reg.SEED))
        self.assertEqual(samples,list(scatter(reg.SEED)))
        self.assertNotEqual(samples,list(scatter(reg.SEED+1)))
        for g in grains:
            self.assertTrue(g.HasAPI(UsdPhysics.RigidBodyAPI))
            self.assertTrue(g.HasAPI(UsdPhysics.CollisionAPI))
            mass = UsdPhysics.MassAPI(g).GetMassAttr().Get()
            if g.GetName().startswith("Rock"):
                expected = math.prod(g.GetAttribute("xformOp:scale").Get())*3000
            else:
                radius = UsdGeom.Sphere(g).GetRadiusAttr().Get()
                self.assertTrue(.0055 <= radius <= .0085)
                expected = 4*math.pi*radius**3/3*2700
            self.assertAlmostEqual(mass,expected,places=8)
        self.assertAlmostEqual(self.scene.GetPrimAtPath("/World/Physics").GetAttribute(
            "physics:gravityMagnitude").Get(),1.62)

    def test_open_ground(self):
        # Outside the vehicle and grains there is only one physical shape.
        terrain = [p for p in self.scene.Traverse() if p.HasAPI(UsdPhysics.CollisionAPI)
                   and not str(p.GetPath()).startswith((sr.ROOT+"/",reg.GRAINS+"/"))]
        self.assertEqual([str(p.GetPath()) for p in terrain],[reg.GROUND])
        self.assertEqual(UsdPhysics.MeshCollisionAPI(terrain[0]).GetApproximationAttr().Get(),"none")
        grid, faces = ground_grid()
        authored = UsdGeom.Mesh(terrain[0])
        np.testing.assert_allclose(authored.GetPointsAttr().Get(),grid.reshape(-1,3),atol=1e-6)
        np.testing.assert_array_equal(authored.GetFaceVertexIndicesAttr().Get(),faces.ravel())
        # No vertical triangles or steep containing walls. Sample both sides of
        # the triangle diagonal to catch a mismatched visual interpolation.
        triangles = grid.reshape(-1,3)[faces.reshape(-1,3)]
        a,b,c = triangles.transpose(1,0,2)
        normal = np.cross(b-a,c-a)
        self.assertTrue(np.all(normal[:,2] > 0))
        self.assertLess(np.max(np.linalg.norm(normal[:,:2],axis=1)/normal[:,2]),.5)
        x,y,z = triangles.mean(axis=1).T
        np.testing.assert_allclose(elevation(grid,x,y),z,atol=1e-7)
        xy = np.array([s[:2] for s in scatter(reg.SEED)])
        self.assertTrue(xy[:,1].min()<-.16 and xy[:,1].max()>.16)
        self.assertGreater(np.ptp(elevation(grid,*xy.T)),.010)

    def test_clearance_and_travel(self):
        self.assertFalse(self.scene.GetPrimAtPath(sr.CHASSIS+"/HullCollider"))
        lip = self.scene.GetPrimAtPath(sr.BUCKET+"/Lip")
        self.assertTrue(lip.HasAPI(UsdPhysics.CollisionAPI))
        self.assertEqual(UsdPhysics.MeshCollisionAPI(lip).GetApproximationAttr().Get(),"convexHull")
        section = np.array(UsdGeom.Mesh(lip).GetPointsAttr().Get())[:4]
        self.assertAlmostEqual(section[2,2]-section[1,2],.001)
        self.assertAlmostEqual(section[3,2]-section[0,2],.007)
        self.assertAlmostEqual(section[:,0].max(),.1)
        for name in ("BinFloor","SideWall0","EndWall1","Backstop"):
            prim = self.scene.GetPrimAtPath(sr.CHASSIS+"/"+name)
            self.assertTrue(prim.HasAPI(UsdPhysics.CollisionAPI))
        wrist = UsdPhysics.RevoluteJoint.Get(self.scene,sr.WRIST_J)
        self.assertTrue(wrist.GetCollisionEnabledAttr().Get())
        self.assertFalse(self.scene.GetPrimAtPath(sr.CHASSIS+"/RearRamp"))
        for target in (0,59,87.8,-158,-180,-242,-157,-104):
            self.assertLessEqual(wrist.GetLowerLimitAttr().Get(),-target-reg.BIAS)
            self.assertGreaterEqual(wrist.GetUpperLimitAttr().Get(),-target-reg.BIAS)
        with self.assertRaises(ValueError):
            lunar_look.dress(self.scene)

    def test_wrist_sweep(self):
        guard = WristGuard(self.scene)
        def pose(pitch):
            r = Gf.Rotation(Gf.Vec3d.YAxis(),-pitch)
            return Gf.Matrix4d(1).SetRotate(r).SetTranslateOnly((.65,0,0))

        for i in range(-2520,921):
            self.assertGreater(guard.gap(pose(i/10)),.0109)
        for i in range(-158,-243,-1):
            guard.check(pose(i),"POUR")
        self.assertAlmostEqual(guard.report()["pour_end_deg"],-242)
        with self.assertRaises(RuntimeError):
            guard.check(pose(-241),"POUR")

        # Restore the old beam envelope and reproduce the original failure.
        stage = reg.build()
        beam = stage.GetPrimAtPath(sr.BOOM+"/Beam")
        beam.GetAttribute("xformOp:translate").Set((.325,0,0))
        beam.GetAttribute("xformOp:scale").Set((.65,.04,.04))
        with self.assertRaisesRegex(RuntimeError,"clearance"):
            WristGuard(stage).check(pose(-158),"HOLD")
        joint = UsdPhysics.RevoluteJoint.Get(stage,sr.WRIST_J)
        joint.GetCollisionEnabledAttr().Set(False)
        with self.assertRaises(ValueError):
            WristGuard(stage)

    def test_take_preserves_samples(self):
        scene = reg.build()
        take = Take(scene,20)
        path = scene.GetPrimAtPath(reg.GRAINS).GetChildren()[0].GetPath()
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
