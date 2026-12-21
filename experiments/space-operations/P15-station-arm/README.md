# P15 · Space station robotic arm

[Space operations](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**Can a robotic arm move a payload without violating joint limits?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. Isaac Sim could run the arm controller against an OpenUSD model of the fixtures. PhysX could resolve joint limits and gripper contact during the transfer.

## First build

Fix the base and set two reachable fixture poses. Check the gripper frame against the payload frame.

## Verification plan

Track placement error, grasp retention and joint margins from pickup through release.

## Completion criteria

Use inverse kinematics to reach a payload and transfer it between fixtures. Report end-effector error, joint-limit violations and whether the payload stays attached. State how the base is constrained.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P14 · Satellite docking](../../space-operations/P14-satellite-docking/README.md)

Next · [P13 · Asteroid lander](../../space-operations/P13-asteroid-lander/README.md)
