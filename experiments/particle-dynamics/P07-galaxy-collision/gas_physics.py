"""Gas-rich P07. All masses remain live after conversion to stellar populations."""
import numpy as np
import warp as wp

from dynamics import CASES, COMPONENTS, DT, EPS, G, MD, ND, RD, Solver, advance, galaxy, initial
from tracers import LIVE

NG = 8192
FRACTION = 0.20
MASS = MD*FRACTION/NG
H = 0.42
CS = 0.016
FLOOR = G*(3*H)**2/(2*np.pi)
NORM = 21/(16*np.pi*H**3)
THRESHOLD = 3.46e7
EFF = 0.01
SEED = 1707
SUBSTEPS = 4
VEC = wp.array(dtype=wp.vec3)
SCALAR = wp.array(dtype=float)


def setup(single=None, samples=0, *, factor=1, gas_count=NG,
          components=COMPONENTS, fraction=FRACTION):
    """Replace part of each disk with a thin, nearly circular gas disk."""
    sides = 2 if single is None else 1
    # Sample the gas separately from the massive stellar particles.
    if components!=COMPONENTS or fraction!=FRACTION:
        if single is None or samples:
            raise ValueError("Custom disks are initialized separately")
        p, v, m = galaxy(CASES[0],single,factor,gas_count,components)
    else:
        p, v, m = initial(CASES[0], single, factor=factor, tracers=gas_count)
    live, disk = LIVE*factor, ND*factor
    gas_x, gas_v = [], []
    for a, b, w in zip(np.split(p, sides), np.split(v, sides), np.split(m, sides)):
        origin, bulk = (np.average(z, weights=w, axis=0) for z in (a,b))
        x, u = a[live:]-origin, b[live:]-bulk
        r = np.linalg.norm(x[:, :2], axis=1)
        tang = np.c_[-x[:,1]/r, x[:,0]/r, np.zeros_like(r)]
        # Infer circular support from the same ring model and asymmetric drift.
        bins = np.linspace(0.,5*RD,46)
        j = np.minimum(np.searchsorted(bins, r)-1, len(bins)-2)
        speed = (u*tang).sum(1)
        mean = np.bincount(j, weights=speed)/np.bincount(j)
        dispersion = np.bincount(j, weights=(speed-mean[j])**2)/np.bincount(j)
        centers = (bins[:-1]+bins[1:])/2
        vc = np.sqrt(np.maximum(0., mean**2 + 2*dispersion*(2*centers/RD-0.5)))
        x[:, 2] *= 0.48
        u = tang*np.interp(r, centers, vc)[:, None]
        # Match the removed stellar mass's centre and net momentum exactly.
        gas_x.append(x-x.mean(0)+a[:disk].mean(0))
        gas_v.append(u-u.mean(0)+b[:disk].mean(0))
        w[:disk] *= 1-fraction
    state = (np.vstack([*gas_x,p[m>0]]), np.vstack([*gas_v,v[m>0]]),
             np.r_[np.full(sides*gas_count, components[0]*fraction/gas_count),m[m>0]])
    if not samples:
        return state
    if factor!=1 or gas_count!=NG:
        raise ValueError("Passive light replay requires the original disk sampling")
    # A separate draw avoids reusing the gas positions as old light sources.
    x, u, mass = initial(CASES[0], single, tracers=samples+NG)
    result = [a[mass==0].reshape(sides,-1,3)[:, NG:].reshape(-1,3) for a in (x,u)]
    return state, result


@wp.kernel
def density(grid: wp.uint64, x: VEC, born: SCALAR, rho: SCALAR):
    i = wp.tid()
    rho[i] = 0.
    if born[i] < 0.:
        total = float(0.)
        for j in wp.hash_grid_query(grid, x[i], 2.*H):
            if born[j] < 0.:
                q = wp.length(x[i]-x[j])/H
                s = wp.max(0., 1.-0.5*q)
                total += s*s*s*s*(1.+2.*q)
        rho[i] = total*(MASS*NORM)


@wp.kernel
def hydro(grid: wp.uint64, x: VEC, u: VEC, rho: SCALAR, a: VEC, heat: SCALAR,
          cross: SCALAR, split: int, dt: float, visc: float):
    i = wp.tid()
    acc = wp.vec3(0.)
    ri = rho[i]
    work = float(0.)
    inter = float(0.)
    if ri > 0.:
        for j in wp.hash_grid_query(grid, x[i], 2.*H):
            dx = x[i]-x[j]
            r2 = wp.dot(dx, dx)
            rj = rho[j]
            if rj > 0. and r2 < 4.*H*H and i != j:
                s = 1.-wp.sqrt(r2)/(2.*H)
                grad = dx*(-5.*NORM/(H*H)*s*s*s)
                du = u[i]-u[j]
                mu = wp.min(0., wp.dot(dx, du))*H/(r2 + 0.01*H*H)
                c = wp.sqrt(CS*CS+FLOOR*(ri+rj))
                pi = visc*(2.*mu-c)*mu*2./(ri+rj)
                pressure = CS*CS*(1./ri+1./rj)+2.*FLOOR
                acc -= grad*(MASS*(pressure+pi))
                loss = 0.5*dt*MASS*pi*wp.dot(du, grad)
                work += loss
                if (i < split) != (j < split):
                    inter += loss
    a[i] = acc
    heat[i] += work
    cross[i] += inter


@wp.kernel
def convert(rho: SCALAR, born: SCALAR, clock: SCALAR, time: float, dt: float):
    i = wp.tid()
    if born[i] < 0. and rho[i] >= THRESHOLD:
        inv_tff = wp.sqrt(32.*G*rho[i]/(3.*wp.pi))
        clock[i] -= EFF*dt*inv_tff
        if clock[i] <= 0.:
            born[i] = time


class GasRun:
    def __init__(self, device, single=None):
        self.sim = Solver(setup(single), device, EPS)
        self.n = NG if single is not None else 2*NG
        self.device = device
        self.grid = wp.HashGrid(64,64,32,device=device)
        self.x, self.u = self.sim.p[:self.n], self.sim.v[:self.n]
        self.a = wp.empty(self.n, dtype=wp.vec3, device=device)
        self.rho, self.heat, self.cross = [wp.zeros(self.n, dtype=float, device=device)
                                          for _ in range(3)]
        self.born = wp.full(self.n, -1., dtype=float, device=device)
        clocks = np.random.default_rng(SEED).exponential(size=2*NG)
        self.clock = wp.array(clocks[-NG:] if single==1 else clocks[:self.n],
                              dtype=float, device=device)
        self.update_density()

    def update_density(self):
        self.grid.build(self.x, 2*H)
        wp.launch(density, self.n, [self.grid.id,self.x,self.born,self.rho],device=self.device)

    def step(self, time, substeps=SUBSTEPS, visc=1.):
        sim = self.sim
        wp.launch(advance,sim.n,[sim.p,sim.v,sim.a,DT/2,0.],device=self.device)
        dt = DT/substeps
        for _ in range(substeps):
            wp.launch(hydro,self.n,[self.grid.id,self.x,self.u,self.rho,self.a,
                      self.heat,self.cross,NG,dt,visc],device=self.device)
            wp.launch(advance,self.n,[self.x,self.u,self.a,dt,dt],device=self.device)
            self.update_density()
        wp.launch(convert,self.n,[self.rho,self.born,self.clock,time,DT],device=self.device)
        self.update_density()
        wp.launch(advance,sim.n-self.n,[sim.p[self.n:],sim.v[self.n:],sim.a[self.n:],0.,DT],
                  device=self.device)
        sim.force()
        wp.launch(advance,sim.n,[sim.p,sim.v,sim.a,DT/2,0.],device=self.device)
