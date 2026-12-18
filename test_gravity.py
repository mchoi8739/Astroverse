import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from pxr import Usd, UsdPhysics
import gravity as lab


class GravityTest(unittest.TestCase):
    def test_positions(self):
        for device in ["cpu"] + (["cuda:0"] if lab.wp.is_cuda_available() else []):
            rows = lab.sample(device)
            t = np.arange(lab.FRAMES) / lab.FPS
            for row, g in zip(rows, lab.BODIES.values(), strict=True):
                np.testing.assert_allclose(row, np.maximum(0, 4 - g * t**2 / 2), atol=1e-6)

    def test_stages(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(lab, "OUT", Path(directory)):
            lab.export(lab.sample("cpu"))
            stage = Usd.Stage.Open(str(lab.OUT / "Moon.usda"))
            self.assertTrue(stage.GetPrimAtPath("/World/Moon").HasAPI(UsdPhysics.RigidBodyAPI))
            physics = UsdPhysics.Scene.Get(stage, "/World/Physics")
            self.assertAlmostEqual(physics.GetGravityMagnitudeAttr().Get(), 1.62)
            stage = Usd.Stage.Open(str(lab.OUT / "Comparison.usda"))
            for name in lab.BODIES:
                pos = stage.GetPrimAtPath("/World/" + name).GetAttribute("xformOp:translate")
                self.assertEqual(pos.GetNumTimeSamples(), lab.FRAMES)
                self.assertAlmostEqual(pos.Get(lab.FRAMES - 1)[2], lab.RADIUS)
            del stage, physics, pos
