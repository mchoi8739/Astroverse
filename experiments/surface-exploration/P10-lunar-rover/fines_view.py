"""Render tracked, size-preserving grain instances in a measured Talon replay."""
import json
import subprocess

import numpy as np
from pxr import Gf, Usd, UsdGeom, UsdLux, UsdShade, Vt

from fines import BED, HERE, ISAAC, ROOT, SEED, SOURCE, bodies
from regolith import BIN_X, GRAINS

SHOTS = ((290,357,"Cut"),(357,460,"Rise"),(500,547,"Carry"),
         (873,933,"Open"),(933,967,"Pour"),(967,979,"Stream"),
         (979,1025,"Settle"),(1252,1304,"Sample"))
FRAMES = [i for a,b,_ in SHOTS for i in range(a,b)]
VIDEO = ROOT/"P10-SR-Fine-Regolith.mp4"


def instances(stage,name,indices,data,pts,frames):
    from lunar_ground import mesh,stone
    from lunar_look import bind
    rng = np.random.default_rng(338)
    path = "/World/"+name
    system = UsdGeom.PointInstancer.Define(stage,path)
    kind = data["kind"][indices]
    r = data["r"][indices].astype(np.float32)
    choices = rng.integers(0,6,len(r),dtype=np.int32)
    choices += kind.astype(np.int32)*6
    models = []
    for i in range(18):
        p,f = stone(rng)
        p -= p.mean(0)
        p *= 1./np.linalg.norm(p,axis=1).mean()
        model = mesh(stage,path+"/Type"+str(i),p,f,p[:,:2]*.2)
        grey = i%6 if i>=12 else 2+i%4
        mat = UsdShade.Material.Get(stage,"/World/Looks/Shale"+str(grey))
        bind(model,mat)
        models.append(model.GetPath())
    system.CreatePrototypesRel().SetTargets(models)
    system.CreateProtoIndicesAttr(Vt.IntArray.FromNumpy(choices))
    system.CreateScalesAttr(Vt.Vec3fArray.FromNumpy(np.repeat(r[:,None],3,axis=1)))
    system.CreateExtentAttr([(-1.,-2.,-.1),(3.,2.,2.)])
    positions = system.CreatePositionsAttr()
    for f in frames:
        x = np.ascontiguousarray(pts(f))
        if x.shape!=(len(r),3):
            raise ValueError("Wrong number of grain transforms")
        positions.Set(Vt.Vec3fArray.FromNumpy(x),f)
    return system


def camera(stage,motion):
    from scoop_render import STUDY_CAM
    cam = UsdGeom.Camera.Define(stage,STUDY_CAM)
    cam.CreateHorizontalApertureAttr(.36)
    cam.CreateVerticalApertureAttr(.2025)
    cam.CreateClippingRangeAttr((.0015,500.))
    cam.CreateFStopAttr(36.)
    focus = cam.CreateFocusDistanceAttr()
    lens = cam.CreateFocalLengthAttr()
    pose = cam.AddTransformOp()
    inspection = UsdLux.SphereLight.Define(stage,"/World/BinInspection")
    inspection.CreateRadiusAttr(.008)
    inspection.CreateNormalizeAttr(False)
    light_pose = inspection.AddTranslateOp()
    power = inspection.CreateIntensityAttr()
    # Offsets in world coordinates. Follow the measured tool, then the first bin.
    for start,end,shot in SHOTS:
        for f in range(start,end):
            u = (f-start)/(end-start-1)
            cup,_,base = motion[6*f,:3]
            if shot in ("Cut","Rise","Carry"):
                if shot=="Cut":
                    target = np.array([.064,0,.022,1])@cup
                    target[:3] += (.016,0,-.012)
                    delta,l = (.266,-.193,.260),41
                elif shot=="Rise":
                    target = np.array([.073,0,-.004,1])@cup
                    delta,l = (.193,-.105-.045*u,.085+.066*u),47
                else:
                    target = np.array([.050,0,-.012,1])@cup
                    delta,l = (.126,-.046+.048*u,.214),57
            else:
                height = {"Open":.665,"Pour":.600,"Stream":.569,
                          "Settle":.415,"Sample":.436}[shot]
                target = np.array([BIN_X,0,height-.42,1])@base
                if shot=="Open":
                    target = np.array([.055,0,-.007,1])@cup
                    delta,l = (.079,-.023,.245),52
                elif shot=="Pour":
                    target[0] += .034
                    delta,l = (.275,-.026,.405),75
                elif shot=="Stream":
                    # Virtual inspection camera just inside the side of the funnel.
                    target[0] += .057
                    delta,l = (-.080,-.090,-.007),23
                elif shot=="Settle":
                    delta,l = (.018,-.016,.122),30
                else:
                    delta,l = (.012,-.014,.350-.04*u),67
            target = Gf.Vec3d(*target[:3])
            eye = target+Gf.Vec3d(*delta)
            light_pose.Set(eye+(eye-target).GetNormalized()*.018,f)
            power.Set(22000. if shot in ("Stream","Settle") else 0.,f)
            pose.Set(Gf.Matrix4d(1.).SetLookAt(eye,target,Gf.Vec3d.ZAxis()).GetInverse(),f)
            focus.Set((eye-target).GetLength(),f)
            lens.Set(l/100,f)


def prepare():
    from lunar_look import dress
    from lunar_ground import textures
    from regolith_replay import Take
    original = Usd.Stage.Open(str(SOURCE/str(SEED)/"talon"/"Regolith_check.usda"))
    original.SetEditTarget(original.GetSessionLayer())
    for p in list(original.GetPrimAtPath(GRAINS).GetChildren()):
        p.SetActive(False)
    stage = Take(original,20).stage
    stage.SetStartTimeCode(FRAMES[0])
    stage.SetEndTimeCode(1305)
    layer = stage.GetRootLayer()
    layer.customLayerData = dict(layer.customLayerData,resolvedGrains=True)
    motion = np.load(ROOT/"motion.npy")
    for j,path in enumerate(bodies()):
        p = stage.GetPrimAtPath(path)
        pos = p.GetAttribute("xformOp:translate")
        orient = p.GetAttribute("xformOp:orient")
        for f in FRAMES:
            mat = Gf.Matrix4d(motion[f*6,j].tolist())
            pos.Set(mat.ExtractTranslation(),f)
            orient.Set(Gf.Quatf(mat.ExtractRotationQuat().GetNormalized()),f)
    textures(BED)
    dress(stage)
    lamp = stage.GetPrimAtPath("/World/Inspection").GetAttribute("inputs:intensity")
    for t,value in ((17.,0.),(19.,560.),(25.,780.),(41.,650.)):
        lamp.Set(value,t*20)
    camera(stage,motion)
    data = np.load(BED/"initial.npz")
    ids = np.load(BED/"carry/ids.npy")
    bed_ids = np.setdiff1d(np.arange(len(data["m"])),ids)
    def moving(f):
        if f<460:
            return np.load(BED/"cut"/f"{6*f}.npy")[ids]
        return np.load(BED/"carry"/f"{6*f}.npy")

    def settled(f):
        return np.load(BED/"cut"/f"{6*f}.npy")[bed_ids]
    instances(stage,"Moving",ids,data,moving,FRAMES)
    ground = instances(stage,"Bed",bed_ids,data,settled,[f for f in FRAMES if f<460])
    ground.CreateVisibilityAttr().Set("inherited",290)
    ground.GetVisibilityAttr().Set("invisible",460)
    if not layer.Export(str(BED/"Lunar-Open.usdc")):
        raise RuntimeError("Cannot save the granular replay")
    print("GRAIN_REPLAY_OK",len(FRAMES),len(ids),len(bed_ids),flush=True)


def render():
    prepare()
    subprocess.run([str(ISAAC),"-B",str(HERE/"lunar_view.py"),"--study",str(BED),"--video"],check=True)


def counts():
    """Instantaneous center count in the scoop, then fully contained grains in the bin."""
    from fines_audit import cup,inside
    ids = np.load(BED/"carry/ids.npy")
    motion = np.load(ROOT/"motion.npy")
    base = np.load(BED/"initial.npz")
    k,r = base["kind"],base["r"]
    values = []
    for f in FRAMES:
        t = f*6
        path = BED/("cut" if f<460 else "carry")/f"{t}.npy"
        x = np.load(path)
        kind = k if f<460 else k[ids]
        region = cup(x,motion[t,0]) if f<933 else inside(x,motion[t,2],r[ids])
        values.append(np.bincount(kind[region],minlength=3))
    return np.array(values)


def movie():
    from collections import defaultdict
    from hybrid_movie import Sheet,window,WHITE,DIM,GOLD,TEAL,BG,PANEL
    from talon_clips import checked_movie
    intro = SHOTS[0][1]-SHOTS[0][0]
    recap = intro+len(FRAMES)
    end = recap+120
    sheet = Sheet(1920,1080,end)
    clip = BED/"Study.mp4"
    if clip.stat().st_mtime_ns<(BED/"Lunar-Open.usdc").stat().st_mtime_ns:
        raise ValueError("Refresh the grain replay first")
    a = json.loads((BED/"audit.json").read_text())
    outcome = a["verified"]
    data = counts()
    dark_start,dark_end = FRAMES.index(967),FRAMES.index(1252)
    sheet.inputs.extend([checked_movie("adaptive",SEED),clip,clip])
    sheet.graph.extend([
        f"[0:v]trim=start_frame=40:end_frame={40+intro},scale=896:504:flags=lanczos,setsar=1,settb=1/20,setpts=N[old]",
        f"[1:v]trim=end_frame={intro},scale=896:504:flags=lanczos,setsar=1,settb=1/20,setpts=N[new]",
        f"[v0][old]overlay=44:262{window(0,intro)}[v1]",
        f"[v1][new]overlay=980:262{window(0,intro)}[v2]",
        f"[2:v]eq=gamma=1.46{window(dark_start,dark_end)},settb=1/20,setpts=N+{intro}[main]",
        f"[v2][main]overlay=0:0{window(intro,recap)}[v3]"])
    first = window(0,intro)
    sheet.label("ASTROVERSE     /     P10-SR",44,46,26,TEAL,"consolab",first)
    sheet.label("TALON    /    731","1876-text_w",46,26,TEAL,"consolab",first)
    sheet.label("What changes when the soil can flow?",44,104,57,WHITE,"segoeuib",first)
    for x,hue,title,detail in (
            (44,GOLD,"01    /    Coarse parcels","624 soil parcels    /    11–17 mm"),
            (980,TEAL,"02    /    Loose grains","300,012 sand grains    +    33,638 fines")):
        sheet.box(x,246,896,10,hue,first)
        sheet.label(title,x,190,35,hue,"segoeuib",first)
        sheet.label(detail,x,801,33,WHITE,"segoeuib",first)
    sheet.label("Same recorded arm motion    /    Different beds    /    103 rocks each    /    Half speed",
                44,958,31,DIM,"segoeui",first)
    slow = [(intro+FRAMES.index(a),intro+FRAMES.index(b)) for a,b in ((344,380),(958,990))]
    for start,stop,name in SHOTS:
        lo = intro+FRAMES.index(start)
        hi = lo+stop-start
        when = window(lo,hi)
        sheet.box(40,34,408,63,BG+"@0.9",when)
        sheet.label(f"TALON    /    {name.upper()}",62,50,30,TEAL,"consolab",when)
    for lo,hi in slow:
        when = window(lo,hi)
        sheet.box(459,34,158,63,BG+"@0.9",when)
        sheet.label("0.25x",484,50,30,GOLD,"consolab",when)
    split = intro+FRAMES.index(933)
    sheet.box(0,994,1920,86,BG+"@0.92",window(intro,recap))
    sheet.label("SCOOP REGION",48,1020,30,TEAL,"consolab",window(intro,split))
    sheet.label("INSIDE BIN",48,1020,30,TEAL,"consolab",window(split,recap))
    for j,(x,label) in enumerate(((518,"FINES"),(1030,"SAND"),(1550,"ROCK"))):
        sheet.label(label,x,1020,30,DIM,"consolab",window(intro,recap))
        periods = defaultdict(list)
        for i,v in enumerate(data[:,j]):
            periods[v].append(i+intro)
        for v,ticks in periods.items():
            runs = np.split(ticks,np.flatnonzero(np.diff(ticks)>1)+1)
            expr = "+".join(f"between(n,{run[0]},{run[-1]})" for run in runs)
            sheet.label(f"{v:,}",x+130,1016,37,WHITE,"consolab",":enable='"+expr+"'")
    last = window(recap,end)
    sheet.label("P10-SR   /   TALON   731      +      BIN  01",64,70,29,TEAL,"consolab",last)
    sheet.label("What stayed in the bin?",62,130,65,WHITE,"segoeuib",last)
    for i,(key,title,desc) in enumerate((("fines","Fine grains","80–130 micrometres"),
                                        ("sand","Sand","1.52–2.00 mm"),("rock","Rock","Volume-equivalent sphere"))):
        x = 64+i*608
        sheet.box(x,281,576,423,PANEL,last)
        sheet.box(x,281,576,7,TEAL if i!=2 else GOLD,last)
        sheet.label(title,x+31,325,43,WHITE,"segoeuib",last)
        sheet.label(desc,x+31,398,28,DIM,"segoeui",last)
        r = outcome[key]
        sheet.label(f"{r['count']:,}",x+28,465,94,TEAL if i!=2 else GOLD,"consolab",last)
        mass = f"{r['grams']*1.e6:.1f} micrograms" if i==0 else f"{r['grams']:.2f} g"
        sheet.label(mass,x+31,611,38,WHITE,"segoeuib",last)
    sheet.label("Tracked through pickup, transfer and the final 3 seconds of bin retention.",
                65,795,35,WHITE,"segoeui",last)
    sheet.label("One illustrative cut   /   Prescribed motion   /   Assumed fine-grain attraction",
                65,881,29,DIM,"segoeui",last)
    warp = f"+clip(N,0,{intro})"+"".join(f"+3*clip(N-{a},0,{b-a})" for a,b in slow)
    sheet.styles.extend(["settb=1/20",f"setpts='N{warp}'","fps=20"])
    sheet.save(VIDEO,extra_frames=intro+sum(3*(b-a) for a,b in slow))
