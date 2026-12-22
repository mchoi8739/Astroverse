"""Adaptive gas with shock heating, optically thin cooling and stellar feedback."""
import numpy as np
import warp as wp

from dynamics import G
from tree import F, V

# Schure et al. (2009), table 2, log10 Lambda_hd from 4 through 8 in log10 T.
RATES = [-25.2890,-21.5972,-21.6595,-21.2693,-20.8281,-20.6815,-20.6896,
         -20.7089,-21.3767,-21.5740,-21.7073,-21.7877,-22.1537,-22.3587,
         -22.3342,-22.3780,-22.5353,-22.6208,-22.5945,-22.5287,-22.4543]
KPC = 3.08567758e21
MYR = 3.15576e13
MSUN = 1.98847e33
MP = 1.67262e-24
V2 = (KPC/MYR)**2
KELVIN = (2./3.)*0.61*MP*V2/1.380649e-16
COOL = (MSUN/KPC**3)/(1.4*MP)**2*MYR/V2
U0 = 1.e4/KELVIN
SN = 1.e49/MSUN/V2
HEAT = 10.**7.5/KELVIN
C2 = 21./(16.*np.pi)
LIMIT = 3.46e8
ETA = 1.24
DELAY = 8.
DECAY = 12.


@wp.func
def radiate(u: float, rho: float, dt: float, rates: F):
    # Integrate du/dt = -rho C Lambda(T) exactly on each power-law segment.
    temp = wp.max(1.e4,u*KELVIN)
    span = float(dt)
    k = wp.min(19,int(wp.floor(5.*(wp.log10(temp)-4.))))
    while k>=0 and span>0. and temp>1.e4:
        bottom = wp.pow(10.,4.+0.2*float(k))
        slope = 5.*(rates[k+1]-rates[k])
        scale = rho*COOL*KELVIN*wp.pow(10.,rates[k])/bottom
        exponent = 1.-slope
        initial = wp.pow(wp.max(1.,temp/bottom),exponent)
        needed = (initial-1.)/(exponent*scale)
        if span < needed:
            temp = bottom*wp.pow(initial-exponent*span*scale,1./exponent)
            break
        temp = bottom
        span -= needed
        k -= 1
    return wp.clamp(temp/KELVIN,U0,wp.max(u,U0))


@wp.func
def weight(q: float):
    s = wp.max(0.,1.-0.5*q)
    return s*s*s*s*(1.+2.*q)


@wp.kernel
def index_active(x: V,born: F,points: V,cell: float):
    i = wp.tid()
    if born[i]<0.:
        points[i] = x[i]
    else:
        # Distribute retired entries over the hash table instead of the dense core.
        # They are always rejected by the gas mask in each neighbour kernel.
        points[i] = cell*wp.vec3(float(i%192),float((i//192)%192),float(i//36864))


@wp.kernel
def estimate(grid: wp.uint64,x: V,born: F,h: F,m: float,rho: F):
    i = wp.hash_grid_point_id(grid,wp.tid())
    total = float(0.)
    if born[i]<0.:
        p = x[i]
        hi = h[i]
        for j in wp.hash_grid_query(grid,p,2.*hi):
            if born[j]<0.:
                d = x[j]-p
                d2 = wp.dot(d,d)
                if d2<4.*hi*hi:
                    total += weight(wp.sqrt(d2)/hi)
        total *= m*C2/(hi*hi*hi)
    rho[i] = total


@wp.kernel
def adapt(rho: F, h: F, m: float, hmin: float, hmax: float):
    i = wp.tid()
    if rho[i]>0.:
        target = wp.clamp(ETA*wp.cbrt(m/rho[i]),hmin,hmax)
        h[i] = 0.4*h[i]+0.6*target


@wp.kernel
def inject(grid: wp.uint64,x: V,born: F,begin: float,end: float,
           radius: float,eff: float,feedback: F,events: F,
           thermal: float,random: F,u: F,heated: F):
    i = wp.tid()
    t = born[i]
    if t>=0. and t+DELAY>begin and t+DELAY<=end:
        norm = float(0.)
        p = x[i]
        for j in wp.hash_grid_query(grid,p,radius):
            if born[j]<0.:
                norm += weight(2.*wp.length(p-x[j])/radius)
        if norm>0.:
            select = random[i]*HEAT < thermal*SN
            draw = norm*random[i+born.shape[0]]
            chosen = int(-1)
            for j in wp.hash_grid_query(grid,p,radius):
                if born[j]<0.:
                    w = weight(2.*wp.length(p-x[j])/radius)
                    if w>0.:
                        wp.atomic_add(feedback,j,eff*SN*w/norm)
                        if select and draw>=0.:
                            draw -= w
                            chosen = j
            if chosen>=0:
                wp.atomic_add(u,chosen,HEAT)
                heated[i] = 1.
            events[i] = 1.
        else:
            events[i] = -1.


@wp.kernel
def pressure(rho: F,h: F,u: F,feedback: F,pr: F,sound: F):
    i = wp.tid()
    if rho[i]>0.:
        thermal = (2./3.)*(u[i]+feedback[i])
        jeans = (G/(2.*wp.pi))*16.*h[i]*h[i]*rho[i]
        pr[i] = wp.max(thermal,jeans)/rho[i]
        sound[i] = wp.sqrt(wp.max(thermal*(5./3.),2.*jeans))


@wp.kernel
def interact(grid: wp.uint64,x: V,v: V,h: F,rho: F,pr: F,sound: F,
             mass: float,a: V,du: F,viscous: F,limit: F):
    # Evaluate the h_i half of each pair and apply the opposite impulse to j.
    i = wp.hash_grid_point_id(grid,wp.tid())
    if rho[i]<=0.:
        return
    p = x[i]
    vel = v[i]
    hi = h[i]
    ri = rho[i]
    pi = pr[i]
    ci = sound[i]
    h2 = hi*hi
    coeff = 5.*C2*mass/(h2*h2*hi)
    dv = wp.vec3(0.)
    work = float(0.)
    diss = float(0.)
    signal = 2.*ci
    for j in wp.hash_grid_query(grid,p,2.*hi):
        d = p-x[j]
        r2 = wp.dot(d,d)
        if r2>0. and r2<4.*h2 and rho[j]>0.:
            r = wp.sqrt(r2)
            s = 1.-0.5*r/hi
            w = coeff*s*s*s
            radial = wp.dot(d,vel-v[j])
            mu = wp.min(radial,0.)*hi/(r2+0.01*h2)
            c = 0.5*(ci+sound[j])
            signal = wp.max(signal,2.*c-3.*wp.min(0.,radial/r))
            visc = (2.*mu-c)*mu/(ri+rho[j])
            impulse = d*(w*(pi+visc))
            dv += impulse
            wp.atomic_sub(a,j,impulse)
            work -= w*radial*(pi+visc)
            diss -= w*radial*visc
    wp.atomic_add(a,i,dv)
    du[i] = work
    viscous[i] = diss
    wp.atomic_max(limit,0,signal/hi)


@wp.kernel
def evolve(x: V,v: V,a: V,u: F,du: F,feedback: F,rho: F,dust: F,
           viscous: F,shock: F,cooled: F,rates: F,dt: float,compatible: bool):
    i = wp.tid()
    if rho[i]>0.:
        dv = a[i]*dt
        v[i] += dv
        # Pair work cancels v.dot(dv). Include the finite kick's quadratic
        # term before applying the temperature floor and radiative losses.
        correction = .5*wp.dot(dv,dv) if compatible else 0.
        heat = wp.max(U0,u[i]+dt*du[i]-correction)
        after = radiate(heat,rho[i],dt,rates)
        cooled[i] += heat-after
        u[i] = after
        shock[i] += dt*viscous[i]
        # Dust abundance relative to the initial Milky Way normalization.
        nh = rho[i]/3.46e7
        growth = wp.min(1.,nh/100.)/20.
        destroy = (wp.min(1.,feedback[i]/0.02)/4.
                   + wp.min(1.,viscous[i]/0.003)/5.
                   + wp.min(1.,wp.max(0.,heat*KELVIN-1.e6)/1.e6)/2.)
        rate = growth+destroy
        goal = growth/wp.max(rate,1.e-12)
        dust[i] = wp.clamp(goal+(dust[i]-goal)*wp.exp(-dt*rate),0.,1.)
        feedback[i] *= wp.exp(-dt/DECAY)
    x[i] += v[i]*dt


@wp.kernel
def formation(rho: F, u: F, feedback: F, born: F, clock: F, t: float, dt: float):
    i = wp.tid()
    if born[i]<0. and rho[i]>=LIMIT and u[i]*KELVIN<=2.e4 and feedback[i]<0.002:
        clock[i] -= 0.01*dt*wp.sqrt(32.*G*rho[i]/(3.*wp.pi))
        if clock[i]<=0.:
            born[i] = t
            rho[i] = 0.


class Plasma:
    def __init__(self,x,v,mass,eps,clocks,eff=0.1,thermal=0.,second=False,compatible=True,
                 random_offset=None):
        self.device,self.n,self.x,self.v = x.device,len(x),x,v
        self.compatible = compatible
        self.mass,self.eps,self.eff = mass,eps,eff
        self.thermal = thermal
        self.grid = wp.HashGrid(192,192,64,device=self.device)
        self.points = wp.empty_like(x)
        self.hmin,self.hmax = 0.5*eps,4.*eps
        self.cell = (1.6 if self.n>=65536 else 2.4)*eps
        def full(value):
            return wp.full(self.n,float(value),dtype=float,device=self.device)
        self.born,self.clock = full(-1),wp.array(clocks,dtype=float,device=self.device)
        self.feedback,self.events,self.shock,self.cooled = [full(0) for _ in range(4)]
        self.heated = full(0)
        offset = (self.n if second else 0) if random_offset is None else random_offset
        self.random = wp.array(np.random.default_rng(1708).random((offset+self.n,2))[
            offset:].T.copy().reshape(-1),
            dtype=float,device=self.device)
        self.u,self.dust,self.h,self.rho = full(U0),full(1.),full(1.6*eps),full(0)
        self.pr,self.sound,self.du,self.viscous = [full(0) for _ in range(4)]
        self.a = wp.empty_like(x)
        self.limit = wp.zeros(1,dtype=float,device=self.device)
        self.rates = wp.array(RATES,dtype=float,device=self.device)

    def launch(self,kernel,*args):
        wp.launch(kernel,self.n,list(args),device=self.device)

    def density(self,iterations=1):
        if self.n>=65536:
            self.launch(index_active,self.x,self.born,self.points,self.cell)
            self.grid.build(self.points,self.cell)
        else:
            self.grid.build(self.x,self.cell)
        for i in range(iterations):
            self.launch(estimate,self.grid.id,self.x,self.born,self.h,self.mass,self.rho)
            if i+1<iterations:
                self.launch(adapt,self.rho,self.h,self.mass,self.hmin,self.hmax)

    def step(self,time,dt,cfl=0.38):
        left = dt
        count = 0
        while left>1.e-7:
            self.density()
            if count==0:
                self.launch(inject,self.grid.id,self.x,self.born,time-dt,time,
                            3.*self.eps,self.eff,self.feedback,self.events,
                            self.thermal,self.random,self.u,self.heated)
            self.launch(pressure,self.rho,self.h,self.u,self.feedback,self.pr,self.sound)
            self.a.zero_()
            self.limit.zero_()
            self.launch(interact,self.grid.id,self.x,self.v,self.h,self.rho,self.pr,
                        self.sound,self.mass,self.a,self.du,self.viscous,self.limit)
            rate = float(self.limit.numpy()[0])
            if not np.isfinite(rate) or count>=512:
                raise ValueError(f"Invalid gas step {rate}, {count}")
            step = min(left,cfl/max(rate,1.e-6))
            self.launch(evolve,self.x,self.v,self.a,self.u,self.du,self.feedback,self.rho,
                        self.dust,self.viscous,self.shock,self.cooled,self.rates,step,self.compatible)
            self.launch(adapt,self.rho,self.h,self.mass,self.hmin,self.hmax)
            left -= step
            count += 1
        self.launch(formation,self.rho,self.u,self.feedback,self.born,self.clock,time+dt,dt)
        return count
