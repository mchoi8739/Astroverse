# P10-SR · Paired survey of three collectors

[Project](README.md) · [Progress](progress.md) · [Mechanisms](fingers.md) · [Hybrid](hybrid.md) · [Research log](../../../docs/log/2026-12-18.md)

**Which collector returns the most material per joule, and how often does it miss a mixed sample?** This study compares only Talon, Sweep and Talon + Sweep on the same 100 initial particle packings. The earlier three-packing study supplied the pilot, the drive schedules and the replay check.

Follow-up experiment · [Fixed versus adaptive Talon on these same 100 packings](adaptive.md).

## Results

**Talon returned the most material per estimated joule.** The hybrid led on completed attempts, but its 32 load stops erased that advantage across all 100 attempts. The earlier three-packing pilot had no stops for these three tools. Removing its seeds leaves the efficiency ranking unchanged over the other 97 packings.

| Collector | g/attempt | g/completed cycle | Soil g/attempt | Rock g/attempt | Motor W | J/attempt | J/completed cycle | g/J |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Talon | 49.72 | 63.74 | 34.73 | 14.99 | 1.108 | 60.56 | 74.05 | 0.821 |
| Sweep | 41.64 | 52.05 | 26.18 | 15.46 | 1.195 | 66.90 | 79.70 | 0.622 |
| Talon + Sweep | 46.44 | 68.29 | 33.18 | 13.25 | 1.330 | 66.70 | 91.19 | 0.696 |

| Collector | Load stops | Completed empty | One material | Both materials | Mixed failure | 95% Wilson interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Talon | 22 | 0 | 2 | 76 | 24% | 16.7–33.2% |
| Sweep | 20 | 0 | 7 | 73 | 27% | 19.3–36.4% |
| Talon + Sweep | 32 | 0 | 4 | 64 | 36% | 27.3–45.8% |

No attempt met both site targets in one pass. Sweep had the fewest load stops and the greatest average chip mass. Talon had the lowest observed mixed failure rate. Paired intervals for differences in failure rates include zero, so this sample does not establish a reliability advantage.

### Paired differences

Each cell gives the first tool minus the second, followed by the 95% paired bootstrap interval. Failure differences are percentage points.

| Pair | Mass per attempt (g) | Efficiency (g/J) | Mixed failure (pp) |
| --- | ---: | ---: | ---: |
| Talon − Sweep | +8.08 [−0.45, +16.39] | +0.199 [+0.123, +0.274] | −3 [−16, +10] |
| Talon − Hybrid | +3.28 [−6.50, +12.99] | +0.125 [+0.049, +0.203] | −12 [−25, +1] |
| Sweep − Hybrid | −4.80 [−13.45, +3.79] | −0.074 [−0.145, −0.002] | −9 [−21, +3] |

### Energy breakdown

Each component column is mean electrical energy in joules per attempt. The peak is the highest single-step input estimate across all motors combined. Values are rounded independently.

| Collector | Four wheels | Shoulder | Wrist | Tool only | Tool mean (W) | All motors peak (W) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Talon | 11.78 | 29.17 | 7.49 | 12.12 | 0.222 | 8.81 |
| Sweep | 12.01 | 29.83 | 8.02 | 17.03 | 0.304 | 9.98 |
| Talon + Sweep | 11.10 | 26.19 | 6.94 | 22.48 | 0.448 | 8.78 |

| Collector | g/J at 45% tool gearbox efficiency | g/J at 60% | g/J at 75% | Steps above nominal tool voltage | Steps above tool gearbox power screen |
| --- | ---: | ---: | ---: | ---: | ---: |
| Talon | 0.715 | 0.821 | 0.882 | 10 / 655,645 | 24 / 655,645 |
| Sweep | 0.525 | 0.622 | 0.682 | 62 / 672,012 | 90 / 672,012 |
| Talon + Sweep | 0.556 | 0.696 | 0.789 | 44 / 601,862 | 97 / 601,862 |

These estimates support starting the next instrumented bench test with Talon. They do not qualify the electrical hardware. The operating-point flags in the table warrant measurement of drive current, reducer loading and the energy cost of recovery after a stop.

## Study design

- Run seeds 731 through 830 inclusive. Each seed places fresh rigid proxies on the same [open slope](regolith.md#open-terrain). Recompute the three pilots with telemetry and include them once. All tools use 1.62 m/s², the same rover motion and the same 120 Hz CPU PhysX contact model. A complete attempt lasts 65.25 s or 7,830 steps.
- The [runner](survey.py) compares a SHA-256 fingerprint of the ground mesh, particle names, positions, orientations, sizes and masses before accepting a matched triplet. The [worker](survey_worker.py) checks the full input file, records the actual motion and runs the shared [collection controller](collect.py). A headless [Kit experience](survey.kit) loads USD and PhysX. No grain is attached to a collector or repositioned.
- Direct PhysX reads replace per-step USD writes for the survey. At 120 Hz the worker checks the wrist, tool links, boom and contact reports. Tracking starts with tool contact. The same ID must lift above 0.29 m, travel with the scoop, reach the bin and remain fully inside throughout the final three seconds. Sampling follows the [original trace protocol](regolith.md#what-the-solver-measures). The survey queries touched IDs only. Intermediate scoop and bin counts can therefore differ from the full recording. Only traced mass is scored.
- The sum of absolute vertical tool-contact impulses divided by the time step has a 15 N cutoff. A stop earns zero delivery and incurs the energy spent through that step. Recovery, reset and another attempt would cost extra. The protocol does not simulate those operations. An infrastructure error or an invalid trace blocks the report and requires a retry.
- A **mixed-sample failure** means no verified soil, no verified rock, or both. Counts partition into over-limit stops, empty completed transfers, one-material transfers and mixed transfers. An empty return includes stops when reported as a rate. The separate [site objective](mission.md#proposed-acceptance-test) is at least 200 g of soil and 50 g of rock. A site permits multiple passes. The single-pass threshold check cannot establish the mission failure rate.

## Motor model

The [estimator](drive_energy.py) covers all four wheel drives, shoulder, wrist and one or two tool drives. It estimates electrical input at the drive supply. It excludes computers, heaters, the graphics card, bench time and the rest of a sortie.

For each motor and solver step, measure the driven link angle relative to its parent, unwrap successive angles and compute angular speed by backward difference. The [OpenUSD force drive](https://openusd.org/release/api/class_usd_physics_drive_a_p_i.html) gives a bounded spring and damper estimate. We use the measured end-of-step state, target position and target velocity with gains in degrees. Constant joint-frame offsets cancel. The step estimate is a reconstruction. The solver does not expose measured electrical current here.

$$
\tau = \operatorname{clip}\big[k_p(q^*-q)+k_d(\dot q^*-\dot q),-\tau_{max},\tau_{max}\big].
$$

Let $N$ be reduction, $\eta$ gearbox efficiency, $K_t$ the motor torque constant in N·m/A, $K_v$ the speed constant in rpm/V and $R$ the winding resistance. Convert joint velocity to rad/s for $\omega$. We approximate drag by ramping the no-load current to its catalog value over the first 60 motor rpm. This ramp is a modelling choice.

$$
n=30N|\omega|/\pi,\quad I_L=|\tau|/(N\eta K_t),\quad I_d=I_0\min(1,n/60).
$$

$$
P=\frac{R(I_L+I_d)^2+(n/K_v)\left[I_d+I_L\,\mathbf{1}_{\tau\omega>0}\right]}{0.90}.
$$

The current term charges copper loss while holding a blocked drive. Negative shaft work receives no regeneration credit. This quasi-static model omits motor inductance, reflected rotor acceleration, backlash, detailed brake behaviour and thermal feedback. The 90% drive efficiency and existing rover references come from the [sizing assumptions](sizing.py).

| Drives | Electrical reference | Reduction | Assumed efficiency |
| --- | --- | ---: | ---: |
| Wheels and wrist | [DCX 32 L, 24 V](https://www.maxongroup.com/maxon/view/product/motor/dcmotor/DCX/DCX32/DCX32L01GBKL511) and [GP 42 C](https://www.maxongroup.com/maxon/view/product/gear/planetary/gp42/203127) | 126 | 60% |
| Shoulder | Same drive plus the existing 5× final reduction | 630 | 51% |
| Each claw or brush | [DCX 12 L, 6 V](https://www.maxongroup.com/maxon/view/product/motor/dcmotor/DCX/DCX12/DCX12L01EBKL563) and [GPX 12, three stages](https://www.maxongroup.com/medias/sys_master/root/9406694916126/Cataloge-Page-EN-374.pdf) | 83 | 60% |

The tool reference uses $K_t=0.00644$, $K_v=1480$, $R=3.68$ Ω and $I_0=0.0172$ A. The 83× ratio is nominal. We repeat the electrical calculation at 45% and 75% tool gearbox efficiency with the same motions. The latter is the listed maximum. The catalog masses and power limits do not modify the simulation. The hybrid still has 30 g per moving link and the other tools have 60 g each. Extra stationary motor and bracket mass remains outside this comparison.

The voltage screen flags steps where estimated back EMF plus resistive drop exceeds the nominal motor voltage. The gearhead screen flags absolute tool output power above 0.65 W, the reference intermittent rating. Each group counts an affected step once even if both hybrid drives flag it. These conservative checks indicate points for hardware review. They do not change a completed collection into a failed one.

## Scoring

Integrate the sum of drive input powers at 1/120 s per step. Divide total joules by total executed time for time-weighted mean watts. Divide total joules by 100 for energy per attempt. Divide total verified grams by total joules for g/J. This keeps early stops in the denominator without giving each short trial the same weight as a full cycle. The full-cycle column averages energy only for attempts that finished. Peak watts refer to the maximum simultaneous input estimate in one step.

Use [95% Wilson intervals](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) for marginal failure proportions. The [paired analysis](survey_report.py) resamples whole matched triplets 20,000 times with replacement, using NumPy generator seed 731. Each draw recomputes mean mass, the ratio of sums and the failure rate. Difference intervals are the 2.5th and 97.5th percentiles, with no multiple-comparison adjustment. Intervals describe variation within this scatter generator. They exclude model uncertainty, lunar dust cohesion, different terrains and physical wear.

## Reproduction

Use the [Windows setup](../../../docs/setup.md) and run from the repository root. The survey needs Isaac Sim for solver runs and the existing Python environment for preparation and analysis. Choose a worker count appropriate for available CPU and memory. Use one solver invocation at a time. An interrupted run resumes from atomically completed trial files. Keep a separate output directory for a changed protocol.

~~~powershell
.\launch.cmd Survey --prepare
.\launch.cmd Survey --run --workers 8
.\launch.cmd Survey --status
.\launch.cmd Survey --report
~~~

The default study lives under `out/survey/`. Each trial stores the input signature, USD, a `run.json` record and `drives.npy`. The latter contains one row per 120 Hz step with target wheel speed, four measured wheel angles, then target and measured angle pairs for shoulder, wrist and the tool drives. Wheel order is front left, front right, rear left, rear right. The hybrid stores claw before brush. Units are degrees and degrees per second.

With the nine earlier pilot takes on disk, `.\launch.cmd Survey --check-pilot` compares inputs, traced IDs, masses, peak load and the angles derived from [raw USD orientations](survey_clips.py). We compared 86,130 angles at 20 Hz with a tolerance of 0.001°. The largest difference was below 0.000007°.

To rerun selected trials as a strict reproducibility check on the same installation, use the worker directly. It compares the drive arrays, peak load, termination and verified IDs without overwriting the records. This optional bit-for-bit motion check can be sensitive to changes of platform or solver version.

~~~powershell
$worker = "experiments/surface-exploration/P10-lunar-rover/survey_worker.py"
if (!$env:ISAACSIM_PATH) { $env:ISAACSIM_PATH = "C:\isaacsim" }
& "$env:ISAACSIM_PATH\python.bat" -B $worker --repeat 733/talon 733/sweep 733/hybrid
~~~

- `trials.csv` contains 300 outcomes with energy components, sensitivity checks and packing fingerprints.
- `motors.csv` contains per-drive electrical energy estimates, mean and peak input, joint speed and estimated peak torque.
- `summary.csv` contains all-attempt and full-cycle metrics. `paired.csv` contains differences computed as the first tool minus the second.

### Comparison movie

[Download the film](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Survey-100.mp4) · [Trial data](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-300-Trials.csv) · [Telemetry and replay files](downloads.md#two-studies-on-100-matched-packings)

Generate the [Talon and Sweep clips](fingers.md#run-from-powershell) and [hybrid clip](hybrid.md#watch-the-drives) for seed 733 first. Use the same [FFmpeg setup](regolith.md#export-a-movie) and Windows fonts as the earlier study.

~~~powershell
.\launch.cmd Survey --clips
.\launch.cmd Survey --movie
~~~

The [comparison](survey_movie.py) uses two illustrative cases. The pilot episode shows a successful transfer. The [second cut](survey_clips.py) shows a load stop on seed 736. Its measured joint traces must reproduce the survey exactly through the displayed cut. The final pose is held and marked after cutoff. The instantaneous readout averages six solver steps ending at each displayed 20 Hz pose. The mass and peak-load values are final values for each illustrated trial. The lower scorecard and final grid use the complete cohort. Read the grid left to right, then top to bottom. Each location corresponds to the same seed in all three grids.

See the [regression command](regolith.md#regression-tests) and [survey tests](test_survey.py).
