# Astroverse

A personal lab for space physics and robotics with NVIDIA Warp, OpenUSD and Isaac Sim.

[20-project roadmap](docs/roadmap.md) · [Setup and launch](docs/setup.md) · [Gravity experiment](docs/gravity.md) · [Research log](docs/log/README.md) · [Recording workflow](AGENTS.md)

The [roadmap](docs/roadmap.md) tracks each project from its first runnable scene to a reproducible result. The four-metre drop below is the starting exercise for the lunar projects.

## 01 · A four-metre drop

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
