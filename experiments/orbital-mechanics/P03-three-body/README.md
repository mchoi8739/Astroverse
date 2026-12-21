# P03 · Three-body problem

[Orbital mechanics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**When does a tiny displacement become visible?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. OpenUSD could replay both triples on one timeline so the first visible divergence can be compared with the separation curve. [P01](../P01-solar-system/playback.py) has an example of time-sampled positions.

## First build

Save one initial state and a second with a single small position offset. Record both in the same units.

## Verification plan

Plot pairwise trajectory divergence alongside energy drift at two integration step sizes.

## Completion criteria

Run a chaotic configuration twice with a small initial displacement. Plot separation and energy drift. Repeat at half the time step to check which part of the divergence is numerically resolved.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P01 · Solar System](../../orbital-mechanics/P01-solar-system/README.md)

Next · [P04 · Lagrange points](../../orbital-mechanics/P04-lagrange-points/README.md)
