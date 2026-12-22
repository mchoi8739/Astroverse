"""Independent force, energy and gas checks for the higher-resolution run."""
import unittest
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory

import numpy as np
import warp as wp

from galaxy import OUT
from campaign import FIELDS, checkpoint, restore
from plasma import COOL, HEAT, KELVIN, RATES, SN, U0, Plasma, radiate
from tree import Tree


@wp.kernel
def cooling_cases(x: wp.array(dtype=float), rates: wp.array(dtype=float),
                  dt: float, out: wp.array(dtype=float)):
    i = wp.tid()
    out[i] = radiate(x[i],1.e6,dt,rates)


class DeepChecks(unittest.TestCase):
    def test_resume_rebuilds_gravity_and_gas(self):
        with wp.ScopedDevice("cpu"), TemporaryDirectory() as folder:
            state = SimpleNamespace()
            state.p = wp.array([[-.04,0.,0.],[.04,0.,0.]],dtype=wp.vec3)
            state.v = wp.array([[.05,0.,0.],[-.05,0.,0.]],dtype=wp.vec3)
            state.gas = Plasma(state.p,state.v,1.e4,.1,[2.,2.],.1,.4)
            tree = Tree(2,"cpu")
            gm = wp.full(2,1.e-6,dtype=float)
            acc = wp.zeros_like(state.p)
            state.gravity = lambda: tree.force(state.p,gm,acc,.1,.55)
            state.gas.step(0.,.125)
            state.gravity()
            expected = acc.numpy().copy()
            path = Path(folder)/"sample.npz"
            checkpoint(state,path,1)
            state.gas.step(.125,.125)
            fields = [state.p,state.v]+[getattr(state.gas,k) for k in FIELDS]
            wanted = [a.numpy().copy() for a in fields]
            for a in fields+[acc]:
                a.zero_()
            self.assertEqual(restore(state,path),1)
            np.testing.assert_array_equal(expected,acc.numpy())
            state.gas.step(.125,.125)
            for a,b in zip(fields,wanted):
                np.testing.assert_allclose(a.numpy(),b,rtol=1.e-6)

    def test_converging_flow_dissipates(self):
        with wp.ScopedDevice("cpu"):
            x = wp.array([[-.04,0.,0.],[.04,0.,0.]],dtype=wp.vec3)
            v = wp.array([[.1,0.,0.],[-.1,0.,0.]],dtype=wp.vec3)
            gas = Plasma(x,v,1.e4,.1,[2.,2.])
            gas.step(0.,.001)
            self.assertTrue(np.all(gas.shock.numpy()>0))
            self.assertLess(v.numpy()[0,0],.1)
            np.testing.assert_allclose(v.numpy().sum(axis=0),0.,atol=1.e-7)
            before = .01+2.*U0
            after = .5*(v.numpy()**2).sum()+gas.u.numpy().sum()+gas.cooled.numpy().sum()
            self.assertLess(abs(float(after)-before)/before,1.e-4)

    def test_octants_and_duplicates(self):
        rng = np.random.default_rng(95)
        # Include coincident bodies and an empty upper half of the domain.
        p = rng.normal(0,0.5,(1500,3)).astype('f')
        p[:25] = [1.,2.,3.]
        p -= 10.
        gm = rng.uniform(.0001,.002,len(p)).astype('f')
        delta = p.astype(float)[None,:,:]-p.astype(float)[::25,None,:]
        exact = (delta * (gm/(np.sum(delta**2,axis=2)+.04)**1.5)[:,:,None]).sum(axis=1)
        for device in ["cpu"]+(["cuda:0"] if wp.is_cuda_available() else []):
            with self.subTest(device=device),wp.ScopedDevice(device):
                tree = Tree(len(p),device)
                pos = wp.array(p,dtype=wp.vec3)
                source = wp.array(gm,dtype=float)
                acc = wp.empty_like(pos)
                tree.force(pos,source,acc,.2,0.)
                np.testing.assert_allclose(acc.numpy()[::25],exact,atol=4e-6,rtol=1.e-5)
                tree.force(pos,source,acc,.2,.5)
                rel = np.linalg.norm(acc.numpy()[::25]-exact,axis=1)/np.linalg.norm(exact,axis=1)
                self.assertLess(np.percentile(rel,95),.005)

    def test_radiation(self):
        with wp.ScopedDevice("cpu"):
            u = wp.array([U0,1.e6/KELVIN,1.e7/KELVIN],dtype=float)
            result = wp.empty_like(u)
            rates = wp.array(RATES,dtype=float)
            wp.launch(cooling_cases,3,[u,rates,.001,result])
            initial = u.numpy()
            cooled = result.numpy()
            np.testing.assert_allclose(cooled[0],U0,rtol=1.e-6)
            self.assertTrue(np.all(cooled[1:]<initial[1:]))
            # Schure et al. table point at 10^6 Kelvin, small-step limit.
            estimate = .001*1.e6*COOL*10.**(-21.7073)
            self.assertAlmostEqual((initial[1]-cooled[1])/estimate,1.,delta=.01)
            wp.launch(cooling_cases,3,[u,rates,1.e6,result])
            np.testing.assert_allclose(result.numpy(),U0,rtol=1.e-5)

    def test_pressure_momentum_and_delay(self):
        with wp.ScopedDevice("cpu"):
            pos = wp.array([[0.,0.,0.],[-.05,0.,0.],[.08,0.,0.]],dtype=wp.vec3)
            vel = wp.zeros_like(pos)
            gas = Plasma(pos,vel,2.e4,.1,[2.,2.,2.])
            gas.born.assign(np.array([0.,-1.,-1.],dtype="f"))
            gas.h.assign(np.array([.15,.114,.19],dtype="f"))
            gas.step(7.75,.25)
            self.assertEqual(gas.events.numpy().sum(),0)
            gas.step(8.,.25)
            self.assertEqual(gas.events.numpy().sum(),1)
            self.assertAlmostEqual(gas.feedback.numpy().sum(),.1*SN*np.exp(-.25/12),places=6)
            gas.step(8.25,.25)
            self.assertAlmostEqual(gas.feedback.numpy().sum(),.1*SN*np.exp(-.50/12),places=6)
            np.testing.assert_allclose(vel.numpy().sum(axis=0),0.,atol=1.e-6)

    def test_delayed_pressure_expands_symmetric_gas(self):
        # Two gas parcels straddle a stellar population at the origin.
        # Changing only the pressure channel must accelerate both away from it.
        def radial_speed(efficiency):
            pos = wp.array([[0.,0.,0.],[-.04,0.,0.],[.04,0.,0.]],dtype=wp.vec3)
            vel = wp.zeros_like(pos)
            gas = Plasma(pos,vel,15258.7890625,.06,[1.,1.,1.],efficiency)
            gas.born.assign(np.array([0.,-1.,-1.],dtype="f"))
            gas.step(8.,.001)
            speed = vel.numpy()[:,0]
            self.assertAlmostEqual(float(speed[0]),0.,places=7)
            self.assertAlmostEqual(float(speed[1]+speed[2]),0.,places=7)
            return float(speed[2])

        with wp.ScopedDevice("cpu"):
            cold = radial_speed(0.)
            pressurized = radial_speed(.1)
            self.assertGreater(cold,0.)
            self.assertGreater(pressurized,cold)

    def test_stochastic_heating(self):
        with wp.ScopedDevice("cpu"):
            pos = wp.array([[0.,0.,0.],[.1,0.,0.]],dtype=wp.vec3)
            gas = Plasma(pos,wp.zeros_like(pos),1.e4,.1,[2.,2.],0.,.4)
            gas.born.assign(np.array([0.,-1.],dtype="f"))
            gas.random.zero_()
            gas.step(8.,.001)
            np.testing.assert_array_equal(gas.heated.numpy(),[1.,0.])
            self.assertAlmostEqual(float(gas.u.numpy()[1])/HEAT,1.,delta=.002)


if __name__ == "__main__":
    unittest.main()
