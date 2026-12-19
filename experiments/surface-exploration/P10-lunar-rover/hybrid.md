# P10-SR · Talon + Sweep

[Ten-tool comparison](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Ten-733.mp4) · [Trial data](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Hybrid-Trials.csv) · [Per-seed recordings and scenes](downloads.md#collector-development)

[Project](README.md) · [Five reference tools](scoops.md) · [Four powered tools](fingers.md) · [Regolith model](regolith.md) · [Notebook](../../../docs/log/2026-12-18.md)

**Does adding a brush to a claw improve sample return?** With both drives active the hybrid delivered 75.19 g per attempt over three matched packings. The original Talon averaged 73.29 g. The hybrid lost 14.90 g relative to Talon on seed 731, gained 17.64 g on 732 and gained 2.97 g on 733. The original Sweep still led in rock mass. This small sample leaves the choice of hardware open.

The [100-packing follow-up](survey.md) compares the three finalists on more packings, including early load stops and estimated electrical input.

## Two drives on one wrist

The [hybrid design](finger_tools.py) keeps the 120 mm pan, fork, five lower teeth and four Talon hooks. The old brush bar would obstruct the closing claw. The new brush hangs from a higher shaft with five narrow struts. Each ends in two rigid tips. Three struts move between the hooks and two pass outside them.

| Drive | Axis through the pan frame (x, z) | Open to closed | Torque limit | Moving mass |
| --- | --- | --- | ---: | ---: |
| Talon | (37, 35) mm | −48° to 0° | 0.115 N·m | 30 g |
| Sweep | (61, 80) mm | −44° to −4° | 0.130 N·m | 30 g |

Both axes run along Y. The 95 mm brush tips follow a circular arc. The total moving mass matches each earlier powered collector. The pan keeps the common reference inertia. The two independent motors have separate torque limits. This comparison does not equalize electrical demand or include the extra bearings, brackets, motors and wiring in the mass estimate.

The brush starts 4.45 s into the 5 s cut. Its command ramps over 0.55 s. The claw then closes over the 0.45 s braking phase. Both stay commanded shut through transfer. Over the bin the claw opens first for 0.45 s, then the brush retracts for 0.55 s. The original wrist tips downward. The controller advances on time even when an actuator stalls. PhysX determines the link poses and particle motion.

## Ten-tool comparison

The [runner](hybrid.py) reads the nine saved references and solves the hybrid separately. For each seed, [the audit](scoops.py) checks a hash of the terrain and the starting grain identities, transforms, sizes and masses across the ten tools. CPU PhysX ran at 120 Hz under 1.62 m/s² with the original 15 N vertical contact cutoff. The three packings contained 727, 726 and 735 rigid proxies on one synthetic slope.

Masses are in grams. A traced sample must pass the contact, lift, transfer and over-bin checks and stay inside the bin throughout the last three seconds. A stop contributes zero to the per-attempt means. The soil and rock means are rounded independently. Both counts the trials that returned both materials.

| Collector | 731 | 732 | 733 | Mean | Soil | Rock | Both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Talon + Sweep | 39.57 | 92.10 | 93.91 | 75.19 | 60.43 | 14.77 | 3/3 |
| Talon | 54.47 | 74.46 | 90.94 | 73.29 | 59.68 | 13.61 | 3/3 |
| Sweep | 42.64 | 58.91 | 68.92 | 56.82 | 38.83 | 18.00 | 3/3 |
| Zipper | 27.34 | 34.47 | 52.11 | 37.97 | 30.58 | 7.39 | 2/3 |
| Weave | 41.84 | 41.32 | 21.12 | 34.76 | 19.50 | 15.26 | 2/3 |
| Excavator | 30.79 | 25.28 | 35.50 | 30.52 | 23.10 | 7.43 | 2/3 |
| Original scoop | 27.00 | 9.51 | 32.31 | 22.94 | 15.20 | 7.74 | 1/3 |
| Sliding gate | 15.92 | 29.20 | 17.30 | 20.81 | 11.51 | 9.29 | 1/3 |
| Hood | 7.29 | Stop | 52.57 | 19.95 | 17.52 | 2.43 | 0/3 |
| Rake | Stop | Stop | 54.67 | 18.22 | 15.20 | 3.02 | 1/3 |

The hybrid retained 77.31 g on average by the bin-only criterion. On seed 732 an extra 6.34 g in the bin did not meet every intermediate tracking requirement. All three hybrid trials completed 7,830 steps. The largest vertical contact metric was 9.672 N.

### How far did each drive move?

The [controller](finger_control.py) measures the relative pose of each link at every step. At fold end the brush travel percentage measures rotation. The millimetres measure rearward displacement of the tip along the pan. Positive overlap means the claw tips passed into the empty gaps between the lower teeth.

| Packing | Claw | Brush | Brush displacement | Claw overlap |
| --- | ---: | ---: | ---: | ---: |
| Empty | 100.05% | 100.00% | 59.34 mm | +3.73 mm |
| 731 | 93.72% | 52.51% | 28.84 mm | −0.12 mm |
| 732 | 66.90% | 99.93% | 59.30 mm | −17.87 mm |
| 733 | 99.91% | 53.12% | 29.21 mm | +3.64 mm |

Only seed 733 kept the claw tips interleaved throughout the loaded carry. The small unloaded overshoot comes from joint tolerance. The minimum measured clearance bound across the standard runs was 1.048 mm between moving hardware and other tool solids, 12.914 mm to the boom and 10.054 mm to the chassis during the audited discharge. The wrist and link checks sample at 120 Hz. The recorded discharge is checked at 20 Hz. Sampled checks cannot rule out contact between samples.

## Which drive helps on the same hardware?

For each packing, the reference and three control trials used byte-identical hybrid USD scenes. A disabled joint remained mounted and driven at its open target. At fold end these joints were within 0.1% of open. The [replay check](scoops.py) compares both measured joint positions with the recorded transforms at each phase boundary to within 0.00001 of full travel.

| Active drives on the hybrid | 731 (g) | 732 (g) | 733 (g) | Mean (g) | Both materials |
| --- | ---: | ---: | ---: | ---: | ---: |
| Neither | 18.73 | 29.17 | 39.38 | 29.09 | 1/3 |
| Claw only | 39.03 | 77.89 | 59.35 | 58.76 | 3/3 |
| Brush only | 31.15 | 87.84 | 89.08 | 69.36 | 2/3 |
| Both | 39.57 | 92.10 | 93.91 | 75.19 | 3/3 |

With both drives, the gain over the better single-drive setting was 0.54, 4.26 and 4.83 g respectively. These controls isolate actuation on the hybrid. The standalone Talon and Sweep have different moving masses per link, geometry and timing. Their measurements answer the separate question of which complete design to carry.

## Reproduce on Windows

Run the [setup](../../../docs/setup.md) first. Use the repository root in PowerShell. The [nine earlier trials per packing](fingers.md#run-from-powershell) must be on disk before `--compare`. A new solve replaces the matching generated hybrid files under `out/hybrid/`. Reference folders stay separate.

~~~powershell
.\launch.cmd Hybrid --seeds 731 732 733
.\launch.cmd Hybrid --report --seeds 731 732 733
.\launch.cmd Hybrid --compare --seeds 731 732 733
foreach ($drive in 'talon','sweep','both') {
    .\launch.cmd Hybrid --disable $drive --seeds 731 732 733
    if ($LASTEXITCODE -ne 0) { throw "Control failed for $drive" }
}
~~~

The comparison writes `all-tools-731-732-733.csv` and `means-731-732-733.csv`. Control files use the name of the disabled drive. Add `--report` to a control command to audit it without simulating. In the CSV the generic fold field gives the smaller of the two drive fractions and the hold field gives the larger. Use the separate claw and brush columns for each drive.

### Watch the drives

Use [FFmpeg with libx264](regolith.md#export-a-movie) and drawtext for video export. In the Isaac Sim window, watch the brush move first and the claw close behind it. The bench and video renders run headlessly.

~~~powershell
.\launch.cmd Hybrid --play --seeds 733
.\launch.cmd Hybrid --bench
foreach ($s in 731,732,733) {
    .\launch.cmd Hybrid --video --seeds $s
    if ($LASTEXITCODE -ne 0) { throw "Render failed for $s" }
}
.\launch.cmd Hybrid --detail --seeds 731 732 733
# Requires the nine earlier seed 733 videos as well
.\launch.cmd Hybrid --overview 733 --seeds 731 732 733
~~~

The [close-ups](hybrid_movie.py) show a measured unloaded reference on the right, aligned to the field closing and opening commands. Outside those windows the inset holds poses to bridge the skipped time. Bars show the two loaded joint positions from the recorded USD. Closing and reopening play at quarter speed with repeated frames. Mass labels show the final traced result throughout. In the overview each tile shows seed 733 and the bar chart averages all three packings.

Run the [P10 tests](regolith.md#regression-tests). The [hybrid checks](test_hybrid.py) cover independent motion, drive limits, controls, output isolation and replay validation. The particle model omits fine dust, cohesion, crushing and flexible bristles. No single attempt met the 200 g soil and 50 g rock target. More packings and a measured power budget would help judge whether the extra actuator is worthwhile.
