"""Causal Talon feedback. The independent raw-load trip stays in collect.run."""
import math

from finger_tools import closure

HZ = 120
DECAY = math.exp(-1/(.2*HZ))
MAX_RELIEF = 1.1


class Controller:
    """One instance per attempt. Never reads the seed, soil geometry or scoring data."""
    def __init__(self):
        self.load = self.relief = self.jaw = self.previous = 0.

    def observe(self,phase,force):
        if not math.isfinite(force) or force<0:
            raise ValueError("Invalid tool contact load")
        if phase in ("CUT","BRAKE"):
            self.load = max(force,self.load*DECAY)

    def command(self,phase,t,boom):
        """Next boom angle in degrees and claw target as a fraction of travel."""
        nominal = closure("talon",phase,t)
        if phase=="CUT":
            target = min(MAX_RELIEF,.13*max(0.,self.load-2.5))
            self.relief += max(-.18/HZ,min(3./HZ,target-self.relief))
        if phase in ("CUT","BRAKE"):
            # Preserve any delay through braking. Avoid driving the tip back into the bed.
            scale = max(.55,1.-.45*max(0.,self.load-5.)/7.)
            self.jaw += scale*(nominal-self.previous)
            boom += self.relief
        elif phase=="CURL":
            self.jaw = min(1.,self.jaw+1.5/HZ)
            boom += self.relief*(1.-t)
        else:
            self.jaw = nominal
        self.previous = nominal
        return boom,self.jaw
