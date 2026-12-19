"""Mission constraints and fail-closed checks. No Kit runtime needed."""
import unittest
import numpy as np
from pxr import Gf,UsdGeom,UsdPhysics
import regolith as reg
from field_feedback import flex,displaced
from field_route import bin_check,budget,mobility,overlap_offset
from field_site import FLOOR,SEEDS,STROKE,material,weigh
from field_transit import centre,inspect,stage_for
from field_trials import Factors


class Mission(unittest.TestCase):
    def setUp(self):
        mass = {"Soil0001":.2,"Rock0002":.05}
        self.row = dict(site="A",seed=SEEDS[0],mass_kg=mass,retained=list(mass),
                        verified=list(mass),physical_g=[200,50],traced_g=[200,50],
                        lock_ticks=360,lock_error_m=.0005)

    def test_lip_overlap_uses_distance_to_the_box(self):
        points = np.array([[.05,0,0],[.103,0,-.025],[.11,0,0]])
        np.testing.assert_allclose(overlap_offset(points),[0.,.005,.010])

    def test_bin_limits(self):
        bin_check("A",self.row)
        for changes in (dict(site="B"),dict(lock_error_m=.00051),dict(lock_ticks=359),
                        dict(verified=["Rock0002","Rock0002"]),dict(retained=["Rock0002"]),
                        dict(physical_g=[200,60])):
            with self.assertRaises(ValueError):
                bin_check("A",dict(self.row,**changes))

    def test_untraced_load_counts_toward_payload(self):
        s = self.row
        s["mass_kg"]["Soil0003"] = .09
        s["retained"].append("Soil0003")
        s["physical_g"] = weigh(s["retained"],s["mass_kg"])
        with self.assertRaisesRegex(ValueError,"over limit"):
            bin_check("A",s)

    def test_quantity_by_type(self):
        for soil,rock in ((.199,.08),(.25,.049)):
            mass = {"Soil0001":soil,"Rock0002":rock}
            grams = weigh(mass,mass)
            with self.assertRaisesRegex(ValueError,"below target"):
                bin_check("A",dict(self.row,mass_kg=mass,physical_g=grams,traced_g=grams))

    def test_closed_slot_identity(self):
        self.assertAlmostEqual((reg.RIM-FLOOR)*(2*reg.HALF)**2,.0005)
        self.assertGreater(STROKE,.047+reg.HALF)
        cargo = {"A_Soil0001":[None,.007,None,.004]}
        def sample(i):
            return Gf.Matrix4d(1.).SetTranslate(Gf.Vec3d(*centre(i),.04))
        inspect(cargo,lambda _:sample(0),Gf.Matrix4d(1.))
        with self.assertRaisesRegex(ValueError,"containment"):
            inspect(cargo,lambda _:sample(1),Gf.Matrix4d(1.))

    def test_vault_colliders(self):
        stage = stage_for({})
        self.assertTrue(stage.GetPrimAtPath("/World/Pad").IsA(UsdGeom.Plane))
        for s in "ABC":
            prefix = reg.CHASSIS+"/Vault"+s
            for name in ("Base","Cap","End0","End1","Side0","Side1"):
                self.assertTrue(stage.GetPrimAtPath(prefix+name).HasAPI(UsdPhysics.CollisionAPI))

    def test_bed(self):
        for seed in SEEDS:
            points = list(material(seed))
            self.assertEqual(points,list(material(seed)))
            self.assertTrue(any(row[4] for row in points))
            self.assertTrue(any(row[4] is None for row in points))

    def test_feedback_direction_and_compensation(self):
        a,v = flex(0.,0.,1.)
        self.assertGreater(a,0)
        motion = np.tile(np.eye(4),(4,1,1))
        motion[:2,3,0] = .65
        other = displaced(motion,a)
        self.assertGreater(other[0,3,2],0)
        np.testing.assert_allclose(other[:2,:3],motion[:2,:3])
        for _ in range(300):
            a,v = flex(a,v,0.)
        self.assertLess(abs(a),1.e-8)

    def test_factor_separation(self):
        commands = []
        for mode in ("fixed","boom","jaw","both"):
            controller = Factors(mode)
            controller.observe("CUT",12.)
            commands.append(controller.command("CUT",.99,-65.8))
        (a,b),(c,d),(e,f),(g,h) = commands
        self.assertEqual((a,b,c,f),(e,d,g,h))
        self.assertLess(a,c)
        self.assertGreater(b,f)

    def test_low_power_and_time(self):
        row = budget(1800,2700,2700)
        self.assertAlmostEqual(row["usable_Wh"],208.32)
        with self.assertRaisesRegex(ValueError,"margin"):
            budget(1800,2700,2700,capacity=180.)
        with self.assertRaisesRegex(ValueError,"Time"):
            budget(200,2701,60)

    def test_drive_sign_and_support(self):
        row = dict(lost_ticks=0,stow_error_deg=.2,max_cross_m=.01,rollback_m=.001,drift_m=.001,
                   up=dict(speed_m_s=.2,slip=.01,metre_s=5.),
                   down=dict(speed_m_s=-.2,slip=.01,metre_s=5.),brake_up_m=.4,brake_down_m=.4)
        mobility(row)
        for changes in (dict(lost_ticks=1),dict(down=row["up"]),dict(brake_up_m=.7)):
            with self.assertRaises(ValueError):
                mobility(dict(row,**changes))


if __name__=="__main__":
    unittest.main()
