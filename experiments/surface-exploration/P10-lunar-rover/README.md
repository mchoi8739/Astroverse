# P10 · Lunar rover

[Surface exploration](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**Watch** · [Return to the lander](#three-site-return) · [Open-ground sampling](#open-ground-sampling) · [All 48 recordings](downloads.md#individual-mp4s)

**Explore** · [Videos and measurements](#earlier-releases) · [Collector trials](#talon-control-study) · [Drive the rover](#drive-the-rover) · [Omniverse stack](#omniverse-stack) · [Libraries and tools](#libraries-and-tools)

## Three-site return

https://github.com/user-attachments/assets/24b5e462-a94f-4c44-8afc-9ac9f4851945

**[Download the 1080p original](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Homecoming.mp4)** · [Interactive field log](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Log.html) · [Experiment data · 205 MB](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Data.zip) · [All return files](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-return-01)

In the 26.25-second film, the rover visits three sites and returns **903.87 g** in three closed wells. The [mission](sortie.md) took **33 min 49 s** of simulated operations, including time for inspection and handling. Two runs followed the same level route and stopped **5.23 mm** from the handoff mark. The [reproduction commands](sortie.md#run-from-powershell) generate the film, paired site views, motor estimates and raw traces under `out/sortie/`.

[Site inventory](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Manifest.csv) · [206 particle paths](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Particles.csv) · [Route](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Route.csv) · [Mission results](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Results.json)

| Site | Soil (g) | Chips (g) | Sealed (g) | Compare the camera views |
| --- | ---: | ---: | ---: | --- |
| A · 6 m | 205.143 | 80.135 | 285.278 | [Before](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-A-before.png) · [After](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-A-after.png) |
| B · 14 m | 217.638 | 67.661 | 285.298 | [Before](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-B-before.png) · [After](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-B-after.png) |
| C · 22 m | 201.828 | 131.466 | 333.294 | [Before](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-C-before.png) · [After](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-C-after.png) |

Open the downloaded field log in a browser, select a site and drag the slider to compare the surface before and after each dig. All three sites met the sealed-bin mass targets. The stricter scoop-to-bin trace accounted for 855.18 g and fell short of the 200 g soil target at A and C. The [independent geometry check](sortie.md#what-happened-at-the-lip) located the other 12 bodies along the scoop lip during lift and above the hopper during the same pass. The field run used centimetre-scale soil proxies and separate PhysX scenes.

[Uncaptioned recording](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Return-Clean.mp4) · [OpenUSD stages and textures](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Return-Scenes.zip) · [Control comparisons](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Controls.csv) · [All data and checksums](downloads.md#return-to-the-lander)

## Open-ground sampling

https://github.com/user-attachments/assets/1542d314-903f-4aa0-917c-74a6508dd1a0

**[Download Take 03 in 1080p](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-take-03/P10-SR-Lunar.mp4)** · [Contact measurements](regolith.md) · [Take 02 · Backward pour](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-take-02) · [Take 01 · First prototype](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-take-01)

Watch the blade enter the open slope at **00:11**. At **00:44** the scoop tips down between the fork arms. The bin retained **27.00 g** in this single pass with the original scoop. Run `.\launch.cmd Lunar` for the RTX replay or `.\launch.cmd Regolith` to see live contact forces and bin mass in Isaac Sim.

## Earlier releases

**[Simulation library](downloads.md)** · [Individual MP4s](downloads.md#individual-mp4s) · [48-video index](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Video-Index.csv) · [Earlier release assets](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-granular-01) · [Earlier checksums](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/SHA256SUMS.txt)

| Experiment | MP4 | Measurements |
| --- | --- | --- |
| [Sand, fine grains and rock](fines.md) | [Comparison](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fine-Regolith.mp4) · [Clean close-ups](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Grain-Closeups.mp4) | [Checkpoint counts and masses](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fines.csv) |
| [Fixed and adaptive Talon](adaptive.md) | [Two controllers](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Talon-Adaptive.mp4) | [Paired changes](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/Talon-100-Pairs.csv) · [200 trials](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/Talon-200-Trials.csv) |
| [Three collectors](survey.md) | [100 packings](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Survey-100.mp4) | [Summary](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Summary.csv) · [300 trials](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-300-Trials.csv) |
| [Talon + Sweep](hybrid.md) | [All ten tools](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Ten-733.mp4) | [Means](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Ten-Means.csv) · [Trials](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Hybrid-Trials.csv) |
| [Powered tools](fingers.md) | [Nine tools](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Nine-733.mp4) · [Four powered tools](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fingers-733.mp4) · [Unloaded bench](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Bench.mp4) | [Trials](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fingers-Trials.csv) |
| [Reference tools](scoops.md) | [Five tools](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Scoops-733.mp4) | [Trials](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Sampling-Trials.csv) |

## Sand, fine grains and rock

The [granular replay](fines.md) follows **333,753 particles** through a recorded Talon cut. In the illustrated transfer the bin retained 517 sand grains, 13 fine grains and one rock. The [44-second comparison](fines.md#watch-the-cut) shows both beds, the gaps between the teeth and the retained grains. This separate GPU study tests whether weak attraction changes fine-grain transport.

## Talon control study

Talon is the selected collector. We replayed fixed commands and tested load feedback on the same 100 particle packings. See [paired results and controller settings](adaptive.md), [comparison video](adaptive.md#comparison-movie) and [mission progress](progress.md). Use `.\launch.cmd Talon --status` to check both run counts. After generating the runs and clips, `.\launch.cmd Talon --movie` builds `out/talon/P10-SR-Talon-Adaptive.mp4`.

Load stops fell from 22 to 12. Soil-only returns rose from 2 to 11, so mixed returns increased by just one. Adaptive Talon delivered 53.31 g per attempt at an estimated 0.797 g/J. Fixed Talon delivered 49.72 g at 0.821 g/J.

### Earlier design studies

The [three-collector survey](survey.md) covers 300 attempts across Talon, Sweep and the hybrid. Its [motor model](survey.md#motor-model) and [comparison video](survey.md#comparison-movie) remain available.

[Compare Talon + Sweep against all nine earlier tools](hybrid.md). Run `.\launch.cmd Hybrid --seeds 731 732 733` for the three matched trials. In the recorded close-up, watch the brush sweep back through the open claw, then follow both drives as the claw closes.

[Watch three interdigitating collectors and a powered sweep arm](fingers.md) close without a load, then compare what they deliver on the same slope. Run `.\launch.cmd Fingers --bench` for the unloaded motion or `.\launch.cmd Fingers --seeds 733` for all four collection trials.

[Compare five sampling tools](scoops.md) on the same open slope. The original scoop, toothed bucket, rake, hood and sliding gate use the same arm. Run `.\launch.cmd Scoops --seeds 733` to reproduce the five-way trial, then `.\launch.cmd Scoops --tool excavator --seeds 733 --play` to inspect the bucket.

Run `.\launch.cmd SR` to try the [P10-SR sampling arm](sample-return.md) for the [rock and regolith sample-return mission](mission.md). Watch the scoop touch the pad, withdraw and tip above a bin. Press **G** to replay. See the [component and motor budgets](budgets.md) for its sizing estimates. The separate flat-track prototype below still uses the original 44 kg model.

Review the [placement analysis](stability.md) and [mass properties, wheel loads and tipping results](stability-results.md) before fitting the battery and sample bins.

## Omniverse stack

**Isaac Sim 6.2.0 on Omniverse Kit** opens the OpenUSD rover and terrain. CPU PhysX handles the wheels, arm and sample contacts during the [return mission](sortie.md). The [Kit viewport](lunar_view.py) uses the RTX renderer (`RealTimePathTracing`) to turn recorded motion into the film.

**NVIDIA Warp on CUDA** runs the separate [fine-grain solver](fines_solver.py) and [arm feedback experiment](field_feedback.py). The main mission uses larger soil particles in PhysX. Its sample masses come from those runs.

### Libraries and tools

The [Windows launcher](../../../launch.cmd) builds scenes with the repository's Python environment (`.venv`) and opens them with Isaac Sim 6.2.0 (`python.bat`). The two environments exchange USD files in `out/`. The versions below describe the Windows setup we tested.

| Task | Libraries and tools | How P10 uses them |
| --- | --- | --- |
| Size the rover | Python 3.12.16, NumPy 2.5.5 | [Sizing](sizing.py) estimates mass, torque and power. [Stability analysis](stability.py) computes the centre of mass, inertia tensor and tipping margins for different battery and bin positions. |
| Build the scene | OpenUSD (`usd-core` 26.11, `pxr`) | The [rover model](sr_model.py) and [sampling scene](regolith.py) use `UsdGeom` and `UsdPhysics` to define geometry, masses, joints and collision shapes. |
| Simulate motion | NVIDIA Isaac Sim, PhysX (`omni.physx`) | PhysX runs on the CPU at 60 Hz for the [flat track](drive.py) and 120 Hz for the [arm](sr_drive.py) and [sampling run](collect.py). Contact reports track wheel loads and scoop contact with soil and rock chips. |
| Resolve smaller grains | NVIDIA Warp 1.20.1, CUDA | [Granular contacts](fines_kernels.py) use spatial grids and moving boundaries at 3,840 Hz. The smaller particles follow their own trajectories. |
| Drive and inspect | Omniverse Kit, `carb.input`, `omni.ui`, `omni.timeline` | The [driver](controls.py) handles keyboard input and camera changes. The [sampling display](collect_view.py) shows scoop load, contact force and bin contents. |
| Render the replay | OpenUSD `UsdShade` and `UsdLux`, NVIDIA RTX | The [recorder](regolith_replay.py) saves body positions and orientations at 20 Hz. The [RTX viewer](lunar_view.py) renders this motion with [procedural textures](lunar_ground.py), [lighting and cameras](lunar_look.py). |
| Export video | FFmpeg 7.1 with `libx264` | The video, bench and montage commands use FFmpeg to encode RTX frames and compose comparisons. Our [export setup](regolith.md#export-a-movie) uses the executable supplied by `imageio-ffmpeg` 0.6.0. |
| Check the results | Python `unittest`, NumPy, OpenUSD | [Regression tests](regolith.md#regression-tests) cover the model and scoop motion. The [replay audit](audit_open.py) measures particle displacement and checks that the fork and scoop clear the chassis. |

See the [Windows setup guide](../../../docs/setup.md) for `uv` and `pip` commands. The [requirements file](../../../requirements.txt) pins NVIDIA Warp for the [free-fall experiment](../../../gravity.py) and the new granular solver.

## Drive the rover

Run this from the [configured Windows checkout](../../../docs/setup.md) in an ordinary PowerShell session.

```powershell
.\launch.cmd Rover
```

The launcher builds `out/P10_Rover.usda` and starts an Isaac Sim window with live controls. Look for **P10 / LUNAR ROVER**. Opening the USD alone loads the model without the keyboard controller. Save custom scenes separately because the launcher regenerates its output.

| Input | Action |
| --- | --- |
| W / S | Hold to drive forward or reverse |
| A / D | Pivot left or right. Combine with W or S to arc |
| Release | Command zero wheel speed. Allow room to stop |
| C | Toggle the fixed start and track views near the start |
| R | Stop and restart the simulation at the start |

Keep the Isaac Sim window focused and the timeline playing. The HUD shows the current command and chassis position in metres. The view switches to the fixed overview when the rover leaves the start area. The green line is X = 0 m, the orange line is X = 10 m. The track has open edges. Use R to recover after driving off.

## Model

The [generator](rover.py) mounts four 3 kg wheels on a 32 kg chassis using independent Y-axis revolute joints. Each wheel has a 0.24 m rolling radius and a force drive with a 2.5 N·m torque limit. Straight travel commands ±250°/s. A turn at rest sets opposite wheel speeds of 135°/s. [Keyboard control](controls.py) mixes commands and brakes on release or focus loss. PhysX computes chassis motion from contact forces.

The model uses a flat rigid surface, uniform gravity and a simple friction material. Static and dynamic coefficients of 1.0 and 0.85 are test parameters. The treads, solar cells and mast are visual details. Only the chassis box and wheel cylinders collide with the pad. No suspension, soil deformation or active sensors are modelled.

### Why 44 kg?

We chose a simple, symmetric test vehicle for the first driving experiment. The 32 kg chassis and four identical 3 kg wheel assemblies are provisional inputs. They do not come from a flight vehicle, a parts inventory or material densities. The mast, battery housing and solar panels have no individual mass or collision shapes. Changing their appearance alone will not move the model's centre of mass.

The hull collision box measures 1.12 × 0.83 × 0.27 m. Wheel centres are 0.84 m apart fore to aft and 1.10 m apart across the vehicle. On level ground, the nominal static weight is 44 × 1.62 = 71.28 N. Equal load sharing would give 17.82 N per wheel. The contact checks establish simultaneous contact, not equal loads. A calibrated model would require component masses, centres of mass and moments of inertia.

## Test and reproduce

```powershell
.\.venv\Scripts\python.exe .\experiments\surface-exploration\P10-lunar-rover\test_rover.py -v
.\launch.cmd Rover --check
```

The [unit tests](test_rover.py) exercise input mixing and round-trip the USD model. The [Isaac Sim check](drive.py) uses CPU PhysX at 60 Hz and reads contact reports. It checks simultaneous four-wheel contact during settling and straight travel, forward displacement, braking, reverse, both yaw directions and chassis clearance. Look for `P10_PHYSICS_OK`.

### Flat-track measurements

After two seconds of settling, the chassis reached X = 10.0171 m after 10.23 s of driving. Applying the brake at that sample brought it to X = 10.7082 m. The extra 0.6911 m is measured from the brake command. X stayed unchanged to four decimal places for the next second. See the [run record](../../../docs/log/2026-12-17.md) for the full sequence and warnings.

### Generate the empty course

Use the [four-metre drop](../../../docs/gravity.md) as a reference for gravity and units. To inspect the course alone, run [build_track.py](build_track.py) from the repository root. Save manual edits separately.

```powershell
.\.venv\Scripts\python.exe .\experiments\surface-exploration\P10-lunar-rover\build_track.py
```

In Isaac Sim, choose **File → Open** and select `out/P10_Track.usda`. Switch the viewport to **Overview**. The green start line is at X = 0 m and the orange finish line at X = 10 m. Edge ticks mark metres. The pad extends from −2 m to +14 m, leaving 4 m for braking. Only the pad has collision geometry.

## From the track to the lander

The flat driving prototype covers steps 1–5. The [progress record](progress.md) links the collector studies, the loaded 10° test and the segmented lander route. Physical validation needs measured motor losses, graded simulant and closure tests.

---

Next · [P16 · Pilot a lunar lander](../../surface-exploration/P16-lunar-lander/README.md)
