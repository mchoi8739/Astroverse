# Astroverse

A personal lab for space physics and robotics with NVIDIA Warp, OpenUSD and Isaac Sim.

## P10-SR · Return to the lander

[![P10-SR beside the lander after returning with three closed sample bins](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Homecoming.jpg)](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Homecoming.mp4)

**[Download the film · 1080p · 26.25 s](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Homecoming.mp4)** · [Interactive field log](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Log.html) · [Experiment data · 205 MB](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Data.zip) · [All return files](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-return-01)

The rover delivered **903.87 g** from three sites in **33 min 49 s** of simulated operations, including handling allowances. Two runs matched. The rover stopped **5.23 mm** from the handoff mark on a level route built from separate PhysX scenes.

Download the HTML field log and open it locally. Select a site and move the slider to compare the surface before and after sampling. The [mission report](experiments/surface-exploration/P10-lunar-rover/sortie.md) explains why the original centre-based trace counted 855.18 g and how the second check accounted for all 206 returned bodies.

[Site inventory](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Manifest.csv) · [206 particle paths](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Particles.csv) · [Route](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Route.csv) · [Mission results](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Results.json)

## P10-SR · Loose sand, fines and rock

[Download the comparison film · 44 s](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fine-Regolith.mp4) · [RTX close-ups](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Grain-Closeups.mp4) · [Particle model and results](experiments/surface-exploration/P10-lunar-rover/fines.md) · [Rover progress](experiments/surface-exploration/P10-lunar-rover/progress.md)

The GPU replay resolves 333,753 particles against the recorded Talon motion. A single illustrative transfer retained 517 sand grains, 13 fine grains and one rock. This finer bed was tested separately from the three-site return.

## Videos and experiment data

Browse the [simulation library](experiments/surface-exploration/P10-lunar-rover/downloads.md) or download the [index of 48 individual MP4s](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Video-Index.csv). The [return mission](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-return-01) and [earlier collector studies](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-granular-01) have separate data bundles.

| Experiment | Film | Data |
| --- | --- | --- |
| Three-site return | [Return film](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Homecoming.mp4) · [Uncaptioned replay](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Return-Clean.mp4) | [Final runs](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Flight-Data.zip) · [OpenUSD scenes](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-return-01/P10-SR-Return-Scenes.zip) |
| Loose grains | [Original and new beds](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fine-Regolith.mp4) | [Counts and masses](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fines.csv) |
| Adaptive control | [Fixed and adaptive Talon](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Talon-Adaptive.mp4) | [100 matched pairs](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/Talon-100-Pairs.csv) |
| Energy and reliability | [Talon, Sweep and hybrid](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Survey-100.mp4) | [300 attempts](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-300-Trials.csv) |
| Tool selection | [Ten collectors](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Ten-733.mp4) | [Pilot means](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Ten-Means.csv) |

### Fixed and adaptive Talon

[Controller comparison](experiments/surface-exploration/P10-lunar-rover/adaptive.md) · [Rover progress](experiments/surface-exploration/P10-lunar-rover/progress.md) · [Reproduce the comparison movie](experiments/surface-exploration/P10-lunar-rover/adaptive.md#comparison-movie)

Talon led the [three-collector survey](experiments/surface-exploration/P10-lunar-rover/survey.md) at 0.821 g per estimated joule. We tested whether adjusting boom height and claw speed under load could improve collection on those same 100 packings. Run `.\launch.cmd Talon --status` for local trial counts. After generating the runs and clips, `.\launch.cmd Talon --movie` builds `out/talon/P10-SR-Talon-Adaptive.mp4`.

### Earlier demonstration · Open-ground sampling · Take 03

https://github.com/user-attachments/assets/1542d314-903f-4aa0-917c-74a6508dd1a0

[Download the 1080p replay](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-take-03/P10-SR-Lunar.mp4) · [Experiment guide](experiments/surface-exploration/P10-lunar-rover/regolith.md)

Watch the scoop cut into the open slope at 00:11 and tip downward between the two fork arms at 00:44. The rover collected 27.00 g in the bin. Run `.\launch.cmd Lunar` to replay the experiment in Isaac Sim.

Earlier runs · [Backward pour](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-take-02) · [First prototype](https://github.com/mchoi8739/Astroverse/releases/tag/p10-sr-take-01)

[20-project roadmap](docs/roadmap.md) · [Setup and launch](docs/setup.md) · [Gravity experiment](docs/gravity.md) · [Research log](docs/log/README.md) · [Recording workflow](AGENTS.md)

## Project catalog

**[P10-SR · Collect lunar soil and rocks](experiments/surface-exploration/P10-lunar-rover/regolith.md)** — Run `.\launch.cmd Lunar` for the RTX replay or `.\launch.cmd Regolith` to run the contact experiment with live mass readings.

**[P10-SR · Sampling arm](experiments/surface-exploration/P10-lunar-rover/sample-return.md)** — Run `.\launch.cmd SR` for a live arm cycle in Isaac Sim. Watch the scoop contact the pad, withdraw and tip above a bin. Press **G** to replay.

Start with the [four-metre drop](docs/gravity.md) or drive the [P10 lunar rover](experiments/surface-exploration/P10-lunar-rover/README.md) on a flat 10 m course. The other 19 projects are planned.

Run `.\launch.cmd Rover` from the configured Windows checkout. Hold **W/S** to drive and **A/D** to turn. Release to brake. Press **R** to reset or **C** to change the fixed view.

Browse the [experiment folders](experiments/README.md) by subject or follow this suggested order. Track completed runs in the [roadmap](docs/roadmap.md).

| Suggested order | Field | Projects |
| ---: | --- | --- |
| 1 | [Surface exploration](experiments/surface-exploration/README.md) | [P10 · Lunar rover](experiments/surface-exploration/P10-lunar-rover/README.md) · [P16 · Pilot a lunar lander](experiments/surface-exploration/P16-lunar-lander/README.md) · [P11 · Mars exploration rover](experiments/surface-exploration/P11-mars-rover/README.md) · [P12 · Walking on the Moon](experiments/surface-exploration/P12-lunar-walking/README.md) |
| 2 | [Orbital mechanics](experiments/orbital-mechanics/README.md) | [P02 · Binary stars](experiments/orbital-mechanics/P02-binary-stars/README.md) · [P01 · Solar System](experiments/orbital-mechanics/P01-solar-system/README.md) · [P03 · Three-body problem](experiments/orbital-mechanics/P03-three-body/README.md) · [P04 · Lagrange points](experiments/orbital-mechanics/P04-lagrange-points/README.md) · [P17 · Earth satellite constellation](experiments/orbital-mechanics/P17-satellite-constellation/README.md) |
| 3 | [Space operations](experiments/space-operations/README.md) | [P14 · Satellite docking](experiments/space-operations/P14-satellite-docking/README.md) · [P15 · Space station robotic arm](experiments/space-operations/P15-station-arm/README.md) · [P13 · Asteroid lander](experiments/space-operations/P13-asteroid-lander/README.md) · [P20 · Lunar base digital twin](experiments/space-operations/P20-lunar-base/README.md) |
| 4 | [Particle dynamics](experiments/particle-dynamics/README.md) | [P06 · Globular cluster](experiments/particle-dynamics/P06-globular-cluster/README.md) · [P05 · Protoplanetary disk](experiments/particle-dynamics/P05-protoplanetary-disk/README.md) · [P18 · Asteroid impact and fragmentation](experiments/particle-dynamics/P18-asteroid-impact/README.md) · [P07 · Galaxy collision](experiments/particle-dynamics/P07-galaxy-collision/README.md) |
| 5 | [Observational astrophysics](experiments/observational-astrophysics/README.md) | [P19 · Space telescope](experiments/observational-astrophysics/P19-space-telescope/README.md) · [P08 · Black hole gravitational lensing](experiments/observational-astrophysics/P08-black-hole-lensing/README.md) · [P09 · Black hole accretion disk](experiments/observational-astrophysics/P09-accretion-disk/README.md) |

## Introductory experiment · A four-metre drop

How long does a sphere take to touch down on the Moon? Explore the same question in two ways.

- **Moon** uses a live rigid body and a static landing pad. Change the gravity magnitude under `/World/Physics` while stopped, then press Play.
- **Comparison** plays back position samples computed with Warp at 60 fps. Left to right, the blue, orange and white spheres represent Earth, Mars and the Moon. Scrub to frame 60 to compare their heights.

| Body | Gravity (m/s²) | Impact (s) |
| --- | ---: | ---: |
| Earth | 9.81 | 0.903 |
| Mars | 3.71 | 1.468 |
| Moon | 1.62 | 2.222 |

The sphere starts at rest with its underside 4 m above the pad. Gravity is uniform and there is no drag. The comparison uses `max(0, h - g t² / 2)` for clearance and stops each sphere at contact. The live scene uses the physics solver, so contact timing and rebound may differ.

## Windows quick start

Use Python 3.12 in a dedicated environment. The generator uses CUDA when available and falls back to CPU.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe gravity.py
.\.venv\Scripts\python.exe -m unittest -v
```

Install [Isaac Sim 6.2 for Windows](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_workstation.html) separately. The launcher assumes `C:\isaacsim`. For another location, set `ISAACSIM_PATH` to the directory containing `python.bat`. Run from an ordinary PowerShell session outside any activated Python environment.

```powershell
.\launch.cmd
.\launch.cmd Comparison
```

The comparison loops automatically. Press **Play** for the live Moon scene. The first startup can take several minutes while shaders compile. Alternatively, open either file under `out/` in Isaac Sim and select `/World/Overview` as the viewport camera.

To run the headless physics check after generating the files, use `C:\isaacsim\python.bat viewer.py --check`. The viewer uses Isaac Sim's bundled Python. Keep standalone OpenUSD packages in the generator environment.

Generated scenes, environments and vendor software stay local. This is an independent experiment.
