# P10-SR · Five sampling tools

[Comparison film](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Scoops-733.mp4) · [Trial data](https://github.com/mchoi8739/Astroverse/releases/download/p10-sr-granular-01/P10-SR-Sampling-Trials.csv) · [Individual recordings and scenes](downloads.md#collector-development)

[Project](README.md) · [Physics and calibration limits](regolith.md) · [Mission](mission.md) · [Run notes](../../../docs/log/2026-12-18.md)

**Which tool returns the most material per attempt?** On three matched packings the toothed bucket returned 30.52 g per attempt. It beat the original scoop on all three and brought back both soil and rock on two. The rake returned the largest single sample but stopped twice under load. These results describe this model and these packings.

The [powered collector study](fingers.md) compares these runs with three interdigitating tools and a sweeper. Its launcher writes to a separate directory.

## Reproduce the study

Use the [Windows setup](../../../docs/setup.md) and run from the repository root. The default [open-ground commands](regolith.md) and their original files stay separate. Watch the wrist and cutting edge in the Isaac Sim window during playback, then check what reaches the first bin.

~~~powershell
# One trial and its recorded playback
.\launch.cmd Scoops --tool excavator --seeds 733
.\launch.cmd Scoops --tool excavator --seeds 733 --play

# All 15 attempts, then regenerate the CSV from the saved runs
.\launch.cmd Scoops --seeds 731 732 733
.\launch.cmd Scoops --report --seeds 731 732 733

# Five matched close-ups for a completed trial
.\launch.cmd Scoops --tool excavator --seeds 733 --stills

# Render all five clips, then assemble the comparison
foreach ($tool in 'original','excavator','rake','hood','gate') {
    .\launch.cmd Scoops --tool $tool --seeds 733 --video
    if ($LASTEXITCODE -ne 0) { throw "Cannot render $tool" }
}
.\launch.cmd Scoops --seeds 733 --montage
~~~

The [runner](scoops.py) stores each scene, solver log, JSON and recorded USD under `out/scoops/<seed>/<tool>/`. Repeating a trial replaces its generated files. A load stop leaves the measured mass blank and blocks playback. Unexpected solver errors stop the batch. The standard comparison writes `out/scoops/comparison-731-732-733.csv`.

The [study camera](scoop_render.py) follows the recorded arm. Each 18 s clip shows the tool, cut and curl, lift, pour and inspection in real time with gaps between phases. The [montage](scoop_movie.py) requires five completed clips from one seed, Windows fonts and [FFmpeg](regolith.md#export-a-movie) with drawtext. It writes `out/scoops/P10-SR-Scoops-733.mp4` for seed 733. Labels show final retained mass throughout. The movie shows one packing, so use the table for the cross-packing comparison.

## What changed at the wrist

All five [physical models](scoop_tools.py) fit the same fork, use a 120 mm nominal width and reach 100 mm from the wrist. The unchanged arm curls from a −7° cutting pitch to +22° and tips down to −62° above bin 1. The rover advances into the cut. The excavator variant tests a bucket on that arm, with no additional backhoe linkage or pull stroke.

| Tool | Mechanism and design question |
| --- | --- |
| `original` | Rebuild the unchanged Take 03 scoop with its continuous bevel. This is the reference for every packing. |
| `excavator` | Five 14 mm teeth project beyond short bevels. A faceted curved heel guides material into the cavity. Do the teeth improve entry without trapping grains during discharge? |
| `rake` | Six 7 mm tines leave 13.2 mm through-slots. Can the tool shed loose soil and retain larger chips? Modelled soil and rock sizes overlap, so the slots cannot sort them perfectly. |
| `hood` | A deeper rear pocket and 56 mm partial cover catch material rolling towards the wrist. Does this reduce spill during lifting? |
| `gate` | A separate 36 g shutter slides on a driven prismatic joint. The 2 N drive commands 46 mm of travel during curling, holds through folding, then reopens before pouring. The shutter can stall. |

The [Apollo 16 press kit, p. 83](https://www.nasa.gov/wp-content/uploads/static/apollo50th/pdf/A16_PressKit.pdf#page=83) describes a rock rake and a partially covered scoop. The [Surveyor III surface sampler](https://ntrs.nasa.gov/api/citations/19670028267/downloads/19670028267.pdf#page=120) inspired the motorized closure. [NASA Glenn's APEX tests](https://ntrs.nasa.gov/citations/20200003063) illustrate the importance of matching excavation trajectories and preparation. Geometry, clearances, slot spacing, actuator limits and control timing are our own study choices.

## Results

Each cell reports grams of traced material retained throughout the last three seconds. A stop counts as zero delivered **for the per-attempt mean only**. The CSV keeps interrupted measurements empty. “Mixed” counts attempts returning a nonzero amount of each material.

| Tool | 731 | 732 | 733 | Mean per attempt (g) | Completed | Mixed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 27.00 | 9.51 | 32.31 | 22.94 | 3/3 | 1/3 |
| Excavator | 30.79 | 25.28 | 35.50 | 30.52 | 3/3 | 2/3 |
| Rake | Stop | Stop | 54.67 | 18.22 | 1/3 | 1/3 |
| Hood | 7.29 | Stop | 52.57 | 19.95 | 2/3 | 0/3 |
| Gate | 15.92 | 29.20 | 17.30 | 20.81 | 3/3 | 1/3 |

The rake stopped at 16.36 N and 27.61 N. The hood stopped at 35.42 N. The original 15 N vertical contact cutoff stayed active. The excavator's highest reading was 14.45 N, close to the limit. Its mean advantage over the original came from soil. Average chip yield was 7.43 g for the excavator and 7.74 g for the original.

**Separate shallow-cut checks.** We repeated the three stopped cases with `--relief` at a shoulder target of −64.8° instead of −65.8° and a brake target of −64.5°. The rake stopped at 31.01 N and 18.46 N. The hood completed at a peak of 12.78 N, with 35.27 g inside the cut envelope and no material left at lift end. These retries live under `out/scoops/relief/` and do not enter the standard means.

~~~powershell
.\launch.cmd Scoops --tool rake --seeds 731 732 --relief
.\launch.cmd Scoops --tool hood --seeds 732 --relief
~~~

### Where the material went

Seed 733 was the only packing on which all five completed. Only the rake delivered any chips in that packing.

| Tool | At cut (g) | After lift (g) | Before pour (g) | Bin soil (g) | Bin rock (g) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 82.73 | 32.31 | 32.31 | 32.31 | 0 |
| Excavator | 86.03 | 35.50 | 35.50 | 35.50 | 0 |
| Rake | 98.51 | 54.67 | 54.67 | 45.61 | 9.06 |
| Hood | 74.15 | 52.57 | 52.57 | 52.57 | 0 |
| Gate | 90.61 | 17.30 | 17.30 | 17.30 | 0 |

At cut, lift and hold, the [controller](collect.py) counts particle centres inside a tool-specific bounding region. Grains can enter or leave between observations, especially through the rake. The decrease is a net change in the estimate. For every completed standard trial, the same particle IDs seen at lift end also appeared at hold end and passed the final transfer trace. Improving capture during curl and early lift is the next priority.

The raised tooth prototype trapped 16.84 g at the tooth roots on seed 731. The final version removed the 3.5 mm step and delivered 30.79 g. This first packing informed the redesign. The shutter travelled 34.83, 34.66 and 46.00 mm at the end of folding across the three packings. Incomplete closure is consistent with obstruction but does not identify its cause.

## Scope and verification

- We used the original slope with 727, 726 and 735 rigid proxies respectively. Within each seed all tools started with identical terrain, particle sizes, masses and poses. CPU PhysX ran at 120 Hz under 1.62 m/s² gravity. Each complete run took 7,830 simulation steps. No particle pose is scripted during collection.
- A successful trace requires contact, lift, transfer, arrival over the bin and full retention. A completed comparison can return one class or none. The original `Regolith --check` still requires both classes.
- The [wrist guard](wrist_clearance.py) checks the 5 mm clearance bound every simulation step. The [replay audit](audit_open.py) checks scoop, fork and optional shutter against chassis bounds during discharge at 20 Hz. It refines close pairs with oriented boxes. These discrete checks cannot exclude a collision between samples.
- The passive attachments retain the original 0.447 kg scoop mass and inertial properties as controlled inputs. The powered gate adds a moving mass. Motor packaging, rail friction, electrical power, structural strength and individual tool inertias need separate engineering validation.
- This is a three-packing screening test on one synthetic slope. It does not model fine dust, compaction, cohesion or grain fracture. No single pass reached the mission's 200 g soil and 50 g chip targets.

Run [the full P10 test suite](regolith.md#regression-tests) for the original rover and [tool-specific checks](test_scoops.py).
