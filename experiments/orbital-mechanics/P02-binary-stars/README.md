# P02 · Binary stars

[Orbital mechanics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**How accurately can we reproduce a circular binary orbit?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. After the CPU period check, an OpenUSD replay could show both stars orbiting a stationary barycentre. [P01's exporter](../P01-solar-system/playback.py) shows how to store positions at each time sample.

## First build

Choose masses and separation. Set opposing velocities so the barycentre stays at rest.

## Verification plan

Measure the return period against T = 2π√(a³/G(M₁ + M₂)), where a is the separation. Repeat with half the step.

## Completion criteria

Start two masses in circular orbits about their barycentre. Compare the simulated period with the two-body solution. Track centre-of-mass drift, energy and angular momentum over several periods.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P12 · Walking on the Moon](../../surface-exploration/P12-lunar-walking/README.md)

Next · [P01 · Solar System](../../orbital-mechanics/P01-solar-system/README.md)
