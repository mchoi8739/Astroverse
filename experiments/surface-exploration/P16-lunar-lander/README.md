# P16 · Pilot a lunar lander

[Surface exploration](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**How much fuel does a controlled lunar descent require?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. Isaac Sim could apply the commanded thrust to a PhysX rigid body. A Kit panel could show altitude, speed and remaining fuel as the lander approaches the pad.

## First build

Start above a level pad with a vertical thruster. Define dry mass, fuel, thrust limits and a throttle input.

Use the [four-metre drop](../../../docs/gravity.md) to check gravity and scene units before adding a vehicle or robot.

## Verification plan

Plot speed, altitude and fuel over time. Compare a controlled touchdown with a late braking attempt.

## Completion criteria

Start with vertical descent, throttle control, fuel use and a display of altitude and speed. Add lateral control. Demonstrate a landing within declared speed and tilt limits and a hard landing that fails the same checks.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P10 · Lunar rover](../../surface-exploration/P10-lunar-rover/README.md)

Next · [P11 · Mars exploration rover](../../surface-exploration/P11-mars-rover/README.md)
