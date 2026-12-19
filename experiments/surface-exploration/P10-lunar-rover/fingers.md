# P10-SR · Interdigitating collectors and a powered sweeper

[Powered tools](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Fingers-733.mp4) · [Unloaded bench](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Bench.mp4) · [All nine tools](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Nine-733.mp4) · [Data and scenes](downloads.md#collector-development)

[Project](README.md) · [Five reference tools](scoops.md) · [Soil and trace model](regolith.md) · [Research log](../../../docs/log/2026-12-18.md)

**Does closing the tool help?** A pivoting claw gave the highest mean traced mass. The auxiliary sweep arm returned the most rock. Only the two side hands actually interleaved throughout the loaded carry. A high closure percentage by itself was a poor predictor of yield.

The [Talon + Sweep follow-up](hybrid.md) combines both drives on a single wrist and compares the resulting tool with these nine designs.

## Mechanisms

All four [designs](finger_tools.py) keep the original 120 mm pan width and two-sided wrist. Moving elements are rigid links with their own mass, inertia, limits and force drives. PhysX computes their actual travel. The controller never repositions a particle. It starts closing near the end of the cut, keeps the command through folding, and reopens the tool during the one-second hold above the bin. The scoop then tips downward through the fork.

| Name and command | Motion | What to watch |
| --- | --- | --- |
| Pivoting claw · `talon` | A 48° hinge swings four hooked fingers between five bevelled lower teeth. The drive is limited to 0.115 N·m. | The hooks can retain a load even when the tips stop short of the lower slots. |
| Opposing hands · `weave` | Two independently driven banks of three fingers fold 78° inward from opposite sides. Staggered lanes let the fingers cross. Each drive is limited to 0.062 N·m. | The top closes over the pan. The front remains open. |
| Vertical comb · `zipper` | A 2 N slide lowers five teeth into the slots between six lower teeth. The commanded stroke is 47 mm. | Watch for a gap above the bottom teeth when particles obstruct the descent. |
| Sweeper and pan · `sweep` | A second arm hinged to the pan carries twelve rigid brush segments through an 88° arc with a 0.130 N·m limit. | It reaches forward, then sweeps back towards the lip. It shares the main boom and has its own joint. |

The sweep starts at 89% of the cut and the other mechanisms at 96%. They reach a 40% closing command at the end of cutting and a full command at the end of braking. All retain the reference pan's mass and inertia as a controlled approximation. Each adds 60 g of moving hardware, split equally between the two hands on `weave`. We estimate inertia from the box geometry. Motor, bearing and bracket masses, flexible bristles, cable routing and electrical demand remain unmodelled.

## Matched results

Each cell in the three seed columns is the mass in grams that completed the contact, lift, transfer and retention trace. The separate bin mean counts all material fully inside the bin throughout the final three seconds. The trace deliberately excludes objects missed at intermediate checks. The same control profile was used for the original boom, wrist and wheels. Gravity was 1.62 m/s². The packings contained 727, 726 and 735 rigid proxies.

| Tool | 731 | 732 | 733 | Traced mean | Soil mean | Chip mean | Bin mean | Both classes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pivoting claw | 54.47 | 74.46 | 90.94 | 73.29 | 59.68 | 13.61 | 75.59 | 3/3 |
| Sweeper and pan | 42.64 | 58.91 | 68.92 | 56.82 | 38.83 | 18.00 | 61.11 | 3/3 |
| Vertical comb | 27.34 | 34.47 | 52.11 | 37.97 | 30.58 | 7.39 | 37.97 | 2/3 |
| Opposing hands | 41.84 | 41.32 | 21.12 | 34.76 | 19.50 | 15.26 | 34.76 | 2/3 |
| Earlier excavator | 30.79 | 25.28 | 35.50 | 30.52 | 23.10 | 7.43 | 30.52 | 2/3 |
| Original scoop | 27.00 | 9.51 | 32.31 | 22.94 | 15.20 | 7.74 | 22.94 | 1/3 |
| Sliding gate | 15.92 | 29.20 | 17.30 | 20.81 | 11.51 | 9.29 | 20.81 | 1/3 |
| Hooded scoop | 7.29 | Stop | 52.57 | 19.95 | 17.52 | 2.43 | 19.95 | 0/3 |
| Rock rake | Stop | Stop | 54.67 | 18.22 | 15.20 | 3.02 | 18.22 | 1/3 |

All 12 powered runs reached verification. The highest vertical contact metric was 13.35 N against a 15 N cutoff. The highest single traced yield was 90.94 g on the claw, although 93.61 g remained in the bin. The extra 2.67 g did not meet the full tracking requirement.

### Does actuating the same tool help?

For seed 733 we repeated each trial with its drive target held open. Each pair started with byte-identical USD scenes. The measured open controls stayed within 0.22 percentage points of zero travel at fold end. The table compares the traced mass delivered to the bin in grams.

| Tool | Held open | Actuated | Change |
| --- | ---: | ---: | ---: |
| Pivoting claw | 60.75 | 90.94 | +30.19 |
| Opposing hands | 18.70 | 21.12 | +2.42 |
| Vertical comb | 54.03 | 52.11 | −1.92 |
| Sweeper and pan | 23.26 | 68.92 | +45.66 |

On this packing all four open controls collected soil alone. Powering the claw and sweeper added 10.57 g of rock each. The sweeper had the largest gain. The vertical comb lost a little soil. Repeat the controls on other packings before generalizing these differences.

### Travel under load

The [unloaded test](finger_bench.py) ran 600 physics steps per mechanism. All four drives reached at least 99.99% of the commanded stroke and reopened within 0.15% of the starting position. With no material between the fingers, the claw tips passed the lower teeth by 3.74 mm, the side fingers crossed by 21.97 mm and the vertical comb crossed by 3.98 mm. The unloaded brush stroke along the pan was 62.61 mm.

The [link monitor](finger_control.py) uses the measured transform of each moving body relative to the pan. Travel at fold end ranged from 70.71% to 78.83% for the claw and 54.40% to 72.42% for the vertical comb. Neither crossed the lower tooth line during the loaded carry. The two side hands achieved 21.98–21.99 mm of tip overlap along the lateral axis in separate lanes. The brush tip moved rearward by 13.97–21.70 mm under load. The commanded free travel is about 63 mm. Values slightly above 100% reflect joint tolerance.

The reported comb overlap is signed. A positive value indicates that the tips passed one another along the closing direction while remaining in distinct slots. Negative values represent a shortfall. A positive geometric clearance between solids is required throughout. At 120 Hz the monitor checks each moving link against the pan, the other moving links and the boom. A separate [replay audit](audit_open.py) checks the frame and hopper during discharge at 20 Hz. The smallest moving-link clearance bound was 1.46 mm. Mating journals are idealized by the joints. These are sampled collision checks.

## Run from PowerShell

Use the [Windows setup](../../../docs/setup.md). Each command below runs from the repository root. The old `Regolith`, `Lunar` and `Scoops` commands remain available. The new launcher writes to `out/fingers/` and never replaces the earlier comparison files.

~~~powershell
# Run one tool, then watch the recorded RTX take
.\launch.cmd Fingers --tool talon --seeds 733
.\launch.cmd Fingers --tool talon --seeds 733 --play

# Standard set, independent audit and open controls
.\launch.cmd Fingers --seeds 731 732 733
.\launch.cmd Fingers --report --seeds 731 732 733
.\launch.cmd Fingers --held-open --seeds 733
.\launch.cmd Fingers --held-open --report --seeds 733

# Read the four new and five previous runs for each seed
.\launch.cmd Fingers --compare --seeds 731 732 733

# Unloaded mechanism test and synchronized footage
.\launch.cmd Fingers --bench
foreach ($tool in 'talon','weave','zipper','sweep') {
    .\launch.cmd Fingers --tool $tool --seeds 733 --video
    if ($LASTEXITCODE -ne 0) { throw "Render failed for $tool" }
}
.\launch.cmd Fingers --montage --seeds 733

# After also rendering the five reference clips
.\launch.cmd Fingers --overview --seeds 733
~~~

The [runner](scoops.py) defaults to seed 733. Repeating a run replaces that tool's generated outputs. The nine-tool comparison requires the [earlier runs](scoops.md) on disk. It verifies per-seed hashes of terrain and particle inputs before writing `all-tools-731-732-733.csv` and `means-731-732-733.csv`. A stopped run has blank yield in the raw CSV and zero delivered mass in per-attempt means. No powered trial stopped in the standard set.

Video needs [FFmpeg with libx264](regolith.md#export-a-movie) and drawtext. In `out/fingers/`, watch `P10-SR-Bench.mp4` (9.5 s) first, then `P10-SR-Fingers-733.mp4` (21.6 s). Both show the claw and opposing hands above the vertical comb and sweeper. The [four-way recording](finger_movie.py) slows the 0.5–2.0 s unloaded closure and the 17.2–18.4 s loaded closure to quarter speed by repeating recorded frames. Other excerpts run at real time. The camera follows the measured bucket. The changing view helps inspect contact but does not affect the simulation.

The [nine-way overview](scoop_movie.py) combines the four powered trials with the [original five clips](scoops.md#reproduce-the-study) at real time. In `P10-SR-Nine-733.mp4`, gold marks the five reference designs and teal marks the four new ones. Teal numbers identify samples containing both soil and rock. Labels show final traced mass throughout. All nine finished seed 733. This is the only packing here with a full set of videos.

These are three synthetic packings on one slope, with large rigid soil proxies and no cohesion or crushing. The results concern the simulated hardware and protocol. None of the tools reached the single-site target of 200 g of soil and 50 g of rock in one pass. See the [test command](regolith.md#regression-tests) and [mechanism tests](test_fingers.py).
