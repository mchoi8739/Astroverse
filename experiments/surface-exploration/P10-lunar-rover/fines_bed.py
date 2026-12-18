"""Initial material and the moving boundaries for a Talon grain-scale replay."""
import math
import numpy as np
from pxr import UsdGeom, UsdPhysics, Gf

from open_ground import scatter, elevation, ground_grid
from regolith import DUST_RHO, ROCK_RHO
from fines import SEED, bodies


def deposit(seed=SEED, depth_scale=1.55):
    """An open asymmetric deposit. Overlap rejection happens before gravity settling."""
    rng = np.random.default_rng(seed)
    grid = ground_grid()[0]
    chips = [(x,y,layer,(np.prod(size)*3/(4*math.pi))**(1/3))
             for x,y,layer,_,size,_ in scatter(seed) if size]
    cx,cy,layer,cr = np.array(chips).T
    cz = elevation(grid,cx,cy)+.012+.023*layer
    coarse = np.column_stack((cx,cy,cz))

    i,j = np.mgrid[-100:102,-94:95]
    batches = []
    for k in range(round(34*depth_scale)):
        x = 1.06+.00214*(i+.5*(k%2)+rng.uniform(-.024,.024,i.shape))
        y = .00214*(j+.5*(k%2)+rng.uniform(-.024,.024,i.shape))
        u,v = x-1.056,y+.003-.24*(x-1.06)
        depth = 33*np.exp(-(u/.112)**2-(v/.079)**2)
        depth += 10*np.exp(-((x-1.13)/.070)**2-((y-.09)/.050)**2)
        depth += 7*np.exp(-((x-1.085)/.065)**2-((y+.10)/.037)**2)
        depth *= 1+.12*np.sin(x*85+y*49)+.08*np.sin(y*124-x*35)
        mask = (depth_scale*depth>k+rng.random(i.shape)) & (rng.random(i.shape)>.04)
        x,y = x[mask],y[mask]
        z = elevation(grid,x,y)+.002+.00215*k+rng.uniform(0,.00008,len(x))
        r = rng.uniform(.00076,.001,len(x))
        tiny = rng.random(len(x))<.10
        r[tiny] = rng.uniform(.00004,.000065,tiny.sum())
        ok = np.ones(len(x),bool)
        for (a,b,c),rad in zip(coarse,cr):
            ok &= (x-a)**2+(y-b)**2+(z-c)**2>(rad+r+.0001)**2
        batches.append(np.column_stack((x,y,z,r))[ok])
    patch = np.vstack(batches)
    pos = np.vstack((patch[:,:3],coarse))
    radii = np.r_[patch[:,3],cr]
    kind = np.where(radii>.003,2,np.where(radii<.0001,0,1))
    masses = 4*math.pi/3*radii**3*np.where(kind==2,ROCK_RHO,DUST_RHO)
    return pos,radii,masses,kind


def poses(matrices):
    """USD row-vector matrices to Warp translation + XYZW transforms."""
    p = np.empty((*matrices.shape[:-2],7),np.float32)
    p[...,:3] = matrices[...,3,:3]
    for out,m in zip(p.reshape(-1,7),matrices.reshape(-1,4,4)):
        q = Gf.Matrix4d(m.tolist()).ExtractRotationQuat().GetNormalized()
        out[3:6] = q.GetImaginary()
        out[6] = q.GetReal()
    return p


def fixtures(stage):
    """Read collision boxes and the five beveled teeth, in parent coordinates."""
    shapes = []
    offsets = [0]
    for path in bodies()[:4]:
        for prim in stage.GetPrimAtPath(path).GetChildren():
            if not prim.HasAPI(UsdPhysics.CollisionAPI):
                continue
            if prim.IsA(UsdGeom.Cube):
                m = np.asarray(UsdGeom.Xformable(prim).GetLocalTransformation()).copy()
                dims = np.linalg.norm(m[:3,:3],axis=1)
                m[:3,:3] /= dims[:,None]
                half = dims*prim.GetAttribute("size").Get()/2
                shapes.append((m,half,0.))
            elif prim.GetName().startswith("Toe"):
                vertices = np.asarray(UsdGeom.Mesh(prim).GetPointsAttr().Get())
                lo,hi = vertices.min(axis=0),vertices.max(axis=0)
                m = np.eye(4)
                m[3,:3] = (lo+hi)/2
                shapes.append((m,(hi-lo)/2,.275))
        offsets.append(len(shapes))
    matrices,extents,slopes = zip(*shapes)
    return poses(np.array(matrices)),np.array(extents),np.array(slopes),offsets
