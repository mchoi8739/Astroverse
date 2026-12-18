# P10-SR · Scoop, transfer and inspect

[Project](README.md) · [Setup](../../../docs/setup.md) · [Original arm](sample-return.md) · [Mission](mission.md) · [Log](../../../docs/log/2026-12-17.md)

Run one command at a time from the repository root in PowerShell. Close the viewer before overwriting its USD file. All output in `out/` is disposable.

| Command | What to watch |
| --- | --- |
| `.\launch.cmd Lunar` | Loop the last successful take in a clean Isaac Sim RTX window. The first launch records a take if one is missing. |
| `.\launch.cmd Lunar --stills` | Render `Lunar-Rover.png`, `Lunar-Cut.png`, `Lunar-Pour.png` and `Lunar-Sample.png` at 1600 × 900. |
| `.\launch.cmd Lunar --video` | Save the current `Lunar.usdc` to `out/P10-SR-Lunar.mp4`. See the encoder setup below. |
| `.\launch.cmd Regolith` | Watch CPU PhysX run with a live HUD. Inspect the result in `Regolith-live.json`. Close the window after the final reading. |
| `.\launch.cmd Regolith --check` | Solve again without a GUI. A passing run prints `REGOLITH_OK` and writes `Regolith-replay.usdc` alongside `Regolith-check.json`. |

To change the initial packing, run `.\launch.cmd Regolith --check --seed 731` with a new integer. Inspect the result before playing it. The viewer reuses the last successful take even if a later experiment failed. Regenerate the take after controller or geometry edits. Other seeds may fail.

## Export a movie

Use an FFmpeg build with libx264 on PATH or point `$env:FFMPEG_EXE` at it. An alternative for this Windows setup is to install the optional wheel locally in the ignored output directory.

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps --only-binary=:all: --target out/video-tools imageio-ffmpeg==0.6.0
.\launch.cmd Lunar --video
```

Video export reads the existing `out/Lunar.usdc` to preserve the scene on screen. It builds the scene if missing. After a **new** physics check, refresh the scene with `.\launch.cmd Lunar --stills` first. A new render can take several minutes while RTX compiles shaders. Wait for `LUNAR_VIDEO_OK` before opening the file.

The encoder receives the camera buffer directly, without desktop UI or audio. The 1920 × 1080 H.264 movie uses 20 frames per second. Frames 0 through 1304 cover 65.25 s. Frame 1305 is the end boundary. Export replaces the previous movie after FFmpeg exits successfully. Copy a take elsewhere to keep it.

## View the operation

The rover backs up so the blade can descend clear of the bed. Watch the drive wheels advance from 12.85 to 17.85 s and the wrist curl by 19.85 s. Look for spilled particles as the loaded arm passes overhead. The scoop starts tipping at 45.65 s. At 48.25 s some particles are crossing the hopper and others are riding on the arm. The wrist clears the view before the final three-second retention check. Times refer to simulation time.

[The recorder](regolith_replay.py) copies positions and orientations for all seven vehicle bodies and all 252 particles every six solver steps. The 20 Hz take contains 1,306 frames including time zero. Physics and joints are disabled in this copy. The [RTX viewer](lunar_view.py) plays USD time samples and interpolates between them. Use the live solver to measure forces.

[Vehicle detailing and cameras](lunar_look.py) add bevels, cable runs, fasteners, blanket folds, turned wheels, six camera moves, a directional sun and a fill light. An inspection light illuminates the hopper during unloading. [Terrain generation](lunar_ground.py) creates the surrounding ridges, relief, craters, loose scree and texture maps locally. The visible mound approximates the box-shaped bed. The soil crust, rock facets and terrain outside the patch are scenery. Their boundaries can differ from the contact surfaces. Keep `Lunar.usdc` beside `Mare.png`, `Patina.png`, `Enamel.png` and `Relief.png` if moving the scene. Select `/World/FilmCam` when opening it manually.

## What the solver measures

[Scene generation](regolith.py) starts with the unloaded P10-SR. A cutout in the hull surrounds an open first bin with a converging hopper and backstop. Its interior is 82 × 82 × 100 mm. The other bins remain fixed. The wrist has an 80° reference offset and joint limits of ±173°. This accommodates a relative pitch command of −242° during dumping, outside the original ±96° range. Hardware clearance, cable routing and torque margin need a separate review. The new hopper and visual hardware have no separate mass allocation.

- The [controller](collect.py) commands wheel speeds and shoulder and wrist angles. PhysX advances at 120 Hz with 1.62 m/s² downward gravity. Particles move by contact and gravity. Each starts with a unique ID.
- The test bed has a 50 mm compacted shelf, a lip and retaining edges. The drive surface is rigid. Seed 731 places 210 spherical soil parcels of diameter 16 mm and 42 rectangular chips with side lengths of 12.5–16 mm. Assumed solid densities are 2,700 and 3,000 kg/m³ respectively. Particle static and dynamic friction are 0.65 and 0.48, with zero specified restitution.
- The arm test aborts if the sum of absolute vertical contact impulses on the scoop divided by the step duration exceeds 15 N. This metric excludes horizontal digging resistance.
- The trace requires a reported scoop contact, the parcel centre inside the scoop above 0.29 m during lift, and subsequent observations in the scoop during transfer and folding or holding. These observations are sampled approximately every 0.1 s and at phase ends. They do not establish continuous containment.
- Retention requires the entire sphere or rotated chip to be inside bin 1 in the chassis frame for all 360 final solver steps. There is a 0.5 mm tolerance at the floor and walls. The rim is a hard upper bound. The verified set is the intersection of the trace and retention sets. Read JSON mass pairs in soil, rock order.

## Reference result

The 65.25 s headless run with seed 731 peaked at 7.61 N. The live run and the recording returned the same mass pairs.

| Final set | Objects | Soil | Chips | Total |
| --- | ---: | ---: | ---: | ---: |
| Retained | 38 | 179.51 g | 57.32 g | 236.83 g |
| Retained with a complete trace | 32 | 162.14 g | 34.03 g | 196.17 g |

Both classes passed the transfer test. The traced masses fall short of the site targets of 200 g soil and 50 g chips. Estimated contents by centre inclusion reached 292.40 g at braking and 254.20 g at the end of lift, above the preliminary 250 g design load. The [mission](mission.md) still requires sampling at multiple sites, sealing and a return traverse.

These large rigid particles are a computational approximation. For scale and morphology, see NASA's [JSC-1 and JSC-1A simulant description](https://ares.jsc.nasa.gov/projects/simulants/jsc-1-1a.html). The chosen coefficients have no experimental calibration. The model omits cohesion, dust transport, grain fracture, soil compaction and wheel sinkage. Compare a resolution sweep and measured scoop loads before applying these results to hardware.

## Regression tests

Run the following with the repository environment. The tests check the USD structure, wrist travel, masses, recording and render meshes. Run the headless experiment separately to test physical transfer.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s experiments/surface-exploration/P10-lunar-rover -p "test_*.py" -v
```
