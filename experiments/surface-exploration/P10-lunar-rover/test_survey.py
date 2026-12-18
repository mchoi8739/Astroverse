"""Pure unit tests for the paired sampling study. No Kit process is started."""
import unittest
import numpy as np

from drive_energy import AUX, DRIVER_EFF, HZ, budget, drive_state, electrical, validate_drives
import finger_tools as ft
from survey import SEEDS, TOOLS
from survey_report import matrix, paired, summarize, wilson


def steady(tool,steps=120):
    row = [0.]*9
    for link in ft.DRIVES[tool]:
        row.extend([link.opened]*2)
    return np.tile(row,(steps,1))


def trial(tool,seed,grams,energy):
    stopped = grams==0
    return dict(tool=tool,seed=seed,packing_sha256=str(seed),total_g=grams,
                soil_g=grams*.8,rock_g=grams*.2,status="overload" if stopped else "complete",
                steps=120 if stopped else 240,seconds=1 if stopped else 2,mixed=int(not stopped),
                empty=int(stopped),site_target=0,peak_W=5.,energy_J=energy,tool_J=energy/4,
                wheel_J=energy/4,shoulder_J=energy/4,wrist_J=energy/4,positive_mechanical_J=.1,
                aux_voltage_flags=0,main_voltage_flags=0,aux_power_flags=0,
                energy_eta45_J=energy*1.1,energy_eta75_J=energy*.9)


class SurveyTests(unittest.TestCase):
    def test_protocol_and_authored_drives(self):
        self.assertEqual(SEEDS,tuple(range(731,831)))
        self.assertEqual(TOOLS,("talon","sweep","hybrid"))
        for tool in TOOLS:
            validate_drives(ft.build(tool,731),tool)

    def test_rate_sign_and_angle_wrap(self):
        data = steady("talon",2)
        data[:,[5,6]] = [[179.99,179.99],[180.01,-179.99]]
        data[:,1] = [0.,-.01]
        torque,omega = drive_state("talon",data)
        self.assertAlmostEqual(omega[1,4],np.deg2rad(.02*HZ))
        self.assertAlmostEqual(torque[1,4],-.8*.02*HZ)
        self.assertAlmostEqual(torque[1,0],.5*.01*HZ)
        data[0,-1] = np.nan
        with self.assertRaises(ValueError):
            drive_state("talon",data)

    def test_static_hold_and_limits(self):
        data = steady("hybrid")
        self.assertAlmostEqual(budget("hybrid",data)["energy_J"],0.)
        data[:,9] = 0.
        data[:,11] = -4.
        tau,omega = drive_state("hybrid",data)
        np.testing.assert_allclose(tau[0,6:],[.115,.130])
        self.assertEqual(abs(omega).max(),0.)
        amps = np.array([.115,.130])/(AUX.reduction*AUX.efficiency*AUX.kt)
        expected = (amps**2).sum()*AUX.resistance/DRIVER_EFF
        result = budget("hybrid",data)
        self.assertAlmostEqual(result["energy_J"],expected)
        self.assertAlmostEqual(result["mean_W"],expected)
        self.assertAlmostEqual(result["tool_J"],result["energy_J"])
        self.assertGreater(result["energy_eta45_J"],expected)
        self.assertLess(result["energy_eta75_J"],expected)

    def test_no_regeneration(self):
        p,_ = electrical(np.array([[.1],[-.1]]),np.array([[2.],[2.]]),[AUX])
        self.assertGreater(p[0,0],p[1,0])
        self.assertGreater(p[1,0],0.)

    def test_paired_protocol(self):
        rows = [trial(t,s,s,1.) for t in TOOLS for s in (1,2)]
        matched = matrix(rows[::-1],(1,2))
        self.assertEqual([r["seed"] for r in matched["sweep"]],[1,2])
        for pair in paired(matched,draws=100):
            self.assertEqual([pair[k] for k in ("low","delta","high")],[0.]*3)
        for bad in (rows[:-1],rows+rows[:1],rows[:-1]+[dict(rows[-1],packing_sha256="mismatch")]):
            with self.assertRaises(ValueError):
                matrix(bad,(1,2))

    def test_failed_cut_energy_is_charged(self):
        r = summarize([trial("talon",1,0,1.),trial("talon",2,9.,5.)])
        self.assertEqual(r["mean_g"],4.5)
        self.assertEqual(r["completed_mean_g"],9.)
        self.assertEqual(r["empty_pct"],50.)
        self.assertEqual(r["overload_pct"],50.)
        self.assertEqual(r["J_per_attempt"],3.)
        self.assertEqual(r["motor_W"],2.)
        self.assertEqual(r["g_per_J"],1.5)
        self.assertEqual(r["mixed_fail_pct"],50.)
        self.assertEqual(r["overloads"],1)
        self.assertEqual(r["one_material"],0)

    def test_wilson_bounds(self):
        self.assertAlmostEqual(wilson(0,100)[1],.0369935,places=6)
        self.assertAlmostEqual(wilson(100,100)[0],.9630065,places=6)
        with self.assertRaises(ValueError):
            wilson(101,100)

    def test_reference_electrical_input(self):
        watts,_ = electrical(np.array([[.1]]),np.array([[2.]]),[AUX])
        amps = .1/(AUX.reduction*AUX.efficiency*AUX.kt)+AUX.no_load
        emf = 2.*AUX.reduction*30/(np.pi*AUX.kv)
        self.assertAlmostEqual(watts[0,0],amps*(amps*AUX.resistance+emf)/DRIVER_EFF)


if __name__=="__main__":
    unittest.main()
