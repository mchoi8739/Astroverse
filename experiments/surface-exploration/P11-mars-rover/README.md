# P11 · Mars exploration rover

[Surface exploration](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**Can the rover avoid obstacles while reaching a waypoint?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. Isaac Sim could pair a camera and RTX lidar with a rover on an OpenUSD course. PhysX could simulate wheel contact under Martian gravity using [P10’s driving model](../P10-lunar-rover/drive.py) as a starting point.

## First build

Add a calibrated camera and lidar to the rover. Save a repeatable map with one obstacle and one goal.

Use the [four-metre drop](../../../docs/gravity.md) to check gravity and scene units before adding a vehicle or robot.

## Verification plan

Compare manual and autonomous runs from the same pose. Report contacts, path length and final position error.

## Completion criteria

Equip the rover with a camera and lidar. Set gravity to 3.71 m/s² and drive a route manually before adding autonomous obstacle avoidance. Replay a fixed obstacle course and report collisions and distance from the goal.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P16 · Pilot a lunar lander](../../surface-exploration/P16-lunar-lander/README.md)

Next · [P12 · Walking on the Moon](../../surface-exploration/P12-lunar-walking/README.md)
