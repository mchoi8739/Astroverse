"""P01. Direct Newtonian gravity in au and TDB days, with an offline DE441 snapshot."""
import csv
import json
from pathlib import Path
import platform

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "out" / "solar"
AU = 149597870.7  # km
YEAR = 365.25
DAYS = 170 * YEAR
SAMPLE = 2.5
CHECK = int(10 * YEAR / SAMPLE)
NAMES = ("Sun", "Mercury", "Venus", "Earth", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune")
KEEP = np.array([0, 1, 2, 3, 4, 6, 7, 8])
# JPL Astrodynamic Parameters, DE440. Combine Earth and Moon at their barycentre.
GM = np.array([1.32712440041279419e11, 22031.868551, 324858.592000,
               398600.435507 + 4902.800118, 42828.375816, 126712764.100000,
               37940584.841800, 5794556.400000, 6836527.100580]) * 86400**2 / AU**3
# JPL Planetary Physical Parameters, sidereal orbital periods in Julian years.
REFERENCE = np.array([0.2408467, 0.61519726, 1.0000174, 1.8808476,
                      11.862615, 29.447498, 84.016846, 164.79132]) * YEAR


def states():
    data = np.loadtxt(HERE / "horizons.csv", delimiter=",", skiprows=1)
    ids = [10, *range(1, 9)]
    if (data.shape != (18, 8) or not np.isfinite(data).all()
            or not np.array_equal(data[:, 0], np.repeat(ids, 2))
            or not np.array_equal(data[:, 1], np.tile([2451545, 2455197.5], 9))):
        raise ValueError("Expected paired J2000 and year-10 Horizons vectors in target order")
    return data[::2, 2:5] / AU, data[::2, 5:] * 86400 / AU, data[1::2, 2:5] / AU


def acceleration(r, gm):
    d = r[None, :, :] - r[:, None, :]
    rr = np.einsum("ijk,ijk->ij", d, d)
    np.fill_diagonal(rr, np.inf)
    return np.einsum("ij,ijk->ik", gm / (rr * np.sqrt(rr)), d)


def integrate(r, v, gm, step, samples, stride):
    """Yoshida fourth-order composition of three drift-kick-drift maps."""
    r, v = r.copy(), v.copy()
    w = 1 / (2 - 2 ** (1 / 3))
    a, b = w * step, (1 - 2 * w) * step
    outer, inner = a / 2, (a + b) / 2
    positions = np.empty((samples + 1, *r.shape))
    velocities = np.empty_like(positions)
    positions[0], velocities[0] = r, v
    for i in range(1, samples + 1):
        for _ in range(stride):
            r += outer * v
            v += a * acceleration(r, gm)
            r += inner * v
            v += b * acceleration(r, gm)
            r += inner * v
            v += a * acceleration(r, gm)
            r += outer * v
        positions[i], velocities[i] = r, v
    return positions, velocities


def norm(x):
    return np.linalg.norm(x, axis=-1)


def invariants(r, v, gm):
    # The common factor G cancels in relative errors.
    energy = (np.sum(v * v, axis=2) @ gm) / 2
    for i, j in zip(*np.triu_indices(len(gm), 1)):
        energy -= gm[i] * gm[j] / norm(r[:, i] - r[:, j])
    angular = (np.cross(r, v) * gm[:, None]).sum(axis=1)
    return dict(energy=float(np.max(abs(energy / energy[0] - 1))),
                angular=float(norm(angular - angular[0]).max() / norm(angular[0])))


def periods(time, helio):
    """Mean time per complete turn from the initial heliocentric longitude."""
    phase = np.unwrap(np.arctan2(helio[..., 1], helio[..., 0]), axis=0)
    turns = (phase - phase[0]) / (2 * np.pi)
    counts = np.floor(turns[-1]).astype(int)
    if np.any(counts < 1) or np.any(np.diff(turns, axis=0) <= 0):
        raise ValueError("Need at least one full, prograde, resolved revolution")
    return counts, np.array([np.interp(n, track, time) / n for n, track in zip(counts, turns.T)])


def circular_check():
    # Two solar/terrestrial masses separated by 1 au for one analytic period.
    gm = GM[[0, 3]]
    r = np.zeros((2, 3))
    r[:, 0] = [-gm[1], gm[0]] / gm.sum()
    omega = np.sqrt(gm.sum())
    v = np.cross([0, 0, omega], r)
    period = 2 * np.pi / omega
    p, _ = integrate(r, v, gm, period / 512, 4, 128)
    actual = p[:, 1] - p[:, 0]
    phase = np.arange(5) * np.pi / 2
    expected = np.column_stack([np.cos(phase), np.sin(phase), np.zeros(5)])
    return float(norm(actual - expected).max())


def run_pair(step):
    r, v, _ = states()
    tracks, errors = {}, {}
    for label, ids in (("full", np.arange(9)), ("control", KEEP)):
        print(f"Integrating {label}, step {step} d", flush=True)
        pos, vel = integrate(r[ids], v[ids], GM[ids], step, int(DAYS / SAMPLE), int(SAMPLE / step))
        errors[label] = invariants(pos, vel, GM[ids])
        tracks[label] = pos[:, 1:] - pos[:, :1]
    full, control = tracks.values()
    delta = full[:, KEEP[1:] - 1] - control
    return full, control, delta, errors


def experiment():
    time = np.arange(int(DAYS / SAMPLE) + 1) * SAMPLE
    circle = circular_check()
    coarse, _, coarse_delta, coarse_errors = run_pair(0.5)
    full, control, delta, fine_errors = run_pair(0.25)
    counts, measured = periods(time, full)
    _, coarse_period = periods(time, coarse)
    check = states()[2]
    residual = norm(full[CHECK] - (check[1:] - check[0])) * AU
    error = measured / REFERENCE - 1
    shift = norm(delta) * AU
    peak = shift.max(axis=0)
    sensitivity = norm(delta - coarse_delta).max(axis=0) * AU / peak
    drift = [*coarse_errors.values(), *fine_errors.values()]
    tests = {
        "circle": circle < 1e-6,
        "periods": np.all(abs(error) < 0.01),
        "period_refinement": np.all(abs(coarse_period / measured - 1) < 1e-4),
        "year10_ephemeris": np.all(residual < 25000),
        "initial_match": np.all(shift[0] == 0),
        "resolved_shifts": np.all(peak > 0) and np.all(sensitivity < 0.01),
        "energy": all(e["energy"] < 1e-7 for e in drift),
        "angular": all(e["angular"] < 1e-10 for e in drift),
    }
    report = {
        "python": platform.python_version(), "numpy": np.__version__,
        "circle_au": circle, "max_relative_drift": {"0.5": coarse_errors, "0.25": fine_errors},
        "periods": {name: dict(turns=int(counts[i]), days=measured[i], reference_days=REFERENCE[i],
                               relative_error=error[i], coarse_days=coarse_period[i],
                               year10_residual_km=residual[i]) for i, name in enumerate(NAMES[1:])},
        "shifts": {NAMES[j]: dict(year10_km=shift[CHECK, i], final_km=shift[-1, i],
                                  peak_km=peak[i], peak_day=time[shift[:, i].argmax()],
                                  refinement_over_peak=sensitivity[i]) for i, j in enumerate(KEEP[1:])},
        "checks": {k: bool(v) for k, v in tests.items()},
    }
    OUT.mkdir(exist_ok=True, parents=True)
    summary = json.dumps(report, indent=2, allow_nan=False)
    print(summary)
    (OUT / "results.json").write_text(summary + "\n", encoding="utf-8")
    if not all(tests.values()):
        raise SystemExit("Validation failed")
    np.savez(OUT / "tracks.npz", day=time, full_au=full, control_au=control,
             full_names=NAMES[1:], control_names=[NAMES[j] for j in KEEP[1:]])
    with (OUT / "separation.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["day", *(NAMES[j] + "_km" for j in KEEP[1:])])
        writer.writerows(np.column_stack([time, shift]))


if __name__ == "__main__":
    experiment()
