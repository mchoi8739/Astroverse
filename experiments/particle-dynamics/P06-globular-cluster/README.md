# P06 · Globular cluster

[Particle dynamics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**How do numerical errors change with particle count?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. NVIDIA Warp could evaluate softened gravity on CUDA for comparison with a direct CPU sum. See [P07’s implementation](../P07-galaxy-collision/dynamics.py) for the force calculation.

## First build

Create a seeded spherical cluster. Document the velocity distribution and gravitational softening.

## Verification plan

Compare per-particle accelerations with direct summation on a small sample, then plot half-mass radius over time.

## Completion criteria

Evolve a seeded self-gravitating cluster. Compare a small GPU run with direct CPU forces, then track energy drift and half-mass radius as particle count increases.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P20 · Lunar base digital twin](../../space-operations/P20-lunar-base/README.md)

Next · [P05 · Protoplanetary disk](../../particle-dynamics/P05-protoplanetary-disk/README.md)
