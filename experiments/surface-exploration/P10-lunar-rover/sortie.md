# P10-SR · Three-site sample return

[Project](README.md) · [Mission criteria](mission.md) · [Progress](progress.md) · [Run log](../../../docs/log/2026-12-19.md)

**[Return film](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Homecoming.mp4)** · [Offline field log](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Log.html) · [Mission archive](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Data.zip) · [Scenes, pilot trials and checksums](downloads.md#return-to-the-lander)

[Site inventory](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Manifest.csv) · [206 particle paths](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Particles.csv) · [Route](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Route.csv) · [Mission results](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Results.json)

**The simulated rover returned 903.870 g in three closed wells.** Two runs with the same seeds produced identical station records, raw measurement arrays, transit traces and hill traces. The rover stopped 5.23 mm from the handoff mark. This is a segmented, level-route demonstration under 1.62 m/s². The separate 10° test used the full 1 kg payload allowance.

The acceptance measure is the mass of all bodies inside each sealed bin, with their original site IDs. A stricter transfer measure requires a sampled sequence of tool contact, lift, carry, arrival over the bin and sustained retention. The two measures answer different questions. **Only B passed the 200 g soil threshold using the strict transfer measure.** Do not use the total payload to infer the efficiency of the scoop.

## What returned

| Site · seed | Passes / stops | Soil (g) | Chips (g) | Sealed (g) | Strict soil / chips (g) | Bodies | Estimated drive energy during sampling (J) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · 940 | 6 / 0 | 205.143 | 80.135 | 285.278 | 190.585 / 80.135 | 65 | 433.87 |
| B · 941 | 5 / 1 | 217.638 | 67.661 | 285.298 | 202.505 / 67.661 | 65 | 380.82 |
| C · 942 | 6 / 1 | 201.828 | 131.466 | 333.294 | 187.710 / 126.584 | 76 | 452.51 |
| **Total** | **17 / 2** | **624.609** | **279.261** | **903.870** | **580.799 / 274.379** | **206** | **1,267.20** |

Each site contributed four bodies outside the original centre-based trace. The strict total was 855.179 g. The mass gap was 48.692 g. C had just **0.039 g** of margin to the one-third kilogram cap, much less than one simulated soil parcel. There is no demonstrated robustness to uncertainty in a balance or a different packing.

### What happened at the lip

An independent check of saved poses found evidence of transport for all 206 returned bodies. Each started below 290 mm. During a lift, the particle volume intersected the original Talon capture envelope above 290 mm at two or more recorded times. During the same pass, the centre was then observed above the rim within the 200 mm square hopper area. Chips use the radius of their inscribed sphere. This is a sparse geometric check. It does not establish uninterrupted contact.

For the 12 bodies that missed the original score, seven or eight lift snapshots per ID showed volume overlap and none of those snapshots put the centre inside the envelope. At the last overlap, centres were 0.102–2.518 mm outside the envelope near the teeth. The smallest particle radius in this set was 5.610 mm. The per-ID file `passage.csv` retains both the original score and the independent observations. A body seen on multiple passes counts only once at return.

| Acceptance item | Observation | Interpretation |
| --- | --- | --- |
| Route | Stations at 6, 14 and 22 m. The maximum sampled position was 23.036 m. Accumulated longitudinal travel was 48.640 m including local digging motion. | Inside the 100 m radius and 240 m distance limits. The rover reversed along the same corridor. |
| Sampling and identity | Three separate beds. Six RTX photographs at 1.5 s and after closure, with tick and site in `images.json`. | All three bins contained at least 200 g of soil and 50 g of chips. The photographs use a virtual external camera. |
| Closure | 0.500 L per well. Each shutter stayed within 0.006 mm of its target for 360 ticks. During transit, 499 checks across loaded legs found no ID out of its assigned well within a 0.5 mm tolerance. | Checks covered the final stop. The largest geometric overrun relative to ideal wall bounds was 0.0283 mm. |
| Arrival | Handoff offset 0.005229 m after braking. Minimum separation of the modeled envelopes was 0.745 m. | Within 1 m. No crossing of the lander exclusion boundary. No docking or unloading. |
| Time | 299.78 s transit, 1,309.10 s sampling, 420 s allowed for inspection and handling. | 33 min 49 s of a 120 min daylight budget. |
| Energy | 48.163 Wh estimated consumption plus 9.633 Wh reserve. | 150.525 Wh of the 208.320 Wh usable allocation remained after setting aside the reserve. No solar input. |

The [energy model](sizing.py) applies 53 W continuously, another 45 W during transit and 40 W during sampling. Handling allocates a minute before and after each station and one minute at delivery. These are planning allowances. The separate [motor estimate](drive_energy.py) integrates seven drive channels at 120 Hz, including the withdrawal maneuvers. It excludes shutter power, avionics, heating and standby loads. Adding it to the pack budget would double count part of the sampling load.

## How the run works

1. [Station simulation](field_site.py) keeps the rover, shutter and loose material active for every cut at one site. Four staggered layers of 12–16 mm soil proxies and loose cuboid chips sit on a 35 mm central rise with open edges. The long strip is a controlled feed bed. Previous passes can displace grains and leave empty patches. No material is replenished between passes. Talon advances during cutting and brakes before transfer.
2. [Collection](collect.py) stops feed on the first measured vertical contact load above 15 N. B reached 22.679 N and C reached 17.175 N. Both withdrew for four seconds and resumed on disturbed material. Recovery cost an estimated 2.433 and 2.643 J respectively. The cutoff reacts to an impulse after it occurs. It cannot limit its peak.
3. The bin has an 82 mm square opening and a 74.36 mm effective depth. A 22 g shutter travels 96 mm in two seconds under a prismatic drive capped at 8 N. The mass controller uses all contained IDs. It raises the arm for small remaining capacities and reduces cut feed below 55 g of headroom. A previous controller that stopped on the strict trace alone overfilled A and C. The new controller still checks mass after a pour, so a large final scoop can fail the cap.
4. [Transit](field_transit.py) runs four independent PhysX legs. In each leg the arm stows, then wheel speeds ramp toward 0.20 m/s with feedback from lateral error and heading. The controller brakes with a nominal 0.05 m/s² deceleration. The reference surface is a rigid plane. Every loaded body is dynamic. Transfer between stages preserves bin-relative poses and IDs, resets velocity and locates each load in a separate fixed well. Previously loaded wells keep their last transit poses while another station is sampled. Sampling scenes budget a third of a kilogram of ballast per prior station. The software does not simulate tray rotation or shake those other wells during digging.
5. [Acceptance checks](field_route.py) chain measured longitudinal endpoints. Each new scene starts aligned to the corridor. Cross-track error and heading do not accumulate across scene boundaries. The handoff is at the origin. The stationary lander at X = −3.25 m has a 1.65 m exclusion radius, with a further 0.85 m aft allowance for the rover. Proximity is an envelope test. The decorative lander mesh does not drive the solver.

### Mobility under full load

The [flat and inclined tests](field_hill.py) used the same loaded mass properties, a rigid pad and 120 Hz CPU PhysX. Rotating the gravity vector in pad coordinates reproduced a uniform grade. Wheel drive bias compensated for gravity. Slip is one minus chassis displacement divided by mean wheel travel. Braking distance covers a four-second ramp to a hold command. Tests require speeds within 0.01 m/s of target, slip below 2%, stopping within 0.5 m and no wheel contact loss after settling.

| Grade | Forward / reverse speed (m/s) | Forward / reverse slip | Time for 1 m (s) | Forward / reverse braking (m) |
| --- | ---: | ---: | ---: | ---: |
| 0° | 0.19973 / −0.19976 | 0.034% / 0.037% | 5.008 / 5.008 | 0.402 / 0.402 |
| 10° | 0.19901 / −0.20049 | 0.036% / 0.036% | 5.025 / 4.992 | 0.399 / 0.405 |

The uphill restart rolled back 0.0041 mm. Maximum drift during a stationary interval was 1.86 mm on the grade. The wheels retained contact in both tests. This pad cannot validate the 20% loose-soil slip assumption in the sizing study.

## Control and grain experiments

The [factor experiment](field_trials.py) replayed fixed, boom-only, jaw-only and combined commands on seeds 831–842. It also investigated nine previously selected cases where combined control lost a mixed return. Those cases reuse 18 earlier records after matching both scene and packing hashes, plus 18 new single-factor trials. There were 66 new trials in total.

| Mode | Mixed samples / 12 new beds | Stops | Yield before recovery (g/J) | Mixed / 9 selected losses |
| --- | ---: | ---: | ---: | ---: |
| Fixed | 8 | 4 | 1.005 | 9 |
| Boom relief | 11 | 0 | 1.094 | 4 |
| Jaw delay | 8 | 4 | 1.021 | 9 |
| Both | 11 | 0 | 1.065 | 0 |

On the diagnostic set, combined control contacted 91 rocks but lifted only three. Two reached the bin area and none passed retention. Fixed control contacted 89 and retained all 14 it lifted. Boom relief explains the reduction in stops on this small fresh set. The selected losses suggest the combination can disrupt capture. That set cannot estimate population failure probability. The eight fresh withdrawals cost 3.127–3.598 J each, averaging 3.287 J. Historical stops had no recovery measurement.

A [separate CUDA experiment](field_feedback.py) refined 41,818 of the 300,012 sand grains to 0.70–1.50 mm diameter. The other populations included 33,638 fines and 103 chips. Both conditions used the same 333,753 initial bodies, with 32 substeps per 120 Hz tick over seconds 11–23 of seed 731. [Warp contacts](fines_kernels.py) returned equal and opposite forces to a shoulder perturbation model. The model uses 0.72 kg m² assumed inertia, 12 N m/degree stiffness and 0.80 N m s/degree damping. It updates the next boom pose and compensates tool pitch at the wrist.

Peak summed absolute vertical reaction changed from 3.306 to 3.276 N. The maximum tip displacement was 0.06283 mm. At 23 s, 2.496 and 2.550 g of sand respectively were above 115 mm. These observations measure lift only. This small compliant perturbation around a recorded motion does not replace the rigid parcels in the route simulation. Calibrating friction, cohesion, gearbox losses, motor currents, sealing and real cross-contamination requires hardware and graded simulant.

## Run from PowerShell

Start with the [Windows setup](../../../docs/setup.md), Isaac Sim and [FFmpeg](regolith.md#export-a-movie). From the repository root, reproduce the main mission without any historical survey files.

```powershell
.\launch.cmd Mission sites
.\launch.cmd Mission hill
.\launch.cmd Mission transit
.\launch.cmd Mission report
.\launch.cmd Mission render
```

Inspect `out/sortie/primary/mission.json`, `manifest.csv` and `track.csv`. Each leg stores time, longitudinal position, lateral offset and command speed in the four columns of `trace`. The [film](field_view.py) is `out/sortie/P10-SR-Homecoming.mp4` (26.25 s, silent, 1080p, 20 fps). It cuts between different stations. Drive segments are accelerated. Grain positions interpolate sparse half-second snapshots during active portions. The seal close-up holds the final particle positions while the shutter follows its measured stroke. The wide views use a common rover exterior. Consult the stored IDs and traces for measurements.

To repeat the verification and package evidence, prepare [both historical Talon modes](adaptive.md#run-from-powershell) and generate the adaptive motion with `.\launch.cmd Fines --motion`. The feedback run requires CUDA. The 66 new control trials resume completed cases in `out/sortie/controls/`.

```powershell
.\launch.cmd Mission sites --run replay
.\launch.cmd Mission hill --run replay
.\launch.cmd Mission transit --run replay
.\launch.cmd Mission controls
.\launch.cmd Mission feedback
.\launch.cmd Mission check
.\launch.cmd Mission bundle
```

Open `out/sortie/P10-SR-Flight-Log.html` in a browser to compare the six photographs offline. Select A, B or C and drag the slider. The [viewer template](flight_log.html) receives the mission data and images during rendering.

The check compares both full sets of station and transit arrays, hill traces, manifests and containment records. It audits control inputs, GPU traces and six distinct photographs. The bundle adds `P10-SR-Flight-Data.zip` with a SHA-256 list. The movie and viewer are separate. Seeds and solver versions matter for exact repeatability. Generated files stay under `out/`.
