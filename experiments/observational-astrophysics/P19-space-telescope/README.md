# P19 · Space telescope

[Observational astrophysics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**How does exposure time affect detection of faint stars?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. A custom NVIDIA Warp kernel could distribute stellar flux across detector pixels using the chosen point-spread function. The photometry checks would use the simulated counts before display scaling.

## First build

Render a synthetic star field with known fluxes, pixel scale and a specified point-spread function.

## Verification plan

Compare aperture flux, image width and signal-to-noise ratio over repeated noise realizations at two exposures.

## Completion criteria

Simulate a star field with a point-spread function, exposure and detector noise. Compare measured source widths and signal-to-noise ratios across exposures with model predictions.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P07 · Galaxy collision](../../particle-dynamics/P07-galaxy-collision/README.md)

Next · [P08 · Black hole gravitational lensing](../../observational-astrophysics/P08-black-hole-lensing/README.md)
