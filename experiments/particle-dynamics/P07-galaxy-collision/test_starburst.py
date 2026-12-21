"""Small physical controls for gas dynamics, stellar conversion and dust."""
import unittest

import numpy as np
import warp as wp

from dynamics import CASES, G, initial
from gas_physics import CS, EFF, H, MASS, NG, NORM, THRESHOLD, convert, density, hydro, setup
from starburst import ROOT
from dust import CLOUD, RADIUS, extinction


class GasChecks(unittest.TestCase):
    def test_outputs_are_separate(self):
        self.assertEqual(ROOT.parts[-3:], ("out", "galaxy", "starburst"))

    def test_disk_partition(self):
        p,v,m = setup()
        x,u,w = initial(CASES[0])
        self.assertEqual(len(m),49152)
        self.assertAlmostEqual(m[:2*NG].sum(),1.6e10)
        self.assertEqual(m.sum(),w.sum())
        for a,b in ((p,x),(v,u)):
            np.testing.assert_allclose(m@a/m.sum(),w@b/w.sum(),atol=1.e-11)

    def test_colliding_clouds(self):
        for dev in ["cpu"] + (["cuda:0"] if wp.is_cuda_available() else []):
            with self.subTest(device=dev), wp.ScopedDevice(dev):
                x = wp.array([[-H/2,0,0],[H/2,0,0]],dtype=wp.vec3)
                born = wp.full(2,-1.,dtype=float)
                rho = wp.zeros(2,dtype=float)
                grid = wp.HashGrid(8,8,8)
                grid.build(x,2*H)
                wp.launch(density,2,[grid.id,x,born,rho])
                np.testing.assert_allclose(rho.numpy(),MASS*NORM*(1+3/16),rtol=1e-6)
                for sign in (1.,-1.):
                    u = wp.array([[CS*sign,0.,0.],[-CS*sign,0.,0.]],dtype=wp.vec3)
                    a = wp.empty_like(u)
                    heat = wp.zeros_like(rho)
                    cross = wp.zeros_like(rho)
                    wp.launch(hydro,2,[grid.id,x,u,rho,a,heat,cross,1,.125,1.])
                    np.testing.assert_allclose(a.numpy().sum(0),0.,atol=1e-7)
                    self.assertLess(a.numpy()[0,0],0.)
                    self.assertEqual(heat.numpy()[0]>0.,sign==1.)
                    np.testing.assert_array_equal(heat.numpy(),cross.numpy())

    def test_birth_threshold_and_clock(self):
        with wp.ScopedDevice("cpu"):
            rate = EFF*np.sqrt(32*G*THRESHOLD/(3*np.pi))
            rho = wp.array([THRESHOLD*.9,THRESHOLD,THRESHOLD,THRESHOLD],dtype=float)
            born = wp.array([-1.,-1.,-1.,1.],dtype=float)
            clock = wp.array([0.,rate*.4,rate*.6,0.],dtype=float)
            wp.launch(convert,4,[rho,born,clock,2.,.5])
            np.testing.assert_array_equal(born.numpy(),[-1.,2.,-1.,1.])

    def test_single_column(self):
        with wp.ScopedDevice("cpu"):
            xy = wp.zeros(1,dtype=wp.vec3)
            x = wp.array([[0.,0.,0.],[0.,0.,2.],[0.,0.,-2.],[1.,0.,-2.]],dtype=wp.vec3)
            grid = wp.HashGrid(8,8,8)
            grid.build(xy,RADIUS)
            white = wp.array(np.ones((4,3)),dtype=wp.vec3)
            color = wp.empty_like(x)
            tau = wp.empty(4,dtype=float)
            for abundance in (0.,1.):
                wp.launch(extinction,4,[grid.id,xy,x,wp.vec3(1.,0.,0.),wp.vec3(0.,1.,0.),
                          white,color,tau,abundance])
                target = np.array([.5,0.,1.,0.])*CLOUD*abundance
                np.testing.assert_allclose(tau.numpy(),target,atol=1.e-6)
                np.testing.assert_allclose(color.numpy(),np.exp(-target[:,None]*[.78,1.,1.33]),
                                           rtol=1.e-6)


if __name__ == "__main__":
    unittest.main()
