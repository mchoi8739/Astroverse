"""Reconstruct full-vehicle properties from the serialized USD link data."""
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np
from pxr import Gf, Usd, UsdGeom, UsdPhysics

import sr_model as sr
from stability import State, properties, CUT, optimise


def reassemble(stage, pitch):
    theta = math.radians(pitch)
    c, s = math.cos(theta), math.sin(theta)
    swing = np.array([[c,0,-s], [0,1,0], [s,0,c]])
    links = []
    for name in sr.ORIGINS:
        prim = stage.GetPrimAtPath(name)
        api = UsdPhysics.MassAPI(prim)
        m = api.GetMassAttr().Get()
        transform = UsdGeom.Xformable(prim).GetLocalTransformation()
        xyz = np.array(transform.Transform(Gf.Vec3d(api.GetCenterOfMassAttr().Get())))
        xyz[2] -= sr.START_OFFSET
        q = api.GetPrincipalAxesAttr().Get()
        axes = np.array(Gf.Matrix3f(q)).T
        diagonal = np.array(api.GetDiagonalInertiaAttr().Get(), dtype=float)
        if name in (sr.BOOM, sr.BUCKET):
            xyz = sr.SHOULDER + swing @ (xyz-sr.SHOULDER)
            axes = swing @ axes
        links.append((m, xyz, axes@np.diag(diagonal)@axes.T))
    total = sum(m for m, _, _ in links)
    centre = sum(m*xyz for m, xyz, _ in links)/total
    tensor = np.zeros((3, 3))
    for mass, point, local in links:
        offset = point-centre
        tensor += local + mass*(np.eye(3)*np.dot(offset, offset)-np.outer(offset,offset))
    return total, centre, tensor


class SRTests(unittest.TestCase):
    def test_mass_ledger(self):
        for kg in (0, .75, 1):
            with tempfile.TemporaryDirectory() as tmp:
                path = str(Path(tmp)/"test.usda")
                scene = sr.build(kg)
                scene.GetRootLayer().Export(path)
                stage = Usd.Stage.Open(path)
                self.assertEqual(sum(p.HasAPI(UsdPhysics.RigidBodyAPI) for p in stage.Traverse()), 7)
                for angle in (0, CUT, 90, 180):
                    m, c, tensor = reassemble(stage, angle)
                    expected = properties(sr.DESIGN, State(angle, (kg/3,)*3))
                    self.assertAlmostEqual(m, expected[0], places=5)
                    np.testing.assert_allclose(c, expected[1], atol=1e-6)
                    # The physical wrist bracket rotates. The point study used
                    # a fixed box for this 180 g piece, giving a small difference.
                    np.testing.assert_allclose(tensor, expected[2], atol=3e-5 if angle in (CUT,90) else 2e-6)
                del stage

    def test_drives_and_alignment(self):
        stage = sr.build()
        self.assertEqual(sum(p.IsA(UsdPhysics.RevoluteJoint) for p in stage.Traverse()), 6)
        for p in stage.Traverse():
            if not p.IsA(UsdPhysics.RevoluteJoint):
                continue
            joint = UsdPhysics.RevoluteJoint(p)
            drive = UsdPhysics.DriveAPI.Get(p, "angular")
            self.assertEqual(joint.GetAxisAttr().Get(), "Y")
            limits = {sr.SHOULDER_J: 25.72, sr.WRIST_J: 3.17}
            expected = limits.get(str(p.GetPath()), 2.357)
            self.assertAlmostEqual(drive.GetMaxForceAttr().Get(), expected, delta=.005)
            def joint_pos(rel, pos):
                body = stage.GetPrimAtPath(rel.GetTargets()[0])
                return UsdGeom.Xformable(body).GetLocalTransformation().Transform(Gf.Vec3d(pos.Get()))
            np.testing.assert_allclose(joint_pos(joint.GetBody0Rel(), joint.GetLocalPos0Attr()),
                                       joint_pos(joint.GetBody1Rel(), joint.GetLocalPos1Attr()), atol=1e-6)
        self.assertAlmostEqual(sr.WHEEL_SPEED*math.pi/180*sr.spec.RADIUS, sr.spec.SPEED)
        for bad in (-.1, 1.01, float("nan")):
            with self.assertRaises(ValueError):
                sr.build(bad)

    def test_layout(self):
        self.assertEqual(sr.DESIGN, optimise()[0][0])
        stage = sr.build()
        for name, expected in [("Battery", sr.DESIGN.battery),
                               ("Tray", (sr.DESIGN.tray_x,0,sr.TRAY_Z-.06))]:
            prim = stage.GetPrimAtPath(sr.CHASSIS + "/" + name)
            xyz = np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(
                Usd.TimeCode.Default()).ExtractTranslation())
            xyz[2] -= sr.START_OFFSET
            np.testing.assert_allclose(xyz, expected, atol=1e-6)


if __name__ == "__main__":
    unittest.main()
