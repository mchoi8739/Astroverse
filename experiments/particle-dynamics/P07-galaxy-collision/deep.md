# P07 · A gas-rich major merger at higher resolution

[Project and playback](README.md) · [Previous gas model](starburst.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/2026-12-21.md#p07-higher-resolution-galaxy-interaction-on-a-single-rtx-5070-ti)

[Single-GPU computing techniques](#single-gpu-computing-techniques) · [Validation](#how-to-check-the-results) · [Physical model](#what-the-gpu-computes)

## Reproduce the experiment

Use the project Python environment with Warp, NumPy, CUDA, nvidia-smi and [FFmpeg](README.md#reproduce-the-film). Reserve 90 GB of free space for the full pair, the two pilots and both films. The commands assume PowerShell at the repository root. The [serial runner](../../../tools/serial_run.py) returns 75 when another job holds the simulation slot or CUDA is busy. Wait for that job to finish before retrying.

```powershell
$py = ".\.venv\Scripts\python.exe"
$p = "experiments/particle-dynamics/P07-galaxy-collision"
& $py -B tools/serial_run.py $py -B -m unittest discover -s $p -v
& $py -B tools/serial_run.py $py -B "$p/campaign.py" pilot --save
& $py -B tools/serial_run.py $py -B "$p/campaign.py" pilot --thermal --save
& $py -B tools/serial_run.py $py -B "$p/campaign.py" full --thermal --save
& $py -B "$p/deep_audit.py" pilot-pair pilot-pair-thermal --scan
```

### Render from a completed run

Once `out/galaxy/deep/full-pair-thermal/complete.json` exists, keep the original frames, `birth.npy`, checkpoint and diagnostics together. Run the checks and renderers below to reuse the existing trajectories. The two `--proof` commands produce lightweight previews. Each renderer writes to a temporary MP4 and replaces the previous local film only after the encoder exits successfully.

```powershell
$py = ".\.venv\Scripts\python.exe"
$p = "experiments/particle-dynamics/P07-galaxy-collision"
& $py -B "$p/deep_audit.py" full-pair-thermal --scan
& $py -B tools/serial_run.py $py -B "$p/deep_film.py" full --thermal --proof
& $py -B tools/serial_run.py $py -B "$p/deep_film.py" full --thermal
& $py -B tools/serial_run.py $py -B "$p/deep_layers.py" full --proof
& $py -B tools/serial_run.py $py -B "$p/deep_layers.py" full
Invoke-Item out/galaxy/deep/full-pair-thermal/P07-Deep-4K.mp4
Invoke-Item out/galaxy/deep/full-pair-thermal/P07-Deep-Layers.mp4
```

The full calculation is independent of the pilots. Each invocation of [campaign.py](campaign.py) creates a directory in `out/galaxy/deep/`. The full pair with both feedback channels uses `full-pair-thermal/`. A completed run skips integration on restart. To pause, create an empty file named `pause` inside the running directory. Wait for the next diagnostic sample and the checkpoint write before removing that flag. Repeat the same command to resume. Use separate output directories for changes to model parameters or code. The manifest checks runtime settings only. Parallel floating-point accumulation can change rounding and eventually the individual star formation histories.

| Local data | Meaning |
| --- | --- |
| `config.json`, `complete.json` | Initial configuration and completion marker with the final sample |
| `series.csv` | One row per Myr including core separation (kpc), cumulative births, remaining gas count, mean dust fraction, temperature and timings |
| `checks.json` | Device samples every 10 Myr and direct gravity checks every 50 Myr |
| `checkpoint.npz` | Latest restart state with positions, velocities and gas variables, replaced every 50 Myr |
| `birth.npy` | Conversion time in Myr or −1 for surviving gas, in original particle order |
| `frames/NNNN.npz` | Positions of gas and its descendants, original stars and bulges in kpc. Display channels store dust fraction, log₁₀ temperature in K, square root of viscous work per mass and smoothing length in kpc. Halos contribute gravity and stay outside the optical frames. |
| `audit.json` | Independent reconstruction of mass and event counts, diagnostics and frame checks from [deep_audit.py](deep_audit.py) |
| `panels.csv` | Frame times, horizontal field of view and number of populations younger than 50 Myr across the entire pair |

The [four-panel film](deep_layers.py) uses FFmpeg drawtext and Segoe UI Bold on Windows. At upper left, starlight passes through intervening dust. Upper right shows integrated optical depth on a nonlinear scale. Lower left shows recent viscous dissipation in orange and gas above 100,000 K in blue. Lower right isolates stellar populations younger than 50 Myr with the youngest in pink. Each diagnostic uses its own intensity scale. A shared 5 kpc scale bar follows the change in field width from 62 to 19 kpc.

Both films use 30 frames per second and 1 Myr per frame. To match times, add 250 frames (8⅓ seconds) to the four-panel playback time to find the same instant in the wide film. The upper-left panel uses the same particle positions and viewing direction, projected again at the closer scale. Exposure and blur depend on pixel scale, so compare structure and timing across films. Pixel brightness is illustrative.

### Reading the dust and gas maps

The [optical renderer](deep_film.py) estimates a dimensionless optical depth τ along each line of sight. A background source transmits a fraction exp(−τ) of its direct green light, about 37% at τ = 1 and 5% at τ = 3. Red and blue use 0.78τ and 1.33τ. The upper-right map shows the approximate full column on a nonlinear scale. Each source in the upper-left view sees only the dust in front of it. See [dust extinction](https://burro.case.edu/Academics/Astr323/Lectures/ISM.pdf#page=27) for the attenuation law. The film omits scattered light and infrared re-emission.

In the original lower-left map, a compact point represents a gas parcel of about 15,259 solar masses. The blue contribution scales with log₁₀(T/K) above 5 and saturates at 7.5. Shocks, discrete feedback pulses and cooling can change which particles light up in a single frame. At 327 Myr, 647 of 1,008,407 gas parcels exceeded the threshold across the entire simulation. Of those, 537 remained above it at 328 Myr and 114 others entered the hot sample. This diagnostic emphasizes rare hot parcels and does not predict a visible colour or an X-ray surface brightness.

The [first-passage measurements](../../../docs/log/2026-12-22.md#zigzag-structure-at-first-passage-in-p07) compare face-on density, gas origin and dissipation. The folded interface is already visible in the saved gas. Its detailed shape remains sensitive to the model and requires a controlled convergence study.

## Single-GPU computing techniques

The [collisionless baseline, original gas study and high-resolution merger](README.md#omniverse-stack) all use one 16 GiB GeForce RTX 5070 Ti at `cuda:0`. The first two models sum gravitational forces directly. This model changes the gravity algorithm and gas physics on the same hardware. The timings and utilization samples below belong to the high-resolution project. The CPU still handles setup, host control, storage and H.264 encoding.

We chose a fixed particle count and gravity accuracy after benchmarking on a 16 GiB RTX 5070 Ti. The gas solver adjusts its time step as conditions change. It does not read power, temperature or GPU utilization to control the workload. We left power limits and clock settings unchanged.

### Benchmark before choosing the run size

Use the same `$py` and `$p` as above and run these commands individually on an idle GPU. Benchmark files in `out/galaxy/deep/benchmark-*.json` are overwritten on repeat runs.

```powershell
& $py -B tools/serial_run.py $py -B "$p/tree_bench.py" 1 8 32 96 192 320
& $py -B tools/serial_run.py $py -B "$p/deep.py" pilot medium large full
```

1. **Measure gravity alone.** [tree_bench.py](tree_bench.py) multiplies 32,768 collisionless particles by each requested factor. Warm up once, synchronize the GPU and average three full tree builds and force evaluations. At the largest size the following two settings bracket our production choice.

   | Opening parameter θ | Mean time | 95th percentile force error | 99th percentile |
   | ---: | ---: | ---: | ---: |
   | 0.55 | 195.48 ms | 0.10066% | 0.12242% |
   | 0.40 | 905.70 ms | 0.03308% | 0.03770% |

   The smaller opening parameter required about 4.6 times as long and reduced the 95th percentile error by a factor of three. We chose an intermediate θ of 0.48 and checked it again on the actual gas-rich pair. The initial 95th and 99th percentiles there were 0.06496% and 0.08103%. Testing more settings could identify a faster combination at the same accuracy.

2. **Include the gas.** [deep.py](deep.py) times five coupled steps after warm-up. The initial trial used θ = 0.55 and 0.25 Myr per step. These are historical timings before we changed the neighbour search and gas work update.

   | Gravitating particles | Gas parcels | Mean initial step |
   | ---: | ---: | ---: |
   | 163,840 | 32,768 | 9.65 ms |
   | 1,179,648 | 131,072 | 42.39 ms |
   | 4,194,304 | 524,288 | 145.03 ms |
   | 10,485,760 | 1,048,576 | 342.04 ms |

3. **Run the encounter through closest approach.** The production run uses the largest tested case, eight gravity steps per Myr and stochastic heating. Each gravity interval may contain many gas steps. The first 50 Myr took 13.92 seconds per simulated Myr on average. The same metric rose to 85.75 seconds during 675–700 Myr. Estimate remaining time from recent differences in `series.csv` columns `seconds` and `myr`, accounting for changes in the number of `hydro_steps` and the cost of each step in crowded regions.

### How the work is divided

| Stage | Implementation | Why it helps |
| --- | --- | --- |
| Spatial ordering | [Morton codes, radix sort and gather](tree.py) | Put nearby sources next to each other in memory and give nearby targets similar paths through the tree. |
| Gravity | [Threaded octree traversal](tree.py) | Each particle follows child and successor links without a private traversal stack. A distant group contributes one quadrupole approximation. Nearby leaves use direct particle forces. |
| Local gas interactions | [Hash grid and compact kernels](plasma.py) | A search visits nearby cells, then tests actual distance against twice the local smoothing length. Converted stars leave the dense gas buckets. Pair impulses use atomic updates when several threads change the same neighbour. |
| Accuracy checks | [Direct reference kernel](tree_bench.py) | Split each of 512 reference sums into 1,024 parallel partial sums and accumulate in double precision. The production tree uses single precision. |
| Data and movies | [Archive](campaign.py) and [renderer](deep_film.py) | Keep the evolving state on the GPU between samples. Save the visible particles every Myr and a full restart every 50 Myr. Render after integration so the solver and renderer do not compete for the same card. |

### Read the measurements

During the first encounter, 120 separate `nvidia-smi` samples about one second apart averaged 98.21% GPU utilization, 189.01 W and 58.78 °C. These figures describe that window only. [GPU utilization](https://docs.nvidia.com/deploy/nvidia-smi/index.html) reports the fraction of the sampling interval with a kernel running. It does not measure how close the code is to theoretical peak throughput. The device memory reading covers all applications. `pool_high` records the high-water mark of the Warp memory pool in bytes. Neither value alone establishes the largest problem that could run on the card.

To sample the device during a run, use a second PowerShell window and stop the monitor with Ctrl+C in that window.

```powershell
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,memory.total,power.draw,temperature.gpu --format=csv -l 1
```

## How to check the results

The [completed integration](../../../docs/log/2026-12-21.md#p07-checkpoint-and-stopping-point) took 9,600 gravity steps and 168,860 gas steps. The [archive check](../../../docs/log/2026-12-22.md#rendering-two-4k-views-of-the-p07-galaxy-merger) read all 1,201 saved frames and reconstructed the gas-to-star mass transfers. The star formation rate peaked at 23.12 solar masses per year over 653–673 Myr using a 20 Myr sliding window.

At 50 Myr intervals we compared 512 fixed targets with direct gravitational sums accumulated in double precision. These are numerical diagnostics for this model. They do not measure agreement with an observed merger.

| Diagnostic | Maximum across the 25 checks | Limit |
| --- | ---: | ---: |
| 95th percentile relative gravity error | 0.07001% | 0.5% |
| 99th percentile relative gravity error | 0.10260% | 1% |
| Centre-of-mass drift | 0.08734 kpc | 0.1 kpc |
| Relative angular momentum change | 0.02208% | 1% |

The two pilot runs use the original explicit gas work update. Larger runs include the quadratic change in specific kinetic energy, subtracting |Δv|²/2 from the thermal work before cooling. A [head-on collision test](test_deep.py) motivated this change. The differences in time step, opening angle and work update also affect comparisons across resolutions.

## What the GPU computes

The [initial conditions](README.md#model-and-sources) use the same aligned, equal-mass disks and live bulges and halos as the earlier experiment. Each disk supplies 8 billion solar masses of gas as in the [gas study](starburst.md#physical-assumptions). Each whole galaxy has 250 billion solar masses. The initial velocity prescription retains the baseline ring softening and approximate Jeans solution, so the disks can adjust before impact.

| Quantity | Earlier gas pair | Pilot | Full |
| --- | ---: | ---: | ---: |
| Gravitating particles | 49,152 | 163,840 | 10,485,760 |
| Initial gas parcels | 16,384 | 32,768 | 1,048,576 |
| Solar masses per gas parcel | 976,562.50 | 488,281.25 | 15,258.79 |
| Plummer softening in pc | 360 | 180 | 60 |
| Gravity interval in Myr | 0.5 | 0.25 | 0.125 |
| Gas smoothing length in pc | 420 | 90–720 | 30–240 |

**Gravity.** [tree.py](tree.py) rebuilds a Morton-sorted octree on the GPU at each gravity step. Sources in distant cells contribute a second-order expansion of the softened Newtonian force. The enclosing radius about the cell's centre of mass must be smaller than θ times the target distance and the target must lie outside that cell. Open other cells down to direct sums at leaves. The 18-level key range of ±512 kpc applies to spatial sorting. The moments, bounds and forces use the original coordinates even outside that range. This approach draws on [GPU tree gravity](https://arxiv.org/abs/1106.1900). The pilot uses θ = 0.55 and the full run uses 0.48. [deep.py](deep.py) applies half gravity kicks on either side of the drift and gas evolution.

**Hydrodynamics.** [plasma.py](plasma.py) estimates density using the [Wendland C2 kernel](https://arxiv.org/abs/1204.2471) with support 2h. Each substep moves h 60% toward the bounded target 1.24 (m/ρ)¹ᐟ³. For each directed kernel contribution, apply the opposite impulse to its neighbour. Converging flows dissipate through artificial viscosity. The global gas time step is at most 0.38 times the smallest ratio of smoothing length to pair signal speed. Thermal pressure uses γ = 5/3 and a mean particle mass of 0.61 proton masses. A pressure floor G (4h)² ρ² / (2π) limits unresolved collapse. The explicit gas update omits smoothing-length derivative corrections and does not conserve total energy exactly.

**Radiation.** Use 21 log-spaced samples from the solar abundance Λhd column of [Schure et al. (2009), table 2](https://arxiv.org/pdf/0909.5204) from 10⁴ through 10⁸ K. Integrate the interpolated power laws at fixed density over each substep, using the last slope above the tabulated range. Cooling stops at 10,000 K. Cloud chemistry, cold molecular gas and metallicity evolution lie below this model's scope.

**Births and feedback.** A parcel above roughly 10 hydrogen nuclei/cm³ at T ≤ 20,000 K and with stored feedback energy below 0.002 (kpc/Myr)² accumulates a hazard of 1% per local free-fall time. Once it crosses an exponential threshold drawn with seed 1707, the entire parcel becomes a collisionless stellar population at unchanged mass and velocity. For a discussion of the sensitivity of merger simulations to feedback see [Cox et al.](https://arxiv.org/abs/astro-ph/0503201).

At 8 Myr after conversion each population has a nominal [supernova budget](https://academic.oup.com/mnras/article/512/1/199/6539346) of 10⁴⁹ erg per solar mass. Gas within three softening lengths shares 10% of this in a pressure reservoir with a 12 Myr decay time. In `--thermal`, use seed 1708 to deposit a further 40% in expectation through individual heating events of ΔT = 10⁷⋅⁵ K. Choose a recipient by kernel weight. Count missed injections if there is no gas nearby. This hybrid uses the stochastic heating idea of [Dalla Vecchia & Schaye (2012)](https://arxiv.org/abs/1203.5667). Delay, coupling fractions, numerical floors and thresholds are experiment choices. The pressure reservoir is phenomenological. Individual stellar explosions and returned gas mass are unresolved.

**Dust and optics.** [Dust growth and destruction](https://arxiv.org/abs/1609.07547) motivate a bounded abundance variable carried by each gas parcel. The rate of growth toward the initial abundance is min(1, nH/100 cm⁻³) / 20 Myr. Feedback pressure, viscous dissipation and heat above a million K erode it. [deep_film.py](deep_film.py) accumulates projected Gaussian columns on a 960 × 540 × 128 grid. At fixed image position, height above the orbital plane increases toward this camera. Integrate from the near side to each source and apply the [wavelength-dependent attenuation](starburst.md#physical-assumptions) of the previous study. Blue light fades on a 46 Myr timescale and pink emission on a 6 Myr timescale. The camera, field stars, luminosity weights, colours, glow and exposure are synthetic. No grain size distribution, scattering, infrared re-emission or spectral synthesis is solved.
