"""P10-SR rigid mass model and static support analysis. SI units, +X forward, +Y left."""
from dataclasses import dataclass
from itertools import product
from math import asin, cos, degrees, pi, radians, sin
import numpy as np

import sizing as spec

X, Y = 0.42, 0.55
HALF = np.array([X, X, Y, Y])
EDGES = ("front", "rear", "left", "right")
NORMALS = np.array([[1, 0], [-1, 0], [0, 1], [0, -1]])
CORNERS = np.array([[1, 1], [1, -1], [-1, 1], [-1, -1]])
SHOULDER = np.array([0.59, 0., 0.68])
TOOL = .10
CUT = -degrees(asin(SHOULDER[2] / (spec.REACH + TOOL)))
PACK = np.array([.22, .14, .11])
TRAY_R, INDEX_R, TRAY_Z = .14, .08, .445
ROWS = {name: count * unit for name, count, unit, _ in spec.parts()}
BATTERY = ROWS["Battery cells"] + ROWS["Battery housing, BMS and busbars"]


@dataclass(frozen=True)
class Layout:
    battery: tuple
    tray_x: float


# Feasible comparison layout, never fitted to the original drive prototype.
BASE = Layout((-.30, 0., .45), .02)


@dataclass(frozen=True)
class State:
    angle: float = 180.0
    bins: tuple = (0., 0., 0.)
    scoop: float = 0.
    index: int = 0


@dataclass(frozen=True)
class Case:
    name: str
    state: State
    grade: float = 0.  # positive grade has +X downhill, unless side is set
    accel: float = 0.  # signed acceleration along the same axis
    side: bool = False
    reaction: float = 0.  # vertical force on scoop, positive upward


def arm(angle):
    a = radians(angle)
    axis = np.array([cos(a), 0., sin(a)])
    wrist = SHOULDER + spec.REACH * axis
    return axis, wrist, wrist + TOOL * axis


def feasible(layout):
    x, y, z = layout.battery
    # Dedicated central bay, clear of drive pods, front shoulder and side avionics.
    if np.any(np.abs([x, y]) + PACK[:2]/2 > np.array([.50, .24]) + 1e-9):
        return False
    if z - PACK[2]/2 < .32 or z + PACK[2]/2 > .525:
        return False
    if abs(layout.tray_x) + TRAY_R > .50:
        return False
    # Distance between the tray axis and the closest point on the pack rectangle.
    gap = np.maximum(np.abs([x - layout.tray_x, y]) - PACK[:2]/2, 0.)
    if np.linalg.norm(gap) < TRAY_R + .02 - 1e-9:
        return False
    # One bin centre must index beneath the curled scoop. A 20 mm tolerance
    # represents a preliminary funnel alignment allowance.
    drop_x = SHOULDER[0] - spec.REACH
    return abs(abs(layout.tray_x - drop_x) - INDEX_R) <= .0200001


def candidates():
    for tx in range(-36, 37):
        if abs(abs(tx/100 - (SHOULDER[0]-spec.REACH)) - INDEX_R) > .0200001:
            continue
        for x, y, z in product(range(-39, 40), range(-16, 17, 2), (.38, .40, .42, .44, .45, .46)):
            item = Layout((x/100, y/100, z), tx/100)
            if feasible(item):
                yield item


def elements(layout, state):
    """Return named masses, centroids and local inertia tensors in vehicle axes."""
    if (min(state.bins) < 0 or max(state.bins) > spec.PAYLOAD/3 + 1e-9 or
            not 0 <= state.scoop <= .25 or sum(state.bins)+state.scoop > spec.PAYLOAD+1e-9):
        raise ValueError("Invalid sample load")
    result = []
    eye = np.eye(3)

    def box(key, pos, size, fraction=1., rotation=None):
        mass = ROWS[key] * fraction
        d2 = np.square(size)
        tensor = np.diag(d2.sum() - d2) * mass/12
        if rotation is not None:
            tensor = rotation @ tensor @ rotation.T
        result.append((key, mass, np.array(pos), tensor))

    def cylinder(key, pos, mass, radius, length, axis=2, ring=False):
        axial = mass*radius**2 * (1 if ring else .5)
        transverse = axial/2 + mass*length**2/12
        diag = np.full(3, transverse)
        diag[axis] = axial
        result.append((key, mass, np.array(pos), np.diag(diag)))

    # Effective distributed structures. The two sheet faces bracket the battery bay.
    box("Frame", (0, 0, .42), (1.12, .83, .22))
    for z in (.30, .55):
        box("Deck and covers", (0, 0, z), (1.12, .83, .001), .5)
    box("Brackets and fasteners", (0, 0, .39), (1.08, .80, .20))
    box("Harness and connectors", (0, 0, .43), (1, .72, .18))
    box("Insulation, heaters and dust covers", (0, 0, .45), (1.12, .83, .26))
    for x, y in CORNERS:
        for name, radius, width, ring in (("Wheel drums", spec.RADIUS, .18, True),
                                          ("Wheel webs", spec.RADIUS, .002, False),
                                          ("Hubs and cleats", .145, .13, False)):
            cylinder(name, (x*X, y*Y, spec.RADIUS), ROWS[name]/4, radius, width, 1, ring)
        for name, offset, radius, length in (("Wheel motors", .295, .016, .07),
                                             ("Wheel reducers", .365, .021, .07),
                                             ("Bearing blocks, mounts and brakes", .43, .045, .06)):
            cylinder(name, (x*X, y*offset, spec.RADIUS), ROWS[name]/4, radius, length, 1)

    box("Power distribution and drives", (-.09, .32, .40), (.28, .12, .12))
    box("Computer and avionics", (-.09, -.32, .40), (.28, .12, .12))
    # Offset instrument heads leave the arm's vertical sweep free.
    for side in (-1, 1):
        box("Mast, stereo cameras and IMU", (.23, side*.29, .80), (.10, .09, .52), .5)
    box("Communications", (-.40, .31, .61), (.15, .10, .10))
    box("Shoulder structure and final drive", (.535, 0, .59), (.15, .18, .18))
    axis, wrist, _ = arm(state.angle)
    u, _, w = axis
    rot = np.array([[u, 0, -w], [0, 1, 0], [w, 0, u]])
    box("Arm link", (SHOULDER+wrist)/2, (spec.REACH, .04, .04), rotation=rot)
    box("Wrist bracket", wrist, (.08, .12, .07))
    for pos in (SHOULDER, wrist):
        for name, offset in (("Shoulder and wrist motors", -.035),
                             ("Shoulder and wrist reducers", .035)):
            cylinder(name, pos+[0, offset, 0], ROWS[name]/2, .021, .07, 1)
    box("Scoop and cutting edge", wrist+.065*axis, (.07, .12, .055), rotation=rot)
    if state.scoop:
        result.append(("Scoop contents", state.scoop, wrist+.065*axis, eye*state.scoop*.03**2/3))

    for key in ("Battery cells", "Battery housing, BMS and busbars"):
        box(key, layout.battery, PACK)
    cylinder("Bin selector, seals and latch", (layout.tray_x, 0, TRAY_Z-.06),
             ROWS["Bin selector, seals and latch"], TRAY_R, .03)
    phase = 0 if layout.tray_x < -.06 else pi
    for i, fill in enumerate(state.bins):
        a = phase + (i-state.index)*2*pi/3
        bx, by = layout.tray_x+INDEX_R*cos(a), INDEX_R*sin(a)
        cylinder("Sample bins with closures", (bx, by, TRAY_Z+.01),
                 ROWS["Sample bins with closures"]/3, .044, .11)
        if fill:
            height = fill / (spec.SAMPLE_DENSITY * 1000*pi*.04**2)
            cylinder("Retained sample", (bx, by, .405+height/2), fill, .04, height)
    return result


def properties(layout, state):
    items = elements(layout, state)
    mass = sum(m for _, m, _, _ in items)
    center = sum(m*p for _, m, p, _ in items)/mass
    inertia = np.zeros((3, 3))
    for _, m, p, tensor in items:
        d = p-center
        inertia += tensor + m*((d@d)*np.eye(3)-np.outer(d, d))
    return mass, center, inertia


def balance(mass, center, case):
    """Return normal force, centre of pressure, four signed edge moments and spring loads."""
    angle = radians(case.grade)
    weight = mass * spec.G * cos(angle)
    tangent = mass * (spec.G * sin(angle) - case.accel)
    normal = weight - case.reaction
    if normal <= 0:
        raise ValueError("No positive support force")
    tip = arm(case.state.angle)[2]
    if case.reaction and abs(tip[2]) > 1e-8:
        raise ValueError("Cut reaction must act at ground level")
    first = weight*center[:2] - case.reaction*tip[:2]
    first[int(case.side)] += tangent*center[2]
    cop = first/normal
    moments = normal*HALF - NORMALS @ first
    loads = normal/4 * (1 + CORNERS @ (cop/[X, Y]))
    return normal, cop, moments, loads


def cases():
    # At each indexing step consider all empty/full extremes, including asymmetric loads.
    for fills in product((0., spec.PAYLOAD/3), repeat=3):
        for idx in range(3):
            stowed = State(180, fills, 0, idx)
            for sign in (-1, 1):
                yield Case("drive", stowed, sign*10, -sign*spec.ACCEL)
                yield Case("cross", stowed, sign*10, 0, True)
            for scoop in ((0.,) if fills[idx] else (0., .25)):
                for angle in (CUT, 0, 45, 90, 135, 180):
                    s = State(angle, fills, scoop, idx)
                    yield Case("sweep", s)
                    if angle == CUT:
                        for force in (-spec.DIG_FORCE, spec.DIG_FORCE):
                            yield Case("cut", s, reaction=force)
            if not fills[idx]:
                # Carry up to a quarter kg while the current bin is partially full.
                partial = list(fills)
                partial[idx] = spec.PAYLOAD/3 - .25
                for a in (CUT, 0, 45, 90, 135, 180):
                    s = State(a, tuple(partial), .25, idx)
                    yield Case("transfer", s)
                    if a == CUT:
                        for force in (-spec.DIG_FORCE, spec.DIG_FORCE):
                            yield Case("cut", s, reaction=force)


def optimise():
    """Exploit linearity in battery first moments. Tray positions are enumerated."""
    scenarios = list(dict.fromkeys(cases()))
    layouts = list(candidates())
    scores, downward = [], []
    for tx in sorted({p.tray_x for p in layouts}):
        group = [p for p in layouts if p.tray_x == tx]
        offset = np.array([p.battery for p in group]) - BASE.battery
        worst = np.full(len(group), np.inf)
        lightest = worst.copy()
        no_up = worst.copy()
        no_up_load = worst.copy()
        for case in scenarios:
            m, c, _ = properties(Layout(BASE.battery, tx), case.state)
            _, _, margins, loads = balance(m, c, case)
            a = radians(case.grade)
            delta = spec.G*cos(a)*offset[:, :2].copy()
            delta[:, int(case.side)] += (spec.G*sin(a)-case.accel)*offset[:, 2]
            delta *= BATTERY
            edge = (margins - delta @ NORMALS.T).min(axis=1)
            corner = (loads + (delta/[X, Y]) @ CORNERS.T/4).min(axis=1)
            worst = np.minimum(worst, edge)
            lightest = np.minimum(lightest, corner)
            if case.reaction <= 0:
                no_up = np.minimum(no_up, edge)
                no_up_load = np.minimum(no_up_load, corner)
        scores.extend(zip(group, worst, lightest))
        downward.extend(zip(group, no_up, no_up_load))
    # Reject predicted wheel lift. Prefer the largest minimum edge moment, then
    # the lowest pack, best minimum corner load and smallest offset from centre.
    def rank(row):
        p, moment, load = row
        return (round(moment, 8), -p.battery[2], round(load, 8), -abs(p.battery[1]))
    best = max((r for r in scores if r[2] > 0), key=rank)
    alternate = max((r for r in downward if r[2] > 0), key=rank)
    return best, next(r for r in scores if r[0] == BASE), len(scores), scenarios, alternate
