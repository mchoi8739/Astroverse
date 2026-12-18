"""Regenerate the P10-SR mass, static stability and load report."""
from math import atan2, degrees
from pathlib import Path

import numpy as np

from stability import (BASE, CUT, EDGES, HALF, NORMALS, X, Case, State, arm, balance,
                       optimise, properties, spec)

FULL = (1/3,)*3
CASES = [
    Case("Empty / parked", State()),
    Case("First site / 250 g", State(180, (.25, 0, 0))),
    Case("Two sites / 500 g", State(180, (.25, .25, 0), index=1)),
    Case("Goal / 750 g", State(180, (.25,)*3)),
    Case("Full / 1 kg", State(180, FULL)),
    Case("Full / uphill start", State(180, FULL), -10, .06),
    Case("Full / downhill brake", State(180, FULL), 10, -.06),
    Case("Full / left downhill", State(180, FULL), 10, 0, True),
    Case("Raised / last scoop", State(90, (1/3, 1/3, 0), .25, 2)),
    Case("Extended / last scoop", State(0, (1/3, 1/3, 0), .25, 2)),
    Case("Cut / no load", State(CUT)),
    Case("Cut / upward 20 N", State(CUT), reaction=20),
    Case("Cut / downward 20 N", State(CUT), reaction=-20),
]


def tipping_angles(center):
    return [degrees(atan2(d, center[2])) for d in HALF-NORMALS@center[:2]]


def limits(layout):
    m, center, _ = properties(layout, State(CUT))
    tip = arm(CUT)[2][0]
    up = m*spec.G*(X+center[0])/(tip+X)
    down = m*spec.G*(X-center[0])/(tip-X)
    return up, down


def report():
    best, base, count, cases, alternate = optimise()
    layout = best[0]
    out = ["# P10-SR · Placement results", "",
           "[Methods and assumptions](stability.md) · [Implementation](stability.py)", "",
           f"Evaluated {count:,} layouts against {len(cases)} states each. "
           "All positions are in the rover frame. Coordinates below use millimetres.", "",
           "| Layout | Battery X, Y, Z | Tray X, Y, Z | Worst moment (N·m) | Lightest corner (N) | Upward tip force (N) |",
           "| --- | --- | --- | ---: | ---: | ---: |"]

    def xyz(pos):
        return ", ".join(f"{x*1000:.1f}" for x in pos)

    for name, (design, moment, lightest) in (("Reference", base), ("Selected", best)):
        out.append(f"| {name} | {xyz(design.battery)} | {design.tray_x*1000:.0f}, 0, 445 | "
                   f"{moment:.3f} | {lightest:.3f} | {limits(design)[0]:.2f} |")
    up, down = limits(layout)
    out += ["", f"Worst restoring moment improved by {(best[1]/base[1]-1)*100:.1f}%. "
            f"At first cut, the theoretical vertical thresholds are {up:.2f} N upward and "
            f"{down:.2f} N downward. The upward threshold divided by 1.5 is {up/1.5:.2f} N.",
            "", "## Centres of mass and locked-body tipping angles", "",
            "Angles refer to a static incline with no braking or tool force, even for the cut posture. "
            "They exclude slip, tool interference and surface deformation.", "",
            "| Pose | kg | X, Y, Z (mm) | Nose down | Nose up | Left down | Right down |",
            "| --- | ---: | --- | ---: | ---: | ---: | ---: |"]
    for c in CASES:
        if c.grade or c.reaction:
            continue
        m, pos, _ = properties(layout, c.state)
        angles = " | ".join(f"{angle:.2f}°" for angle in tipping_angles(pos))
        out.append(f"| {c.name} | {m:.3f} | {xyz(pos)} | {angles} |")
    out += ["", "## Reactions and limiting edge", "",
            "Wheel loads in N assume equal vertical stiffness. CoP coordinates are in mm. "
            "The last two columns show the minimum signed edge moment in N·m for each layout.", "",
            "| Case | FL | FR | RL | RR | CoP X, Y | Selected edge | Reference | Selected |",
            "| --- | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: |"]
    for c in CASES:
        old = balance(*properties(BASE, c.state)[:2], c)[2].min()
        _, cop, moments, loads = balance(*properties(layout, c.state)[:2], c)
        corners = " | ".join(f"{f:.2f}" for f in loads)
        out.append(f"| {c.name} | {corners} | {xyz(cop)} | {EDGES[moments.argmin()]} | "
                   f"{old:.3f} | {moments.min():.3f} |")
    out += ["", "## Sensitivity to the tool load", "",
            "Excluding all upward tool loads changes the optimal placement. "
            f"The same grid then selects battery ({xyz(alternate[0].battery)}) mm and "
            f"tray X = {alternate[0].tray_x*1000:.0f} mm. Its limiting moment is "
            f"{alternate[1]:.2f} N·m in that narrower set. "
            f"Its empty upward tipping threshold is {limits(alternate[0])[0]:.2f} N.",
            "", "Signed values below zero indicate a violated support assumption. "
            "Do not interpret them as physical tensile ground reactions.", "",
            "| Upward force (N) | Rear-edge moment (N·m) | Minimum corner estimate (N) |",
            "| ---: | ---: | ---: |"]
    for f in (0, 15, 20, 24, 25, 30):
        st = State(CUT)
        _, _, e, wheels = balance(*properties(layout, st)[:2], Case("cut", st, reaction=f))
        out.append(f"| {f} | {e[1]:.3f} | {wheels.min():.3f} |")
    out += ["", "## Inertia tensors at the instantaneous centre of mass", "",
            "Rows and columns follow X, Y, Z in kg·m². Principal moments are in ascending order.", ""]
    for c in CASES:
        if c.grade or c.reaction:
            continue
        tensor = properties(layout, c.state)[2]
        principal = ", ".join(f"{v:.5f}" for v in np.linalg.eigvalsh(tensor))
        out += [f"### {c.name}", "", "```text",
                np.array2string(tensor, precision=5, floatmode="fixed"),
                "```", "", f"Principal moments are {principal} kg·m².", ""]
    return "\n".join(out)


if __name__ == "__main__":
    result = report()
    Path(__file__).with_name("stability-results.md").write_text(result, encoding="utf-8")
    print("Wrote stability-results.md")
