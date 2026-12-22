"""Analytic ring and mass checks for the P07 disk diagnostics."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from disk_modes import fourier
from isolation_plot import density_ratio
from mass_profile import profile, remnant_profile
from dynamics import ND, NB, NH


class DiskModes(unittest.TestCase):
    def test_final_radii_exclude_inherited_populations_and_gas(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root/"pair"
            (folder/"states").mkdir(parents=True)
            cfg = dict(single=None,model=[1,2,.06],epoch_myr=500,end=1200)
            (folder/"config.json").write_text(json.dumps(cfg))
            x = np.full((4+2*(ND+NB+NH),3),3.)
            x[1,2] += .05
            x[3,0] -= .35
            np.savez(folder/"states"/"1200.npz",p=x,born=[500.,501.,-1.,1700.])
            remnant_profile(root)
            np.testing.assert_allclose(np.load(folder/"new-star-radii-kpc.npy"),[.05,.35])
            with (folder/"new-star-profile.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(float(rows[0]["fraction"]),.5)
            self.assertEqual(float(rows[-1]["mass_msun"]),8.e9)

    def test_outer_bins_and_phase(self):
        points = np.array([[3.,0.,0.],[-3.,0.,0.],[0.,3.5,0.],[0.,-3.5,0.],[5.,0.,0.]])
        items = [(r,n,z) for r,m,n,z,_ in fourier(points,np.zeros(3),np.linspace(3.,5.,5))
                 if m==2]
        self.assertEqual(items,[(3.,2,1.),(3.5,2,-1.)])

    def test_flat_surface_density_has_no_arms(self):
        xy = np.indices((400,400)).reshape(2,-1).T*.1-19.95
        center = np.array([3.,-11.])
        r,contrast = density_ratio(xy+center,center)
        np.testing.assert_allclose(contrast[r<12.],1.,atol=1.e-12,rtol=0)

    def test_enclosed_mass_and_stellar_conversion(self):
        cfg = dict(single=1,model=[1,8,.06],
                   companion=dict(gas_mass_msun=5.e9,disk_msun=2.e10,
                                  halo_msun=1.5e11,bulge_msun=5.e9))
        p = np.zeros((5+ND+NB+NH,3))
        p[0,2] = 6.  # a gas parcel outside a 5 kpc sphere, inside a cylinder
        p[-NH//2:,0] = 7.
        born = np.array([-1.,-1.,-1.,2.,1.])
        inner,outer = profile(cfg,p,born,(5,np.inf))
        np.testing.assert_allclose(inner[1:7],[2.e9,2.e9,15.e9,5.e9,75.e9,24.e9])
        np.testing.assert_allclose(outer[1:7],[3.e9,2.e9,15.e9,5.e9,150.e9,25.e9])
        self.assertEqual(outer[-1],6.)

    def test_axisymmetry_and_repeated_pair(self):
        phi = np.arange(16)*2*np.pi/16
        ring = np.column_stack((3.5*np.cos(phi),3.5*np.sin(phi),np.ones_like(phi)))
        center = np.array([14.,4.,1.])
        result = list(fourier(ring+center,center))
        self.assertEqual(len(result),6)
        for r,m,n,z,power in result:
            self.assertEqual((r,n),(3.,16))
            self.assertLess(abs(z),1.e-12)
            self.assertAlmostEqual(power,-1./15.)
        two = ring[[1,9]*10]
        for r,m,n,z,power in fourier(two+center,center):
            self.assertAlmostEqual(abs(z),float(m%2==0))
            if m==2:
                self.assertAlmostEqual(power,1.)
                self.assertAlmostEqual(np.angle(z)/2,phi[1])
