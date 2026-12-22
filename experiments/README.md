# Experiment catalog

[Astroverse](../README.md) · [Progress checklist](../docs/roadmap.md) · [Research log](../docs/log/README.md)

Browse by subject. Project IDs refer to the original idea list and remain stable if the suggested order changes.

## [Surface exploration](surface-exploration/README.md)

Build vehicles and robots that move under different surface gravities.

- [P10 · Lunar rover](surface-exploration/P10-lunar-rover/README.md)
- [P16 · Pilot a lunar lander](surface-exploration/P16-lunar-lander/README.md)
- [P11 · Mars exploration rover](surface-exploration/P11-mars-rover/README.md)
- [P12 · Walking on the Moon](surface-exploration/P12-lunar-walking/README.md)

## [Orbital mechanics](orbital-mechanics/README.md)

Validate orbital motion before using it in a spacecraft scenario.

- [P02 · Binary stars](orbital-mechanics/P02-binary-stars/README.md)
- [P01 · Solar System](orbital-mechanics/P01-solar-system/README.md)
- [P03 · Three-body problem](orbital-mechanics/P03-three-body/README.md)
- [P04 · Lagrange points](orbital-mechanics/P04-lagrange-points/README.md)
- [P17 · Earth satellite constellation](orbital-mechanics/P17-satellite-constellation/README.md)

## [Space operations](space-operations/README.md)

Connect vehicle motion and robotic control to a mission objective.

- [P14 · Satellite docking](space-operations/P14-satellite-docking/README.md)
- [P15 · Space station robotic arm](space-operations/P15-station-arm/README.md)
- [P13 · Asteroid lander](space-operations/P13-asteroid-lander/README.md)
- [P20 · Lunar base digital twin](space-operations/P20-lunar-base/README.md)

## [Particle dynamics](particle-dynamics/README.md)

Compare particle models across scales, from collisions to galaxies.

- [P06 · Globular cluster](particle-dynamics/P06-globular-cluster/README.md)
- [P05 · Protoplanetary disk](particle-dynamics/P05-protoplanetary-disk/README.md)
- [P18 · Asteroid impact and fragmentation](particle-dynamics/P18-asteroid-impact/README.md)
- [P07 · Galaxy collision](particle-dynamics/P07-galaxy-collision/README.md) · [Three models on one GPU](particle-dynamics/P07-galaxy-collision/README.md#omniverse-stack)

## [Observational astrophysics](observational-astrophysics/README.md)

Predict what a camera or telescope would measure.

- [P19 · Space telescope](observational-astrophysics/P19-space-telescope/README.md)
- [P08 · Black hole gravitational lensing](observational-astrophysics/P08-black-hole-lensing/README.md)
- [P09 · Black hole accretion disk](observational-astrophysics/P09-accretion-disk/README.md)

## Adding a runnable experiment

Keep the entry point and project-specific code beside the project README. Document the launch command from the repository root, dependencies, input sources, units, expected output and a repeatable test. Keep generated scenes and measurements under the ignored root `out/` directory. Link a dated result from the project guide and update the roadmap.
