# P07 · Galaxy collision

[Particle dynamics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**How does disk orientation change the spread of stars after first passage?** In the aligned encounter, two tidal arms wrap around the cores. At 200 Myr after first passage the outer radius of disk B had grown by 37.51 kpc. Tilting B by 70° reduced that growth to 29.70 kpc.

## Watch the encounter

All three P07 models use **one GeForce RTX 5070 Ti** for their particle calculations. The [two 4K films](#high-resolution-galaxy-merger) follow the 10.5-million-particle merger. The three earlier films cover the collisionless and lower-resolution gas models. [See the hardware and code for each run](#omniverse-stack).

[4K merger and close-up](#high-resolution-galaxy-merger) · [Collisionless baseline](#collisionless-baseline) · [Gas and star formation](#gas-and-star-formation) · [Four-panel comparison](#four-panel-comparison) · [Omniverse stack](#omniverse-stack)

### Collisionless baseline

https://github.com/user-attachments/assets/dea7fbb5-1ff5-42eb-846b-8fcffd3f9cd2

Watch the first passage at **00:10.8**. Two tidal arms stretch out at **00:14–00:18**. Look for the compact remnant near **00:30**. This view spans 1.2 billion years.

[Original MP4 · 1080p · 40 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Galaxy-Collision.mp4) · [Reproduce the film](#reproduce-the-film) · Local file `out/galaxy/P07-Galaxy-Collision.mp4`

### Gas and star formation

https://github.com/user-attachments/assets/4c946405-2c14-4702-909b-9af34dbfe244

Compare the same 1.2 billion years with gas in both disks. At **00:10.7** a dust lane crosses the bulges. Follow the arms as the cores move apart.

[Original MP4 · 1080p · 40 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Starburst.mp4) · [Gas model and data](starburst.md#run-and-verify) · Local file `out/galaxy/starburst/P07-Starburst.mp4`

**Completed.** This film already includes gas collisions, star formation and dust obscuration. [See what changes in the larger simulation](#high-resolution-galaxy-merger).

### Four-panel comparison

https://github.com/user-attachments/assets/38041179-8ca0-4a14-92f2-f6dcbbf86404

At **00:02.4**, compare the top row with and without dust. At **00:14.7**, look for the young stars in blue at lower right and see how much of the central burst the dust hides. This close-up covers 250–849 Myr.

[Original MP4 · 1080p · 20 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Layers.mp4) · [Read the panels](starburst.md#watch-the-two-films) · Local file `out/galaxy/starburst/P07-Layers.mp4`

### High-resolution galaxy merger

[Single-GPU computing techniques and benchmarks](deep.md#single-gpu-computing-techniques) · [Physics](deep.md#what-the-gpu-computes) · [Numerical checks](deep.md#how-to-check-the-results)

#### Wide view · 0–1,200 Myr

https://github.com/user-attachments/assets/ba74c1a1-8ae7-49e8-8138-35f452caf6ac

Follow the two tidal tails at **00:14**. The central dust pattern becomes easier to see as the cores merge. Each second spans 30 million years.

[Original MP4 · 4K · 40 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Deep-4K.mp4) · [Measurements and figures · ZIP](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Deep-Data.zip)

#### Four panels · 250–849 Myr

https://github.com/user-attachments/assets/65a75d2c-5b1d-47bf-8cf1-382c8183ce3b

Watch the folded gas interface at **00:00.6–00:01.7**. The shared bar spans 5 kpc. The camera reprojects the same particles at a closer scale, so brightness can differ between films.

| Upper left | Upper right |
| --- | --- |
| Starlight attenuated by foreground dust | Dust optical depth. Brighter regions indicate more extinction through the full column. |
| **Lower left** | **Lower right** |
| Orange shows recent viscous dissipation. Blue marks gas above 100,000 K. | Stars younger than 50 Myr. The youngest populations appear pink. |

[Original MP4 · 4K · 20 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Deep-Layers.mp4) · [Read the maps](deep.md#reading-the-dust-and-gas-maps) · [Gas interface at 268 Myr](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/interface-268.png) · [Pilot comparison](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/interface-pilot.png)

Both players use 720p previews. [Render and open the 4K originals](deep.md#render-from-a-completed-run) at `out/galaxy/deep/full-pair-thermal/P07-Deep-4K.mp4` and `P07-Deep-Layers.mp4`.

| What to watch | Wide film · 40 s | Four panels · 20 s |
| --- | ---: | ---: |
| First passage at 8.99 kpc separation | 00:10.9 | 00:02.6 |
| Two long tidal tails in the wide view | 00:14.0 | 00:05.7 |
| Second passage at 2.07 kpc separation | 00:20.4 | 00:12.1 |
| Peak 20 Myr star formation window | 00:21.8–00:22.4 | 00:13.4–00:14.1 |

The 1.2 billion year run converted 495,700 gas parcels into stellar populations totalling 7.56 billion solar masses. The peak 20 Myr average was 23.12 solar masses per year. See the [measurements and validation](deep.md#how-to-check-the-results), [data files and rendering commands](deep.md#render-from-a-completed-run) and [film log](../../../docs/log/2026-12-22.md#rendering-two-4k-views-of-the-p07-galaxy-merger).

| What changes | [Gas and star formation](starburst.md) | [High-resolution run](deep.md) |
| --- | --- | --- |
| Gravitating particles | 49,152 | 10,485,760 |
| Initial gas parcels | 16,384 | 1,048,576 |
| Mass per gas parcel | 976,563 solar masses | 15,259 solar masses, 1/64 as much |
| Gravity | Direct summation with 360 pc softening | GPU octree with 60 pc softening, checked against direct sums |
| Gas smoothing length | Fixed at 420 pc | Adapts to density from 30 to 240 pc |
| Gas temperature | Approximately constant | Shocks heat the gas and radiation cools it |
| Star formation | Depends on gas density and free-fall time | Also requires cool gas and low feedback pressure |
| After stars form | New stellar populations interact through gravity | After 8 million years, supernova feedback adds pressure and heat to nearby gas |
| Dust | Fixed abundance per unit of gas | Grows in dense gas and breaks down in shocks and hot gas |
| Video | 1080p originals | Two 4K originals |

The first close pass occurred at 327 million years in the larger run, compared with 322 million years in the published gas run. Both simulations represent groups of stars. Individual stars, cold molecular clouds and individual supernova remnants remain unresolved. The camera, colour and luminosity weights are illustrative.

## Omniverse stack

**NVIDIA Warp 1.20.1 on CUDA** runs the particle kernels on one GeForce RTX 5070 Ti (`cuda:0`, 16 GiB) in the [project Python environment](../../../requirements.txt). The P07 programs run independently of Isaac Sim, Kit, PhysX, USD and the Omniverse RTX renderer.

| Model | Gravitating particles in the main pair | Device selection and run record |
| --- | ---: | --- |
| [Collisionless baseline](#collisionless-baseline) | 32,768 | [galaxy.py](galaxy.py) defaults to `cuda:0` for gravity, light tracers and rendering. [December 19 run](../../../docs/log/2026-12-19.md#p07-galaxy-collision-and-disk-inclination) |
| [Gas and star formation](#gas-and-star-formation) | 49,152 | [starburst.py](starburst.py) uses `cuda:0` for the encounter, isolated controls, light tracers and both films. [Device logs](../../../docs/log/2026-12-21.md#p07-single-gpu-execution-and-physical-limits) |
| [High-resolution galaxy merger](#high-resolution-galaxy-merger) | 10,485,760 | [tree_bench.py](tree_bench.py) defines the shared device for [gravity and gas](deep.py) and rendering. [Benchmark and run record](../../../docs/log/2026-12-21.md#p07-higher-resolution-galaxy-interaction-on-a-single-rtx-5070-ti) |

| Stage | What runs in Warp |
| --- | --- |
| Gravity | [Gravity kernels](dynamics.py) sum softened particle forces and advance the massive bodies. [Light tracers](tracers.py) follow the recorded field without changing it. |
| Gas and star formation | The [gas solver](gas_physics.py) uses `wp.HashGrid` to find neighbours for density and pressure calculations. A separate kernel converts gas parcels into stellar populations. |
| Synthetic images | [Image kernels](film.py) project the tracers, blur the light and map it to display colours. The [dust pass](dust.py) estimates how much light foreground gas absorbs. |

The CPU handles orchestration, NumPy initial conditions, file I/O and the assembly of the [four-panel comparison](gas_comparison.py). Warp renders the images on the GPU. FFmpeg encodes H.264 on the CPU using libx264.

The larger run uses the same Warp and CUDA stack with a new [gravity tree](tree.py) and [gas solver](plasma.py). The [4K renderer](deep_film.py) integrates dust along the line of sight. The [close-up renderer](deep_layers.py) combines the four diagnostic views and FFmpeg adds the labels.

## Reproduce the film

The commands below reproduce the collisionless baseline. Use `.\launch.cmd Galaxy gas` for the [two gas films and their data](starburst.md#run-and-verify). The [gas study](starburst.md) measured 4.46 times as much new stellar mass in the encounter as in both isolated controls combined for this realization.

Use the [project Python environment](../../../docs/setup.md) and a CUDA GPU. Supply FFmpeg with libx264 on PATH, via `FFMPEG_EXE`, or in the existing `out/video-tools/imageio_ffmpeg/binaries` folder. Allow about 6 GB of free space for a first run. From PowerShell in the repository root, run

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s experiments/particle-dynamics/P07-galaxy-collision -v
.\launch.cmd Galaxy
```

The launcher writes to `out/galaxy/`. To rerun individual stages, use these commands in order. Regenerate downstream stages after changing any inputs.

| Command | Output |
| --- | --- |
| `.\launch.cmd Galaxy --stage study` | 15 time-series CSVs plus live positions every 0.5 Myr in `aligned.npy` |
| `.\launch.cmd Galaxy --stage stars` | `stars.npy` with 262,144 massless tracers sampled every Myr |
| `.\launch.cmd Galaxy --stage movie` | `P07-Galaxy-Collision.mp4` and eight stills |

Each frame spans 1 Myr at 30 fps. The changing orthographic view pulls back as debris spreads. Read distances from the CSVs because the scale and viewing angle change.

## Model and sources

[Toomre & Toomre (1972)](https://www.giss.nasa.gov/pubs/abs/to03000u.html) showed how tides generate bridges and tails. Here all massive particles respond to one another, including those in the two dark halos. The orientation and halo contrasts follow questions explored by [Dubinski, Mihos & Hernquist](https://arxiv.org/abs/astro-ph/9509010). The parameters below define a synthetic pair. We have not fitted a particular observed system.

| Component per galaxy | Mass (solar masses) | Particles | Distribution |
| --- | ---: | ---: | --- |
| Stellar disk | 4 × 10¹⁰ | 5,120 | Exponential scale 3.6 kpc, edge 18 kpc, sech² vertical scale 0.42 kpc |
| Bulge | 1 × 10¹⁰ | 1,024 | Hernquist scale 0.9 kpc, edge 9 kpc |
| Dark halo | 2 × 10¹¹ | 10,240 | Hernquist scale 12 kpc, edge 75 kpc |

We draw the truncated spherical components from the [Hernquist (1990) profile](https://articles.adsabs.harvard.edu/pdf/1990ApJ...356..359H) with cumulative mass proportional to r²/(r+a)². We use a spherical Jeans approximation with Gaussian velocities and zero pressure at each cutoff. Disk rotation uses the midplane force of softened rings and approximate pressure support. The disk structure follows [Hernquist (1993)](https://articles.adsabs.harvard.edu/pdf/1993ApJS...86..389H). Approximate initial velocities allow some relaxation. The isolation tests quantify its effect on the radii.

The initial galaxy centres of mass are 84 kpc apart along x, with zero net momentum. In the baseline, both disks rotate in the orbital plane in the same sense as the orbit. The incoming speed is 0.83 times the point-mass escape speed. We set the tangential speed to √(2 G M p)/84 in kpc/Myr with total mass M and p = 8 kpc. This sets the orbital angular momentum. The actual closest approach depends on the evolving mass distribution. Random seeds are 712 and 713 for the galaxies and 812 and 813 for light tracers.

The Warp kernel sums the acceleration G m **d** / (|**d**|² + ε²)³ᐟ² for each source at displacement **d**, with ε = 0.36 kpc. We convert [nominal solar GM and kpc](https://docs.astropy.org/en/stable/constants/) using Julian years. A single-precision kick-drift-kick integrator advances 2,400 steps of 0.5 Myr. Potential energy excludes each particle's own softened potential. The solver imposes no orbital decay or merger time.

## Measurement and checks

Every 4 Myr, estimate each bulge centre by successively averaging its original particles within 6, 3 and 1.5 kpc, starting from their coordinate medians. Use the first sampled local minimum of centre separation as first passage. At +200 Myr compare the change from the initial 99th percentile of 3D disk particle radii about their original bulge (ΔR99). This proxy includes transferred stars and measures radial spread. It cannot isolate the length of a single curved arm.

| Only input changed | Passage (Myr) | Closest separation at first pass (kpc) | A ΔR99 (kpc) | B ΔR99 (kpc) |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 324 | 9.06 | 37.06 | 37.51 |
| B inclination 70° | 320 | 9.29 | 36.08 | 29.70 |
| B mass halved, fixed sizes | 368 | 9.28 | 19.57 | 38.10 |
| Escape speed fraction 1.00 | 284 | 9.58 | 33.48 | 34.42 |
| Wider approach, p = 15 kpc | 356 | 16.46 | 40.29 | 38.87 |
| Both halo scales 20 kpc | 324 | 10.10 | 29.88 | 28.74 |

All six isolated controls passed the 20% limit on changes in median and 90th-percentile radii. The largest was 9.25%. The 15 runs passed the 0.5% limits on relative energy and angular momentum errors and the 0.03 kpc centre-of-mass drift limit. Halving the step, doubling the particle count or increasing ε to 0.54 kpc gave B ΔR99 of 37.58, 36.92 and 36.78 kpc respectively. Increasing the count also resamples the galaxies. More independent seeds are needed to estimate uncertainty.

In the aligned run, the measured bulge centres remained within 0.55 kpc of one another over the final 200 Myr. The model resolves a compact remnant. Separations below the softening scale have limited physical meaning.

## What the camera shows

The tracers follow the recorded gravitational field with the same time step. They do not affect the dynamics or the measurements. The renderer combines tracer light and live bulge positions. Colors depend on initial radius, with seeded brightness variation, a synthetic background star field, optical blur and tone mapping. The dark matter contributes only gravity. Gas pressure, shocks, cooling, star formation, feedback and dust absorption are omitted. The film illustrates collisionless stellar dynamics and does not predict observed colors or luminosities.

[Run record](../../../docs/log/2026-12-19.md#p07-galaxy-collision-and-disk-inclination) · [Film verification](../../../docs/log/2026-12-21.md#p07-film-verification)

---

Previous · [P18 · Asteroid impact and fragmentation](../../particle-dynamics/P18-asteroid-impact/README.md)

Next · [P19 · Space telescope](../../observational-astrophysics/P19-space-telescope/README.md)
