# P10-SR · Scoop, transfer and inspect

[Project](README.md) · [Setup](../../../docs/setup.md) · [Original arm](sample-return.md) · [Mission](mission.md) · [Log](../../../docs/log/2026-12-17.md)

Run one command at a time from the repository root in PowerShell. Close the viewer before overwriting its USD file. All output in `out/` is disposable.

| Command | What to watch |
| --- | --- |
| `.\launch.cmd Lunar` | Loop the last successful take in a clean Isaac Sim RTX window. The first launch records a take if one is missing. |
| `.\launch.cmd Lunar --stills` | Render six 1600 × 900 PNGs named `Lunar-Rover`, `Lunar-Cut`, `Lunar-Hold`, `Lunar-Pour`, `Lunar-Drain` and `Lunar-Sample`. |
| `.\launch.cmd Lunar --video` | Render the reverse pour to `out/P10-SR-Lunar.mp4`. See the encoder setup below. |
| `.\launch.cmd Regolith` | Watch CPU PhysX run with a live HUD. Inspect the result in `Regolith-live.json`. Close the window after the final reading. |
| `.\launch.cmd Regolith --check` | Solve again without a GUI. A passing run prints `REGOLITH_OK` and writes `Regolith-replay.usdc` alongside `Regolith-check.json`. |

To change the initial packing, run `.\launch.cmd Regolith --check --seed 731` with a new integer. Inspect the result before playing it. The viewer reuses the last successful take even if a later experiment failed. Regenerate the take after controller or geometry edits. Other seeds may fail.

## Export a movie

Use an FFmpeg build with libx264 on PATH or point `$env:FFMPEG_EXE` at it. An alternative for this Windows setup is to install the optional wheel locally in the ignored output directory.

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps --only-binary=:all: --target out/video-tools imageio-ffmpeg==0.6.0
.\launch.cmd Lunar --video
```

All three Lunar commands rebuild `out/Lunar-Reverse.usdc` from the last successful recording. If the recording is missing or uses the original straight beam, the launcher runs a fresh physics check first. Close any older viewer and launch again to see the new take. A new render can take several minutes while RTX compiles shaders. Wait for `LUNAR_VIDEO_OK` before opening the file.

The encoder receives the camera buffer directly, without desktop UI or audio. The 1920 × 1080 H.264 movie uses 20 frames per second. Frames 0 through 1304 cover 65.25 s. Frame 1305 is the end boundary. Export replaces the previous movie after FFmpeg exits successfully. Copy a take elsewhere to keep it.

## View the operation

The rover backs up so the blade can descend clear of the bed. Watch the drive wheels advance from 12.85 to 17.85 s and the wrist curl by 19.85 s. The loaded scoop sits between two side supports as the boom folds. At 45.65 s the cutting edge rotates upward. At 48.70 s material spills over the heel into the aft chute. The wrist clears the view before the final three-second retention check. Times refer to simulation time.

[The recorder](regolith_replay.py) copies positions and orientations for all seven vehicle bodies and all 252 particles every six solver steps. The 20 Hz take contains 1,306 frames including time zero. Physics and joints are disabled in this copy. The [RTX viewer](lunar_view.py) plays USD time samples and interpolates between them. Use the live solver to measure forces.

[Vehicle detailing and cameras](lunar_look.py) add bevels, cable runs, fasteners, blanket folds, turned wheels, six camera moves, a directional sun and a fill light. An inspection light illuminates the hopper during unloading. [Terrain generation](lunar_ground.py) creates the surrounding ridges, relief, craters, loose scree and texture maps locally. The visible mound approximates the box-shaped bed. The soil crust, rock facets and terrain outside the patch are scenery. Their boundaries can differ from the contact surfaces. Keep `Lunar-Reverse.usdc` beside `Mare.png`, `Patina.png`, `Enamel.png` and `Relief.png` if moving the scene. Select `/World/FilmCam` when opening it manually.

## Why the wrist changed

In the [first recording](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-take-01), the wrist joint filtered contacts between its two connected bodies. The controller kept the scoop open by folding it back along a solid beam, then commanded another 84° of forward rotation. The blade centre was inside the beam in 123 of 1,306 frames, first at 43.10 s, before tipping began. A successful particle transfer alone missed this defect.

The revised wrist replaces the end of the beam with a fork and side journals. The cutting edge rotates up and back over the wrist. The commanded scoop pitch relative to the boom goes from −158° to −23° instead of continuing to −242°. A 36° reference offset and ±130° joint limits allow relative pitches from −166° to +94°. The previous command is outside that range. A sloped rear guide catches material leaving the heel.

PhysX now enables contact between boom and scoop. A separate [wrist check](wrist_clearance.py) runs at every solver step. For each pair of collision solids it bounds both in the boom frame and checks for at least one separating axis with 5 mm of clearance. This conservative check includes the visible cutting lip. It excludes the mating pins, bearing interiors and cosmetic details. The run aborts on a failed gap check, a reported boom-to-scoop contact or an invalid pour. The software tests also restore the old beam envelope to reproduce the failure.

## What the solver measures

[Scene generation](regolith.py) starts with the unloaded P10-SR. A cutout in the hull surrounds an open first bin with a converging hopper and backstop. Its interior is 82 × 82 × 100 mm. The other bins remain fixed. This experiment retains the initial link masses and inertia tensors. The fork, hopper, longer wrist travel than the original SR variant, bearing loads and cable routing still need mechanical sizing.

- The [controller](collect.py) commands wheel speeds and shoulder and wrist angles. PhysX advances at 120 Hz with 1.62 m/s² downward gravity. Particles move by contact and gravity. Each starts with a unique ID.
- The test bed has a 50 mm compacted shelf, a lip and retaining edges. The drive surface is rigid. Seed 731 places 210 spherical soil parcels of diameter 16 mm and 42 rectangular chips with side lengths of 12.5–16 mm. Assumed solid densities are 2,700 and 3,000 kg/m³ respectively. Particle static and dynamic friction are 0.65 and 0.48, with zero specified restitution.
- The arm test aborts if the sum of absolute vertical contact impulses on the scoop divided by the step duration exceeds 15 N. This metric excludes horizontal digging resistance.
- The trace requires a reported scoop contact, the parcel centre inside the scoop above 0.29 m during lift, and subsequent observations in the scoop during transfer and folding or holding. These observations are sampled approximately every 0.1 s and at phase ends. They do not establish continuous containment.
- Retention requires the entire sphere or rotated chip to be inside bin 1 in the chassis frame for all 360 final solver steps. There is a 0.5 mm tolerance at the floor and walls. The rim is a hard upper bound. The verified set is the intersection of the trace and retention sets. Read JSON mass pairs in soil, rock order.

## Reference result

The 65.25 s headless run with seed 731 peaked at 1.97 N. The minimum separation bound was 10.97 mm across 7,830 solver steps. The measured relative pitch went from −158.01° to −23.18° during the pour. See the `wrist` field in the JSON report.

| Final set | Objects | Soil | Chips | Total |
| --- | ---: | ---: | ---: | ---: |
| Retained | 41 | 196.88 g | 56.37 g | 253.25 g |
| Retained with a complete trace | 34 | 156.35 g | 56.37 g | 212.72 g |

Both classes passed the transfer test. The traced rock mass exceeded 50 g. Soil fell short of the 200 g site target even when counting all retained particles. Estimated contents by centre inclusion reached 291.38 g at braking and 253.25 g at the end of lift, above the preliminary 250 g design load. The [mission](mission.md) still requires sampling at multiple sites, sealing and a return traverse.

These large rigid particles are a computational approximation. For scale and morphology, see NASA's [JSC-1 and JSC-1A simulant description](https://ares.jsc.nasa.gov/projects/simulants/jsc-1-1a.html). The chosen coefficients have no experimental calibration. The model omits cohesion, dust transport, grain fracture, soil compaction and wheel sinkage. Compare a resolution sweep and measured scoop loads before applying these results to hardware.

## Regression tests

Run the following with the repository environment. The tests check the USD structure, wrist travel, masses, recording and render meshes. Run the headless experiment separately to test physical transfer.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s experiments/surface-exploration/P10-lunar-rover -p "test_*.py" -v
```
