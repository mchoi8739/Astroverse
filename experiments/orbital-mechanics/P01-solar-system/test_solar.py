"""Small reference problems for P01. Run with unittest discovery in this directory."""
import unittest

import numpy as np

import solar


class SolarTests(unittest.TestCase):
    def test_snapshot_and_frame(self):
        r, v, target = solar.states()
        self.assertEqual(target.shape, (9, 3))
        self.assertAlmostEqual(solar.norm(r[3] - r[0]), 0.9833, places=4)
        self.assertAlmostEqual(solar.norm(v[3] - v[0]) * solar.AU / 86400, 30.29, places=2)
        self.assertLess(solar.norm(r[0]), 0.01)
        self.assertGreater(solar.norm(r[0]), 0.005)

    def test_pair_force(self):
        r = np.array([[0., 0., 0.], [0., 0., 2.]])
        gm = np.array([4., 2.])
        a = solar.acceleration(r, gm)
        np.testing.assert_allclose(a, [[0, 0, 0.5], [0, 0, -1]])
        np.testing.assert_allclose(gm @ a, 0)

    def test_circular_orbit(self):
        self.assertLess(solar.circular_check(), 1e-6)

    def test_period_across_branch_cut(self):
        days = np.arange(41)
        angle = (2 * np.pi / 12.25) * days + 3
        r = np.stack([np.cos(angle), np.sin(angle), np.zeros_like(angle)], axis=1)
        counts, measured = solar.periods(days, r[:, None])
        self.assertEqual(counts[0], 3)
        self.assertAlmostEqual(measured[0], 12.25)
        with self.assertRaises(ValueError):
            solar.periods(days[:5], r[:5, None])

    def test_control_invariant_to_uniform_motion(self):
        r, v, _ = solar.states()
        ids = solar.KEEP
        self.assertEqual(set(ids), set(range(9)) - {solar.NAMES.index("Jupiter")})
        p, _ = solar.integrate(r[ids], v[ids], solar.GM[ids], 0.25, 8, 10)
        q, _ = solar.integrate(r[ids] + 2, v[ids] - 0.1, solar.GM[ids], 0.25, 8, 10)
        np.testing.assert_allclose(p - p[:, :1], q - q[:, :1], rtol=0, atol=2e-13)


if __name__ == "__main__":
    unittest.main()
