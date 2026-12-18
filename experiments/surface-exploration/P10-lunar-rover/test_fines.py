"""Geometry, mass budget and bookkeeping checks for the granular replay."""
import unittest
import numpy as np

from fines import SEED
from fines_audit import inside, cup
from fines_bed import deposit, fixtures, poses, scatter
from finger_tools import build
from regolith import BIN_X, FLOOR, RIM, HALF, DUST_RHO, ROCK_RHO


class FineBed(unittest.TestCase):
    def test_mass_and_sizes(self):
        x,r,m,k = deposit()
        count = np.bincount(k)
        self.assertEqual(count.tolist(),[33638,300012,103])
        self.assertTrue((2*r[k==0]>=.00008).all() and (2*r[k==0]<=.00013).all())
        self.assertTrue((2*r[k==1]>=.00152).all() and (2*r[k==1]<=.002).all())
        self.assertGreater((x[:,2]-r).min(),0.)
        target = sum(4*np.pi*rad**3*DUST_RHO/3
                     for _,_,_,rad,size,_ in scatter(SEED) if not size)
        rock = sum(np.prod(size)*ROCK_RHO for _,_,_,_,size,_ in scatter(SEED) if size)
        self.assertLess(abs(m[k<2].sum()/target-1),.002)
        self.assertAlmostEqual(m[k==2].sum(),rock)
        self.assertTrue(np.all(np.diff((k==2).astype(int))>=0))
        self.assertTrue(np.all(k[-103:]==2))

    def test_talon_collision_geometry(self):
        tr,h,slope,offsets = fixtures(build("talon",SEED))
        self.assertEqual(offsets,[0,13,22,42,46])
        self.assertEqual(sum(slope>0),5)
        self.assertTrue(np.all(h>0))
        np.testing.assert_allclose(np.linalg.norm(tr[:,3:],axis=1),1.,atol=1.e-6)
        rot = np.array([[0.,1.,0.,0.],[-1.,0.,0.,0.],[0.,0.,1.,0.],[1.,2.,3.,1.]])
        np.testing.assert_allclose(poses(rot),[1,2,3,0,0,.5**.5,.5**.5],atol=1.e-6)

    def test_scope_and_full_containment(self):
        m = np.eye(4)
        m[3,:3] = [0.,0.,.42]
        x = np.array([[BIN_X,0,FLOOR+.001],[BIN_X,0,RIM],
                      [BIN_X,HALF-.0004,FLOOR+.009],[BIN_X,0,FLOOR-.0003]])
        np.testing.assert_array_equal(inside(x,m,np.full(4,.001)),[True,False,False,False])
        x = np.array([[.06,0,.42],[.101,0,.42],[.06,.056,.42],[.06,0,.39]])
        np.testing.assert_array_equal(cup(x,m),[True,False,False,False])


if __name__=="__main__":
    unittest.main()
