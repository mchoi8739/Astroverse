# P17 · Earth satellite constellation

[Orbital mechanics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**How does orbital plane spacing change revisit times?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. NVIDIA Warp could propagate batches of satellites on CUDA. OpenUSD could replay the resulting positions alongside a rotating Earth and a ground station.

## First build

Place one satellite in a circular orbit. Define Earth rotation, a ground site and a minimum elevation angle.

## Verification plan

Check the period and ground track before comparing the longest coverage gaps for two plane spacings.

## Completion criteria

Propagate multiple orbital planes around Earth. Draw ground tracks and calculate coverage over a chosen site. Validate a single satellite period and compare revisit intervals for two constellations.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P04 · Lagrange points](../../orbital-mechanics/P04-lagrange-points/README.md)

Next · [P14 · Satellite docking](../../space-operations/P14-satellite-docking/README.md)
