"""Controller bounds, causal replay and matched-packing regression tests."""
import unittest

import numpy as np

from finger_tools import closure
from talon_control import Controller, HZ, MAX_RELIEF
from talon_report import check_trace, comparison, PROGRAM
from talon_study import MODES, SEEDS, dest
from survey_report import paired
from test_survey import trial


class TalonTests(unittest.TestCase):
    def test_nominal_motion_without_load(self):
        c = Controller()
        self.assertEqual(len(PROGRAM),7830)
        for phase,t,boom,_,_ in PROGRAM:
            a,q = c.command(phase,t,boom)
            self.assertEqual(a,boom)
            self.assertAlmostEqual(q,closure("talon",phase,t))
            c.observe(phase,0.)

    def test_load_delay_slew_and_limits(self):
        c = Controller()
        self.assertEqual(c.command("CUT",.01,-65.8),(-65.8,0))
        c.observe("CUT",14.9)
        self.assertAlmostEqual(c.command("CUT",.02,0)[0],3/HZ)
        for i in range(120):
            c.observe("CUT",14.9)
            a,_ = c.command("CUT",(i+1)/120,0)
            self.assertLessEqual(a,MAX_RELIEF)
        self.assertAlmostEqual(c.relief,MAX_RELIEF)
        self.assertAlmostEqual(c.jaw,.4*.55)
        for i in range(54):
            c.observe("BRAKE",14.9)
            a,q = c.command("BRAKE",(i+1)/54,0)
            self.assertEqual(a,MAX_RELIEF)
        self.assertAlmostEqual(q,.55)
        for i in range(186):
            a,q = c.command("CURL",(i+1)/186,0)
            self.assertLessEqual(q,1.)
            self.assertAlmostEqual(a,MAX_RELIEF*(185-i)/186)
        self.assertEqual((a,q),(0.,1.))
        self.assertEqual(c.command("HOLD",.25,180),(180,.75))
        self.assertEqual(c.command("POUR",.25,180),(180,0.))
        for bad in (float("inf"),float("nan"),-1):
            with self.assertRaises(ValueError):
                c.observe("CUT",bad)

    def test_release_rate_and_contact_memory(self):
        c = Controller()
        c.observe("CUT",10.)
        for _ in range(HZ):
            last = c.relief
            c.command("CUT",.1,0.)
            self.assertGreaterEqual(c.relief-last,-.18/HZ-1e-12)
            c.observe("CUT",0.)
        self.assertLess(c.load,.1)
        self.assertGreater(c.relief,0.)

    def test_causal_replay_checks_terminal_trip(self):
        n = next(i for i,p in enumerate(PROGRAM) if p[0]=="CUT")+4
        run = dict(mode="adaptive",steps=n,phase="CUT",status="overload",peak_N=15.1)
        raw = np.zeros((n,3))
        raw[-4:,0] = (15.,1.,0.,15.1)
        d = np.zeros((n,11))
        d[:,9:11] = -48.
        c = Controller()
        for i,(phase,t,boom,pitch,speed) in enumerate(PROGRAM[:n]):
            a,_ = c.command(phase,t,boom)
            d[i,[0,5,7]] = speed,-a,a-pitch
            c.observe(phase,raw[i,0])
        result = check_trace("adaptive",run,d,raw)
        self.assertAlmostEqual(result["max_relief_deg"],3*3/HZ)
        raw[-3,0] = 15.01
        with self.assertRaisesRegex(ValueError,"cutoff"):
            check_trace("adaptive",run,d,raw)
        raw[-3,0] = 0.
        d[-1,7] += .001
        with self.assertRaisesRegex(ValueError,"commands"):
            check_trace("adaptive",run,d,raw)

    def test_paired_controls(self):
        groups = {mode:[dict(trial("talon",s,0 if i==0 and mode=="fixed" else 5,2),
                             mode=mode,scene_sha256=str(s),peak_N=10,max_relief_deg=0,max_claw_lag_pct=0)
                        for i,s in enumerate(SEEDS[:2])] for mode in MODES}
        self.assertEqual([c["delta_g"] for c in comparison(groups,SEEDS[:2])],[5,0])
        diffs = list(paired(dict(reversed(groups.items())),draws=40,include_stops=True))
        self.assertEqual(len(diffs),6)
        self.assertEqual(next(d["delta"] for d in diffs if d["metric"]=="overload_pct"),-50)
        for key in ("seed","packing_sha256","scene_sha256","mode"):
            row = groups["adaptive"][0]
            old,row[key] = row[key],"changed"
            with self.assertRaises(ValueError):
                list(comparison(groups,SEEDS[:2]))
            row[key] = old
        with self.assertRaises(ValueError):
            list(comparison(groups))
        with self.assertRaises(ValueError):
            dest("sweep",731)


if __name__=="__main__":
    unittest.main()
