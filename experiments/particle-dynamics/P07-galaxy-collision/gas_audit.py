"""Check the saved gas run against its controls and the comparison movie data."""
import numpy as np

from gas_physics import MASS, NG


def audit(root):
    def read(tag, first=0, last=1200):
        data = np.genfromtxt(root/(tag+".csv"),names=True,delimiter=",")
        np.testing.assert_array_equal(data["myr"],np.arange(first,last+1))
        for name in data.dtype.names:
            np.testing.assert_equal(np.isfinite(data[name]).all(),True)
        return data

    pair = read("pair")
    refined = read("pair-refined",last=500)
    a,b = read("isolated-0"),read("isolated-1")
    for data,n in ((pair,2),(refined,2),(a,1),(b,1)):
        mass = data["new_stars_msun"]
        np.testing.assert_array_equal(data["gas_msun"]+mass,NG*n*MASS)
        np.testing.assert_array_equal(np.diff(mass),data["sfr_msun_yr"][1:]*1e6)
        if (np.diff(mass).min()<0 or data["angular_error"].max()>0.005
                or data["drift_kpc"].max()>0.03 or data["cross_loss"].min()<0
                or (data["cross_loss"].max()>0)!=(n==2)):
            raise ValueError("Mass, dissipation or orbit audit failed")
    births = np.load(root/"birth.npy")
    clouds = np.load(root/"clouds.npy",mmap_mode="r")
    counts = np.searchsorted(np.sort(births[births>=0]),pair["myr"],side="right")
    np.testing.assert_array_equal(counts*MASS,pair["new_stars_msun"])
    for t,frame in enumerate(clouds):
        np.testing.assert_array_equal(frame[:,0]>0,(births<0)|(births>t))
    np.testing.assert_allclose(clouds[:,:,1].sum(1,dtype=float)*MASS,pair["loss"],rtol=1e-6)
    transmission = read("transmission",250,849)
    for row in transmission:
        ages = row["myr"]-births
        young = (births>=0)&(ages>=0)&(ages<50)
        np.testing.assert_equal(young.sum(),row["young_populations"])
        if not all(0<row[c]<=1 for c in ("red","green","blue")):
            raise ValueError("Nonphysical transmission")
    ratio = pair["new_stars_msun"][-1]/(a["new_stars_msun"][-1]+b["new_stars_msun"][-1])
    print("Final pair / isolated mass",ratio)
    print("Refined / pair at 500 Myr",refined["new_stars_msun"][-1]/pair["new_stars_msun"][500])
    peak = np.convolve(pair["sfr_msun_yr"][1:],np.ones(50)/50,"valid")
    start = peak.argmax()
    print("Peak 50 Myr SFR",start,start+50,peak[start])
    print("First minimum, Myr",pair["separation_kpc"][:401].argmin())
    print("Transmission and young counts",transmission[[72,442]])


if __name__ == "__main__":
    from starburst import ROOT
    audit(ROOT)
