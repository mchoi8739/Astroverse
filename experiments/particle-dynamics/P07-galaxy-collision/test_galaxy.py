"""Independent small-system checks for the P07 force law and orbit setup."""
import unittest

import numpy as np
import warp as wp

from dynamics import CASES, EPS, G, ND, NB, NH, OUTER, Solver, initial, norm
from galaxy import measure


class GalaxyTests(unittest.TestCase):
    def test_force_energy_and_reversal(self):
        p = np.array([[0., 0., 0.], [1., 2., -1.], [-3., 0., 1.]])
        v = np.array([[0., .1, 0.], [0., -.1, .03], [.1, 0., 0.]])
        m = np.array([1., 2., 3.])*1e10
        diff = p[None, :, :] - p[:, None, :]
        distance = np.sqrt((diff**2).sum(2)+EPS**2)
        expected = (diff * (G*m/distance**3)[:, :, None]).sum(1)
        energy = .5*(m @ (v*v).sum(1)) - G*np.triu(np.outer(m,m)/distance, 1).sum()
        for device in ["cpu"] + (["cuda:0"] if wp.is_cuda_available() else []):
            with self.subTest(device=device):
                s = Solver((p.copy(), v.copy(), m), device)
                np.testing.assert_allclose(s.a.numpy(), expected, atol=1e-8)
                self.assertAlmostEqual(s.invariants()[0]/energy, 1., places=5)
                s.step(.5)
                s.step(-.5)
                np.testing.assert_allclose(s.p.numpy(), p, atol=1e-6)
                np.testing.assert_allclose(s.v.numpy(), v, atol=1e-6)

    def test_initial_conditions_and_inclination(self):
        p, v, m = initial(CASES[0])
        n = ND+NB+NH
        self.assertEqual(len(m), 2*n)
        self.assertAlmostEqual(m.sum()/5e11, 1.)
        for x in (p, v):
            np.testing.assert_allclose(np.average(x, weights=m, axis=0), 0, atol=1e-10)
        centers = [np.average(a, weights=m[:n], axis=0) for a in np.split(p, 2)]
        self.assertAlmostEqual(norm(centers[1]-centers[0]), OUTER)
        tilted = initial(CASES[1])[0]
        np.testing.assert_array_equal(tilted[:n], p[:n])
        np.testing.assert_allclose(norm(tilted[n:]-centers[1]), norm(p[n:]-centers[1]))
        self.assertGreater(tilted[n:n+ND, 2].std(), 5*p[n:n+ND, 2].std())

    def test_massless_light_preserves_sources(self):
        base = initial(CASES[0])
        more = initial(CASES[0], tracers=50)
        for x, y in zip(base, more):
            np.testing.assert_allclose(x, y[more[2] > 0], atol=1e-11)

    def test_measurement_is_translation_invariant(self):
        p = initial(CASES[0])[0]
        c, r = measure(p, 2, 1)
        moved, sizes = measure(p + [8., 3., -2.], 2, 1)
        np.testing.assert_allclose(moved, c + [8., 3., -2.])
        np.testing.assert_allclose(sizes, r)


if __name__ == "__main__":
    unittest.main()
