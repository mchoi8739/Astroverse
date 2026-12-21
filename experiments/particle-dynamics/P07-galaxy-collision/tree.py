"""GPU Morton octree for softened Newtonian gravity. Distances in kpc."""
import warp as wp

V = wp.array(dtype=wp.vec3)
F = wp.array(dtype=float)
I = wp.array(dtype=int)
K = wp.array(dtype=wp.int64)
P = wp.array(dtype=wp.vec4)
LINK = wp.array(dtype=wp.vec4i)
LEVELS = 18
LEAF = 16


@wp.func
def spread(x: float):
    a = wp.int64(wp.clamp(int((x+512.)*256.),0,262143))
    a = (a | (a << wp.int64(32))) & wp.int64(0x1f00000000ffff)
    a = (a | (a << wp.int64(16))) & wp.int64(0x1f0000ff0000ff)
    a = (a | (a << wp.int64(8))) & wp.int64(0x100f00f00f00f00f)
    a = (a | (a << wp.int64(4))) & wp.int64(0x10c30c30c30c30c3)
    return (a | (a << wp.int64(2))) & wp.int64(0x1249249249249249)


@wp.kernel
def codes(x: V, key: K, ids: I, nodes: LINK, count: I):
    i = wp.tid()
    p = x[i]
    key[i] = spread(p[0]) | (spread(p[1]) << wp.int64(1)) | (spread(p[2]) << wp.int64(2))
    ids[i] = i
    if i == 0:
        nodes[0] = wp.vec4i(0,x.shape[0],-1,-1)
        count[0] = 1


@wp.kernel
def gather(ids: I, x: V, gm: F, particles: P):
    i = wp.tid()
    j = ids[i]
    p = x[j]
    particles[i] = wp.vec4(p[0],p[1],p[2],gm[j])


@wp.kernel
def split(nodes: LINK, start: int, key: K, shift: int, count: I):
    i = start+wp.tid()
    a = nodes[i]
    if a[1]-a[0] <= LEAF:
        return
    offset = wp.atomic_add(count,0,8)
    if offset+8 > nodes.shape[0]:
        return
    lo = a[0]
    prefix = (key[lo] >> wp.int64(shift+3)) << wp.int64(shift+3)
    first = int(-1)
    # Empty octants are reserved but skipped by the threaded traversal.
    hi = a[1]
    nxt = a[3]
    for k in range(8):
        octant = 7-k
        # Warp clamps lower_bound to end-1. Permit an empty top octant.
        left = wp.lower_bound(key,lo,hi+1,prefix | (wp.int64(octant)<<wp.int64(shift)))
        j = offset+octant
        nodes[j] = wp.vec4i(left,hi,-1,nxt)
        if hi>left:
            first = j
            nxt = j
        hi = left
    nodes[i] = wp.vec4i(lo,a[1],first,a[3])


@wp.func
def xyz(a: wp.vec4):
    return wp.vec3(a[0],a[1],a[2])


@wp.kernel
def moments(nodes: LINK, start: int, particles: P, cm: P, diagonal: P,
            mixed: V, low: V, high: V):
    i = start+wp.tid()
    a = nodes[i]
    if a[0]==a[1]:
        return
    begin = a[0]
    end = a[1]
    internal = a[2]>=0
    if internal:
        begin = a[2]
        end = begin+8-(begin-1)%8
    origin = xyz(particles[a[0]])
    lo = origin
    hi = origin
    total = float(0.)
    centre = wp.vec3(0.)
    for j in range(begin,end):
        if internal and nodes[j][0]==nodes[j][1]:
            continue
        data = particles[j] if not internal else cm[j]
        p = xyz(data)
        if internal:
            lo = wp.min(lo,low[j])
            hi = wp.max(hi,high[j])
        else:
            lo = wp.min(lo,p)
            hi = wp.max(hi,p)
        total += data[3]
        centre += (p-origin)*data[3]
    centre = origin+centre/total
    diag = wp.vec3(0.)
    off = wp.vec3(0.)
    for j in range(begin,end):
        if internal and nodes[j][0]==nodes[j][1]:
            continue
        data = particles[j] if not internal else cm[j]
        d = xyz(data)-centre
        diag += wp.cw_mul(d,d)*data[3]
        off += wp.vec3(d[0]*d[1],d[0]*d[2],d[1]*d[2])*data[3]
        if internal:
            diag += xyz(diagonal[j])
            off += mixed[j]
    low[i] = lo
    high[i] = hi
    cm[i] = wp.vec4(centre[0],centre[1],centre[2],total)
    # Enclose every source in a sphere about its centre of mass.
    edge = wp.max(hi-centre,centre-lo)
    diagonal[i] = wp.vec4(diag[0],diag[1],diag[2],wp.dot(edge,edge))
    mixed[i] = off


@wp.func
def multipole(d: wp.vec3, r2: float, mass: float, diag: wp.vec3, off: wp.vec3):
    # Second-order Taylor expansion of d / (d.d + eps²)^(3/2).
    m = wp.cw_mul(diag,d) + wp.vec3(off[0]*d[1]+off[1]*d[2],
                                   off[0]*d[0]+off[2]*d[2],off[1]*d[0]+off[2]*d[1])
    inv2 = 1./r2
    correction = 7.5*wp.dot(d,m)*inv2 - 1.5*(diag[0]+diag[1]+diag[2])
    return (d*(mass+correction*inv2) - m*(3.*inv2))*(inv2*wp.sqrt(inv2))


@wp.kernel
def traverse(ids: I, nodes: LINK, particles: P, cm: P, diagonal: P, mixed: V,
             opening2: float, eps2: float, acc: V):
    i = wp.tid()
    target = xyz(particles[i])
    force = wp.vec3(0.)
    idx = int(0)
    while idx>=0:
        node = nodes[idx]
        body = cm[idx]
        d = xyz(body)-target
        r2 = wp.dot(d,d)
        diag = diagonal[idx]
        if diag[3] < opening2*r2 and (i<node[0] or i>=node[1]):
            force += multipole(d,r2+eps2,body[3],xyz(diag),mixed[idx])
        elif node[2]>=0:
            idx = node[2]
            continue
        else:
            for j in range(node[0],node[1]):
                src = particles[j]
                delta = xyz(src)-target
                inv = 1./wp.sqrt(wp.dot(delta,delta)+eps2)
                force += delta*(src[3]*inv*inv*inv)
        idx = node[3]
    acc[ids[i]] = force


class Tree:
    def __init__(self,n,device):
        self.n, self.device = n,device
        self.capacity = max(n,131072)
        def buf(dtype,size=None):
            return wp.empty(size or self.capacity,dtype=dtype,device=device)
        self.keys = buf(wp.int64,2*n)
        self.ids = buf(int,2*n)
        self.particles = buf(wp.vec4,n)
        self.nodes = buf(wp.vec4i)
        self.count = buf(int,1)
        self.cm, self.diag = buf(wp.vec4),buf(wp.vec4)
        self.mix, self.low, self.high = (buf(wp.vec3) for _ in range(3))

    def force(self,x,gm,acc,eps,theta):
        def launch(kernel,size,*args):
            wp.launch(kernel,size,list(args),device=self.device)
        launch(codes,self.n,x,self.keys,self.ids,self.nodes,self.count)
        wp.utils.radix_sort_pairs(self.keys,self.ids,self.n,end_bit=3*LEVELS)
        launch(gather,self.n,self.ids,x,gm,self.particles)
        levels = [(0,1)]
        for depth in range(LEVELS):
            start,end = levels[-1]
            launch(split,end-start,self.nodes,start,self.keys,3*(LEVELS-1-depth),self.count)
            total = int(self.count.numpy()[0])
            if total > self.capacity:
                raise ValueError(f"Octree storage {total} exceeds {self.capacity}")
            if total == end:
                break
            levels.append((end,total))
        for start,end in reversed(levels):
            launch(moments,end-start,self.nodes,start,self.particles,self.cm,self.diag,
                   self.mix,self.low,self.high)
        launch(traverse,self.n,self.ids,self.nodes,self.particles,self.cm,self.diag,
               self.mix,theta*theta,eps*eps,acc)
        return total
