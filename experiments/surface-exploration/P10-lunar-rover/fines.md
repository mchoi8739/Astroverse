# P10-SR · Sand, fine grains and rock in one Talon cut

[Project](README.md) · [Rover progress](progress.md) · [Talon control study](adaptive.md) · [Original bed](regolith.md#open-terrain)

The earlier soil parcels were 11–17 mm across. Both parcels and chips had stone-like render meshes. The fine-looking material between them was an interpolated surface with no mass. The new replay follows **333,753 independent particles** under the same measured arm motion. No particle is attached to the tool, spawned at discharge or added to the bin.

## Watch the cut

[Comparison film](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fine-Regolith.mp4) · [Clean RTX footage](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Grain-Closeups.mp4) · [Particle counts and masses](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fines.csv) · [Raw positions and replay files](downloads.md#granular-replay)

Open `out/fines/P10-SR-Fine-Regolith.mp4`. The opening compares the old parcels on the left with the granular bed on the right. Both use the adaptive Talon motion for seed 731. The full-screen replay follows the teeth into the bed, shows spillage between the prongs and looks inside the hopper. The two slow sections repeat measured frames at quarter speed.

The counters show centers inside the scoop envelope and then whole particles inside the bin. They are instantaneous observations. The last card requires a continuous three-second bin check and a history of transport. Fine grains are near or below one pixel in some shots. Their sizes are preserved. The video uses no airborne cloud effect or extra grains to fill gaps.

## One recorded cut, two contact laws

The two Warp runs start from identical positions, radii and masses. The only difference is a short-range attraction in particle pairs involving fine grains. The control sets it to zero. The row at the end of the cut counts everything in the scoop envelope. Some grains still enter or leave during curl, so the rows do not follow a closed batch.

| Checkpoint | Fine grains | Sand grains | Rocks |
| --- | ---: | ---: | ---: |
| Initial deposit | 33,638 | 300,012 | 103 |
| End of cut, 17.85 s | 88 | 2,282 | 1 |
| End of curl, 19.85 s | 6 | 418 | 1 |
| End of lift, 26.45 s | 13 | 517 | 1 |
| Over the bin, 44.65 s | 13 | 517 | 1 |
| Verified in bin, 65.25 s | 13 | 517 | 1 |
| Verified in bin, attraction off | 0 | 541 | 1 |

Of the 2,282 sand IDs in the tool region at cut end, 1,835 were back below 115 mm world height by 23 s. At that instant the low material was below 58 mm and all remaining airborne particles were above 305 mm. The two groups were distinct. The counts indicate substantial loss during extraction. They do not identify which opening each particle crossed.

| Verified material | With attraction | Without attraction |
| --- | ---: | ---: |
| Fine grains | 25.51 µg | 0 µg |
| Sand | 4.0684 g | 4.2862 g |
| Rock | 7.1869 g | 7.1869 g |
| Total | 11.2553 g | 11.4731 g |

These two runs show sensitivity to an assumed force law for a single packing. The original [100-packing results](adaptive.md#results) remain unchanged. New mass, energy and reliability estimates for the rover require a two-way simulation that lets the bed change the arm trajectory and trip its load guard.

## Numerical model

- **Particle sizes and masses.** The [bed generator](fines_bed.py) uses an irregular, overlapping set of lobes above the existing open terrain. The sand diameters are 1.52–2.00 mm and the fine tracer diameters are 80–130 µm. Soil density is 2,700 kg/m³. Original chip centers and volumes give 103 sphere proxies at 3,000 kg/m³. The new dry soil mass of 2.3535 kg is within 0.2% of the earlier 2.3571 kg. Rock mass is unchanged at 0.7529 kg. The two soil bands omit intermediate sizes. The fine band accounts for only 58.44 mg in the whole bed.
- **Scale.** A [NASA review of lunar simulants](https://ntrs.nasa.gov/api/citations/20060051776/downloads/20060051776.pdf#page=56) reports lunar soil median sizes of 40–130 µm. This computational bed is dominated by much coarser sand. The fine tracers probe transport. They cannot reproduce the full lunar particle-size distribution or the behavior of ultrafine dust.
- **Moving boundaries.** [Record](fines.py) the 120 Hz PhysX motion after checking all 7,830 drive and contact rows, peak and verified IDs against adaptive Talon 731. [Warp](fines_solver.py) interpolates the four moving boundary frames for the scoop, claw, chassis and boom. It uses the USD collision boxes, five beveled teeth and the terrain triangles. Tooth edges use intersecting face planes. Wheel contacts, wrist cylinders and decorative hardware are excluded. No new force enters the recorded controller. The 15 N safety guard applied to the source motion only.
- **Integration.** Start at simulation time 11 s, before the cutting edge reaches the bed. Advance under 1.62 m/s² gravity without air drag. The [solver](fines_kernels.py) rebuilds two spatial grids at each of 32 substeps per motion tick, giving 3,840 Hz. Semi-implicit Euler advances nonrotating soft spheres. For penetration δ in meters and separating velocity v in m/s, normal repulsion per reduced mass is `max(0, 1.6e6 δ − 980 v)`. Tangential damping of 750 s⁻¹ is capped at 0.58 times normal repulsion between grains, 0.72 on terrain and 0.33 on hardware.
- **Attraction.** For pairs involving a fine grain, subtract up to 8 m/s² along the normal per reduced mass. Attraction fades linearly to zero over a 15 µm separation. At contact, the nominal equilibrium compression is 5 µm. This adjustable surrogate permits separation. It applies between particles only. [NASA's review of lunar dust adhesion](https://ntrs.nasa.gov/citations/20070020448) motivates examining contact forces. It does not supply these coefficients. Electrostatic charging, particle spin, angular interlocking, fragmentation, real adhesion to metal and material calibration remain open.
- **Tracing.** At 23 s, remove the separated low bed from further computation and preserve the positions, velocities and IDs of every particle above 115 mm. [Audit](fines_audit.py) checks continuity at that boundary, then intersects the IDs in the scoop at 26.45, 36.45 and 44.65 s with those fully inside the bin throughout the final 360 motion ticks. The floor and side tolerance is 0.5 mm. The rim is a hard limit. The verified subset also requires direct tool contact by 23 s. Contact with another moving grain alone can transport material, so the CSV also lists the broader delivered set.
- **Rendering.** [OpenUSD point instancers](fines_view.py) use the tracked positions and particle radii. Faceted surfaces and inspection lighting aid visibility. The old interpolated soil surface is disabled. The recorded segments use 20 Hz positions, with no smoothing between physics samples at the displayed frames.

## Reproduce on Windows

Use the [local environment](../../../docs/setup.md), an NVIDIA CUDA GPU, Isaac Sim and [FFmpeg](regolith.md#export-a-movie). For a fresh checkout, prepare survey scenes and run [both Talon modes](adaptive.md#run-from-powershell) for at least seeds 731, 732 and 759. Use `.\launch.cmd Talon --clips` to generate the old reference footage for the comparison. Existing Talon runs can be reused.

~~~powershell
.\launch.cmd Fines --motion
.\launch.cmd Fines --solve
.\launch.cmd Fines --control
.\launch.cmd Fines --audit
.\launch.cmd Fines --render
.\launch.cmd Fines --movie
~~~

Use the console to check `MOTION_OK`, `FALL_OK` for all particles in each run, two `FINES_OK` messages and `LUNAR_VIDEO_OK`. Each solve checks the first tick against discrete free fall with a 0.5 µm tolerance. The [regression tests](test_fines.py) cover the initial populations, mass budget, moving geometry and bin test. Run the [full suite](regolith.md#regression-tests) separately.

The launcher writes `motion.npy`, `measurements.csv`, the comparison MP4 and two simulation folders under `out/fines/`. In each of `matched/` and `control/`, `initial.npz` maps row IDs to coordinates, radii, masses and classes. `cut/` and `carry/` contain local ID maps and positions at the times specified by the 120 Hz filenames. `audit-ids.npz` and `audit.json` store the checkpoint sets and totals. The RTX take is `matched/Study.mp4`. Rerunning replaces generated outputs. Keep older recordings separately.
