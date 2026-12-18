"""Independent checks for P10-SR mass accounting, tensors and support equilibrium."""
import unittest
import numpy as np

from analyse_stability import CASES, FULL, limits, tipping_angles
from stability import (BASE, BATTERY, CORNERS, CUT, ROWS, X, Y, Case, Layout, State,
                       arm, balance, elements, feasible, optimise, properties, spec)


class StabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.best, cls.base, cls.count, cls.scenarios, cls.other = optimise()
        cls.design = cls.best[0]

    def test_all_rows_and_payload(self):
        totals = {}
        for name, mass, pos, tensor in elements(self.design, State()):
            totals[name] = totals.get(name, 0.) + mass
        self.assertEqual(set(totals), set(ROWS))
        for k in ROWS:
            self.assertAlmostEqual(totals[k], ROWS[k])
        self.assertAlmostEqual(properties(self.design, State(180, FULL))[0], spec.masses()[1])
        with self.assertRaises(ValueError):
            properties(BASE, State(0, FULL, .1))
        self.assertAlmostEqual(arm(CUT)[2][2], 0)

    def test_translation_and_tensor(self):
        moved = Layout((-.31, .01, .40), BASE.tray_x)
        for state in (State(), State(45, (.3, .31, .04), .2, 2)):
            m, c, tensor = properties(BASE, state)
            _, cp, _ = properties(moved, state)
            np.testing.assert_allclose(m*(cp-c), BATTERY*(np.array(moved.battery)-BASE.battery))
            np.testing.assert_allclose(tensor, tensor.T, atol=1e-12)
            eigen = np.linalg.eigvalsh(tensor)
            self.assertGreater(eigen[0], 0)
            self.assertLess(eigen[-1], eigen[0]+eigen[1])
            # Independent inertia calculation about the ground origin using cross matrices.
            def shift(p):
                x, y, z = p
                cross = np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
                return cross.T @ cross
            origin = sum(t+w*shift(p) for _, w, p, t in elements(BASE, state))
            np.testing.assert_allclose(origin - m*shift(c), tensor, atol=1e-12)

    def test_support_balance(self):
        for case in CASES:
            m, c, _ = properties(self.design, case.state)
            normal, cop, margins, loads = balance(m, c, case)
            self.assertAlmostEqual(sum(loads), normal)
            np.testing.assert_allclose((loads @ CORNERS)*[X,Y], cop*normal, atol=1e-12)
            self.assertAlmostEqual(margins[1], 2*X*sum(loads[:2]))
            self.assertAlmostEqual(margins[2], 2*Y*sum(loads[1::2]))
            self.assertTrue(np.all(loads > 0))

    def test_tip_boundaries(self):
        up, down = limits(self.design)
        m, c, _ = properties(self.design, State(CUT))
        for f, edge in ((up, 1), (-down, 0)):
            self.assertAlmostEqual(balance(m, c, Case("cut", State(CUT), reaction=f))[2][edge], 0)
        self.assertTrue(20 < up < 30)
        m, c, _ = properties(self.design, State())
        angle = tipping_angles(c)[0]
        self.assertAlmostEqual(balance(m, c, Case("tip", State(), angle))[2][0], 0)

    def test_grid_against_direct_recomputation(self):
        self.assertTrue(feasible(self.design))
        self.assertTrue(feasible(BASE))
        self.assertFalse(feasible(Layout((0.,0.,.38), .02)))
        self.assertFalse(feasible(Layout((.40,0.,.38), .02)))
        self.assertGreater(self.best[1], self.base[1])
        self.assertGreater(self.best[2], 0)
        self.assertLess(self.other[0].battery[0], 0)
        self.assertGreater(self.design.battery[0], 0)
        for design, worst, lightest in (self.best, self.base):
            direct = [balance(*properties(design, s.state)[:2], s) for s in self.scenarios]
            self.assertAlmostEqual(min(v[2].min() for v in direct), worst)
            self.assertAlmostEqual(min(v[3].min() for v in direct), lightest)


if __name__ == "__main__":
    unittest.main()
