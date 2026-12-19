# P10 · Rover progress

[Project](README.md) · [Project roadmap](../../../docs/roadmap.md) · [Mission criteria](mission.md) · [Research log](../../../docs/log/README.md)

**In progress · Sample return to a lander.** The current experiment ends with material in the rover's first bin. A full mission also requires a route, separate sealed samples and verified delivery.

## Evidence so far

The [simulation library](downloads.md) links each study to its recordings, tables, input scenes and available raw traces.

| Milestone | Evidence | Scope |
| --- | --- | --- |
| Level driving and braking | [10 m test](README.md#flat-track-measurements) | The original 44 kg prototype reached 10.0171 m before braking and stopped at 10.7082 m. |
| Mission and mass budget | [Sizing](budgets.md) and [stability](stability-results.md) | Estimated the payload, drivetrain, battery and mass distribution. These are design calculations. |
| Sampling arm | [Arm checks](sample-return.md) | Modelled the shoulder, wrist and two-sided fork. Verified motion on a flat pad. |
| Open-ground transfer | [Soil and rock transfer](regolith.md) | Replaced the enclosed test bed with scattered particles, revised the fork and checked the downward pour. |
| Collector screening | [Five reference tools](scoops.md) and [four powered variants](fingers.md) | Compared nine mechanisms across three pilot packings. |
| Combined collector | [Talon + Sweep](hybrid.md) | Added two independent drives, a tenth tool and nine same-hardware control trials. |
| Energy and reliability | [100 matched packings](survey.md) | Compared three finalists on 300 attempts including load stops. The first three seeds are part of the 100. |
| Contact feedback | [Fixed and adaptive Talon](adaptive.md) | Replayed the 100 original Talon cases and ran 100 paired adaptive cuts. Preserved the 15 N stop and tracked mixed returns separately. |
| Grain transport | [Sand, fines and rock](fines.md) | Tested two contact laws on the same 333,753 bodies with the recorded Talon motion. Tracked fine and coarse material separately through the bin check. |

## Current decision

Use Talon as the selected collector. In [200 paired attempts](adaptive.md#results), feedback cut load stops from 22 to 12. Soil-only returns rose from 2 to 11, leaving 77 mixed samples versus 76 on fixed commands. Estimated yield was 0.797 versus 0.821 g/J. Keep fixed Talon as the efficiency reference and use adaptive control to study interruptions. The [57.9 s comparison](adaptive.md#comparison-movie) includes successful transfers and a new stop. The [earlier survey](survey.md#results) documents the hardware selection.

## Open verification

- [ ] Measure cohesion and friction on graded simulant. Test finer distributions and feed the material reaction back to the arm before comparing controls again.
- [ ] Separate boom relief from claw delay and test on fresh packings. Investigate the nine lost rock returns. Measure recovery cost after a stop.
- [ ] Measure motor current and gearbox losses on hardware. Check high-load transients and calibrate the particle model against a regolith simulant.
- [ ] Test repeated cuts into a disturbed surface. Retain 200 g of soil and 50 g of chips per site. Confirm three labelled bins close and remain isolated.
- [ ] Demonstrate a loaded 10° restart and controlled descent. Compare slip, travel time and braking with the flat run.
- [ ] Visit all three sites and return within 1 m of the lander. Verify payload, time and remaining battery against the [acceptance test](mission.md#proposed-acceptance-test).
