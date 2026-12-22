# P07 · Galaxy collision

[Particle dynamics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**How does disk orientation change the spread of stars after first passage?** In the aligned encounter, two tidal arms wrap around the cores. At 200 Myr after first passage the outer radius of disk B had grown by 37.51 kpc. Tilting B by 70° reduced that growth to 29.70 kpc.

## Watch the encounter

All four experiments use **one GeForce RTX 5070 Ti**. Start with the unequal encounter below. Compare it with the [collisionless baseline](#collisionless-baseline), the [first gas model](#gas-and-star-formation) and the [equal-mass high-resolution merger](#high-resolution-galaxy-merger).

[Physics by experiment](#physics-by-experiment) · [Hardware and code](#omniverse-stack) · [Measurements and figures](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Settled-Data.zip)

### Evolving two disks before the encounter

What grows in a rotating disk before a companion can disturb it? Each galaxy evolves alone for 500 million years. We then place the two saved systems 84 kpc apart and follow another 1.2 billion years. B has 70% of A’s total mass, 80% of its scale lengths and 5 billion solar masses of gas compared with A’s 8 billion. We tilt B by 25° at placement.

#### From isolation to merger

https://github.com/user-attachments/assets/59231a70-4ebe-43b4-ace1-a5bc7d3fa329

At **00:16.7** the clock switches from independent evolution to time since placement. The camera widens during the last 80 Myr of isolation. The apparent distance between the disks in that opening sequence is for display only. At **00:31** follow the bridge and the two curved tidal tails.

[Original MP4 · 4K · 56.7 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Settled-4K.mp4) · [Frame at 31 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Passage-430.png) · [Initial conditions](settled.md#experiment-design)

#### Dust, gas and young stars

https://github.com/user-attachments/assets/9abf3c8e-646b-4914-85a4-dc86f50f46d4

The upper panels compare starlight through dust with the integrated dust optical depth. At lower left, orange shows gas dissipation and blue traces gas above 100,000 K. At lower right, stars younger than 50 Myr follow the bridge. At **00:18.6** compare the dust spiral with the young stars.

[Original MP4 · 4K · 20 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Settled-Layers-Diffuse.mp4) · [Same frames with native gas smoothing](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Settled-Layers.mp4) · [Compare the gas maps](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/adaptive-check.png) · [Colour and smoothing choices](settled.md#temperature-and-resolution)

| Milestone | Wide film | Four panels |
| --- | ---: | ---: |
| First passage at 9.35 kpc | 00:28.4 | 00:03.4 |
| Second passage at 2.09 kpc | 00:40.3 | 00:15.3 |
| Peak 20 Myr star formation window | 00:42.9–00:43.6 | 00:17.9–00:18.6 |

Over 1.2 billion years after placement, **both galaxies together** converted 6.413 billion solar masses of gas into 420,275 stellar populations. The average rate was 5.34 solar masses per year. The peak 20 Myr average was 25.11. The model cannot resolve individual stars or determine whether a black hole formed. [Mass accounting and central resolution](settled.md#what-the-new-stellar-mass-represents)

#### Galaxy A in isolation

https://github.com/user-attachments/assets/ea56749b-0960-4eb5-8e38-d4c3faa11305

At **00:05** look for curved dust features around the bright centre. The two individual films use the same face-on view, exposure and 5 kpc scale bar.

[Original MP4 · 4K · 16.7 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Isolation-A-4K.mp4) · [Gas and stellar density through 500 Myr](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Isolation-Structure.png)

#### Galaxy B in isolation

https://github.com/user-attachments/assets/11610973-6542-421a-93b6-b8b39f5823c0

Watch the smaller disk before the tilt. Both outer stellar disks stay nearly circular during preparation. By 250 Myr after placement each has a strong twofold distortion, well before the first close pass.

[Original MP4 · 4K · 16.7 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Isolation-B-4K.mp4) · [Outer disks across six cases](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Outer-Disks.png) · [How we measured the arms](settled.md#why-are-the-outer-arms-fainter-in-isolation)

The four players use 720p previews. The [data package](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Settled-Data.zip) includes time series, birth times, disk modes, mass profiles, numerical checks and figures. Full particle snapshots and restart states stay local under `out/galaxy/deep/settled-full-500-1200/`. [Reproduce the run and open the original films](settled.md#reproduce-or-resume)

## Earlier encounters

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

[Original MP4 · 4K · 20 s](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Deep-Layers.mp4) · [Read the maps](deep.md#reading-the-dust-and-gas-maps) · [Gas interface at 268 Myr](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/interface-268.png) · [Pilot comparison](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/interface-pilot.png) · [Diffuse hot gas version](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Deep-Layers-Diffuse.mp4)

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

## Physics by experiment

All four experiments follow the mutual Newtonian gravity of live stellar disks, bulges and dark matter halos. Differential rotation, tidal bridges, tails and orbital decay emerge from the evolving forces. The integrators use softened gravity and kick–drift–kick steps. No spiral arms or merger time are prescribed.

| Experiment | Gravity and orbit | Gas, stars and dust |
| --- | --- | --- |
| [Collisionless baseline](#model-and-sources) | Direct summation, 360 pc softening, 0.5 Myr steps. Six orbital and structural cases with isolated controls. | Existing stellar populations and passive light tracers. No gas, new stars or dust. |
| [Gas and star formation](starburst.md#physical-assumptions) | Direct summation with the same softening. Four gas substeps per 0.5 Myr gravity step. | Nearly isothermal smoothed particle hydrodynamics (SPH), fixed 420 pc smoothing length, pressure floor, shock dissipation, density-dependent star formation and dust attenuation at fixed abundance. No supernova feedback. |
| [High-resolution pair](deep.md#what-the-gpu-computes) | GPU octree, 60 pc softening, 0.125 Myr gravity steps. Equal disks interact from the start. | Adaptive SPH, thermal pressure, shocks, radiative cooling to 10,000 K, stochastic star formation, delayed pressure and thermal feedback, dust growth and destruction. |
| [Unequal pair after isolation](settled.md#experiment-design) | Same high-resolution solver. Independently evolved disks retain their internal velocities, gas histories and stellar ages at launch. | Same high-resolution gas model. Equal parcel masses with different gas counts. Feedback events can cross the launch time. |

**What the colours mean.** The gas dynamics evolve independently of the synthetic camera. The renderer estimates how foreground dust attenuates starlight. The orange and blue gas maps are visual diagnostics of dissipation and temperature. In the unequal encounter the blue channel uses extra smoothing for sparse gas. [Rendering choices](settled.md#temperature-and-resolution)

**Limits and checks.** Cold molecular clouds, magnetic fields, black hole growth and active galactic nucleus feedback are absent. The three gas experiments convert whole parcels to populations of stars. Compare the [baseline checks](#measurement-and-checks), [first gas controls](starburst.md#results-and-limits), [high-resolution tests](deep.md#how-to-check-the-results) and [unequal pair audit](settled.md#encounter-results).

## Omniverse stack

**NVIDIA Warp 1.20.1 on CUDA** runs the particle kernels on one GeForce RTX 5070 Ti (`cuda:0`, 16 GiB) in the [project Python environment](../../../requirements.txt). The P07 programs run independently of Isaac Sim, Kit, PhysX, USD and the Omniverse RTX renderer.

| Model | Gravitating particles in the main pair | Device selection and run record |
| --- | ---: | --- |
| [Collisionless baseline](#collisionless-baseline) | 32,768 | [galaxy.py](galaxy.py) defaults to `cuda:0` for gravity, light tracers and rendering. [December 19 run](../../../docs/log/2026-12-19.md#p07-galaxy-collision-and-disk-inclination) |
| [Gas and star formation](#gas-and-star-formation) | 49,152 | [starburst.py](starburst.py) uses `cuda:0` for the encounter, isolated controls, light tracers and both films. [Device logs](../../../docs/log/2026-12-21.md#p07-single-gpu-execution-and-physical-limits) |
| [High-resolution galaxy merger](#high-resolution-galaxy-merger) | 10,485,760 | [tree_bench.py](tree_bench.py) defines the shared device for [gravity and gas](deep.py) and rendering. [Benchmark and run record](../../../docs/log/2026-12-21.md#p07-higher-resolution-galaxy-interaction-on-a-single-rtx-5070-ti) |
| [Isolated preparation and encounter](settled.md) | 5,242,880 and 5,046,272 in isolation, then 10,289,152 | [settled.py](settled.py) runs the same Warp solver sequentially. NumPy assembles the two states on the CPU. [settled_film.py](settled_film.py) uses Warp projection and FFmpeg encoding. |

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
