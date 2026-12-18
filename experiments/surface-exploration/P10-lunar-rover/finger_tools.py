"""Powered P10-SR end effectors. All dimensions in metres, hinge angles in degrees."""
from dataclasses import dataclass

import numpy as np
from pxr import Gf, UsdGeom, UsdPhysics, UsdShade

import regolith as reg
import sr_model as sr
from scoop_tools import S, section

TOOLS = ("talon", "weave", "zipper", "sweep")
ROOT = sr.OUT / "fingers"
HYBRID_ROOT = sr.OUT / "hybrid"
BRUSH_LENGTH = .095


@dataclass(frozen=True)
class Drive:
    name: str
    origin: tuple
    axis: str
    opened: float
    closed: float
    effort: float

    @property
    def body(self):
        return sr.ROOT + "/" + self.name

    @property
    def joint(self):
        return self.body+"Joint"

    @property
    def kind(self):
        return "linear" if self.axis=="Z" else "angular"

    def target(self, fraction):
        return self.opened + (self.closed-self.opened)*fraction


DRIVES = {
    "talon": (Drive("Claw", (.037,0,.035), "Y", -48.,0.,.115),),
    "weave": tuple(Drive(name, (.065,s*.049,.031), "X", -s*78.,0.,.062)
                   for name,s in (("HandL",1), ("HandR",-1))),
    "zipper": (Drive("Comb", (.091,0,.026), "Z", .047,0.,2.),),
    "sweep": (Drive("SweepArm", (.066,0,.042), "Y", -83.,5.,.130),),
    "hybrid": (Drive("HybridClaw", (.037,0,.035), "Y", -48.,0.,.115),
                 Drive("HybridBrush", (.061,0,.080), "Y", -44.,-4.,.130))
}


def hybrid_targets(phase, t, disable=None):
    """Return independent claw and brush targets on a fixed time schedule."""
    claw = brush = 0.
    if phase == "CUT":
        brush = max(0., (t-.89)/.11)
    elif phase == "BRAKE":
        claw, brush = t, 1.
    elif phase in ("CURL", "LIFT", "TRANSFER", "FOLD"):
        claw = brush = 1.
    elif phase == "HOLD":
        claw = max(0., 1.-t/.45)
        brush = min(1., (1.-t)/.55)
    if disable in ("talon", "both"):
        claw = 0.
    if disable in ("sweep", "both"):
        brush = 0.
    return claw, brush


def closure(name, phase, t):
    """Nominal closure from 0 (clear) to 1 (carrying). The drive can stall."""
    if phase == "CUT":
        start = .89 if name=="sweep" else .96
        return .4*max(0., (t-start)/(1-start))
    if phase == "BRAKE":
        return .4+.6*t
    if phase in ("CURL","LIFT","TRANSFER","FOLD"):
        return 1.
    if phase=="HOLD":
        return 1.-t
    return 0.


def fixed(stage, mat, name, center, size, color=sr.METAL):
    reg.box(stage, S+name, center, size, color, mat)


def lower_teeth(stage, mat, count, pitch, width):
    stage.RemovePrim(S+"Lip")
    for i in range(count):
        y = (i-(count-1)/2)*pitch
        section(stage,mat,f"Toe{i}",[(.080,-.0275),(.100,-.0275),(.100,-.026),
                                    (.080,-.0205)], y-width/2,y+width/2, sr.WHITE)


def pin(stage, parent, name, center, axis, length, radius):
    # Journal passes through its bearing. The revolute joint models that interface.
    rod = UsdGeom.Cylinder.Define(stage,parent+"/"+name)
    rod.CreateAxisAttr(axis)
    rod.CreateHeightAttr(length)
    rod.CreateRadiusAttr(radius)
    rod.AddTranslateOp().Set(center)
    rod.CreateDisplayColorAttr([sr.GOLD])


def moving_link(stage, mat, tool, spec, parts):
    body = UsdGeom.Xform.Define(stage,spec.body)
    origin = stage.GetPrimAtPath(sr.BUCKET).GetAttribute("xformOp:translate").Get()
    pos = origin + Gf.Vec3d(*spec.origin)
    rotation = Gf.Quatf(1)
    if spec.kind=="angular":
        axis = Gf.Vec3d.XAxis() if spec.axis=="X" else Gf.Vec3d.YAxis()
        rotation = Gf.Quatf(Gf.Rotation(axis,spec.opened).GetQuat())
    else:
        pos += Gf.Vec3d(0,0,spec.opened)
    body.AddTranslateOp().Set(pos)
    body.AddOrientOp().Set(rotation)
    UsdPhysics.RigidBodyAPI.Apply(body.GetPrim())
    # Equal 60 g moving budget across designs. Volume fractions weight the
    # rectangular components, including their parallel-axis contributions.
    items = []
    volume = sum(np.prod(size) for _,_,size in parts)
    for name,xyz,size in parts:
        reg.box(stage,spec.body+"/"+name,xyz,size,sr.GOLD,mat)
        mass = .060/len(DRIVES[tool])*np.prod(size)/volume
        d2 = np.square(size)
        items.append((name,mass,np.array(xyz),np.diag(d2.sum()-d2)*mass/12))
    sr.author_mass(body.GetPrim(), np.zeros(3), items)

    if spec.kind=="angular":
        joint = UsdPhysics.RevoluteJoint.Define(stage,spec.joint)
        stiffness, damping = .25, .004
    else:
        joint = UsdPhysics.PrismaticJoint.Define(stage,spec.joint)
        stiffness, damping = 1600., 15.
    joint.CreateBody0Rel().SetTargets([sr.BUCKET])
    joint.CreateBody1Rel().SetTargets([spec.body])
    joint.CreateLocalPos0Attr(Gf.Vec3f(*spec.origin))
    joint.CreateLocalPos1Attr((0,0,0))
    joint.CreateAxisAttr(spec.axis)
    joint.CreateLowerLimitAttr(min(spec.opened,spec.closed))
    joint.CreateUpperLimitAttr(max(spec.opened,spec.closed))
    joint.CreateCollisionEnabledAttr(True)
    drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(),spec.kind)
    drive.CreateTypeAttr("force")
    drive.CreateStiffnessAttr(stiffness)
    drive.CreateDampingAttr(damping)
    drive.CreateTargetPositionAttr(spec.opened)
    drive.CreateTargetVelocityAttr(0.)
    drive.CreateMaxForceAttr(spec.effort)


def install(stage, tool):
    mat = UsdShade.Material.Get(stage,"/World/ScoopLiner")
    for spec in DRIVES[tool]:
        x,y,z = spec.origin
        parts = []
        if spec.axis=="Y":
            prefix = spec.name if tool=="hybrid" else ""
            for s,tag in ((-1,"R"),(1,"L")):
                fixed(stage,mat,prefix+"ArmMount"+tag,(x,s*.057,z/2),(.014,.006,z+.013))
                pin(stage,sr.BUCKET,prefix+"Pivot"+tag,(x,s*.057,z),"Y",.012,.008)
            pin(stage,spec.body,"Axle",(0,0,0),"Y",.118,.003)
            parts.append(("BandHub",(0,0,0),(.009,.098,.009)))
        if tool=="talon" or spec.name=="HybridClaw":
            lower_teeth(stage,mat,5,.022,.010)
            for i in range(4):
                lane = (i-1.5)*.022
                parts.extend([(f"Finger{i}",(.0275,lane,0),(.055,.007,.006)),
                              (f"BandTip{i}",(.055,lane,-.030),(.006,.007,.065))])
        elif spec.name=="HybridBrush":
            # A high shaft stays above the claw. Five paired rigid tips sweep
            # through its three gaps and two outer lanes if either motor stalls.
            for i in range(5):
                lane = (i-2)*.022
                parts.extend([(f"Strut{i}",(0,lane,-.038),(.006,.006,.076)),
                              (f"Pad{i}",(0,lane,-.076),(.007,.010,.005))])
                for k in (-1,1):
                    parts.append((f"Bristle{i}_{int(k>0)}",(0,lane+k*.0028,-BRUSH_LENGTH+.009),
                                  (.004,.004,.018)))
        elif tool=="zipper":
            lower_teeth(stage,mat,6,.018,.009)
            for s,tag in ((-1,"R"),(1,"L")):
                fixed(stage,mat,"Rail"+tag,(x,s*.056,.038),(.011,.007,.084))
                fixed(stage,mat,"Motor"+tag,(x,s*.056,.082),(.012,.010,.008),sr.GOLD)
            parts.append(("BandHeader",(0,0,0),(.009,.100,.007)))
            for i in range(5):
                lane = (i-2)*.018
                parts.extend([(f"BandTip{i}",(0,lane,-.02675),(.007,.005,.0535)),
                              (f"Cover{i}",(-.020,lane,0),(.040,.005,.005))])
        elif tool=="weave":
            sign = 1 if y>0 else -1
            for index,dx in enumerate((-.031,.031)):
                fixed(stage,mat,spec.name+f"Mount{index}",(x+dx,sign*.057,.020),
                      (.008,.006,.033))
                pin(stage,sr.BUCKET,spec.name+f"Pivot{index}",(x+dx,sign*.053,z),
                    "Y",.012,.005)
            pin(stage,spec.body,"Axle",(0,0,0),"X",.064,.002)
            parts.append(("BandSpine",(0,0,0),(.058,.005,.005)))
            for i in range(3):
                lane = -.025+.020*i+(.010 if sign<0 else 0.)
                parts.extend([(f"Finger{i}",(lane,-sign*.030,0),(.006,.060,.005)),
                              (f"BandTip{i}",(lane,-sign*.060,-.009),(.006,.005,.021))])
        elif tool=="sweep":
            for s,tag in ((-1,"R"),(1,"L")):
                parts.append(("Arm"+tag,(0,s*.044,-.021),(.006,.006,.042)))
            parts.append(("BandBroom",(0,0,-.041),(.009,.098,.007)))
            for i in range(12):
                parts.append((f"Bristle{i}",(0,(i-5.5)*.008,-.050),(.004,.006,.016)))
        moving_link(stage,mat,tool,spec,parts)
    layer = stage.GetRootLayer()
    layer.customLayerData = dict(layer.customLayerData,activeTool=tool)


def build(tool, seed):
    stage = reg.build(seed)
    install(stage,tool)
    return stage
