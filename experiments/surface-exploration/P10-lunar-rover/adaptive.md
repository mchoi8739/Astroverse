# P10-SR · Fixed and adaptive Talon

[Project](README.md) · [Progress](progress.md) · [Previous collector survey](survey.md) · [Research log](../../../docs/log/2026-12-18.md)

**Can the same claw avoid overloads and still deliver both soil and rock?** Talon led the [three-collector survey](survey.md#results) on estimated grams per joule. We kept its geometry, actuators, drive limits, wheel commands, absolute scoop pitch schedule, release sequence and safety checks. Only the boom and claw commands during digging, braking and curling can change.

## Results

Follow-up · [Loose sand and fine grains](fines.md) follows the measured adaptive motion on seed 731 with a new particle model. The original 100 pairs below are unchanged.

**Load stops fell from 22 to 12. Mixed returns rose from 76 to 77.** In 15 packings the adaptive controller succeeded where fixed commands missed a mixed sample. In 14 others it lost a previously successful mixture. The evidence favors feedback for avoiding interruptions. We retain fixed Talon as the efficiency reference and keep feedback available as an experimental mode.

| Outcome across 100 attempts | Fixed | Adaptive |
| --- | ---: | ---: |
| Completed | 78 | 88 |
| Load stops during cut / brake / curl | 21 / 1 / 0 | 10 / 1 / 1 |
| Median peak vertical contact load (N) | 9.84 | 7.60 |
| Completed empty | 0 | 0 |
| Only soil | 2 | 11 |
| Both materials | 76 | 77 |
| Mixed failure rate (95% Wilson interval) | 24% (16.7–33.2%) | 23% (15.8–32.2%) |
| Single-pass site targets met | 0 | 0 |

Each row below follows the same packings from a fixed outcome to their adaptive outcomes.

| Fixed outcome | Adaptive mixed | Adaptive soil only | Adaptive stop |
| --- | ---: | ---: | ---: |
| Mixed | 62 | 9 | 5 |
| Soil only | 1 | 1 | 0 |
| Stop | 14 | 1 | 7 |

Feedback avoided 15 previous stops and introduced five new ones. On the 73 packings both finished, fixed averaged 62.91 g and adaptive averaged 59.91 g. This subset helps explain the smaller completed samples. The main comparison counts every attempt, including stops.

| Collection and estimated electrical input | Fixed | Adaptive |
| --- | ---: | ---: |
| Total g/attempt | 49.72 | 53.31 |
| Soil g/attempt | 34.73 | 37.42 |
| Rock g/attempt | 14.99 | 15.90 |
| g/completed cycle | 63.74 | 60.58 |
| Mean input across seven motors (W) | 1.108 | 1.125 |
| Mean simulated seconds/attempt | 54.64 | 59.47 |
| J/attempt | 60.56 | 66.89 |
| J/completed cycle | 74.05 | 74.26 |
| Wheels / shoulder / wrist / claw (J/attempt) | 11.78 / 29.17 / 7.49 / 12.12 | 12.43 / 32.29 / 8.17 / 14.00 |
| g/J | 0.821 | 0.797 |
| Mixed returns per kJ | 12.55 | 11.51 |

Finishing more cycles raised energy per attempt by 10.5% while average mass increased by 7.2%. At assumed claw gearbox efficiencies of 45% and 75%, fixed gave 0.715 and 0.882 g/J, adaptive 0.690 and 0.859 g/J. The nominal tool voltage screen flagged 10 of 655,645 fixed steps and 9 of 713,612 adaptive steps. The gearbox power screen flagged 24 and 18 respectively. These transient estimates need bench measurements.

### Paired differences

| Adaptive minus fixed | Estimate | 95% paired interval |
| --- | ---: | ---: |
| Load stops (percentage points) | −10 | −19 to −2 |
| Mixed failures (percentage points) | −1 | −12 to +9.03 |
| Mass (g/attempt) | +3.59 | −3.13 to +10.59 |
| Estimated input (W) | +0.0165 | +0.0020 to +0.0330 |
| Energy (J/attempt) | +6.33 | +1.17 to +11.71 |
| Efficiency (g/J) | −0.024 | −0.085 to +0.039 |

The intervals for mixed failure, mass and g/J include zero. They leave the direction of those effects uncertain. All 100 fixed replays reproduced the previous survey's full drive arrays, loads at peak and particle audits. The adaptive target raised the boom on 98 attempts and delayed the claw on 55. The largest offsets were 0.909° and 14.41 percentage points of commanded travel. A useful next test is to isolate each action and investigate the nine mixed returns that became soil-only returns.

## How the controller works

The original Talon tripped 21 times while cutting and once while braking. Only the last 0.20 s of the 5 s cut includes a commanded claw motion. Waiting for the claw to close would miss many high loads. We inspected fixed traces to choose the following settings and held them constant across all adaptive attempts.

1. At 120 Hz, sum the absolute vertical components of tool contact impulses and divide by the step duration. A raw reading **above 15 N** ends either run immediately. The trip includes the offending step. This scalar can include several simultaneous contacts and differs from the net vertical force.
2. During cutting and braking the [controller](talon_control.py) keeps the larger of the latest load and the previous envelope multiplied by `exp(−1 / (120 × 0.20))`. A command uses only measurements available at the end of the preceding step. Every run starts with an empty history.
3. During cutting, raise the boom target by 0.13° per newton above 2.5 N, up to 1.10°. Limit the increase to 3°/s and the decrease to 0.18°/s. Compensate at the wrist to preserve the scheduled absolute pitch. Hold the offset during braking and fade it linearly over the 1.55 s curl.
4. Above 5 N, reduce each scheduled claw-closing increment linearly to 55% at 12 N and hold that minimum above 12 N. During curl, catch up at up to 1.5 full strokes per second. The actual claw can lag its target under torque limits. The original hold and release program resumes after curling.

The joint targets adapt to load within one cut. There is no training between runs, knowledge of the packing, change to the overload threshold or simulated retry. A sudden spike can trip the guard before the next command. The two feedback actions were tested together, so this comparison cannot separate their effects.

## Paired protocol

- Reuse the Talon USD inputs for seeds 731–830 from the earlier study. Each pair starts from the same unmodified scene at 1.62 m/s². The bed resets between attempts. Every scene and packing has a SHA-256 fingerprint. The two runs share the CPU PhysX [collection loop](collect.py) and use the same 7,830-step maximum (65.25 s).
- Count only [verified particles](survey.md#study-design) that pass contact, lift, carry, bin arrival and three seconds of final retention. A mixed success needs both classes. A stop earns zero grams and spends energy through the last simulated tick. A one-material return earns its mass but misses the mixed objective. The site target of 200 g soil and 50 g rock is a separate check.
- Apply the same [electrical model](survey.md#motor-model) to four wheels, shoulder, wrist and claw. Mean input is total estimated joules divided by total simulated seconds. Efficiency is total verified grams divided by total joules, including all stops. No motor current, reset energy, onboard computing or thermal loads were measured.
- The [report](talon_report.py) verifies the original inputs, recorded drive settings, matched IDs, derived masses, cutoff step and clearance guards. It reconstructs every command from the recorded force history with an absolute tolerance of 1e−9 in command units. It checks fixed telemetry against the earlier survey when present. Missing or invalid runs prevent reporting.
- Each paired 95% percentile interval uses 20,000 resamples of the same 100 seed pairs with replacement, NumPy RNG seed 731. Recompute ratios from sums within each resample. Individual failure intervals use Wilson scores. The baseline informed controller design, so these intervals describe variability within this study. A separate seed range is needed to evaluate generalization.

## Run from PowerShell

Use the [local environment and Isaac Sim](../../../docs/setup.md). If the original survey scenes already exist, skip preparation. Only the existing Talon scenes are needed for physics.

~~~powershell
.\launch.cmd Survey --prepare
.\launch.cmd Talon --run --mode fixed --workers 8
.\launch.cmd Talon --run --mode adaptive --workers 8
.\launch.cmd Talon --status
.\launch.cmd Talon --report
~~~

The [runner](talon_study.py) also accepts `--run` without a mode to resume both sets and `--seeds 731 732 759` for a subset. Each scored attempt goes to `out/talon/<mode>/<seed>/talon/`. The runner skips existing records. Use a fresh output directory for changed settings. The original `out/survey/` trials remain separate.

- `contact.npy` stores the raw load (N), height of a cutting-edge reference point (world z, m) and measured claw travel fraction. `drives.npy` follows the [survey column layout](survey.md). Each row is the end of one 120 Hz step, starting at 1/120 s. `run.json` contains fingerprints, termination and the particle audit for completed runs.
- `trials.csv` contains 200 scored attempts. `changes.csv` aligns each pair by seed. `motors.csv` contains 1,400 drive records. `summary.csv` and `paired.csv` contain the campaign statistics and paired differences.
- Run the [regression suite](regolith.md#regression-tests) including [controller and replay checks](test_talon_control.py).

## Comparison movie

[Download the film](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Talon-Adaptive.mp4) · [Matched results](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/Talon-100-Pairs.csv) · [Telemetry and replay files](downloads.md#two-studies-on-100-matched-packings)

Use the [FFmpeg setup](regolith.md#export-a-movie) and Windows fonts from the previous comparison.

~~~powershell
.\launch.cmd Talon --clips
.\launch.cmd Talon --movie
~~~

Open `out/talon/P10-SR-Talon-Adaptive.mp4` (57.9 s, 1080p20, silent). The [replay worker](talon_clips.py) independently repeats each illustrated attempt and checks all measured drive and contact rows, termination, peak and delivered particle IDs before rendering. The [comparison](talon_movie.py) places the fixed commands on the left and feedback on the right. Each view follows its own measured tool or chassis transform using the same camera offsets.

| Packing | Fixed | Adaptive | What to watch |
| --- | --- | --- | --- |
| 731 | 54.47 g | 47.10 g | Both deliver a mixture. Compare closure and the final bin. |
| 759 | 17.03 N stop | 38.83 g | The adaptive claw carries 23.72 g of soil and 15.11 g of rock. |
| 732 | 74.46 g | 19.86 N stop | The same adjustment can introduce a stop. Only the cut is shown. |

These examples illustrate different outcomes. All 100 pairs contribute to the scorecards. The contact readout shows the maximum over the last six physics steps ending at each 20 Hz pose, truncated at a stop. Boom offset is a command in degrees. Claw closure is measured motion. A red banner marks a held final pose. Slow sections repeat recorded frames at quarter speed. In the final grid, read left to right from seed 731, then down. A black dot marks a change in mixed-sample success.
