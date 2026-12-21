# P14 · Satellite docking

[Space operations](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**Can the chaser dock and still abort an unsafe approach?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. OpenUSD could define the two docking frames. A relative orbit solver could drive the approach in Isaac Sim, with PhysX handling contact at the docking port.

## First build

Define the target frame and close the distance along one axis with bounded thrust.

## Verification plan

Log relative pose and speed at capture. Repeat outside the capture limits and verify that the chaser retreats.

## Completion criteria

Approach a target in a relative orbital frame with limited thrust. Measure position, alignment and closing speed at contact. Demonstrate a successful capture and a safe abort outside the approach limits.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P17 · Earth satellite constellation](../../orbital-mechanics/P17-satellite-constellation/README.md)

Next · [P15 · Space station robotic arm](../../space-operations/P15-station-arm/README.md)
