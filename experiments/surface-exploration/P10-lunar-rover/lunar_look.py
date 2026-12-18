"""Dress an Isaac Sim transform recording for RTX playback. All lengths in metres."""
import math
import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdPhysics, UsdShade

import sr_model as sr
from lunar_ground import mesh, stone, textures, terrain
from regolith import GRAINS, GROUND

CAM = "/World/FilmCam"


def bind(prim, mat):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat)


def palette(stage):
    result = {}

    def make(name, color, metal, rough):
        path = "/World/Looks/"+name
        mat = UsdShade.Material.Define(stage, path)
        shader = UsdShade.Shader.Define(stage, path+"/Finish")
        shader.CreateIdAttr("UsdPreviewSurface")
        inp = shader.CreateInput
        inp("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(color)
        inp("metallic", Sdf.ValueTypeNames.Float).Set(metal)
        inp("roughness", Sdf.ValueTypeNames.Float).Set(rough)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        if name in ("Mare","Dust","Alloy","Ceramic") or name.startswith("Shale"):
            reader = UsdShade.Shader.Define(stage, path+"/UV")
            reader.CreateIdAttr("UsdPrimvarReader_float2")
            reader.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("st")
            albedo = {"Dust":"Patina","Ceramic":"Enamel"}.get(name,"Mare")
            maps = [("normal","Relief","raw")]
            if name in ("Mare","Dust","Ceramic"):
                maps.append(("diffuseColor",albedo,"sRGB"))
            for key, file, space in maps:
                tex = UsdShade.Shader.Define(stage, path+"/"+file)
                tex.CreateIdAttr("UsdUVTexture")
                add = tex.CreateInput
                add("file", Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath("./"+file+".png"))
                add("sourceColorSpace", Sdf.ValueTypeNames.Token).Set(space)
                for axis in "ST":
                    add("wrap"+axis, Sdf.ValueTypeNames.Token).Set("repeat")
                add("st", Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(), "result")
                if key=="normal":
                    gain = {"Dust":.51,"Alloy":.16,"Ceramic":.091}.get(name,1.55)
                    add("scale", Sdf.ValueTypeNames.Float4).Set((gain,gain,2,1))
                    add("bias", Sdf.ValueTypeNames.Float4).Set((-gain/2,-gain/2,-1,0))
                    inp(key, Sdf.ValueTypeNames.Normal3f)
                shader.GetInput(key).ConnectToSource(tex.ConnectableAPI(), "rgb")
        result[name] = mat

    make("Mare", (.12,.118,.114), 0., .91)
    for i, grey in enumerate((.048,.067,.081,.094,.115,.139)):
        make("Shale"+str(i), (grey,grey*.97,grey*.94), .02, .83)
    make("Ceramic", (.56,.554,.53), .21,.41)
    make("Titanium", (.38,.40,.41), .78,.33)
    make("Alloy", (.64,.65,.65), .72,.26)
    make("Amber", (.79,.298,.048), .77,.38)
    make("Carbon", (.029,.033,.037), .22,.47)
    make("Lens", (.009,.046,.11), .55,.084)
    make("Foil", (.93,.51,.112), .87,.24)
    make("Dust", (.069,.065,.061), .25,.63)
    return result


def rounded(stage, prim):
    """Fillet the edges of an existing scaled unit box without changing its transform."""
    dims = np.array(prim.GetAttribute("xformOp:scale").Get())
    margin = min(.003, min(dims)*.19)
    core = dims*.5-margin
    points, normals, indices = [], [], []
    for k in range(3):
        for sign in (-1,1):
            n = len(points)
            u, v = (k+1)%3, (k+2)%3
            for j in (-1, - .999, .999, 1):
                for i in (-1, -.999, .999, 1):
                    p = np.zeros(3)
                    p[k] = sign*dims[k]*.5
                    for axis, q in ((u,i),(v,j)):
                        p[axis] = np.sign(q)*(core[axis] + (margin if abs(q)==1 else 0))
                    c = np.clip(p,-core,core)
                    normal = (p-c)/np.linalg.norm(p-c)
                    points.append((c+normal*margin)/dims)
                    normals.append(normal*dims/np.linalg.norm(normal*dims))
            for i in range(3):
                for j in range(3):
                    a = n+i+4*j
                    for tri in ([a,a+1,a+5],[a,a+5,a+4]):
                        indices.append(tri if sign>0 else tri[::-1])
    verts = np.array(points)*dims
    mesh(stage, prim.GetPath(), points, indices,
         np.stack([verts[:,0]+verts[:,1]*.7,verts[:,2]+verts[:,1]*.86],axis=1)/.15, normals)


def turned(stage, prim):
    """Turn a smooth, chamfered drum with a continuous strip UV."""
    r = prim.GetAttribute("radius").Get()
    h = prim.GetAttribute("height").Get()*.5
    axis = "XYZ".index(prim.GetAttribute("axis").Get())
    n = 112 if r>.09 else 48
    b = min(r*.07,h*.25,.003)
    profile = [(0,-h,0,-1),(r-b,-h,0,-1),(r,-h+b,1,0),
               (r,h-b,1,0),(r-b,h,0,1),(0,h,0,1)]
    pts, uv, faces, normals = [], [], [], []
    for i in range(n+1):
        a = i*math.tau/n
        x,y = math.cos(a),math.sin(a)
        for j,(rad,z,nr,nz) in enumerate(profile):
            idx = len(pts)
            pts.append((rad*x,rad*y,z))
            normals.append((nr*x,nr*y,nz))
            uv.append((r*a/.36,(rad+z)/.36))
            if i and j:
                if j!=1:
                    faces.append((idx-7,idx-1,idx))
                if j!=5:
                    faces.append((idx-7,idx,idx-6))
    mesh(stage,prim.GetPath(),np.roll(pts,axis-2,axis=1),faces,uv,
         np.roll(normals,axis-2,axis=1))


def hardware(stage, mats):
    for prim in list(Usd.PrimRange(stage.GetPrimAtPath(sr.ROOT))):
        if not prim.IsA(UsdGeom.Gprim) or UsdGeom.Imageable(prim).ComputeVisibility()=="invisible":
            continue
        name = prim.GetName()
        finish = "Titanium"
        for tokens, label in (("Side Rail Wing Head Panel ArmMount Beam AftDeck", "Ceramic"),
                              ("Gear Stripe Strip ShoulderCap WristCap Band Hub Foot Battery", "Amber"),
                              ("Lip Blade Heel Rim Bolt Guide Pivot Left Right Tooth Tine Toe", "Alloy"),
                              ("Optic Lamp Light", "Lens"),
                              ("Visor Drive Bezel Axle Vent Housing Opening Conduit", "Carbon"),
                              ("Tyre Tread", "Dust")):
            if any(token in name for token in tokens.split()):
                finish = label
        if name.startswith(("Finger","Cover","ArmL","ArmR")):
            finish = "Amber"
        if name.startswith(("Bristle","BandTip")):
            finish = "Carbon"
        if prim.IsA(UsdGeom.Cube):
            rounded(stage, prim)
        bind(prim, mats[finish])

    def cylinder(parent, name, pos, radius, depth, axis="Y", finish="Alloy"):
        obj = UsdGeom.Cylinder.Define(stage, parent+"/"+name)
        obj.CreateAxisAttr(axis)
        obj.AddTranslateOp().Set(Gf.Vec3d(*map(float,pos)))
        obj.CreateRadiusAttr(float(radius))
        obj.CreateHeightAttr(float(depth))
        bind(obj.GetPrim(),mats[finish])

    def wire(parent, name, pts, width, finish):
        obj = UsdGeom.BasisCurves.Define(stage, parent+"/"+name)
        obj.CreateTypeAttr("linear")
        obj.CreateCurveVertexCountsAttr([len(pts)])
        obj.CreatePointsAttr(pts)
        obj.CreateWidthsAttr([width])
        obj.SetWidthsInterpolation("constant")
        bind(obj.GetPrim(),mats[finish])

    c = sr.CHASSIS
    # Stencilled vehicle identifier on the forward electronics bay.
    letters = {"P": [30,17,17,30,16,16,16], "1":[4,12,4,4,4,4,14],
               "0":[14,17,19,21,25,17,14], "-":[0,0,0,31,0,0,0],
               "S":[15,16,16,14,1,1,30], "R":[30,17,17,30,20,18,17]}
    points, faces = [], []
    for i, char in enumerate("P10-SR"):
        for j, bits in enumerate(letters[char]):
            for k in range(5):
                if bits & (16 >> k):
                    y, z = (i*6+k-17.5)*.007, .061-j*.007
                    n = len(points)
                    points.extend([(.5648,y+u,z+v) for u,v in
                                   ((0,0),(.007,0),(.007,.007),(0,.007))])
                    faces.extend([(n,n+1,n+2),(n,n+2,n+3)])
    bind(mesh(stage,c+"/Identifier",points,faces),mats["Carbon"])
    for j in range(13):
        for k in range(2):
            cylinder(c,f"Fastener{j}_{k}",(.565,-.34+j*.056,.099-k*.189),.003,.004,"X")
    for j in range(20):
        y = -.105+j*.011
        wire(c,"Slot"+str(j),[(.565,y,-.012),(.565,y,-.023)],.004,"Carbon")
    rng = np.random.default_rng(210)
    for i,s in enumerate((-1,1)):
        tag = "Fit"+str(i)
        wire(c,tag+"Signal",[(.194,s*.29,.567),(.184,s*.29,.53),(.199,s*.29,.468),
                              (.205,s*.29,.23),(.184,s*.29,.173)],.009,"Carbon")
        for j in range(4):
            cylinder(c,tag+"Socket"+str(j),(.291,s*.29+(.042 if j%2 else -.042),
                     .589+(.033 if j<2 else -.033)),.0035,.005,"X","Titanium")
        wire(c,tag+"Access",[(.566,s*.164,.096),(.566,s*.164,-.024),
                              (.566,s*.371,-.024)],.003,"Carbon")
        for j in range(7):
            y = s*(.19+.012*j)
            wire(c,tag+"Radiator"+str(j),[(.566,y,.07),(.566,y,.008)],.005,"Carbon")
        for j in range(3):
            cylinder(c,tag+"Cell"+str(j),(.32+.004*j,.29*s,.589),
                     .038-.003*j,.005,"X",("Alloy","Carbon","Titanium")[j])
            cylinder(c,tag+"Sleeve"+str(j),(.23,.29*s,.188+j*.168),.026,.018,"Z","Alloy")
            route = [(float(x),s*(.027+j*.004),float(.009*np.cos(x*12)+.012*np.sin(x*31)))
                     for x in np.linspace(.022,.45,34)]
            z = (j-1)*.005
            route.extend([(.458,s*.076,z),(.47,s*.094,z),(.63,s*.094,z),(.639,s*.091,z)])
            wire(sr.BOOM,tag+"Bus"+str(j),route,.004,("Carbon","Amber","Carbon")[j])
        cylinder(c,tag+"Glass",(.334,.29*s,.589),.025,.006,"X","Lens")
        cylinder(c,tag+"Eye",(.337,.29*s,.589),.012,.004,"X","Carbon")
        for j in range(8):
            a = j*math.pi/4
            cylinder(c, tag+"CapPin"+str(j),(.59+.041*math.cos(a),.106*s,
                                              .26+.041*math.sin(a)),.004,.004)
            cylinder(sr.BOOM,tag+"Pin"+str(j),(.65+.021*math.cos(a),.092*s,.021*math.sin(a)),
                     .0026,.005)
        for j in range(18):
            for a,z in enumerate((-.075,.07)):
                cylinder(c,tag+f"Rivet{j}_{a}",(-.5+j*.059,s*.416,z),.004,.005)
        for j in range(6):
            if j == 5 and stage.GetPrimAtPath(sr.BUCKET+"/Tooth0"):
                continue
            cylinder(sr.BUCKET,tag+f"Fixing{j}",(.037+j*.011,s*.060,-.017),.0027,.003)
        # Tensioned, wrinkled insulation blankets below the two optics.
        n, m = 120, 26
        x,y = np.meshgrid(np.linspace(-.52,.126,n),np.linspace(.227,.382,m)*s)
        folds = .002*np.abs(np.sin(x*65+y*92))+.0018*np.abs(np.cos(x*88-y*55))
        z = .131+folds+rng.uniform(0,.001,x.shape)
        k = np.arange(n*m).reshape(m,n)[:-1,:-1].flatten()
        tri = np.stack([k,k+1,k+n,k+1,k+n+1,k+n],axis=-1).reshape(-1,3)
        bind(mesh(stage,c+"/"+tag+"Blanket",np.stack([x,y,z],axis=2),tri[:,::s]),mats["Foil"])
        for j in range(6):
            wire(c,tag+"Seam"+str(j),[(-.52+j*.127,s*.224,.136),(-.52+j*.127,s*.386,.136)],
                 .004,"Titanium")

    for key, (_,y) in sr.WHEELS.items():
        parent = sr.ROOT+"/"+key
        s = np.sign(y)
        for j, (r,w,finish) in enumerate(((.221,.005,"Titanium"),(.204,.004,"Dust"),
                                          (.161,.007,"Alloy"),(.135,.006,"Carbon"),
                                          (.087,.006,"Titanium"),(.066,.006,"Alloy"))):
            wire(parent,"Bead"+str(j),[(float(r*np.cos(a)),float(s*(.094 if r>.16 else
                 .122 if r<.09 else .104)),float(r*np.sin(a))) for a in np.linspace(0,2*np.pi,80)],w,finish)
        cylinder(parent,"Motor",(0,s*.121,0),.052,.008,finish="Carbon")
        cylinder(parent,"Bearing",(0,s*.126,0),.03,.009)
        for j in range(40):
            a = (j+.5)*math.pi/20
            wire(parent,"Cord"+str(j),[(float(.2403*math.sin(a+dy*.18)),dy,
                 float(.2403*math.cos(a+dy*.18))) for dy in (-.086,0,.086)],.0024,"Carbon")
        for j in range(5):
            r = .17+j*.009
            wire(parent,"Laminate"+str(j),[(float(r*math.cos(a)),float(s*.09),
                 float(r*math.sin(a))) for a in np.linspace(0,2*np.pi,100)],.002,"Carbon")
        for j in range(12):
            a = math.pi*j/6+math.pi/12
            cylinder(parent,"Recess"+str(j),(.11*math.cos(a),s*.101,.11*math.sin(a)),
                     .017,.004,finish="Carbon")
            cylinder(parent,"Stud"+str(j),(.149*math.cos(a),s*.102,.149*math.sin(a)),.004,.005)
    for prim in list(Usd.PrimRange(stage.GetPrimAtPath(sr.ROOT))):
        if prim.IsA(UsdGeom.Cylinder):
            turned(stage,prim)


def aggregate(points, faces, rng):
    # Irregular crust on a single moving soil parcel. All facets share one rigid pose.
    xyz = rng.standard_normal((48,3))
    xyz /= np.linalg.norm(xyz,axis=1,keepdims=True)
    radius = rng.uniform(.06,.16,(len(xyz),1,1))
    corners = np.array([[1,0,-.5],[-.6,.84,-.5],[-.5,-.85,-.5],[0,0,1.]])
    basis = rng.standard_normal((len(xyz),3,3))
    rotation, _ = np.linalg.qr(basis)
    shards = xyz[:,None,:]*.892+(corners@rotation)*radius
    tri = np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
    indices = len(points)+np.arange(len(xyz))[:,None,None]*4+tri
    return np.vstack((points,shards.reshape(-1,3))), np.vstack((faces,indices.reshape(-1,3)))


def dress(stage):
    if any(p.HasAPI(UsdPhysics.RigidBodyAPI) for p in stage.Traverse()):
        raise ValueError("Render only a recorded take")
    for name in ("InspectionLight","Sun","Bounce"):
        stage.RemovePrim("/World/"+name)
    mats = palette(stage)
    terrain(stage,mats,bind)
    rng = np.random.default_rng(491)
    for prim in list(stage.GetPrimAtPath(GRAINS).GetChildren()):
        points, faces = stone(rng)
        chip = prim.GetName().startswith("Rock")
        if chip:
            points = np.clip(points*.56,-.5,.5)
        else:
            points, faces = aggregate(points, faces, rng)
            points *= UsdGeom.Sphere(prim).GetRadiusAttr().Get()*rng.uniform(.89,1.02)
        mesh(stage,prim.GetPath(),points,faces,points[:,:2]*(.41 if chip else 29))
        bind(prim,mats["Shale"+str(rng.integers(0,3) if chip else rng.integers(1,5))])
    hardware(stage,mats)
    for name, xyz, strength, angle in (("Sun",(53,53,0),2570,.53),("GroundFill",(-15,-22,0),129,85)):
        light = UsdLux.DistantLight.Define(stage,"/World/"+name)
        light.CreateIntensityAttr(strength)
        light.CreateAngleAttr(angle)
        light.AddRotateXYZOp().Set(xyz)
    lamp = UsdLux.DistantLight.Define(stage,"/World/Inspection")
    lamp.CreateAngleAttr(5.)
    lighting = lamp.AddRotateXYZOp()
    lighting.Set((14.,24.,0), 44*stage.GetTimeCodesPerSecond())
    lighting.Set((14.,24.,0), 54*stage.GetTimeCodesPerSecond())
    lighting.Set((7.,6.,0), 59*stage.GetTimeCodesPerSecond())
    for t, value in ((0,0),(41,0),(44,790),(57,790),(60,1110)):
        lamp.CreateIntensityAttr().Set(value, t*stage.GetTimeCodesPerSecond())
    return stage


def camera(stage):
    cam = UsdGeom.Camera.Define(stage,CAM)
    # USD camera filmback and focal length use tenths of a stage unit (100 mm here).
    cam.CreateHorizontalApertureAttr(.36)
    cam.CreateVerticalApertureAttr(.2025)
    cam.CreateClippingRangeAttr((.003, 500.))
    pose = cam.AddTransformOp()
    lens = cam.CreateFocalLengthAttr()
    # Time in seconds, eye at start and end, point of interest, focal length in mm.
    shots = [
        (0,(2.66,-2.52,.90),(1.83,-2.92,.78),(.25,0,.47),40),
        (9.85,(1.50,-.74,.57),(1.37,-.60,.44),(1.025,0,.097),43),
        (21.2,(2.53,-2.71,.64),(1.33,-3.06,.76),(.51,0,.65),39),
        (44.,(.148,-.435,1.14),(.323,-.292,1.16),(.137,0,.634),44),
        (53.,(-.61,-1.16,1.58),(-.53,-1.37,1.44),(.20,0,.79),40),
        (60.,(.067,-.052,.99),(.07,-.021,.917),(.069,0,.49),56),
    ]
    fps = stage.GetTimeCodesPerSecond()
    start = None
    for time, a, b, target, focal in reversed(shots):
        end = start-1 if start else int(stage.GetEndTimeCode())
        start = round(time*fps)
        for frame in sorted(set(range(start,end+1,5)) | {end}):
            u = (frame-start)/(end-start)
            eye = Gf.Vec3d(*a)*(1-u)+Gf.Vec3d(*b)*u
            pose.Set(Gf.Matrix4d().SetLookAt(eye, Gf.Vec3d(*target), Gf.Vec3d.ZAxis()).GetInverse(),frame)
            lens.Set(focal/100,frame)
            cam.CreateFocusDistanceAttr().Set((eye-Gf.Vec3d(*target)).GetLength(),frame)
            cam.CreateFStopAttr().Set(8. if time==0 else 22.,frame)
    return cam


if __name__ == "__main__":
    take = sr.OUT/"Regolith-replay.usdc"
    stage = Usd.Stage.Open(str(take)) if take.exists() else None
    if not stage or not stage.GetPrimAtPath(GROUND):
        print("A new recording is required for open-ground sampling.", flush=True)
        raise SystemExit(42)
    textures(sr.OUT)
    dress(stage)
    camera(stage)
    # Keep the full measured track, but start playback after the initial fall.
    stage.SetStartTimeCode(1.5*stage.GetTimeCodesPerSecond())
    if not stage.GetRootLayer().Export(str(sr.OUT/"Lunar-Open.usdc")):
        raise RuntimeError("Could not write Lunar-Open.usdc")
    print("Lunar-Open.usdc ready", flush=True)
