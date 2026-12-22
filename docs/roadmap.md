# Astroverse · 20 projects

[Home](../README.md) · [Windows setup](setup.md) · [Research log](log/README.md)

The [P10 lunar rover](../experiments/surface-exploration/P10-lunar-rover/progress.md) has completed a repeatable simulated return. The [four-metre drop](gravity.md) is a separate introductory exercise and does not count toward the twenty projects.

## How to use this list

The [catalog](../experiments/README.md) groups the projects by subject. The P numbers preserve the original idea list. Read from top to bottom for a suggested build order. Each phase reuses a model, scene or measurement from earlier work. The order can change without renumbering the projects.

1. Choose one unchecked project. Mark it **In progress** and open its linked project guide.
2. Start with the smallest scene described below. Before running it, specify units, assumptions, an expected result and a tolerance or observable pass condition.
3. Record the launch command, inputs, software versions, measured results, failures and limits in the [research log](log/README.md). Include a seed for randomized scenes.
4. Check the box only after a repeatable run meets the stated criterion. Link the evidence next to the box. If interrupted, leave the next action in the log.

## 1 · Learn to drive, land and walk

Use Isaac Sim, PhysX and OpenUSD to explore how contact, traction and control change under different surface gravities.

- [x] **[P10 · Lunar rover](../experiments/surface-exploration/P10-lunar-rover/README.md)** — Completed the 10 m baseline, [collector comparison](../experiments/surface-exploration/P10-lunar-rover/survey.md), [Talon control comparison](../experiments/surface-exploration/P10-lunar-rover/adaptive.md) and [three-site return](../experiments/surface-exploration/P10-lunar-rover/sortie.md). Two runs returned 903.87 g by bin mass. The report records limits on transfer tracking and hardware validation.
- [ ] **[P16 · Pilot a lunar lander](../experiments/surface-exploration/P16-lunar-lander/README.md)** — Start with vertical descent, throttle control, fuel use and a display of altitude and speed. Add lateral control. Demonstrate a landing within declared speed and tilt limits and a hard landing that fails the same checks.
- [ ] **[P11 · Mars exploration rover](../experiments/surface-exploration/P11-mars-rover/README.md)** — Equip the rover with a camera and lidar. Set gravity to 3.71 m/s² and drive a route manually before adding autonomous obstacle avoidance. Replay a fixed obstacle course and report collisions and distance from the goal.
- [ ] **[P12 · Walking on the Moon](../experiments/surface-exploration/P12-lunar-walking/README.md)** — Give a legged robot a short walking task. Replay the same gait under terrestrial and lunar gravity, then tune it for the Moon. Record falls, foot contacts and distance travelled before and after tuning.

## 2 · Build an orbital mechanics toolkit

Use explicit units and reference frames. Validate a small CPU model before scaling it with Warp. Export trajectories to OpenUSD for playback.

- [ ] **[P02 · Binary stars](../experiments/orbital-mechanics/P02-binary-stars/README.md)** — Start two masses in circular orbits about their barycentre. Compare the simulated period with the two-body solution. Track centre-of-mass drift, energy and angular momentum over several periods.
- [x] **[P01 · Solar System](../experiments/orbital-mechanics/P01-solar-system/README.md)** — [Two repeatable 170-year runs](log/2026-12-21.md#p01-solar-system-and-jupiters-influence) matched all eight reference periods within 0.017%. Removing Jupiter shifted Saturn's heliocentric position by 19.45 million km at year 10.
- [ ] **[P03 · Three-body problem](../experiments/orbital-mechanics/P03-three-body/README.md)** — Run a chaotic configuration twice with a small initial displacement. Plot separation and energy drift. Repeat at half the time step to check which part of the divergence is numerically resolved.
- [ ] **[P04 · Lagrange points](../experiments/orbital-mechanics/P04-lagrange-points/README.md)** — Implement the circular restricted three-body problem in a rotating frame. Locate all five equilibrium points, check residual acceleration and compare perturbed trajectories near L1 and L4 for a specified mass ratio.
- [ ] **[P17 · Earth satellite constellation](../experiments/orbital-mechanics/P17-satellite-constellation/README.md)** — Propagate multiple orbital planes around Earth. Draw ground tracks and calculate coverage over a chosen site. Validate a single satellite period and compare revisit intervals for two constellations.

## 3 · Operate spacecraft and robots

Connect orbital motion to local control. Document the transformation between the inertial frame and each vehicle or worksite frame.

- [ ] **[P14 · Satellite docking](../experiments/space-operations/P14-satellite-docking/README.md)** — Approach a target in a relative orbital frame with limited thrust. Measure position, alignment and closing speed at contact. Demonstrate a successful capture and a safe abort outside the approach limits.
- [ ] **[P15 · Space station robotic arm](../experiments/space-operations/P15-station-arm/README.md)** — Use inverse kinematics to reach a payload and transfer it between fixtures. Report end-effector error, joint-limit violations and whether the payload stays attached. State how the base is constrained.
- [ ] **[P13 · Asteroid lander](../experiments/space-operations/P13-asteroid-lander/README.md)** — Adapt the lander to a rotating body with weak, position-dependent gravity. Compare two descent strategies and record contact speed, rebound and whether the vehicle remains on the surface.
- [ ] **[P20 · Lunar base digital twin](../experiments/space-operations/P20-lunar-base/README.md)** — Combine terrain, lighting, a landing zone and rover operations. Select a documented site or facility as the reference. Check dimensions and illumination against its data and replay a supply route. Label a synthetic-only prototype as a simulation until a reference is available.

## 4 · Scale from particles to galaxies

Reuse the orbital tests before increasing particle counts. Record force approximations, softening length, time step, GPU memory use and elapsed time.

- [ ] **[P06 · Globular cluster](../experiments/particle-dynamics/P06-globular-cluster/README.md)** — Evolve a seeded self-gravitating cluster. Compare a small GPU run with direct CPU forces, then track energy drift and half-mass radius as particle count increases.
- [ ] **[P05 · Protoplanetary disk](../experiments/particle-dynamics/P05-protoplanetary-disk/README.md)** — Initialize an orbiting particle disk and introduce a perturber. Check the unperturbed rotation curve and compare radial density profiles. Document which gas, collision and self-gravity effects are included.
- [ ] **[P18 · Asteroid impact and fragmentation](../experiments/particle-dynamics/P18-asteroid-impact/README.md)** — Model a collision with an explicit breakup rule. Compare two impact speeds and report mass balance, momentum residual and the fragment speed distribution. Describe the limits of the breakup model.
- [x] **[P07 · Galaxy collision](../experiments/particle-dynamics/P07-galaxy-collision/README.md)** — Completed [six isolated controls, six encounters and three numerical checks](log/2026-12-19.md#p07-galaxy-collision-and-disk-inclination). Compared mass ratio, speed, approach geometry, inclination and halo scale using core separation and the change in outer disk radius. [Film verification](log/2026-12-21.md#p07-film-verification). The collisionless study, [gas encounter](../experiments/particle-dynamics/P07-galaxy-collision/starburst.md), [high-resolution extension](../experiments/particle-dynamics/P07-galaxy-collision/deep.md) and [unequal encounter after 500 Myr of isolation](../experiments/particle-dynamics/P07-galaxy-collision/settled.md) all use [one RTX 5070 Ti](../experiments/particle-dynamics/P07-galaxy-collision/README.md#omniverse-stack).

## 5 · Model what an observer sees

Keep the physical calculation separate from display settings. Save the observer geometry and exposure assumptions with each result.

- [ ] **[P19 · Space telescope](../experiments/observational-astrophysics/P19-space-telescope/README.md)** — Simulate a star field with a point-spread function, exposure and detector noise. Compare measured source widths and signal-to-noise ratios across exposures with model predictions.
- [ ] **[P08 · Black hole gravitational lensing](../experiments/observational-astrophysics/P08-black-hole-lensing/README.md)** — Trace light rays past a nonrotating black hole. Check weak-field deflection against the analytical limit and test image convergence near the shadow as integration steps shrink.
- [ ] **[P09 · Black hole accretion disk](../experiments/observational-astrophysics/P09-accretion-disk/README.md)** — Add an emitting disk to the ray tracer. Compare face-on and inclined views with and without Doppler and gravitational shifts. Measure the brightness asymmetry and distinguish prescribed emission from any simulated gas dynamics.
