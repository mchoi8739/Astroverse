"""Check P10-SR physics, sizing boundaries and report reproducibility."""
import math
from pathlib import Path
import unittest

import sizing as s


class SizingTests(unittest.TestCase):
    def test_mass_and_return(self):
        dry, loaded, design = s.masses()
        self.assertAlmostEqual(dry, 39.23, places=2)
        self.assertAlmostEqual(loaded - dry, 1)
        self.assertAlmostEqual(design, 1.2 * dry + 1)
        self.assertEqual(len(s.parts()), 25)
        per_site = 2 * s.SCOOP_L * s.FILL * s.SAMPLE_DENSITY + 0.05
        self.assertGreaterEqual(per_site, 0.25)
        self.assertLessEqual(per_site * s.STATIONS, s.PAYLOAD)
        self.assertLessEqual(240 / s.SPEED, s.TRAVEL_H * 3600)

    def test_static_limit(self):
        # With no acceleration, no rolling loss and no slope, no drive torque is required.
        case = s.drive(40, grade=0, crr=0, accel=0, slip=0)
        self.assertEqual(case["motor"], 0)
        self.assertAlmostEqual(case["rpm"] * math.tau * s.RADIUS / 60, s.SPEED)
        with self.assertRaises(ValueError):
            s.drive(40, slip=1)

    def test_drive_and_traction(self):
        mass = s.masses()[2]
        case = s.drive(mass)
        self.assertAlmostEqual(case["force"], 25.61, places=2)
        self.assertAlmostEqual(case["wheel"] * 1.5, 2.357, places=3)
        self.assertLess(case["force"] * 1.5, case["traction"])
        self.assertLess(case["motor"] * 1.5, s.MOTOR_LIMIT)
        self.assertLess(case["rpm"] * s.RATIO, 8000)
        self.assertLess(case["watts"], s.DRIVE_W)
        loose = s.drive(mass, crr=0.22, mu=0.35)
        self.assertGreater(loose["force"], loose["traction"])

    def test_arm_limits(self):
        shoulder, wrist = s.sampler()
        self.assertAlmostEqual(shoulder - s.sampler(0)[0], 15.0)
        a = s.arm_drive(shoulder, 10, s.FINAL_RATIO)
        b = s.arm_drive(wrist, 20, 1)
        for torque, gear, rpm, current, _ in (a, b):
            self.assertLess(torque, 0.8 * s.MOTOR_LIMIT)
            self.assertLess(gear, 15)
            self.assertLess(current, 4.26)
            self.assertLess(rpm, 8000)
        self.assertLess(a[4] + b[4], s.ARM_W)
        self.assertGreater(s.arm_drive(s.sampler(30)[0], 10, s.FINAL_RATIO)[0], s.MOTOR_LIMIT)

    def test_energy(self):
        use, required, count = s.battery()
        self.assertAlmostEqual(use, 158.5)
        per_string = s.CELLS_SERIES * s.CELL_WH
        self.assertLess((count-1) * per_string, required)
        self.assertGreaterEqual(count * per_string * s.USABLE, use * 1.2)

    def test_report_is_current(self):
        self.assertEqual(Path(__file__).with_name("budgets.md").read_text(encoding="utf-8"), s.report())


if __name__ == "__main__":
    unittest.main()
