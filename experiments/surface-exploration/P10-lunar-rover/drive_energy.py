"""Estimate pack-side electrical input from P10-SR drive targets and measured motion.

The telemetry records degrees in the parent-link frame. The two constant joint
biases cancel between target and observation. All channels use angular force drives.
"""
from dataclasses import dataclass

import numpy as np
import sizing as spec
from finger_tools import DRIVES
import sr_model as sr


HZ = 120
DRIVER_EFF = .90


@dataclass(frozen=True)
class Motor:
    kt: float       # N m per A
    kv: float       # rpm per V
    resistance: float
    no_load: float  # A
    volts: float
    reduction: float
    efficiency: float


MAIN = Motor(spec.KT,spec.KV,spec.RESISTANCE,spec.I0,24.,spec.RATIO,spec.EFF)
SHOULDER = Motor(spec.KT,spec.KV,spec.RESISTANCE,spec.I0,24.,
                 spec.RATIO*spec.FINAL_RATIO,spec.EFF*spec.FINAL_EFF)
# DCX 12 L / GPX 12 reference only. The USD moving masses remain unchanged.
AUX = Motor(.00644,1480.,3.68,.0172,6.,83.,.60)


def names(tool):
    return (*sr.WHEELS,"shoulder","wrist",*(d.name for d in DRIVES[tool]))


def channels(tool):
    """Return paths, Kp (N m/deg), Kd (N m s/deg) and saturation torques."""
    return [(sr.ROOT+"/Axle"+w,0.,.5,sr.WHEEL_LIMIT) for w in sr.WHEELS]+[
        (sr.SHOULDER_J,12.,.8,sr.SHOULDER_LIMIT),(sr.WRIST_J,2.,.023,sr.WRIST_LIMIT),
        *((d.joint,.25,.004,d.effort) for d in DRIVES[tool])]


def validate_drives(stage,tool):
    from pxr import UsdPhysics
    for path,kp,kd,limit in channels(tool):
        prim = stage.GetPrimAtPath(path)
        api = UsdPhysics.DriveAPI.Get(prim,"angular")
        settings = [api.GetStiffnessAttr().Get(),api.GetDampingAttr().Get(),api.GetMaxForceAttr().Get()]
        if (api.GetTypeAttr().Get()!="force" or UsdPhysics.RevoluteJoint(prim).GetAxisAttr().Get()!="Y"
                or not np.allclose(settings,[kp,kd,limit],rtol=1e-6,atol=1e-9)):
            raise ValueError(f"Drive model disagrees with USD at {path}")


def drive_state(tool,data):
    """Reconstruct bounded implicit drive torque using end-of-step angles and rates."""
    links = DRIVES[tool]
    if data.ndim!=2 or data.shape[1]!=9+2*len(links) or len(data)==0 or not np.isfinite(data).all():
        raise ValueError("Missing or invalid angular telemetry")
    observed = np.column_stack((data[:,1:5],data[:,6::2]))
    initial = [0.]*6+[d.opened for d in links]
    q = np.unwrap(np.vstack((initial,observed)),period=360.,axis=0)
    speed = np.diff(q,axis=0)*HZ
    qerr = np.zeros_like(speed)
    qerr[:,4:] = (data[:,5::2]-q[1:,4:]+180.)%360.-180.
    verr = -speed
    verr[:,:4] += data[:,0:1]
    kp,kd,limit = np.array([c[1:] for c in channels(tool)]).T
    tau = np.clip(kp*qerr+kd*verr,-limit,limit)
    return tau,np.deg2rad(speed)


def electrical(torque,omega,motors):
    """Non-regenerative screening model. Holding torque still produces copper loss."""
    n,eff,kt,kv,r,i0,volts = np.array([(m.reduction,m.efficiency,m.kt,m.kv,
                                        m.resistance,m.no_load,m.volts) for m in motors]).T
    current = abs(torque)/(n*eff*kt)
    emf = abs(omega)*n*30/(np.pi*kv)
    # Budget no-load current whenever moving, with a smooth transition near zero.
    # At rest only the applied holding torque consumes winding power.
    drag = i0*np.minimum(1.,abs(omega)*n*30/np.pi/60.)
    amps = current+drag
    watts = (amps**2*r+emf*(drag+np.where(torque*omega>0,current,0.)))/DRIVER_EFF
    headroom = volts-(emf+amps*r)
    return watts,headroom


def signals(tool,data,aux=AUX):
    tau,omega = drive_state(tool,data)
    motors = [MAIN]*4+[SHOULDER,MAIN]+[aux]*len(DRIVES[tool])
    watts,margin = electrical(tau,omega,motors)
    if not np.isfinite(watts).all() or (watts<0).any():
        raise ValueError("Invalid power")
    return tau,omega,watts,margin


def budget(tool,data):
    from dataclasses import replace
    tau,omega,power,margin = signals(tool,data)
    total = power.sum(axis=1)
    energy = power.sum(axis=0)/HZ
    tool_power = power[:,6:].sum(axis=1)
    mech = np.maximum(tau*omega,0.)
    row = dict(mean_W=total.mean(),peak_W=total.max(),energy_J=energy.sum(),
               wheel_J=energy[:4].sum(),shoulder_J=energy[4],wrist_J=energy[5],
               tool_J=energy[6:].sum(),tool_mean_W=tool_power.mean(),
               tool_peak_W=tool_power.max(),positive_mechanical_J=mech.sum()/HZ,
               aux_voltage_flags=int((margin[:,6:]<0).any(axis=1).sum()),
               main_voltage_flags=int((margin[:,:6]<0).any(axis=1).sum()),
               aux_power_flags=int((abs(tau[:,6:]*omega[:,6:])>.65).any(axis=1).sum()))
    for efficiency in (.45,.75):
        ref = replace(AUX,efficiency=efficiency)
        other,_ = electrical(tau[:,6:],omega[:,6:],[ref]*len(DRIVES[tool]))
        row[f"energy_eta{int(100*efficiency)}_J"] = energy[:6].sum()+other.sum()/HZ
    return row
