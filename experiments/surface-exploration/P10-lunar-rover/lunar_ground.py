"""Procedural surface relief and mineral textures for the P10-SR replay."""
import struct
import zlib

import numpy as np
from pxr import Sdf, UsdGeom, Vt

from open_ground import GROUND, elevation


def write_texture(path, rgb):
    """Encode a generated RGB8 material map without an imaging dependency."""
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data)))

    h, w, _ = rgb.shape
    rows = np.zeros((h, w*3+1), dtype=np.uint8)
    rows[:, 1:] = np.clip(rgb*255, 0, 255).reshape(h, -1)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows.tobytes(), 3)) + chunk(b"IEND", b""))


def field(x, y, grid, rng):
    knots = rng.standard_normal((grid, grid), dtype=np.float32)
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x-i, y-j
    u, v = u*u*(3-2*u), v*v*(3-2*v)
    a = knots[j%grid, i%grid]*(1-u) + knots[j%grid, (i+1)%grid]*u
    b = knots[(j+1)%grid, i%grid]*(1-u) + knots[(j+1)%grid, (i+1)%grid]*u
    return a*(1-v)+b*v


def textures(out, size=1536):
    rng = np.random.default_rng(429)
    x = np.arange(size)/size
    y = x[:, None]
    h = np.zeros((size, size))
    for i in (4, 8, 16, 32, 64, 128, 256, 512):
        h += field(x*i, y*i, i, rng)*(4/i)**.45
    h += rng.standard_normal(h.shape)*.115
    # Small pits and rims. Wrap all marks across tile edges.
    for _ in range(size*2):
        r = rng.uniform(1.4, 5.6) if rng.random()<.94 else rng.uniform(5, 31)
        a = np.arange(-int(r*1.5), int(r*1.5)+1)
        d = np.hypot(a, a[:, None])/r
        ix, iy = rng.integers(0, size, 2)
        h[(a[:, None]+iy)%size, (a+ix)%size] += (
            .32*np.exp(-((d-1)/.19)**2)-.78*np.maximum(0, 1-d*d))*r**.33
    write_texture(out/"Mare.png", (.334+.025*h[:, :, None])*np.array([1.012, 1., .98]))
    write_texture(out/"Patina.png", (.27+.018*h[:, :, None])*np.array([1.04,1.,.96]))
    write_texture(out/"Enamel.png", (.735+.022*h[:, :, None])*np.array([1.,.991,.955]))
    # PNG rows progress down, USD texture V progresses up.
    dx = (np.roll(h, 1, 1)-np.roll(h, -1, 1))*1.25
    dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*1.25
    n = np.stack([dx, dy, np.ones_like(h)], axis=-1)
    write_texture(out/"Relief.png", .5+.5*n/np.linalg.norm(n, axis=2, keepdims=True))


def mesh(stage, path, points, faces, uv=None, normals=None):
    obj = UsdGeom.Mesh.Define(stage, path)
    points = np.asarray(points, dtype=np.float32).reshape(-1,3)
    indices = np.asarray(faces, dtype=np.int32).flatten()
    obj.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(points))
    obj.CreateExtentAttr([points.min(0).tolist(), points.max(0).tolist()])
    obj.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(indices)//3, 3, np.int32)))
    obj.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(indices))
    obj.CreateSubdivisionSchemeAttr("none")
    if uv is not None:
        st = UsdGeom.PrimvarsAPI(obj).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, "vertex")
        st.Set(Vt.Vec2fArray.FromNumpy(np.asarray(uv, np.float32).reshape(-1, 2)))
    if normals is not None:
        obj.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(np.asarray(normals, np.float32).reshape(-1, 3)))
        obj.SetNormalsInterpolation("vertex")
    return obj.GetPrim()


def stone(rng):
    """An irregular split basalt shape with an offset crown."""
    az = np.arange(7)*np.pi*2/7
    pts, faces = [], []
    for i, (r, z) in enumerate(((.74,-.64), (1.,-.06), (.71,.54), (.33,.84))):
        angles = az+i*.37+rng.uniform(-.14,.14,7)
        radii = r*rng.uniform(.78, 1.16, 7)
        pts.extend(zip(radii*np.cos(angles)+i*.05, radii*np.sin(angles),
                       z+rng.uniform(-.17,.17,7)))
        for j in range(7):
            a, b = 7*i+j, 7*i+(j+1)%7
            if i:
                faces.extend([[a-7,b-7,a], [a,b-7,b]])
            if 0<j<6 and i in (0,3):
                faces.append([0,b,a] if i==0 else [21,a,b])
    return np.array(pts), np.array(faces)


def surface_uv(x, y, z):
    uv = np.stack([x+.14*z,y-.24*z],axis=2)/(.54+.055*np.hypot(x,y)[:,:,None])**.59
    return uv + np.stack([.05*np.sin(3*x+y),.06*np.cos(y*4-x)],axis=2)


def fines(stage, grid, material, bind):
    """Interpolate loose soil between nearby parcel centres in the replay only.

    Fade out isolated or airborne clumps. No geometry here exists in the solver.
    """
    tracks = [(p.GetAttribute("xformOp:translate"),UsdGeom.Sphere(p).GetRadiusAttr().Get())
              for p in stage.GetPrimAtPath("/World/Grains").GetChildren() if p.IsA(UsdGeom.Sphere)]
    radius = np.array([r for _,r in tracks])
    step = .004
    x,y = np.meshgrid(np.arange(.69,1.55,step),np.arange(-.41,.41,step))
    base = elevation(grid,x,y)
    rows,cols = x.shape
    k = np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
    faces = np.stack([k,k+1,k+cols,k+1,k+cols+1,k+cols],axis=-1)
    obj = UsdGeom.Mesh(mesh(stage,"/World/Fines",np.stack([x,y,base],axis=2),
                            faces,surface_uv(x,y,base)))
    obj.CreateExtentAttr([(float(x.min()),float(y.min()),-.02),
                          (float(x.max()),float(y.max()),.13)])
    obj.SetNormalsInterpolation("vertex")
    bind(obj.GetPrim(),material)
    grit = np.random.default_rng(23).normal(0,.00065,base.shape)
    oy,ox = np.mgrid[-8:9,-8:9].reshape(2,-1)
    # Sample more often as the tool sweeps through the deposit.
    frames = sorted(set(range(30,246,10)) | set(range(246,437,2)) |
                    set(range(440,1306,40)) | {1305})
    for frame in frames:
        px,py,pz = np.array([attr.Get(frame) for attr,_ in tracks]).T
        height = pz-elevation(grid,px,py)
        keep = (height>0)&(height<.047)
        radius0 = radius[keep,None]
        u = np.rint((px[keep]-x[0,0])/step).astype(int)[:,None]+ox
        v = np.rint((py[keep]-y[0,0])/step).astype(int)[:,None]+oy
        u = np.clip(u,0,cols-1)
        v = np.clip(v,0,rows-1)
        d2 = ((x[v,u]-px[keep,None])**2+(y[v,u]-py[keep,None])**2)/radius0**2
        # Wide smooth kernels connect the skirts of clumps. Exposed rock
        # chips and lifted grains keep their own recorded rigid transforms.
        w = np.maximum(0,1-d2/15)**2*np.clip((.047-height[keep,None])/.013,0,1)
        value = (height[keep,None]+.72*radius0)*w
        h = np.zeros_like(base)
        np.maximum.at(h,(v,u),value)
        for _ in range(7):
            h = (4*h+np.roll(h,1,0)+np.roll(h,-1,0)+np.roll(h,1,1)+np.roll(h,-1,1))/8
        z = base - .0018 + h*1.14 + grit*np.minimum(h/.007,1)
        gy,gx = np.gradient(z,step)
        normals = np.stack([-gx,-gy,np.ones_like(z)],axis=2)
        normals /= np.linalg.norm(normals,axis=2,keepdims=True)
        for attr, array in ((obj.GetPointsAttr(),np.stack([x,y,z],axis=2)),
                            (obj.GetNormalsAttr(),normals)):
            attr.Set(Vt.Vec3fArray.FromNumpy(array.astype(np.float32).reshape(-1,3)),frame)


def terrain(stage, materials, bind):
    rng = np.random.default_rng(392)
    # Concentrate samples around the bucket and expand out to the distant skyline.
    t = np.arange(-430,431)/430
    axis = 1.45*t + 2.8*t**5 + 85*t**19
    x, y = np.meshgrid(axis+.65, axis)
    d = np.hypot(x, y)
    z = np.zeros_like(d)
    for scale in (32, 16, 8, 4, 2, 1, .5, .25, .125, .0625, .03125, .015625, .0078125):
        z += field(x/scale, y/scale, 256, rng) * scale**.82 * .092 * np.minimum(1, d/scale)
    z += np.maximum(0, d-7)*(.095+.058*np.sin(np.arctan2(y,x)*7))
    # Keep the distant landscape outside the actual contact patch.
    z *= .61*np.clip((d-1.17)*.88, 0, 1)
    for _ in range(185):
        cx, cy = rng.uniform(-7,7,2)
        radius = rng.uniform(.08, .85)
        if np.hypot(cx,cy)<1.5+radius:
            continue
        ix = np.searchsorted(axis+.65, cx+np.array([-1.5,1.5])*radius)
        iy = np.searchsorted(axis, cy+np.array([-1.5,1.5])*radius)
        region = np.s_[iy[0]:iy[1], ix[0]:ix[1]]
        r = np.hypot(x[region]-cx, y[region]-cy)/radius
        z[region] += radius*(.105*np.exp(-((r-1)/.2)**2)-.26*np.maximum(0,1-r*r))
    grit = field(x*27, y*27, 256, rng)*.0028 + field(x*74,y*74,256,rng)*.0018
    # Reconstruct the recorded collision surface from its triangle vertices.
    # No retaining lip, shelf or side ridges are added during rendering.
    vertices = np.asarray(UsdGeom.Mesh.Get(stage,GROUND).GetPointsAttr().Get())
    grid = vertices.reshape(-1,len(np.unique(vertices[:,0])),3)
    near = np.hypot(x-1.10,y)
    field_run = "sortieCuts" in stage.GetRootLayer().customLayerData
    if field_run:
        near = np.hypot(x-np.clip(x,-4.7,3.1),np.maximum(0,abs(y)-1.4))
    blend = np.clip((.94-near)/.45,0,1)
    blend = blend*blend*(3-2*blend)
    z = (z+grit*.66-.001)*(1-blend) + blend*elevation(grid,x,y)
    stage.RemovePrim(GROUND)
    gy, gx = np.gradient(z, axis, axis)
    normals = np.stack([-gx, -gy, np.ones_like(z)], axis=2)
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    size = len(axis)
    k = np.arange(x.size).reshape(x.shape)[:-1,:-1].flatten()
    faces = np.stack([k,k+1,k+size,k+1,k+size+1,k+size], axis=-1)
    uv = surface_uv(x,y,z)
    bind(mesh(stage, "/World/Mare", np.stack([x,y,z],axis=2), faces, uv, normals), materials["Mare"])
    resolved = stage.GetRootLayer().customLayerData.get("resolvedGrains",False)
    if not resolved:
        fines(stage,grid,materials["Mare"],bind)

    # Batch angular scree by finish to avoid thousands of individual draw calls.
    for batch in range(6):
        n = 1150
        ix, iy = rng.integers(35, size-35, (2,n))
        px, py, pz = x[iy,ix], y[iy,ix], z[iy,ix]
        dist = np.hypot(px,py)
        radius = .003*(1+rng.pareto(1.35,n))*np.maximum(1,dist*.97)
        radius = np.minimum(radius, np.where(dist>1.65, .13, .012))
        # No static boulders in the working area. Taper fine surface detail
        # smoothly into the active particles rather than masking out a rectangle.
        dcut = np.hypot(px-1.06,py)
        radius *= .14+.86*np.clip((dcut-.14)/.19,0,1)
        keep = ~((abs(abs(py)-.55)<.108)&(abs(px)<.75))
        if resolved:
            keep &= dcut>.265
        if field_run:
            keep &= ~((px>-.8)&(px<3.2)&(abs(py)<.76))
        xyz = np.stack([px, py, pz], axis=1)[keep]
        base, f = stone(rng)
        n = len(xyz)
        pts = base[None,:,:]*rng.uniform(.86,1.14,(n,len(base),1))*radius[keep,None,None]
        pts[:,:,2] *= rng.uniform(.48,1.13,(n,1))
        a = rng.uniform(0, 2*np.pi, (n,1))
        u, v = pts[:,:,0].copy(), pts[:,:,1].copy()
        pts[:,:,0], pts[:,:,1] = u*np.cos(a)-v*np.sin(a), u*np.sin(a)+v*np.cos(a)
        normals = pts/np.linalg.norm(pts,axis=2,keepdims=True)
        pts += xyz[:,None,:]
        tri = f[None,:,:]+len(base)*np.arange(n)[:,None,None]
        bind(mesh(stage, f"/World/Talus{batch}", pts, tri, pts[:,:,:2]/.135, normals),
             materials["Shale"+str(batch)])
