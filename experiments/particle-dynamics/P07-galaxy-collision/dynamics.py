"""Collisionless gravity in kpc, Myr and solar masses."""
from dataclasses import dataclass

import numpy as np
import warp as wp

G = 1.3271244e20 * (365.25 * 86400 * 1e6)**2 / (3.085677581491367e19)**3
EPS = 0.36
DT = 0.5
DURATION = 1200
OUTER = 84.
RD, ZD = 3.6, 0.42
ND, NB, NH = 5120, 1024, 10240
MD, MB, MH = 4e10, 1e10, 2e11
COMPONENTS = MD, MB, MH
BULGE = (0.9, 9.)
SEED = 712


@dataclass(frozen=True)
class Case:
    name: str = "aligned"
    tilt: float = 0.
    ratio: float = 1.
    speed: float = 0.83
    peri: float = 8.
    halo: float = 12.


CASES = (Case(), Case("tilted", tilt=70), Case("minor", ratio=0.5),
         Case("fast", speed=1.), Case("wide", peri=15.), Case("extended", halo=20.))


def norm(v):
    return np.linalg.norm(v, axis=-1)


def enclosed(r, scale, edge):
    return np.minimum(1., (r / (r + scale) * (1 + scale / edge))**2)


def mass_inside(r, halo, components=COMPONENTS):
    md,mb,mh = components
    disk = 1 - np.exp(-r/RD) * (1 + r/RD)
    return (mh * enclosed(r, halo, 75.) + mb * enclosed(r, *BULGE)
            + md * np.minimum(disk / (1 - 6*np.exp(-5)), 1.))


def sphere(rng, n, scale, edge, halo, components=COMPONENTS):
    """Truncated Hernquist sampling and isotropic Jeans second moment."""
    u = np.sqrt(rng.random(n)) * edge / (edge + scale)
    r = scale * u / (1 - u)
    xyz = rng.normal(size=(n, 3))
    xyz *= (r / norm(xyz))[:, None]
    grid = np.geomspace(1e-5, edge, 4096)
    rho = 1 / (grid * (grid + scale)**3)
    f = rho * G * mass_inside(grid, halo, components) / grid**2
    bins = (f[:-1] + f[1:]) * np.diff(grid) / 2
    sigma2 = np.r_[np.cumsum(bins[::-1])[::-1], 0.] / rho
    vel = rng.normal(size=xyz.shape) * np.sqrt(np.interp(r, grid, sigma2))[:, None]
    return xyz, vel


def disk(rng, n, halo, components=COMPONENTS):
    md,mb,mh = components
    r = rng.gamma(2., RD, n)
    while np.any(mask := r > 5*RD):
        r[mask] = rng.gamma(2., RD, mask.sum())
    phi = rng.uniform(0, 2*np.pi, n)
    c, s = np.cos(phi), np.sin(phi)
    z = ZD * np.arctanh(rng.uniform(-1, 1, n))
    # Azimuthally averaged midplane force of softened exponential rings.
    grid = np.linspace(0, 5*RD, 250)
    rings = (np.arange(256) + 0.5) * (5*RD/256)
    weights = rings * np.exp(-rings/RD)
    cosines = np.cos((np.arange(128) + 0.5) * np.pi/128)
    x = rings[:, None] * cosines
    def radial(q):
        d2 = q*q + rings[:, None]**2 - 2*q*x + EPS**2 + ZD**2
        return np.average(((q-x) / d2**1.5).mean(1), weights=weights)
    acc = np.interp(r, grid, [radial(q) for q in grid])
    sph = mh * enclosed(r, halo, 75.) + mb * enclosed(r, *BULGE)
    vc2 = G * (md * r * acc + sph * r**2 / (r**2 + EPS**2)**1.5)
    sigma_z = np.sqrt(G * md * ZD / (2*RD**2) * np.exp(-r/RD))
    sigma_r = np.minimum(1.8*sigma_z, 0.4*np.sqrt(vc2))
    vr = rng.normal(size=n) * sigma_r
    stream = np.sqrt(np.maximum(0., vc2 + sigma_r**2 * (0.5 - 2*r/RD)))
    vt = stream + rng.normal(size=n)*sigma_r/np.sqrt(2)
    vz = rng.normal(size=n)*sigma_z
    return np.c_[r*c, r*s, z], np.c_[vr*c-vt*s, vr*s+vt*c, vz]


def galaxy(case, second, factor=1, tracers=0, components=COMPONENTS):
    md,mb,mh = components
    rng = np.random.default_rng(SEED + second)
    parts = [disk(rng, ND*factor, case.halo, components),
             sphere(rng, NB*factor, *BULGE, case.halo, components),
             sphere(rng, NH*factor, case.halo, 75., case.halo, components)]
    if tracers:
        parts.append(disk(np.random.default_rng(SEED+100+second), tracers, case.halo, components))
    mass = np.repeat([md/ND/factor, mb/NB/factor, mh/NH/factor, 0.],
                     [ND*factor, NB*factor, NH*factor, tracers])
    tilt = np.radians(case.tilt if second else 0)
    c, s = np.cos(tilt), np.sin(tilt)
    rot = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    ratio = case.ratio if second else 1.
    def centre(values):
        return (values - np.average(values, axis=0, weights=mass)) @ rot.T
    p, v = [centre(np.vstack(values)) for values in zip(*parts)]
    return p, v*np.sqrt(ratio), mass*ratio


def initial(case, single=None, factor=1, tracers=0):
    if single is not None:
        return galaxy(case, single, factor, tracers)
    a, b = (galaxy(case, i, factor, tracers) for i in (0, 1))
    total = a[2].sum() + b[2].sum()
    speed = case.speed * np.sqrt(2 * G * total / OUTER)
    tangential = np.sqrt(2 * G * total * case.peri) / OUTER
    offsets = ([OUTER, 0., 0.], [-np.sqrt(speed**2 - tangential**2), tangential, 0.])
    parts = []
    for i, delta in enumerate(offsets):
        parts.append(np.vstack((a[i] - b[2].sum()/total*np.array(delta),
                                b[i] + a[2].sum()/total*np.array(delta))))
    return *parts, np.r_[a[2], b[2]]


@wp.kernel
def field(p: wp.array(dtype=wp.vec3), sources: wp.array(dtype=wp.vec3),
          gm: wp.array(dtype=float), eps2: float, result: wp.array(dtype=wp.vec3),
          potential: wp.array(dtype=float)):
    i = wp.tid()
    a = wp.vec3(0.0)
    phi = float(0.)
    origin = p[i]
    for j in range(gm.shape[0]):
        d = sources[j] - origin
        inv = 1.0 / wp.sqrt(wp.dot(d, d) + eps2)
        w = gm[j] * inv
        a += d * (w * inv * inv)
        phi -= w
    result[i] = a
    potential[i] = phi


@wp.kernel
def advance(p: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3),
            a: wp.array(dtype=wp.vec3), kick: float, drift: float):
    i = wp.tid()
    v[i] = v[i] + kick * a[i]
    p[i] = p[i] + drift * v[i]


class Solver:
    """Kick-drift-kick with a shared, fixed time step."""
    def __init__(self, state, device, eps=EPS):
        p, v, self.mass = state
        self.device, self.eps = device, eps
        self.n = len(p)
        self.p = wp.array(p, dtype=wp.vec3, device=device)
        self.v = wp.array(v, dtype=wp.vec3, device=device)
        self.a = wp.empty_like(self.p)
        self.phi = wp.empty(self.n, dtype=float, device=device)
        self.gm = wp.array(G*self.mass, dtype=float, device=device)
        self.force()

    def force(self):
        wp.launch(field, self.n, [self.p, self.p, self.gm, self.eps**2,
                                  self.a, self.phi], device=self.device)

    def step(self, dt):
        wp.launch(advance, self.n, [self.p, self.v, self.a, dt/2, dt], device=self.device)
        self.force()
        wp.launch(advance, self.n, [self.p, self.v, self.a, dt/2, 0.], device=self.device)

    def invariants(self):
        p, v, m = self.p.numpy().astype(float), self.v.numpy().astype(float), self.mass
        phi = self.phi.numpy().astype(float) + G*m/self.eps
        energy = 0.5 * (m @ ((v*v).sum(1) + phi))
        angular = m @ np.cross(p, v)
        return energy, angular, np.average(p, axis=0, weights=m)
