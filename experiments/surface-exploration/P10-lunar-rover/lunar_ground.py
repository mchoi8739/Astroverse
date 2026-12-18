"""Procedural surface relief and mineral textures for the P10-SR replay."""
import struct
import zlib

import numpy as np
from pxr import Sdf, UsdGeom, Vt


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
    # Pin the drive lane to the pad and blend the compacted bed into the plain.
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
    z += grit*.66 - .001
    rise = np.clip(1-np.hypot(np.maximum(abs(x-1.065)-.215,0),
                             np.maximum(abs(y)-.18,0))/.24, 0, 1)
    z = (1-rise)*z+rise*(.049+grit*.35)
    side = np.clip((abs(y)-.099)/.014,0,1)*np.clip(1-(abs(y)-.12)/.092,0,1)
    side *= np.clip((.152-abs(x-1.054))/.057,0,1)
    rear = np.clip((x-1.131)/.014,0,1)*np.clip(1-(x-1.156)/.125,0,1)
    rear *= np.clip((.223-abs(y))/.106,0,1)
    z += np.maximum(side*(.048+grit), rear*(.070+grit*1.5))
    z += .003*np.exp(-((x-.962)/.006)**2)*np.clip((.112-abs(y))/.015,0,1)
    gy, gx = np.gradient(z, axis, axis)
    normals = np.stack([-gx, -gy, np.ones_like(z)], axis=2)
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    size = len(axis)
    k = np.arange(x.size).reshape(x.shape)[:-1,:-1].flatten()
    faces = np.stack([k,k+1,k+size,k+1,k+size+1,k+size], axis=-1)
    uv = np.stack([x+.14*z,y-.24*z],axis=2)/(.54+.055*d[:,:,None])**.59
    uv += np.stack([.05*np.sin(3*x+y),.06*np.cos(y*4-x)],axis=2)
    bind(mesh(stage, "/World/Mare", np.stack([x,y,z],axis=2), faces, uv, normals), materials["Mare"])

    # Batch angular scree by finish to avoid thousands of individual draw calls.
    for batch in range(6):
        n = 1150
        ix, iy = rng.integers(35, size-35, (2,n))
        px, py, pz = x[iy,ix], y[iy,ix], z[iy,ix]
        dist = np.hypot(px,py)
        radius = .003*(1+rng.pareto(1.35,n))*np.maximum(1,dist*.97)
        radius = np.minimum(radius, np.where(dist>1.65, .13, .012))
        keep = ~(((abs(py)<.111)&(abs(px-1.02)<.17)) |
                 ((abs(abs(py)-.55)<.108)&(abs(px)<.75)))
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
