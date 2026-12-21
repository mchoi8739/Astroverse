# P09 · Black hole accretion disk

[Observational astrophysics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**How do viewing angle and frequency shifts change the image?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. NVIDIA Warp could evaluate emission and frequency shifts where [P08 rays](../P08-black-hole-lensing/README.md) intersect the disk. The brightness comparison would use the same rays with the shifts switched off.

## First build

Add a thin emitting annulus to the lensing model. Fix the emissivity law and observer frequency band.

## Verification plan

Compare approaching and receding fluxes at fixed exposure for two inclinations, toggling each shift separately.

## Completion criteria

Add an emitting disk to the ray tracer. Compare face-on and inclined views with and without Doppler and gravitational shifts. Measure the brightness asymmetry and distinguish prescribed emission from any simulated gas dynamics.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P08 · Black hole gravitational lensing](../../observational-astrophysics/P08-black-hole-lensing/README.md)
