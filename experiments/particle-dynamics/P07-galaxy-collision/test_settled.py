"""Small regression tests for phase-space placement and state continuity."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from campaign import FIELDS
from dynamics import OUTER, ND, NB
from deep_film import luminous
from deep_layers import adaptive_widths
from gas_physics import setup
from settled import Sequence, offsets, rotate, stitch
from settled_film import isolated_frames, ISOLATION_WIDTH
from tracers import LIVE


class Placement(unittest.TestCase):
    def test_hot_support_uses_projected_neighbours_with_physical_floor_and_cap(self):
        p = np.array([[0.,0.],[1.,0.],[2.,0.],[20.,0.]])
        h = np.array([.2,.2,1.1,.2])
        np.testing.assert_allclose(adaptive_widths(p,h,2),[1.,.5,1.1,1.5])
        np.testing.assert_array_equal(h,[.2,.2,1.1,.2])
        np.testing.assert_array_equal(adaptive_widths(p[:1],h[:1]),h[:1])
        np.testing.assert_array_equal(adaptive_widths(p[:0],h[:0]),h[:0])
        np.testing.assert_allclose(adaptive_widths(p[:2],h[:2]),[.5,.5])

    def test_isolated_stellar_ids_keep_their_colors_at_launch(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            b = Sequence(root,500,True).companion()
            independent = []
            for side in (0,1):
                disk = root/f"disk-{side}"
                (disk/"frames").mkdir(parents=True)
                p = np.random.default_rng(side).normal(size=(ND+NB,3))
                np.savez(disk/"frames"/"0000.npz",stellar0=p)
                independent.append(luminous(disk,1,b,side))
            combined = luminous(root/"pair",1,b,epoch=500)
            np.testing.assert_array_equal(np.vstack(independent),combined)
            np.testing.assert_array_equal(independent[1][-NB:],independent[0][-NB:]*.5)

    def test_fixed_face_on_camera_includes_both_endpoints(self):
        class Lens:
            def load(self,t):
                self.loaded = t
            def draw(self,t,width,right,up):
                return self.loaded,t,width,right,up
        frames = list(isolated_frames(Lens(),501))
        self.assertEqual(len(frames),501)
        for t,row in enumerate(frames):
            self.assertEqual(row,(t,t,ISOLATION_WIDTH,(1.,0.,0.),(0.,1.,0.)))

    def test_compact_mass_and_orbit(self):
        seq = Sequence(Path("."),500,True)
        ng = 8192
        nb = 5*ng//8
        p,v,m = seq.initialize(1,factor=1,gas_count=ng)
        r0,u0,_ = setup(single=1,gas_count=nb,components=(2.e10,5.e9,1.5e11),fraction=.25)
        self.assertAlmostEqual(m.sum()/1.e9,175.)
        self.assertAlmostEqual(m[:nb].sum()/1.e9,5.)
        self.assertAlmostEqual(m[nb:nb+ND].sum()/1.e9,15.)
        np.testing.assert_allclose(p[1]-p[0],.8*(r0[1]-r0[0]))
        np.testing.assert_allclose(v[1]-v[0],(u0[1]-u0[0])/np.sqrt(.8))
        for data in (p,v):
            np.testing.assert_allclose(m@data/m.sum(),0.,atol=1.e-10)
        x,u,w = seq.initialize(None,factor=1,gas_count=ng)
        self.assertAlmostEqual(w.sum()/1.e9,425.)
        np.testing.assert_array_equal(m,np.r_[w[ng:ng+nb],w[ng+nb+LIVE:]])
        self.assertTrue(np.all(w[:ng+nb]==w[0]))
        bodies = np.array([250.e9,175.e9])
        orbit = offsets(bodies)
        np.testing.assert_allclose((bodies/bodies.sum())@orbit[:,0,:],0.,atol=1.e-12)
        np.testing.assert_allclose((bodies/bodies.sum())@orbit[:,1,:],0.,atol=1.e-12)
        self.assertAlmostEqual(orbit[1,0,0]-orbit[0,0,0],84.)
        speed = np.linalg.norm(orbit[1,1]-orbit[0,1])
        equal = offsets([250.e9]*2)
        self.assertAlmostEqual(speed/np.linalg.norm(equal[1,1]-equal[0,1]),np.sqrt(.85))

    def test_inclination_rotates_both_vectors_without_heating(self):
        disk = np.array([[1.,0.,0.],[0.,1.,0.]])
        p,v = rotate(disk.copy(),25.)
        self.assertAlmostEqual(np.linalg.norm(p),1.)
        self.assertAlmostEqual(np.linalg.norm(v),1.)
        spin = np.cross(p,v)
        self.assertAlmostEqual(np.degrees(np.arccos(spin[2])),25.)
        self.assertGreater(spin[2],0.)
        np.testing.assert_allclose(rotate(np.array([p,v]),-25.),disk,atol=1.e-14)

    def test_preserves_particle_order_phases_and_clocks(self):
        rng = np.random.default_rng(72)
        mass = np.array([1.,1.,1.,1.,2.,3.,2.,3.])
        expected = offsets([7.,7.])
        self.assertAlmostEqual(np.linalg.norm(expected[1,0]-expected[0,0]),OUTER)
        self.assertLess(expected[1,1,0],0.)
        np.testing.assert_allclose(expected.sum(axis=0),0.)
        with TemporaryDirectory() as folder:
            seq = Sequence(Path(folder),500)
            for i,path in enumerate(seq.inputs()):
                path.parent.mkdir()
                fields = {k:np.float32(rng.random(2)) for k in FIELDS}
                fields["born"] = np.array([498.+i,-1.],dtype="f")
                np.savez(path,t=500,p=rng.normal(size=(4,3)),v=rng.normal(size=(4,3)),**fields)
            out = stitch(seq.inputs(),mass,[2,2],500)
            with self.assertRaises(ValueError):
                stitch(seq.inputs(),mass,[2,2],400)
            for i,path in enumerate(seq.inputs()):
                ix = np.array([0,1,4,5])+2*i
                with np.load(path) as src:
                    for j,key in enumerate(("p","v")):
                        a = out[key][ix].astype(float)
                        np.testing.assert_allclose(np.diff(a,axis=0),np.diff(src[key],axis=0),
                                                   atol=5.e-6)
                        np.testing.assert_allclose(mass[ix]@a/7,expected[i,j],rtol=0,
                                                   atol=4.e-6 if key=="p" else 1.e-6)
                    for name in FIELDS:
                        np.testing.assert_array_equal(out[name][ix[:2]],src[name])

    def test_checkpoints_survive_replacement(self):
        with TemporaryDirectory() as base:
            folder = Path(base)
            seq = Sequence(folder,50)
            file = folder/"checkpoint.npz"
            np.savez(file,t=0)
            seq.archive(folder,file,0)
            replacement = folder/"other.npz"
            np.savez(replacement,t=50)
            replacement.replace(file)
            seq.archive(folder,file,50)
            for t in (0,50):
                with np.load(folder/"states"/f"{t:04d}.npz") as data:
                    self.assertEqual(int(data["t"]),t)
            with self.assertRaises(ValueError):
                seq.archive(folder,file,0)
