"""Soft-sphere contacts in SI units. Kinematic walls use the measured relative speed."""
import warp as wp

wp.set_module_options({"enable_backward":False})


@wp.func
def response(normal:wp.vec3, overlap:float, relative:wp.vec3, mu:float):
    vn = wp.dot(relative,normal)
    accel = wp.max(0.,1600000.*overlap-980.*vn)
    slip = relative-normal*vn
    friction = wp.min(750.,mu*accel/wp.max(wp.length(slip),1.e-9))
    return normal*accel-slip*friction


@wp.func
def pair(p:wp.vec3, v:wp.vec3, r:float, m:float, other:wp.vec3, w:wp.vec3, s:float, mass:float,
         pull:float):
    d = p-other
    dist = wp.length(d)
    force = wp.vec3(0.)
    if dist>1.e-9 and dist<r+s+.000015:
        if dist<r+s:
            force = response(d/dist,r+s-dist,v-w,.58)
        if wp.min(r,s)<.0001:
            # Reversible short-range attraction. An exploratory parameter, no permanent bonds.
            force -= d/dist*pull*wp.clamp(1.+(r+s-dist)/.000015,0.,1.)
        force *= mass/(mass+m)
    return force


@wp.kernel
def grains(grid:wp.uint64, rocks:wp.uint64, count:int,
           pos:wp.array(dtype=wp.vec3),vel:wp.array(dtype=wp.vec3),
           radii:wp.array(dtype=float),mass:wp.array(dtype=float),
           acceleration:wp.array(dtype=wp.vec3),pull:float):
    i = wp.hash_grid_point_id(grid,wp.tid())
    p = pos[i]
    v = vel[i]
    r = radii[i]
    m = mass[i]
    a = wp.vec3(0.,0.,-1.62)
    for j in wp.hash_grid_query(grid,p,r+.001016):
        if j!=i and j<count:
            a += pair(p,v,r,m,pos[j],vel[j],radii[j],mass[j],pull)
    if count<pos.shape[0]:
        for k in wp.hash_grid_query(rocks,p,r+.010):
            j = k+count
            if j!=i:
                a += pair(p,v,r,m,pos[j],vel[j],radii[j],mass[j],pull)
    acceleration[i] = a


@wp.func
def plane(p:wp.vec3, z:wp.array2d(dtype=float)):
    # Same triangulation as the 8 mm contact grid, level outside its support.
    h = float(0.)
    normal = wp.vec3(0.,0.,1.)
    a = (p[0]-.36)*125.
    b = p[1]*125.+90.
    if a>=0. and a<210. and b>=0. and b<180.:
        i = int(a)
        j = int(b)
        u = a-float(i)
        v = b-float(j)
        lo = z[j,i]
        hi = z[j+1,i+1]
        dx = z[j,i+1]-lo
        dy = z[j+1,i]-lo
        h = lo+u*dx+v*dy
        if u+v>1.:
            dx = hi-z[j+1,i]
            dy = hi-z[j,i+1]
            h = hi+(u-1.)*dx+(v-1.)*dy
        normal = wp.normalize(wp.vec3(-125.*dx,-125.*dy,1.))
    return wp.vec4(normal[0],normal[1],normal[2],(p[2]-h)*normal[2])


@wp.func
def box(p:wp.vec3, half:wp.vec3, slope:float):
    """Closest box face or edge, with an extra cutting plane on a beveled tooth."""
    q = wp.vec3(wp.clamp(p[0],-half[0],half[0]),wp.clamp(p[1],-half[1],half[1]),
                wp.clamp(p[2],-half[2],half[2]))
    diff = p-q
    d = wp.length(diff)
    n = wp.vec3(0.,0.,1.)
    if d>1.e-9:
        n = diff/d
    else:
        gaps = wp.vec3(wp.abs(p[0]),wp.abs(p[1]),wp.abs(p[2]))-half
        axis = wp.argmax(gaps)
        d = gaps[axis]
        n = wp.vec3(0.)
        n[axis] = wp.where(p[axis]>=0.,1.,-1.)
    if slope>0.:
        bevel = wp.normalize(wp.vec3(slope,0.,1.))
        distance = wp.dot(bevel,p-wp.vec3(-half[0],0.,half[2]))
        if distance>d:
            n = bevel
            d = distance
    return wp.vec4(n[0],n[1],n[2],d)


@wp.kernel
def boundaries(pos:wp.array(dtype=wp.vec3),vel:wp.array(dtype=wp.vec3),
               radii:wp.array(dtype=float),acc:wp.array(dtype=wp.vec3),
               ground:wp.array2d(dtype=float),frames:wp.array2d(dtype=wp.transform),
               shapes:wp.array(dtype=wp.transform),half:wp.array(dtype=wp.vec3),
               slopes:wp.array(dtype=float),offsets:wp.array(dtype=int),
               touched:wp.array(dtype=int),tick:wp.array(dtype=int),sub:int,steps:int,
               mass:wp.array(dtype=float),reaction:wp.array(dtype=float)):
    i = wp.tid()
    p = pos[i]
    v = vel[i]
    r = radii[i]
    a = acc[i]
    if p[2]<.08:
        g = plane(p,ground)
        if g[3]<r:
            a += response(wp.vec3(g[0],g[1],g[2]),r-g[3],v,.72)
    t = tick[0]
    alpha = float(sub)/float(steps)
    for body in range(4):
        start = frames[t,body]
        stop = frames[t+1,body]
        origin = wp.lerp(wp.transform_get_translation(start),wp.transform_get_translation(stop),alpha)
        if body<2 and wp.length_sq(p-origin)>.021:
            continue
        if body==2 and (p[2]<.27 or wp.length_sq(p-origin)>.56):
            continue
        if body==3 and p[2]<.09:
            continue
        rot = wp.quat_slerp(wp.transform_get_rotation(start),wp.transform_get_rotation(stop),alpha)
        local = wp.quat_rotate_inv(rot,p-origin)
        if body==3 and (local[0]<-.04 or local[0]>.70 or wp.abs(local[1])>.12 or wp.abs(local[2])>.055):
            continue
        for j in range(offsets[body],offsets[body+1]):
            tr = shapes[j]
            x = wp.transform_point(wp.transform_inverse(tr),local)
            h = half[j]
            if wp.abs(x[0])>h[0]+r or wp.abs(x[1])>h[1]+r or wp.abs(x[2])>h[2]+r:
                continue
            g = box(x,h,slopes[j])
            if g[3]<r:
                normal = wp.quat_rotate(rot,wp.transform_vector(tr,wp.vec3(g[0],g[1],g[2])))
                speed = (wp.transform_point(stop,local)-wp.transform_point(start,local))*120.
                contact = response(normal,r-g[3],v-speed,.33)
                a += contact
                if body<2:
                    touched[i] = 1
                    if reaction.shape[0]>0:
                        # Equal and opposite reaction at the tool, averaged per motion tick.
                        force = -contact*(mass[i]/float(steps))
                        shoulder = wp.transform_get_translation(frames[t,3])
                        lever = p-normal*r-shoulder
                        wp.atomic_add(reaction,0,force[0])
                        wp.atomic_add(reaction,1,force[2])
                        wp.atomic_add(reaction,2,lever[0]*force[2]-lever[2]*force[0])
                        wp.atomic_add(reaction,3,wp.abs(force[2]))
    dt = 1./(120.*float(steps))
    v += a*dt
    pos[i] = p+v*dt
    vel[i] = v


@wp.kernel
def advance(tick:wp.array(dtype=int)):
    tick[0] += 1
