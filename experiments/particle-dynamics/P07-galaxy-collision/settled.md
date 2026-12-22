# P07 · Two disks evolved in isolation before an encounter

[Playback and results](README.md#evolving-two-disks-before-the-encounter) · [Physical model](deep.md#what-the-gpu-computes) · [Research log](../../../docs/log/2026-12-22.md#p07-encounter-after-independent-disk-evolution)

What structure appears when the companion's gravity is absent for the first 500 Myr? The experiment follows the growth of structure before applying the same nominal encounter orbit as the [high-resolution pair](deep.md).

Download the [measurement archive](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Settled-Data.zip) to inspect the time series, birth times, gas and stellar disk modes, enclosed masses and numerical checks without a GPU. The ZIP includes the [isolation maps](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Isolation-Structure.png) and [outer disk comparison](https://github.com/mchoi8739/Astroverse/releases/download/p07-galaxy-collision/P07-Outer-Disks.png). A fresh physics run is needed to regenerate the full particle snapshots and restart files. They account for most of the roughly 113 GB local output. The release tag predates this experiment. Use the implementation on `main` for the commands below.

## Experiment design

Each galaxy starts with a stellar disk, a thin gas disk, a bulge and a live dark matter halo. Each evolves independently for 500 Myr, including self-gravity, gas pressure, shock heating, cooling, dust, star formation and delayed feedback. We set the duration in advance so the launch does not depend on how striking the arms look.

| Initial quantity | A | B |
| --- | ---: | ---: |
| Total mass in billion solar masses | 250 | 175 |
| Dark matter | 200 | 150 |
| Stellar disk | 32 | 15 |
| Stellar bulge | 10 | 5 |
| Gas disk | 8 | 5 |
| Gas fraction of the disk | 20% | 25% |
| Dark matter to baryon mass ratio | 4 to 1 | 6 to 1 |
| Exponential disk scale length | 3.60 kpc | 2.88 kpc |
| Halo scale and outer cutoff | 12 and 75 kpc | 9.6 and 60 kpc |
| Initial gas parcels | 524,288 | 327,680 |
| Total particles | 5,242,880 | 5,046,272 |

The masses above describe the initial truncated models. The cosmic cold dark matter to baryon ratio of about 5.36 follows from 0.120 / 0.0224 in [Planck 2018 VI](https://arxiv.org/abs/1807.06209). The baryon budget of an individual galaxy depends on the aperture and diffuse gas inventory, as discussed by [Bregman et al.](https://arxiv.org/abs/1803.08963). For example, [Miller and Bregman](https://iopscience.iop.org/article/10.1088/0004-637X/800/1/14) inferred a Milky Way baryon fraction of 3–11% under their halo assumptions. We chose the two model ratios to vary the enclosed mass distribution. Neither cutoff is a measured virial radius.

The [initial conditions](dynamics.py) recalculate the spherical Jeans velocity dispersions, disk rotation and asymmetric drift with B's disk, bulge and halo masses. B's common length contraction by 0.8 then scales the velocity unit by 1/√0.8. Both disks use gas parcels of 15,258.7890625 solar masses. B has fewer parcels so the [gas solver](plasma.py) retains its equal-mass interactions. The fixed particle counts include parcels that later convert to stars.

[Placement](settled.py) subtracts each final mass-weighted position and bulk velocity. B is rotated by 25° about the orbital x-axis, applying the same rotation to all positions and velocities. A translation and uniform velocity boost set an 84 kpc separation, a relative speed of 0.83 times the point-mass escape speed for the revised total mass and a transverse component from the 8 kpc orbit parameter. The two systems have opposite bulk momenta. The 8 kpc parameter does not specify the measured closest approach of extended galaxies. See `pair/launch.json` for the bulk orbit and remaining gas.

The combined system stores both initial gas populations first, then the two collisionless sets. Gas converted to stars retains its slot. The clocks, birth times, delayed events, pressure reservoirs, thermal energy, dust and smoothing lengths all follow their original IDs. Absolute age advances from 500 Myr while the encounter clock starts at zero. An 8 Myr feedback delay can span launch. The model regenerates the two deterministic random streams from their original seeds. It rebuilds gravity at the new positions and refreshes gas neighbours at the next substep. The calculated fields for dissipation and radiative losses reset after each 1 Myr sample.

Isolation allows the disks to restructure and consume gas without external tides. This also changes their gas fraction, age distribution and feedback history. The pair starts interacting at a finite separation. Neither the isolated stage nor the sudden application of mutual gravity reproduces a cosmological assembly history. Preparation, mass distribution, gas content and inclination all differ from the earlier encounter. The comparison cannot isolate one cause.

## Before the encounter

At 500 Myr A retained 7.691 billion solar masses of gas and B retained 4.845 billion. Together they had turned 464.16 million solar masses of gas into 30,419 stellar populations. The launch preserved all ten persistent gas and feedback fields exactly. The relative speed was 173.15 km/s. The encounter began with 821,549 gas parcels among 10,289,152 gravitating particles.

[Mass profiles](mass_profile.py) sum the particles inside spheres around each stellar bulge. All baryons here are stars or gas, including previously converted parcels counted once as stars. The dark halo extends much farther than the luminous disk. Some particles move beyond the initial halo boundary during isolation.

| Spherical aperture at 500 Myr | Dark mass / baryon mass in A | Dark mass / baryon mass in B |
| --- | ---: | ---: |
| 2 kpc | 0.56 | 0.98 |
| 5 kpc | 0.97 | 1.63 |
| 10 kpc | 1.40 | 2.39 |
| 20 kpc | 2.15 | 3.75 |
| 40 kpc | 3.20 | 5.22 |
| Entire simulation for each progenitor | 4.00 | 6.00 |

The face-on [density plot](isolation_plot.py) compares a 24 kpc field at 0, 100, 200, 350 and 500 Myr. Each panel divides the projected density smoothed with a 0.5 kpc Gaussian by its azimuthal mean at the same radius. The colour scale saturates at 0.65 and 1.35 times that mean. The contrast reveals curved density enhancements in the gas of both disks, particularly A. It suppresses the large radial brightness gradient visible in the synthetic optical film.

## Encounter results

The [bulge centres](campaign.py) passed within 9.3465 kpc at +353 Myr, separated to 26.7364 kpc at +513 Myr and passed within 2.0929 kpc at +708 Myr. From +789 Myr through the end they stayed within the 60 pc gravitational softening length. Smaller separations are below the force resolution. This experiment does not track central black holes.

| Measurement | Result |
| --- | ---: |
| New stellar populations during the encounter | 420,275 |
| Mass converted during the encounter | 6.413 billion solar masses |
| Mass converted across all three stages | 6.877 billion solar masses |
| Gas remaining at +1,200 Myr | 6.123 billion solar masses |
| Highest 20 Myr mean star formation rate | 25.11 solar masses per year over +787 to +807 Myr |
| Largest instantaneous hot gas count at the 1 Myr cadence | 1,054 parcels above 100,000 K at +779 Myr |

The [audit](deep_audit.py) counts stars born in isolation once. Of 450,358 feedback events due across the two histories and the encounter, 450,310 found gas within 180 pc and 48 had no recipient. The model recorded 141,219 thermal pulses. Gas plus all descendants retained the original 13 billion solar masses. The model does not return stellar mass to the gas.

The encounter used 9,600 gravity steps and 163,570 gas substeps. Across the 25 force checks, the largest sampled 95th and 99th percentile relative gravity errors were 0.0666% and 0.0981% against direct sums. The limits were 0.5% and 1%. The maximum centre-of-mass drift was 0.01196 kpc and the largest relative angular momentum change was 0.0395%, within the respective 0.1 kpc and 1% limits. All 2,203 archived frames passed shape and finiteness checks. These tests check numerical consistency. They cannot establish that the simplified gas and feedback prescriptions reproduce a particular observed galaxy.

The [single GPU](README.md#omniverse-stack) ran one stage at a time. The three integration timers totalled 35,655 s, including 31,220 s for the encounter. The timers exclude pauses, initialization, final archive scans and film production. The encounter resumed at +880 Myr after rendering the two isolated galaxies. The regular archive contains 47 full states across the three stages, plus a separate copy of the +880 Myr restart file.

### What the new stellar mass represents

The 6.413 billion solar masses formed across both galaxies over the 1.2 billion years after placement. That works out to 5.34 solar masses per year on average. Each gas parcel that converts represents a population with a total mass of 15,258.79 solar masses. Its position tracks the population. Individual stars and their compact remnants are unresolved.

At the last snapshot the 3D half-mass radius of the encounter-born populations was 207.48 pc around the centre of A’s original bulge. Of those populations, 146,481 (34.85%) lie inside the 60 pc gravitational softening length. The concentration warrants caution when interpreting the central starburst. The calculation cannot tell how much of that gas would have formed stars, accreted onto a black hole or escaped under a different feedback model.

Gravitational collapse depends on how tightly mass is confined. A [maximum mass for a nonrotating neutron star](https://journals.aps.org/prd/abstract/10.1103/PhysRevD.109.043052) applies to one compact object. For scale, a nonrotating black hole of 6.413 billion solar masses would have a [Schwarzschild radius](https://www.physics.unlv.edu/~jeffery/astro/black_hole/black_hole_schwarzschild_radius_formulae.html) of about 127 au. The model's measured half-mass radius is about 43 million au.

To verify the population count and radius from the unzipped data, run this Python snippet in the directory containing `pair/`. The radii follow the same order as the post-launch subset of the birth array.

```python
import numpy as np

birth = np.load("pair/birth.npy")
r = np.load("pair/new-star-radii-kpc.npy")
assert np.count_nonzero(birth > 500) == len(r) == 420275
print("Formed mass in solar masses", len(r) * 8e9 / 524288)
print("Half-mass radius in pc", 1000 * np.median(r))
print("Fraction within the softening length", np.mean(r < 0.06))
```

## Reproduce or resume

Use the [project environment](../../../docs/setup.md), one available GPU and FFmpeg. Allow about 130 GB of free storage for the full sequence, including intermediate files. From the repository root in PowerShell, run the pilot first or invoke the full command directly.

```powershell
$py = ".\.venv\Scripts\python.exe"
$p = "experiments/particle-dynamics/P07-galaxy-collision"
$env:WARP_CACHE_PATH = Join-Path $PWD "out/galaxy/cache"
& $py -B tools/serial_run.py $py -B -u "$p/settled.py" pilot --prep 32 --end 16 --compact --films
& $py -B tools/serial_run.py $py -B -u "$p/settled.py" full --prep 500 --end 1200 --compact --films
```

[The serial runner](../../../tools/serial_run.py) keeps the two isolation stages, the pair, the archive audits and the four films in one GPU slot. Exit code 75 indicates contention. Remove `--films` to stop after verifying the physics. To request a pause, place an empty file called `pause` in the sequence root. The integration checks every 10 Myr and at the stage endpoint, then saves the restart state and exits. Remove the flag before repeating the same command. A partial film restarts from its first frame. Completed integrations are skipped and rechecked. Parallel sums can change individual stellar birth times between runs.

The [campaign](campaign.py) uses `out/galaxy/deep/settled-full-500-1200/` for the main run. It leaves `full-pair-thermal/` intact. The unequal pilot uses `settled-pilot-32-16/`. Each contains `disk-0/`, `disk-1/` and `pair/`. The earlier equal-mass pilot used `pilot --prep 12 --end 10 --films`. The manifest prevents switching models in an initialized companion directory.

| File in each stage | Contents |
| --- | --- |
| `frames/NNNN.npz` | Sample every Myr, including both endpoints. Gas and descendants, original disk and bulge positions, temperature, dust, viscous work and smoothing length. |
| `states/NNNN.npz` | Full positions and velocities including halos, plus all persistent gas fields every 50 Myr and at both endpoints. Masses follow the size and population ordering in the manifest and [setup](gas_physics.py). |
| `checkpoint.npz`, `config.json` | Current restart state and settings. The pair identifies the two source checkpoints by SHA-256. |
| `series.csv`, `checks.json`, `birth.npy` | Stage time, diagnostics, sampled force checks and absolute birth times. Counts of stars and feedback events include the inherited populations. |
| `complete.json`, `audit.json` | Completion and [independent checks](deep_audit.py) for the stage. |
| `disk-modes.csv`, `disk-strength.csv` | Ring measurements and summary amplitudes from the CPU analysis. |

### Individual galaxy films

Once both isolation histories have passed their full archive scans, the [renderer](settled_film.py) can make two 501-frame films without reading the encounter. Each follows a single disk from 0 through 500 Myr at one frame per Myr and 30 frames per second. The camera faces the disk along its initial spin axis, with a fixed field of 72 × 40.5 kpc and a 5 kpc bar. Both use the same exposure and the original [optical model](deep_film.py). The stars keep the same assigned colours across the individual films and the wide encounter view. B is seen before its 25° launch tilt. The marker `isolation-films.json` records the decoded frame counts.

```powershell
$r = "out/galaxy/deep/settled-full-500-1200"
& $py -B tools/serial_run.py $py -B "$p/settled_film.py" $r --isolation-only
Invoke-Item "$r/P07-Isolation-A-4K.mp4"
Invoke-Item "$r/P07-Isolation-B-4K.mp4"
```

### Encounter films

The root `verified.json` records successful physics checks. The full command checks the individual films or renders them if missing, then generates a 1,701-frame wide film and a 600-frame diagnostic film. In the wide film both isolation histories play simultaneously. Offsets and the last 80 Myr camera move during preparation are for display only. At frame 500 the camera shows the actual launch configuration. The panel film uses encounter time +250 through +849 Myr. `films-Diffuse.json` follows complete FFmpeg decoding, frame counts and validation of stellar ages against `panels-Diffuse.csv`.

```powershell
$r = "out/galaxy/deep/settled-full-500-1200"
& $py -B tools/serial_run.py $py -B "$p/settled_film.py" $r
& $py -B "$p/mass_profile.py" $r --remnant
& $py -B "$p/isolation_plot.py" $r
Import-Csv "$r/mass-profile.csv" | Format-Table
Invoke-Item "$r/P07-Isolation-Structure.png"
Invoke-Item "$r/P07-Settled-4K.mp4"
Invoke-Item "$r/P07-Settled-Layers-Diffuse.mp4"
```

## Disk structure

In [disk_modes.py](disk_modes.py), follow each progenitor by original particle ID. Recenter on its bulge and divide its initial disk plane into ten 1 kpc annuli from 2 to 12 kpc. Undo B's launch tilt in the paired archive. Later tilts and warps remain in the signal. Treat original disk stars and surviving gas separately. In each ring take the average of exp(i m φ) for orders 1–6. Record the amplitude and phase divided by m. Subtract the diagonal self-pair contribution using (N |Aₘ|² − 1)/(N − 1). Average that signed power over rings and progenitors weighted by particle count, then take the square root after clipping the mean to zero. Individual estimates can be negative. This correction removes the independent sampling contribution, but it cannot undo physical responses to initial discreteness.

After 500 Myr in isolation the m = 2 amplitudes of the original stellar disks were 1.81% for A and 1.20% for B. The surviving gas reached 3.24% and 2.84% respectively. A's strongest gas mode among the six measured orders was m = 5 at 6.59%. Several arcs can appear together without a dominant two-armed spiral.

For an early check, use the two previous archives at 200 Myr. These estimates describe twofold structure in the mass distribution, independent of the optical renderer.

| Pair at 200 Myr | Original stellar disk | Surviving gas |
| --- | ---: | ---: |
| Earlier gas model | 6.64% | 8.71% |
| High-resolution model without preparation | 3.08% | 4.73% |

An m = 2 signal can also come from a bar or tidal elongation. Look for a systematic change of phase with radius before identifying winding arms. The comparison spans changes in resolution, force softening and gas physics. [D'Onghia, Vogelsberger and Hernquist](https://arxiv.org/abs/1204.0513) discuss spiral responses to orbiting density perturbations. Our runs do not impose the same perturbers. The diagnostic becomes harder to interpret once the disks interpenetrate.

```powershell
& $py -B "$p/disk_modes.py" out/galaxy/starburst --end 500
& $py -B "$p/disk_modes.py" out/galaxy/deep/full-pair-thermal --end 500
& $py -B "$p/disk_modes.py" "$r/disk-0" --end 500
& $py -B "$p/disk_modes.py" "$r/disk-1" --end 500
& $py -B "$p/disk_modes.py" "$r/pair" --end 1200
```

### Did the earlier arms require a companion?

The first frame of the [earlier four-panel film](README.md#four-panel-comparison) represents 250 Myr, or 8.33 s into [the wide view](README.md#gas-and-star-formation). Curved structure is already visible at 150–200 Myr. The first positive `cross_loss` in the earlier `pair.csv` is at 205 Myr. The two bulges are 26.76 kpc apart at 250 Myr. Mutual tides act even before the two gas populations dissipate energy together.

[A matching control](early_control.py) uses the earlier gas model. It follows 131,072 passive light tracers per disk with and without a companion. The paired positions come from the original `light.npy`. Both isolated disks develop curved overdensities. At 250 Myr, the twofold amplitudes of the unweighted light tracers are 6.94% (paired) and 5.26% (alone) for A, and 10.21% and 10.15% respectively for B. The table above measures the massive particles at an earlier epoch. The two measurements use different populations.

After [generating the earlier archives](starburst.md#run-and-verify), run the following command for the six epochs 0–250 Myr at 50 Myr intervals. The face-on positions relative to each bulge and `strength.csv` are in `out/galaxy/starburst/early-controls/`.

```powershell
& $py -B tools/serial_run.py $py -B "$p/early_control.py"
```

The control preserves self-gravity, differential rotation, particle sampling fluctuations, gas and the live halo. It shows that these realizations can develop arms in isolation. It does not isolate the contribution of each internal mechanism or establish how often real two-armed galaxies interact. See [Kendall et al. on tidal forcing](https://arxiv.org/abs/1411.5792) and [isolated grand-design simulations](https://www.mdpi.com/2075-4434/13/6/132).

### Why are the outer arms fainter in isolation?

The [outer disk comparison](outer_disks.py) measures the original stellar disk between three and five initial exponential scale lengths, or 10.8–18 kpc in A and 8.64–14.4 kpc in compact B. It uses four equal-width annuli and the same m = 2 power correction as above. These apertures emphasize the edge and differ from the 2–12 kpc measurements. The earlier runs use unweighted light tracers. The newer runs use the original massive disk stars.

| Archive | Time relative to placement | Outer m = 2 in A | Outer m = 2 in B |
| --- | --- | ---: | ---: |
| Collisionless | +250 Myr | 24.54% | 20.71% |
| Earlier gas pair | +250 Myr | 27.00% | 22.63% |
| Earlier gas control | 250 Myr alone | 4.68% | 20.19% |
| New isolated disks | 250 Myr alone | 0.82% | 0.31% |
| New isolated disks | 500 Myr alone | 0.73% | 0.67% |
| New encounter | +250 Myr after 500 Myr alone | 18.74% | 21.74% |

The earlier encounters include tides from the start. The new outer disks remained nearly axisymmetric throughout the two isolation samples. By +250 Myr the same stars in the encounter already show a strong twofold distortion, before first passage. The map shows curvature in A and pronounced stretching in B. A control continuing both disks in isolation to 750 Myr would help separate the extra evolution time from the tidal response.

The earlier isolated disks also developed stronger patterns. Raising the number of massive stellar disk particles from 5,120 to 1,474,560 reduces the initial relative sampling fluctuations expected at a fixed spatial scale by a factor of about 17. Differential rotation and self-gravity can amplify those perturbations. [Fujii et al.](https://arxiv.org/abs/1006.1228) observed faster early spiral growth at lower particle counts in a purely stellar model. This scaling applies to initial sampling noise. It does not predict the final arm amplitude. Gas physics, force softening and B's mass distribution also changed.

For a timescale comparison, the median initial 2πR²/(x vᵧ − y vₓ) of A's stellar disk was 124 Myr at one scale length and 546 Myr at 4.8 scale lengths, using radial bins of half-width 0.15 scale lengths. These are instantaneous orbital periods. Spiral structure can have a different pattern speed.

After generating the [collisionless archive](README.md#reproduce-the-film), the [earlier isolated controls](#did-the-earlier-arms-require-a-companion) and the new histories, run the following from the repository root. Thin circles mark three scale lengths. The maps use Gaussian smoothing with a dispersion of one sixth of a scale length. The table uses the unsmoothed positions.

```powershell
& $py -B "$p/outer_disks.py" $r
Import-Csv "$r/outer-disks.csv" | Format-Table
Invoke-Item "$r/P07-Outer-Disks.png"
```

## Temperature and resolution

The 10,000 K cooling floor excludes the [cold interiors of molecular clouds](https://www.chandra.cfa.harvard.edu/edu/formal/stellar_ev/story/index2.html). At 10 hydrogen nuclei per cm³, the purely thermal isothermal Jeans length cₛ √(π / Gρ) is about 534 pc for 10,000 K gas with mean particle mass 0.61 proton masses, or 9 pc for 10 K molecular gas with mean particle mass 2.33 proton masses. Both examples assume 1.4 proton masses per hydrogen nucleus. The latter is well below the 60 pc gravitational softening scale. These are illustrative uniform-gas estimates. The solver adds a resolution-dependent pressure floor and a feedback reservoir. A cold phase would require appropriate cooling, heating, composition and [fragmentation checks](https://adsabs.harvard.edu/pdf/2002MNRAS.330..129K#page=4). Magnetic fields, a hot circumgalactic reservoir, black hole accretion and active galactic nucleus feedback are absent.

In the lower-left panel, orange traces viscous dissipation. The [blue map](deep_layers.py) weights hot parcels by log₁₀(T/K) − 5 clipped to [0, 2.5]. It spreads each weight using a normalized two-dimensional Wendland C2 kernel with support 2h and a sampling floor of 1.5 render pixels.

In `P07-Settled-Layers-Diffuse.mp4`, the display h is at least the archived h. Where hot parcels are sparse, increase it to half the projected distance to the 16th other hot parcel, capping that estimate at 1.5 kpc. With fewer neighbours, use the farthest available neighbour. A solitary parcel retains its original h. A fixed factor of 3.5 boosts this blue channel before tone mapping. This display choice can blend parcels at different depths. It leaves the dynamics, temperature data and dust projection unchanged. The map is a diagnostic and does not predict an observed emission line.

Run `& $py -B tools/serial_run.py $py -B "$p/settled_film.py" $r --native-hot` for `P07-Settled-Layers.mp4`, `panels.csv` and `films.json` with the original gas smoothing lengths and unit exposure factor. The earlier [high-resolution film](README.md#high-resolution-galaxy-merger) retains compact markers. Re-render that earlier archive with `deep_layers.py full --diffuse` for a separate `P07-Deep-Layers-Diffuse.mp4` or use `--no-hot` to display dissipation alone.
