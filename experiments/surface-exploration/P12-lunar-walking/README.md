# P12 · Walking on the Moon

[Surface exploration](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**Which gait settings keep a legged robot upright on the Moon?**

## Omniverse stack

**Planned.** No Omniverse components have been used yet. Isaac Sim could replay the same gait under two gravity settings. PhysX contact reports could track when each foot touches or leaves the surface.

## First build

Choose a legged model, initial posture and fixed walking interval. Record foot contacts.

Use the [four-metre drop](../../../docs/gravity.md) to check gravity and scene units before adding a vehicle or robot.

## Verification plan

Compare distance and falls for the same controller under both gravities, then repeat with lunar tuning.

## Completion criteria

Give a legged robot a short walking task. Replay the same gait under terrestrial and lunar gravity, then tune it for the Moon. Record falls, foot contacts and distance travelled before and after tuning.

## Run record

Planned. No project launcher or measured results yet. Add the command, inputs, pass criteria and a dated evidence link after the first run.

---

Previous · [P11 · Mars exploration rover](../../surface-exploration/P11-mars-rover/README.md)

Next · [P02 · Binary stars](../../orbital-mechanics/P02-binary-stars/README.md)
