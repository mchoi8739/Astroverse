# P10-SR · Scoop, transfer and inspect

For the alternative end effectors and matched trials, see [Five sampling tools](scoops.md). The commands below keep the original open scoop.

The original small rigid bodies represent centimeter-scale parcels. A [separate Talon replay](fines.md) resolves freely moving fine grains, sand and rocks. Its results use a different bed and solver.

[Project](README.md) · [Setup](../../../docs/setup.md) · [Original arm](sample-return.md) · [Mission](mission.md) · [Log](../../../docs/log/2026-12-17.md)

Run one command at a time from the repository root in PowerShell. Close the viewer before overwriting its USD file. All output in `out/` is disposable.

| Command | What to watch |
| --- | --- |
| `.\launch.cmd Lunar` | Loop the last successful take in a clean Isaac Sim RTX window. The first launch records a take if one is missing. |
| `.\launch.cmd Lunar --stills` | Render eight 1600 × 900 PNGs including approach, cut, lift and downward discharge. |
| `.\launch.cmd Lunar --video` | Render the open-ground run to `out/P10-SR-Lunar.mp4`. See the encoder setup below. |
| `.\launch.cmd Regolith` | Watch CPU PhysX run with a live HUD. Inspect the result in `Regolith-live.json`. Close the window after the final reading. |
| `.\launch.cmd Regolith --check` | Solve again without a GUI. A passing run prints `REGOLITH_OK` and writes `Regolith-replay.usdc` alongside `Regolith-check.json`. |

To change the initial packing, run `.\launch.cmd Regolith --check --seed 731` with a new integer. Inspect the result before playing it. The viewer reuses the last successful take even if a later experiment failed. Regenerate the take after controller or geometry edits. Other seeds may fail.

## Export a movie

Use an FFmpeg build with libx264 on PATH or point `$env:FFMPEG_EXE` at it. An alternative for this Windows setup is to install the optional wheel locally in the ignored output directory.

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps --only-binary=:all: --target out/video-tools imageio-ffmpeg==0.6.0
.\launch.cmd Lunar --video
```

All three Lunar commands rebuild `out/Lunar-Open.usdc` from the last successful recording. The launcher solves again if the recording is missing or still contains the former walled bed. Close any older viewer and launch again to see the new take. Wait for `LUNAR_VIDEO_OK` before opening the file. Export replaces the previous movie, so copy older takes elsewhere to keep them.

## View the operation

The [recorder](regolith_replay.py) saves 1,306 poses per body, including time zero and the final boundary. The [RTX viewer](lunar_view.py) starts after the first 1.50 s of settling. The silent 1080p H.264 export uses 1,275 frames at 20 fps for 63.75 s. No desktop UI is recorded.

| Simulation time | Movie time | Observation |
| --- | --- | --- |
| 12.85 s | 11.35 s | The scoop approaches a loose deposit on a low rise. Look for material escaping to either side. |
| 17.85 s | 16.35 s | The wheels slow and the wrist starts to curl. Watch for material sliding off the cutting edge. |
| 26.45 s | 24.95 s | The loaded arm lifts clear of the disturbed ground. |
| 45.65 s | 44.15 s | The scoop rotates downward between the wrist supports. |
| 62.25 s | 60.75 s | The arm retracts for the last three seconds of the retention check. |

## Open terrain

[Ground generation](open_ground.py) creates a single static triangle mesh. The approach rises gradually toward a weathered ridge about 42 mm high. In the working area the mesh spacing is 8 mm. There are no retaining walls, blocking lip, shelf or backing plate on the ground. The perimeter of the simulation is open. The hopper walls are part of the rover.

Seed 731 places 624 spherical soil parcels of 11–17 mm diameter and 103 angular chips with 11–16 mm sides. Random samples from overlapping irregular patches are rejected when their horizontal footprints overlap within a layer. Five loose layers fall onto the slope under lunar gravity. Material can roll, scatter and spill out of the cut. The sampling site and dimensions are synthetic.

[Terrain rendering](lunar_ground.py) samples the recorded triangles in the near field. A time-varying fine surface connects nearby soil parcels using their measured heights. Its influence fades as grains leave the ground. This surface, the distant relief, cosmetic pebbles and mineral textures are visual approximations. Only the collision mesh and the free rigid bodies affect the cut. [Vehicle detailing and cameras](lunar_look.py) add cables, wheels and the inspection light. Keep `Lunar-Open.usdc` beside `Mare.png`, `Patina.png`, `Enamel.png` and `Relief.png` when moving it. Select `/World/FilmCam` for manual playback.

## Why the wrist changed

In the [first recording](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-take-01), the wrist joint filtered contacts between its two connected bodies. The controller kept the scoop open by folding it back along a solid beam, then commanded another 84° of forward rotation. The blade centre was inside the beam in 123 of 1,306 frames, first at 43.10 s, before tipping began. A successful particle transfer alone missed this defect.

The [second recording](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-take-02) introduced the fork and tipped the scoop backward. On open ground, we keep the two side supports and use their central opening. During unloading the cutting edge moves down from +22° to −62° in the world frame with the boom at 180°. The relative pitch decreases from −158° through −180° to −242°. The controller unwraps that angle explicitly. An 80° reference offset and ±172° limits give a modeled wrist range of −252° to +92°. The high aft chute has been removed.

PhysX now enables contact between boom and scoop. A separate [wrist check](wrist_clearance.py) runs at every solver step. For each pair of collision solids it bounds both in the boom frame and checks for at least one separating axis with 5 mm of clearance. This conservative check includes the visible cutting lip. It excludes the mating pins, bearing interiors and cosmetic details. The run aborts on a failed gap check, a reported boom-to-scoop contact or an invalid pour. The software tests also restore the old beam envelope to reproduce the failure.

## What the solver measures

[Scene generation](regolith.py) starts with the unloaded P10-SR. A cutout in the hull surrounds an open first bin with a converging hopper and backstop. Its interior is 82 × 82 × 100 mm. The other bins remain fixed. This experiment retains the initial link masses and inertia tensors. The fork, hopper, longer wrist travel than the original SR variant, bearing loads and cable routing still need mechanical sizing.

- The [controller](collect.py) commands wheel speeds and shoulder and wrist angles. PhysX advances at 120 Hz with 1.62 m/s² downward gravity. Particles move by contact and gravity. Each starts with a unique ID.
- Assumed solid densities are 2,700 kg/m³ for soil and 3,000 kg/m³ for chips. Particle static and dynamic friction are 0.65 and 0.48, with zero specified restitution. The spherical soil proxies use angular damping of 24 s⁻¹ as an uncalibrated rolling resistance approximation. The underlying mesh uses the rover's traction material (1.0 static, 0.85 dynamic).
- The arm test aborts if the sum of absolute vertical contact impulses on the scoop divided by the step duration exceeds 15 N. This metric excludes horizontal digging resistance.
- The trace requires a reported scoop contact, the parcel centre inside the scoop above 0.29 m during lift, and subsequent observations in the scoop during transfer and folding or holding. These observations are sampled approximately every 0.1 s and at phase ends. They do not establish continuous containment.
- Retention requires the entire sphere or rotated chip to be inside bin 1 in the chassis frame for all 360 final solver steps. There is a 0.5 mm tolerance at the floor and walls. The rim is a hard upper bound. The verified set is the intersection of the trace and retention sets. Read JSON mass pairs in soil, rock order.

## Reference result

The 65.25 s headless check with seed 731 peaked at 12.95 N. The blade tapers from 7 mm to 1 mm over its last 20 mm. The shoulder target is −65.8° during the cut with a wheel command of 10.5°/s. The wheels stop driving at 17.85 s as the boom lifts slightly to relieve the load. A centre-inclusion estimate of 55.65 g in the scoop at cut end dropped to 27.00 g by the end of lift.

Of 723 particles still near the ground after lift (centre height under 0.20 m), 133 moved at least 20 mm horizontally between 12.85 and 26.45 s. Of these, 32 moved at least 20 mm laterally. This displacement includes any residual settling.

The minimum scoop-to-boom separation bound was 10.97 mm across 7,830 solver steps. During tipping the measured relative pitch moved from −158.12° to −241.88°. No contact with the hopper was reported. A separate check of the 20 Hz recording from the end of folding through clearing gave chassis clearance bounds of 6.67 mm for the scoop and 12.17 mm for the fork. These bounds apply to discrete samples and modeled solids.

| Final set | Objects | Soil | Chips | Total |
| --- | ---: | ---: | ---: | ---: |
| Retained | 4 | 3.79 g | 23.21 g | 27.00 g |
| Retained with a complete trace | 4 | 3.79 g | 23.21 g | 27.00 g |

One soil parcel and three chips passed the complete transfer check. This falls well short of the [mission](mission.md) requirement of 200 g soil and 50 g rock chips per site. The earlier contained-bed result used different particle sizes, terrain, motion and tool geometry. These trials cannot isolate the effect of the walls alone.

These large rigid particles are a computational approximation. For scale and morphology, see NASA's [JSC-1 and JSC-1A simulant description](https://ares.jsc.nasa.gov/projects/simulants/jsc-1-1a.html). The chosen coefficients have no experimental calibration. The model omits cohesion, dust transport, grain fracture, soil compaction and wheel sinkage. Compare a resolution sweep and measured scoop loads before applying these results to hardware.

## Regression tests

Run the following with the repository environment. The unit tests check the open surface, spatial sampling, masses, wrist sweep, recording and render meshes. Run the headless experiment separately to test physical transfer. The [replay audit](audit_open.py) reads the matching USD and JSON from a passing check and reports displacement and conservative gaps to the chassis during discharge.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s experiments/surface-exploration/P10-lunar-rover -p "test_*.py" -v
.\launch.cmd Regolith --check
.\.venv\Scripts\python.exe -B experiments/surface-exploration/P10-lunar-rover/audit_open.py
```
