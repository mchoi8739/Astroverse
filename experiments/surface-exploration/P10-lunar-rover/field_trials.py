"""Two-factor field experiment and immediate, zero-feed overload withdrawal."""
import json
import numpy as np

from finger_tools import closure
from sortie import ROOT, FRESH, LOSSES, MODES, TALON, save
from talon_control import Controller
from drive_energy import signals
from collect import HZ


def folder(seed):
    return ROOT/"controls"/str(seed)/"talon"


class Factors(Controller):
    def __init__(self,mode):
        super().__init__()
        if mode not in MODES:
            raise ValueError(mode)
        self.mode = mode

    def command(self,phase,t,boom):
        a,q = super().command(phase,t,boom)
        return (a if self.mode in ("boom","both") else boom,
                q if self.mode in ("jaw","both") else closure("talon",phase,t))


def run(app,capture,seed,mode):
    import collect
    from rover import set_motors
    from regolith import BIAS
    from wrist_clearance import WristGuard

    class Trial(capture):
        def bind(self,sim,rig,active,parts,radii):
            self.rig = rig
            self.loads = []
            super().bind(sim,rig,active,parts,radii)

        def observe(self,label,tick,force):
            self.loads.append(force)
            self.controller.observe(label,force)

        def withdraw(self):
            # The cutoff ends scoring immediately. Keep simulating the cost of
            # stopping feed, uncurling and leaving the bed with the same bodies.
            from sr_model import BUCKET
            set_motors(self.rig.stage,(0.,0.))
            a0 = -self.rows[-1][5]
            p0 = a0-self.rows[-1][7]
            q0 = self.active.goal
            guard = WristGuard(self.rig.stage)
            for i in range(4*HZ):
                u = min(1.,(i+1)/(3*HZ))
                a = a0+(-45.-a0)*u
                p = p0+(5.-p0)*u
                self.active.goal = q0*(1.-u)
                link = self.active.links[0]
                self.active.targets[0].Set(link.target(self.active.goal))
                self.rig.write(a,p-a+BIAS)
                self.sim.update_simulation(1/HZ,len(self.rows)/HZ)
                self.sim.update_transformations(False,False,False,False)
                self.sample(a,p,0.)
                self.active.measure("WITHDRAW")
                guard.check(self.cup.matrix*self.arm.matrix.GetInverse(),"WITHDRAW")
            return float(self.rig.poses[BUCKET].matrix.Transform((.100,0.,-.0275))[2])

        def finish(self,status,peak,phase,summary=None):
            steps = len(self.rows)
            z = self.withdraw() if status=="overload" else None
            data = np.array(self.rows)
            watts = signals("talon",data)[2].sum(axis=1)
            work = watts[:steps].sum()/HZ
            recovery = watts[steps:].sum()/HZ
            path = self.path/mode
            path.mkdir(exist_ok=True)
            np.save(path/"drives.npy",data)
            np.save(path/"load.npy",self.loads)
            save(path/"run.json",dict(**self.meta,status=status,mode=mode,phase=phase,peak_N=peak,
                 steps=steps,work_J=work,withdraw_J=recovery,withdraw_z=z,trace=summary))
            print("CONTROL_OK",seed,mode,status,steps,z,flush=True)

    trial = Trial(folder(seed))
    # collect.run binds after reading the controller.
    trial.controller = Factors(mode)
    collect.main(app,False,trial=trial.path,survey=trial)


def analyze():
    from survey_report import write
    rows = []
    for s in FRESH+LOSSES:
        for mode in MODES:
            previous = s in LOSSES and mode in ("fixed","both")
            if previous:
                path = TALON/("fixed" if mode=="fixed" else "adaptive")/str(s)/"talon"
            else:
                path = folder(s)/mode
            r = json.loads((path/"run.json").read_text())
            meta = json.loads((folder(s)/"input.json").read_text())
            if r["packing"]!=meta["packing"] or r["scene"]!=meta["scene"]:
                raise ValueError("Mismatched packing")
            d = np.load(path/"drives.npy")
            n = r["steps"]
            stop = r["status"]=="overload"
            if (not previous and (len(d)!=n+480*stop or
                    (stop and (r["withdraw_z"]<=.1 or np.any(d[n:,0]!=0))))):
                raise ValueError("Incomplete withdrawal")
            f = np.load(path/"contact.npy")[:,0] if previous else np.load(path/"load.npy")
            if len(f)!=n or f.max()!=r["peak_N"] or np.flatnonzero(f>15).tolist()!=([n-1] if stop else []):
                raise ValueError("Mismatch at the cutoff")
            tr = r["trace"]
            if not stop and (not tr or n!=7830 or tr["mechanism"]["steps"]!=n):
                raise ValueError("Invalid full cycle")
            soil,rock = (0.,0.) if stop else tr["verified_g"]
            watts = signals("talon",d)[2].sum(axis=1)
            flags = [len([p for p in tr[stage] if p.startswith("Rock")])
                     if tr else 0 for stage in ("touched","lifted","carried","over_bin","verified")]
            rows.append(dict(seed=s,cohort="fresh" if s in FRESH else "diagnostic",mode=mode,
                             soil_g=soil,rock_g=rock,stop=int(stop),mixed=int(soil>0 and rock>0),
                             peak_N=float(f.max()),motor_J=watts[:n].sum()/HZ,
                             withdrawal_J=watts[n:].sum()/HZ,rock_contact=flags[0],rock_lifted=flags[1],
                             rock_carried=flags[2],rock_above=flags[3],rock_verified=flags[4]))
    write("factors.csv",rows,root=ROOT)
    return rows
