"""P07 isolated controls, matched encounters and convergence checks."""
import argparse
import csv
from pathlib import Path

import numpy as np
import warp as wp

from dynamics import CASES, DT, DURATION, EPS, NB, ND, Solver, initial, norm

OUT = Path(__file__).resolve().parents[3] / "out" / "galaxy"
wp.config.kernel_cache_dir = str(OUT / "cache")
SAMPLE = 4


def core(p):
    """Shrink a sphere around the central bulge, rejecting stripped material."""
    centre = np.median(p, axis=0)
    for radius in (6., 3., 1.5):
        inner = p[norm(p-centre) < radius]
        if len(inner) < 32:
            break
        centre = inner.mean(axis=0)
    return centre


def measure(p, parts, factor):
    centres, radii = [], []
    for block in np.split(p, parts):
        c = core(block[ND*factor:(ND+NB)*factor])
        centres.append(c)
        radii.append(np.percentile(norm(block[:ND*factor]-c), [50, 90, 99]))
    return np.array(centres), np.array(radii)


def simulate(case, device, single=None, dt=DT, factor=1, save=False, eps=EPS):
    parts = 1 if single is not None else 2
    label = case.name
    if single is not None:
        label += f"-iso{single}"
    if dt != DT:
        label += "-half"
    if factor != 1:
        label += "-double"
    if eps != EPS:
        label += "-soft"
    print("Running", label, flush=True)
    sim = Solver(initial(case, single, factor), device, eps)
    e0, l0, x0 = sim.invariants()
    steps = round(DURATION/dt)
    path = OUT / f"{label}.csv"
    movie = None
    if save:
        movie = np.lib.format.open_memmap(OUT / f"{label}.npy", "w+", np.float32,
                                          (steps+1, sim.n, 3))
    rows = []
    for i in range(steps+1):
        if i:
            sim.step(dt)
        if movie is not None:
            movie[i] = sim.p.numpy()
        if i % round(SAMPLE/dt):
            continue
        p = sim.p.numpy().astype(float)
        centres, radii = measure(p, parts, factor)
        energy, angular, x = sim.invariants()
        if not i:
            start = radii
        row = dict(myr=i*dt, separation=norm(centres[-1]-centres[0]),
                   dE=abs(energy/e0-1), dL=norm(angular-l0)/norm(l0), com=norm(x-x0))
        for j, r in enumerate(radii):
            key = "AB"[j] if parts == 2 else "disk"
            row.update({key+"_R50":r[0], key+"_R90":r[1], key+"_R99":r[2],
                        key+"_tail":r[2]-start[j, 2]})
        rows.append(row)
    if movie is not None:
        movie.flush()
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    data = {k: np.array([r[k] for r in rows]) for k in rows[0]}
    errors = [max(data[k]) for k in ("dE", "dL", "com")]
    print(label, "peak |dE/E| |dL|/L COM(kpc)", *errors, flush=True)
    if not np.isfinite(list(data.values())).all() or np.any(np.array(errors) > [0.005, 0.005, 0.03]):
        raise ValueError("Conservation failed for " + label)
    if single is not None:
        drift = [max(abs(data[k]/data[k][0]-1)) for k in ("disk_R50", "disk_R90")]
        print("peak relative change R50 R90", *drift, flush=True)
        if max(drift) > 0.20:
            raise ValueError("Isolated disk drift for " + label)
    else:
        sep = data["separation"]
        i = np.flatnonzero((sep[1:-1] < sep[:-2]) & (sep[1:-1] <= sep[2:]))[0]+1
        print("First passage", i*SAMPLE, sep[i], "tails at +200 Myr",
              data["A_tail"][i+50], data["B_tail"][i+50], flush=True)
    return data


def run(device):
    OUT.mkdir(parents=True, exist_ok=True)
    for case, side in ((CASES[0], 0), (CASES[0], 1), (CASES[1], 1), (CASES[2], 1),
                       (CASES[5], 0), (CASES[5], 1)):
        simulate(case, device, side)
    for case in CASES:
        simulate(case, device, save=case == CASES[0])
    simulate(CASES[0], device, dt=DT/2)
    simulate(CASES[0], device, factor=2)
    simulate(CASES[0], device, eps=EPS*1.5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--stage", choices=["study", "stars", "movie", "all"], default="all")
    args = parser.parse_args()
    if args.stage in ("study", "all"):
        run(args.device)
    if args.stage in ("stars", "all"):
        from tracers import integrate
        integrate(OUT, args.device)
    if args.stage in ("movie", "all"):
        from film import render
        render(OUT, args.device)
