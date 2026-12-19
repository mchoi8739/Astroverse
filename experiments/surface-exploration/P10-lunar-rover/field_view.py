"""Edit a silent 1080p flight record from physical snapshots and full-rate drive logs."""
import base64
import json
import math
import subprocess
import numpy as np
from pxr import Gf, Usd, UsdGeom, UsdShade, Vt

from field_site import LID,LID_Z,STROKE,material
from field_transit import LANDER_X,BODIES
from sortie import ROOT,SITES,HERE,ISAAC,save
from regolith import GRAINS,BIN_X
from lunar_look import dress,bind
from lunar_ground import textures
from regolith_replay import Take
from fines_view import instances
from hybrid_movie import Sheet,TEAL,DIM,GOLD

OUTPUT = ROOT/"P10-SR-Homecoming.mp4"
FOLDER = ROOT/"primary"
SHOTS = (("Outbound",82),("Cut",88),("Lift",71),("Tip",84),("Seal",68),("Return",132))
TOTAL = sum(n for _,n in SHOTS)


def lander(stage):
    """Visual handoff landmark inside the 1.65 m collision exclusion radius."""
    root = UsdGeom.Xform.Define(stage,"/World/Delivery")
    root.AddTranslateOp().Set((LANDER_X,0,0))
    def part(name,color,center,size,box=False,axis=None):
        path = "/World/Delivery/"+name
        if box:
            obj = UsdGeom.Cube.Define(stage,path)
            obj.CreateSizeAttr(1.)
        else:
            obj = UsdGeom.Cylinder.Define(stage,path)
            obj.CreateHeightAttr(size[1])
            obj.CreateRadiusAttr(size[0])
        obj.AddTranslateOp().Set(Gf.Vec3d(*map(float,center)))
        if axis is not None:
            obj.AddOrientOp().Set(Gf.Quatf(Gf.Rotation(Gf.Vec3d.ZAxis(),Gf.Vec3d(*axis)).GetQuat()))
        if box:
            obj.AddScaleOp().Set(size)
        bind(obj.GetPrim(),UsdShade.Material.Get(stage,"/World/Looks/"+color))
    part("Tank","Foil",(0,0,.94),(.774,.85))
    for j,h in enumerate((.51,.57,.96,1.33,1.39)):
        part(f"Ring{j}","Titanium",(0,0,h),(.816,.045))
    part("Module","Ceramic",(0.,0.,1.65),(1.02,1.04,.48),True)
    part("Nozzle","Carbon",(0,0,.40),(.263,.32))
    part("Cabin","Carbon",(0,0,1.81),(1.07,1.09,.096),True)
    part("Mast","Alloy",(-.35,0,2.25),(.025,.79))
    part("Dish","Ceramic",(-.35,0,2.64),(.278,.063),axis=(.6,-.4,.75))
    for j in range(16):
        a = j*math.pi/8
        u = np.array([math.cos(a),math.sin(a),0.])
        part(f"Rib{j}","Amber",u*.778+(0,0,.968),(.019,.83))
        if j%4!=2:
            continue
        tip = u*1.465+(0,0,.09)
        part(f"Foot{j}","Titanium",tip,(.173,.1))
        for n,h in enumerate((.59,1.26)):
            a0 = u*.68+(0,0,h)
            part(f"Leg{j}_{n}","Alloy",(tip+a0)/2,(.039,np.linalg.norm(tip-a0)),axis=(tip-a0))
        part(f"Knee{j}","Foil",u*1.125+(0,0,.60),(.071,.29),axis=tip-a0)
    for j in range(5):
        part(f"Rail{j}","Alloy",(.96-j*.09,0,.27+.195*j),(.074,.437,.024),True)
    return root.CreateVisibilityAttr()


def prepare():
    folder = FOLDER/"A"/"talon"
    source = Usd.Stage.Open(str(folder/"Regolith_check.usda"))
    source.SetEditTarget(source.GetSessionLayer())
    for p in list(source.GetPrimAtPath(GRAINS).GetChildren()):
        p.SetActive(False)
    stage = Take(source,20).stage
    marks = list(range(6))
    for name,n in SHOTS:
        marks.append(6+sum(count for _,count in SHOTS[:SHOTS.index((name,n))]))
    marks.append(6+TOTAL)
    layer = stage.GetRootLayer()
    layer.customLayerData = dict(resolvedGrains=True,sortieCuts=" ".join(map(str,marks)))
    stage.SetEndTimeCode(6+TOTAL)
    textures(ROOT)
    dress(stage)
    bind(stage.GetPrimAtPath(LID+"/Plate"),UsdShade.Material.Get(stage,"/World/Looks/Amber"))
    delivery = lander(stage)
    lamp = stage.GetPrimAtPath("/World/Inspection").GetAttribute("inputs:intensity")
    lamp.Clear()
    cam = UsdGeom.Camera.Define(stage,"/World/StudyCam")
    cam.CreateHorizontalApertureAttr(.36)
    cam.CreateVerticalApertureAttr(.2025)
    cam.CreateClippingRangeAttr((.002,500.))
    cam.CreateFStopAttr(42.)
    lens = cam.CreateFocalLengthAttr()
    focus = cam.CreateFocusDistanceAttr()
    extrinsic = cam.AddTransformOp()
    timelines = {s:{} for s in SITES}
    sites = {s:dict(np.load(FOLDER/s/"talon"/"measurements.npz")) for s in SITES}
    legs = {i:dict(np.load(FOLDER/f"leg{i}.npz")) for i in (0,3)}
    visibility = {}

    def body(path,mat,f):
        obj = stage.GetPrimAtPath(path)
        m = Gf.Matrix4d(mat.tolist())
        obj.GetAttribute("xformOp:translate").Set(m.ExtractTranslation(),f)
        obj.GetAttribute("xformOp:orient").Set(Gf.Quatf(m.ExtractRotationQuat().GetNormalized()),f)

    def frame(f,name,s,tick,u=0.,leg=None):
        if leg is not None:
            data = legs[leg]
            row = data["motion"][tick//6-1].copy()
            row[:,3,0] += data["trace"][tick-1,1]-row[0,3,0]
        else:
            data = sites[s]
            row = data["motion"][min(tick//6,len(data["motion"]))-1]
            timelines[s][f] = tick
        for path,m in zip(BODIES,row):
            body(path,m,f)
        base,cup = row[0],row[2]
        travel = 0.
        if name=="Seal" or name=="After":
            idx = tick-len(data["drives"])+599
            travel = data["lid"][idx]
        elif leg is not None:
            travel = STROKE
        lid = np.eye(4)
        lid[3,:3] = BIN_X-STROKE+travel,0,LID_Z-.42
        body(LID,lid@base,f)
        x = base[3,0]
        delivery.Set("inherited" if leg is not None else "invisible",f)
        visibility[f] = s
        lamp.Set(800. if name in ("Tip","Seal") else 140.,f)
        if name in ("Before","After"):
            target,offset,l = (1.78,0,.07),(.49,-1.00,2.45),36
        elif name=="Outbound":
            target,offset,l = (x-1.02,0,.90),(2.2,-4.54,1.12-.54*u),32
        elif name=="Cut":
            target = (np.array([.069,0,.004,1.])@cup)[:3]
            offset,l = (.258,-.23,.27-.068*u),35
        elif name=="Lift":
            target = (np.array([.067,0,.007,1.])@cup)[:3]
            offset,l = (.226,-.142,.139+.05*u),35
        elif name=="Tip":
            target = (x+BIN_X+.044,0,.609)
            offset,l = (.31,-.162,.405),46
        elif name=="Seal":
            target = (x+BIN_X,0,.503)
            offset,l = (.006,-.124,.36-.015*u),43
        else:
            target = (-1.21+.33*(1-u),0,1.02)
            offset,l = (2.51-1.47*u,-6.20+.6*u,1.58-.72*u),30
        target = Gf.Vec3d(*target)
        eye = target+Gf.Vec3d(*offset)
        extrinsic.Set(Gf.Matrix4d(1.).SetLookAt(eye,target,Gf.Vec3d.ZAxis()).GetInverse(),f)
        lens.Set(l/100,f)
        focus.Set((eye-target).GetLength(),f)

    photos = {}
    for j,s in enumerate(SITES):
        for k,name in enumerate(("Before","After")):
            tick = int(sites[s]["ticks"][-1 if k else 0])
            frame(2*j+k,name,s,tick)
            photos[f"{s}-{name.lower()}"] = dict(frame=2*j+k,site=s,tick=tick)
    f = 6
    for name,length in SHOTS:
        for j in range(length):
            u = j/(length-1)
            if name=="Outbound":
                frame(f,name,None,6*(272+2*j),u,0)
            if name=="Cut":
                frame(f,name,"A",1560+6*j,u)
            if name=="Lift":
                frame(f,name,"B",2400+6*j,u)
            if name=="Tip":
                frame(f,name,"C",5520+6*j,u)
            if name=="Seal":
                frame(f,name,"C",len(sites["C"]["drives"])-599+6*j,u)
            if name=="Return":
                frame(f,name,None,6*(len(legs[3]["motion"])-2*(length-j-1)),u,3)
            f += 1
    for s,data in sites.items():
        meta = json.loads((FOLDER/s/"talon"/"station.json").read_text())
        samples = list(material(meta["seed"]))
        order = [int(key[4:]) for key in data["grains"]]
        radii = np.array([samples[i][3] for i in order])
        grain = dict(kind=np.array([2 if samples[i][4] else 1 for i in order]),r=radii)
        def cloud(frame_id):
            ticks = data["ticks"]
            t = timelines[s][frame_id]
            b = int(np.searchsorted(ticks,t))
            if ticks[b]==t or t>ticks[-1]-600:
                return data["frames"][b,:,:3]
            a = b-1
            w = float((t-ticks[a])/(ticks[b]-ticks[a]))
            return (1-w)*data["frames"][a,:,:3]+w*data["frames"][b,:,:3]
        system = instances(stage,"Site"+s,np.arange(len(order)),grain,cloud,timelines[s])
        show = system.CreateVisibilityAttr()
        for start in marks[:-1]:
            show.Set("inherited" if visibility[start]==s else "invisible",start)
    save(ROOT/"images.json",photos)
    if not layer.Export(str(ROOT/"Lunar-Open.usdc")):
        raise IOError("Cannot export the recorded mission")
    print("SORTIE_TAKE",f,flush=True)


def compose():
    data = json.loads((FOLDER/"mission.json").read_text())
    source = ROOT/"Study.mp4"
    ff = next((ROOT.parent/"video-tools/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"))
    photos = json.loads((ROOT/"images.json").read_text())
    for name,shot in photos.items():
        subprocess.run([str(ff),"-v","error","-y","-ss",str(shot["frame"]/20),"-i",str(source),
                        "-frames:v","1",str(ROOT/(name+".png"))],check=True)
    film = Sheet(1920,1080,TOTAL)
    film.clip(source,0,0,1920,1080)
    film.graph[1] = film.graph[1].replace("[0:v]","[0:v]trim=start_frame=6,setpts=PTS-STARTPTS,")
    film.box(0,0,1920,84,"071421@0.93")
    film.box(0,948,1920,132,"071421@0.95")
    film.box(53,28,9,30,GOLD)
    film.label("ASTROVERSE",80,26,27)
    film.label("P10-SR    /    LUNAR SAMPLE RETURN",318,29,23,DIM)
    film.label("ISAAC SIM     /     PHYSX REPLAY",1516,30,21,TEAL)
    notes = [
        ("Depart the lander","Three sites along a level traverse","01    /    06"),
        ("A    First cut","The boom responds to contact load","06 m"),
        ("B    Lift","Opposing fingers close around loose rock and soil","14 m"),
        ("C    Transfer","The scoop rotates down between the two side supports","22 m"),
        ("C    Seal check","The shutter travels 96 mm over the sample well","0.50 L"),
        ("Return to the lander",f'{data["retained_g"]:.1f} g aboard     /     {data["duration_s"]/60:.1f} min     /     {data["handoff_m"]*100:.1f} cm from the mark',"03    /    03    SEALED")]
    begin = 0
    for (name,length),(title,caption,tag) in zip(SHOTS,notes):
        when = f":enable='between(n,{begin},{begin+length-1})'"
        film.label(title,55,966,39,when=when)
        film.label(caption,56,1020,26,DIM,"segoeui",when)
        film.label(tag,1600,988,28,GOLD,when=when)
        begin += length
    film.save(OUTPUT)
    print("SORTIE_FILM",TOTAL,OUTPUT.name,flush=True)


def viewer():
    images = {name:"data:image/png;base64,"+base64.b64encode(
        (ROOT/(name+".png")).read_bytes()).decode("ascii")
        for name in json.loads((ROOT/"images.json").read_text())}
    data = dict(report=json.loads((FOLDER/"mission.json").read_text()),images=images)
    template = (HERE/"flight_log.html").read_text(encoding="utf-8")
    (ROOT/"P10-SR-Flight-Log.html").write_text(
        template.replace("FLIGHT_RECORDS",json.dumps(data)),encoding="utf-8")


def render():
    prepare()
    subprocess.run([str(ISAAC),"-B",str(HERE/"lunar_view.py"),"--study",str(ROOT),"--video"],check=True)
    compose()
    viewer()
