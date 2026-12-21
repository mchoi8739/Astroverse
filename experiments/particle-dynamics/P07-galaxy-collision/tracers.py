"""Replay recorded gravity for a denser, massless sample of disk light."""
import os

import numpy as np
import warp as wp

from dynamics import CASES, DT, DURATION, EPS, G, ND, NB, NH, advance, field, initial

COUNT = 131072
LIVE = ND+NB+NH


def integrate(out, device):
    history = np.load(out/"aligned.npy", mmap_mode="r")
    state = initial(CASES[0], tracers=COUNT)
    p, v, m = [a.reshape((2, LIVE+COUNT, *a.shape[1:])) for a in state]
    live = p[:, :LIVE].reshape(-1, 3)
    if (history.shape != (int(DURATION/DT)+1, len(live), 3)
            or not np.array_equal(live.astype(np.float32), history[0])
            or not history[-1].any()):
        raise ValueError("Regenerate aligned.npy with the current solver first")
    x, vel = [wp.array(a[:, LIVE:].reshape(-1, 3), dtype=wp.vec3, device=device)
              for a in (p, v)]
    sources = wp.empty(len(live), dtype=wp.vec3, device=device)
    gm = wp.array(G*m[:, :LIVE].flatten(), dtype=float, device=device)
    n = 2*COUNT
    a = wp.empty_like(x)
    phi = wp.empty(n, dtype=float, device=device)
    tmp = out/"stars.partial.npy"
    sample = np.lib.format.open_memmap(tmp, "w+", np.float32, (DURATION+1, n, 3))
    for i, pos in enumerate(history):
        sources.assign(pos)
        wp.launch(field, n, [x, sources, gm, EPS**2, a, phi], device=device)
        if i % 2 == 0:
            sample[i//2] = x.numpy()
            if not np.isfinite(sample[i//2]).all():
                raise ValueError("Nonfinite tracer position")
        if i < len(history)-1:
            wp.launch(advance, n, [x, vel, a, DT if i else DT/2, DT], device=device)
        if i % 200 == 0:
            print(f"Projected light sample at {i*DT:g} Myr", flush=True)
    del sample
    os.replace(tmp, out/"stars.npy")
