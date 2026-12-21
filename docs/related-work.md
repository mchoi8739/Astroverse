# Where has Omniverse been used in space research?

[Roadmap](roadmap.md) · [Research log](log/2026-12-21.md)

The closest matches to the [P10 sample return](../experiments/surface-exploration/P10-lunar-rover/sortie.md) cover different parts of the mission. **OmniLRS** models where the rover drives, **L-REX** models digging, and **Space Robotics Bench** offers repeatable grasping tasks. A single public project covering the full Astroverse roadmap did not emerge from this review.

## How to read the evidence

We checked the 20 roadmap topics on 2026-12-21 against public papers, preprints, theses, project documentation, repositories and demonstrations. We searched for each topic with Omniverse, Kit, Isaac Sim, Isaac Lab and related terms. We used the methods or implementation descriptions to distinguish the physics solver from the scene, sensors and display. This was a targeted search. We did not run the external code or independently verify reported performance.

| Evidence | Projects | Interpretation |
| --- | ---: | --- |
| Core task | 6 | A source describes an implementation of the central task in Omniverse Kit, Isaac Sim or Isaac Lab. Some are community demos. The label makes no claim about passing Astroverse checks. |
| Component | 4 | The source demonstrates a relevant operation such as visual navigation or capture. A key part of the proposed mission remains unverified. |
| Warp | 2 | The author documents a standalone NVIDIA Warp implementation. We could not establish an Omniverse runtime. |
| Unconfirmed | 8 | We found no sufficiently specific implementation on the named platforms. The links give independent scientific references or explain why a candidate fell short. |

Counts refer to roadmap topics. One source can cover multiple topics. Isaac Lab is identified separately where the paper specifies a different physics backend. CUDA, Warp, OpenUSD and NVIDIA hardware alone do not establish that Omniverse ran the experiment. An unconfirmed match leaves the question open.

## Surface exploration

| Project | Evidence | What was actually done | Useful comparison for Astroverse |
| --- | --- | --- | --- |
| P10 · Lunar rover | Core task | The University of Luxembourg and Tohoku University describe [OmniLRS](https://arxiv.org/pdf/2309.08997). Its [Isaac Sim implementation](https://github.com/OmniLRS/OmniLRS) includes a replica of the Lunalab test facility, terrain from lunar elevation maps, procedural rocks and lighting from ephemerides. [SoftServe's L-REX](https://assets.softserveinc.com/brochures/l-rex-lunar-robotic-excavator-softserve.pdf) describes excavation in icy regolith using Isaac Sim, Warp and Modelica. | Validate tool forces independently of how convincing the disturbed soil looks. The L-REX product brief gives no common test bed for comparing collector efficiencies. |
| P11 · Mars rover | Core task | DGIST's [MarsLab preprint](https://arxiv.org/html/2609.34702v1) and [project videos](https://kimhoyun-robotair.github.io/MarsLab/) show a Perseverance-class rover in Isaac Sim with HiRISE terrain, ROS 2 sensors and reference trajectories. The team varied dust and lighting to test localization. | Replay one route with camera and lidar. Report localization drift separately from collisions and distance to goal. |
| P12 · Lunar walking | Core task | A [Stanford preprint](https://arxiv.org/html/2610.30080v1) compares 12 learned Unitree G1 policies across gravity, terrain and contact conditions. It reports Isaac Lab 3.0 with Newton and MuJoCo Warp. | Run a fixed Earth policy on the Moon before tuning. Hold terrain and contact settings constant to isolate gravity. The paper supports Isaac Lab use, without establishing a Kit rendering requirement. |
| P16 · Lunar lander | Core task | Florida Tech's [DreamLander preprint](https://arxiv.org/html/2611.12824v1) uses Isaac Lab and PhysX to train a six-degree-of-freedom terminal descent controller with a constant downward acceleration of 1.62 m/s². | Test terminal guidance against a simple throttle controller under identical initial conditions. Include hard landings and propellant use. |

## Orbital mechanics

| Project | Evidence | What was actually done | Useful comparison for Astroverse |
| --- | --- | --- | --- |
| P01 · Solar System | Core task | The community [sim.warp_nbody extension](https://github.com/Charbel199/sim.warp_nbody) for Omniverse Kit includes a star, eight planets and an asteroid belt. Warp computes pairwise gravity. | Check the epoch, units, initial states and period errors before treating the preset as an ephemeris model. |
| P02 · Binary stars | Unconfirmed | The same extension's “Binary Galaxy” preset contains two stellar disks. A binary star orbit is a different test. [REBOUND](https://github.com/hannorein/rebound) provides an independent N-body integrator. | Test the analytic period and barycentre drift first. |
| P03 · Chaotic three-body motion | Unconfirmed | A general-purpose gravity kernel can evolve three masses. The documentation reviewed did not demonstrate the paired perturbation experiment. [REBOUND](https://github.com/hannorein/rebound) is a useful reference. | Compare the separation histories at two step sizes before interpreting divergence. |
| P04 · Lagrange points | Unconfirmed | [JPL's three-body orbit service](https://ssd-api.jpl.nasa.gov/doc/periodic_orbits.html) supplies all five locations in normalized rotating coordinates. | Match mass ratio and frame before measuring residual accelerations and perturbing L1 and L4. |
| P17 · Earth satellite constellation | Unconfirmed | [SoftServe's presentation](https://info.softserveinc.com/hubfs/files/omv-simulation-first-space-mission-design.pdf?hsLang=uk-ua#page=47) lists constellation dynamics as a development direction. It does not provide a reproducible coverage study. | Compare orbital planes with [Orekit's Walker constellation builder](https://www.orekit.org/site-orekit-12.1.3/apidocs/org/orekit/orbits/WalkerConstellation.html) and measure revisit intervals for a specified site. |

## Space operations

| Project | Evidence | What was actually done | Useful comparison for Astroverse |
| --- | --- | --- | --- |
| P13 · Asteroid landing | Component | Arion Zimmermann's [master's thesis, sections 4 and 7.4](https://arion.sh/assets/docs/coffee-report.pdf) uses Isaac Sim to render rotating asteroid models for pose estimation. | This covers perception. The rotating gravity field, touchdown and rebound still need their own tests. |
| P14 · Satellite docking | Component | The US Naval Research Laboratory's [APIARY paper](https://arxiv.org/html/2512.03729v1) describes Isaac Lab zero-gravity training, Gazebo checks, ground tests at NASA Ames and real Astrobee motion inside the ISS. The authors list orbital rendezvous and docking as follow-on work. | Reuse the pose and velocity tests. Add relative orbital motion, capture contact and a safe abort for two independent spacecraft. |
| P15 · Station arm | Component | [Space Robotics Bench](https://github.com/AndrejOrsula/space_robotics_bench) uses Isaac Sim and Isaac Lab for [fixed-base capture and sample collection](https://andrejorsula.github.io/space_robotics_bench/envs/manipulation.html). Aalborg University's [SKYWALKER thesis](https://projekter.aau.dk/skywalker-autonomous-control-of-a-free-floating-space-manipulator-in-simulated-microgravity-using-re-27290bfc.html) reports grasping with a mobile base on a frictionless floor in Isaac Lab. Its final traversal remained unsolved. | Compare base constraints and report payload retention during fixture-to-fixture transfer. |
| P20 · Lunar base | Component | JPL and California State University, Northridge presented [VIRCLE at LSIC](https://wiki.lnf.infn.it/_media/strutture/roma1/experiments/ams2/2314-2023_10_lsic_fall_meeting_program_book.pdf#page=34). Their Omniverse prototype uses lunar altimetry and a CADRE rover model. They also describe a Chrono model for wheel and soil interaction. | This supports a shared surface environment. Validate dimensions, lighting and a supply route against a specific facility before calling it a base digital twin. |

## Particle dynamics

| Project | Evidence | What was actually done | Useful comparison for Astroverse |
| --- | --- | --- | --- |
| P05 · Protoplanetary disk | Unconfirmed | A disk of orbiting points does not by itself demonstrate a gas response to a planet. [FARGO3D](https://fargo3d.github.io/documentation/intro.html) models disk hydrodynamics and embedded planets. | Label a collisionless calculation explicitly. Compare radial profiles with and without a perturber. |
| P06 · Globular cluster | Unconfirmed | The [Kit extension](https://github.com/Charbel199/sim.warp_nbody) offers a self-gravitating uniform sphere. Its description does not establish a cluster evolution study. [NBODY6++GPU](https://github.com/nbody6ppgpu/Nbody6PPGPU-beijing) is a dedicated stellar dynamics code. | Specify the initial virial ratio, track half-mass radius and test energy drift. |
| P07 · Galaxy collision | Core task | [sim.warp_nbody](https://github.com/Charbel199/sim.warp_nbody) includes colliding galaxy disks. Warp computes softened gravity and the extension sends positions to USD/Fabric. Its documented integration updates velocity before position and its collision rule merges overlaps. | Compare the rendering path separately from the dynamics. For collisionless tidal tails, preserve stellar tracers and test disk stability in isolation. [Barnes](https://arxiv.org/abs/1510.03653) examines how galaxy structure affects the tidal response. |
| P18 · Asteroid impact | Unconfirmed | A merging rule cannot predict a fragment spectrum. A [study of DART-like impacts](https://arxiv.org/abs/2403.00683) uses shock-physics smoothed particle hydrodynamics and varies target structure. | Report mass and momentum residuals before interpreting fragment speeds. |

## Observational astrophysics

| Project | Evidence | What was actually done | Useful comparison for Astroverse |
| --- | --- | --- | --- |
| P08 · Black hole lensing | Warp | [Sagittarius](https://github.com/amirh0ss3in/Sagittarius) describes an adaptive integrator for light rays in Schwarzschild spacetime. The author uses NVIDIA Warp and CUDA. | Test weak-field deflection and step convergence near the shadow before adjusting image contrast. |
| P09 · Accretion disk | Warp | [Sagittarius](https://github.com/amirh0ss3in/Sagittarius) also describes a volumetric disk on a cylindrical grid. [NASA's visualization](https://science.nasa.gov/svs/black-hole-with-accretion-disk-visualization/) illustrates lensing and relativistic beaming. | Switch frequency shifts on and off at fixed inclination. Treat the cinematic disk model separately from any claim of relativistic gas dynamics. |
| P19 · Space telescope | Unconfirmed | [STScI's STPSF](https://www.stsci.edu/jwst/science-planning/proposal-planning-toolbox/psf-simulation-tool) computes JWST point-spread functions from optical path differences. | Compare simulated star widths and noise with an instrument-specific prediction. A sky background alone cannot test the detector. |

## Two comparisons worth running

**P10 · Can a collector ranking survive contact calibration?** The [wheel deformation study](https://arxiv.org/abs/2408.13468) combines single-wheel experiments with discrete-element results to fit a force-to-deformation relationship for Isaac Sim. A scoop needs its own calibration. Measure force versus penetration depth in a documented simulant, then repeat the [100 matched packings](../experiments/surface-exploration/P10-lunar-rover/survey.md) and check whether the ranking by grams per joule changes. Report estimated motor energy and measured electrical energy separately if hardware data become available.

**P07 · Can a viewer reproduce the measurement?** [Schneider et al.](https://experts.arizona.edu/en/publications/nvidia-index-accelerated-computing-for-visualizing-chollas-galact/) used Cholla for gas dynamics and NVIDIA IndeX for visualization. NVIDIA also shows [galactic winds in Omniverse](https://www.nvidia.com/en-eu/omniverse/scientific-visualization/). For the [galaxy encounter](../experiments/particle-dynamics/P07-galaxy-collision/README.md), export particle IDs, timestamps, units and positions. Recalculate the tidal extent from the exported positions before adding synthetic light. The winds example illustrates a visualization workflow, while the galaxy encounter tests gravitational dynamics.
