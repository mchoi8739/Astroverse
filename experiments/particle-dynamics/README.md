# Particle dynamics

[All fields](../README.md) · [Roadmap](../../docs/roadmap.md) · [Setup](../../docs/setup.md)

Compare particle models across scales, from collisions to galaxies.

## Suggested order

1. [P06 · Globular cluster](P06-globular-cluster/README.md) — How do numerical errors change with particle count?
2. [P05 · Protoplanetary disk](P05-protoplanetary-disk/README.md) — How does a companion redistribute material in a disk?
3. [P18 · Asteroid impact and fragmentation](P18-asteroid-impact/README.md) — How does impact speed affect the largest surviving fragment?
4. [P07 · Galaxy collision](P07-galaxy-collision/README.md) — Which encounter geometry produces the longest tidal tails?

## Tools

[P07](P07-galaxy-collision/README.md#omniverse-stack) uses NVIDIA Warp on one GeForce RTX 5070 Ti for the collisionless baseline, the original gas encounter, the high-resolution merger and the [unequal encounter after isolation](P07-galaxy-collision/settled.md). NumPy handles host data and FFmpeg encodes the films. The other project guides describe proposed tools, including OpenUSD, and their verification plans.
