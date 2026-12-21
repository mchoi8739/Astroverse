# P05 · Protoplanetary disk

[Particle dynamics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**How does a companion redistribute material in a disk?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. NVIDIA Warp could advance disk tracers on CUDA with and without the perturber. The [P07 tracer code](../P07-galaxy-collision/tracers.py) illustrates how to follow a prescribed gravitational field.

## First build

Initialize circular tracer orbits in a central potential. Save the random seed and initial radial bins.

## Verification plan

Plot density changes against a control without the companion, using identical bins and sampling times.

## Completion criteria

Initialize an orbiting particle disk and introduce a perturber. Check the unperturbed rotation curve and compare radial density profiles. Document which gas, collision and self-gravity effects are included.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P06 · Globular cluster](../../particle-dynamics/P06-globular-cluster/README.md)

Next · [P18 · Asteroid impact and fragmentation](../../particle-dynamics/P18-asteroid-impact/README.md)
