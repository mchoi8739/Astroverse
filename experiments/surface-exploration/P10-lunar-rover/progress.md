# P10 · Rover progress

[Project](README.md) · [Project roadmap](../../../docs/roadmap.md) · [Mission criteria](mission.md) · [Research log](../../../docs/log/README.md)

**In progress · Sample return to a lander.** The current experiment ends with material in the rover's first bin. A full mission also requires a route, separate sealed samples and verified delivery.

## Evidence so far

| Milestone | Evidence | Scope |
| --- | --- | --- |
| Level driving and braking | [10 m test](README.md#flat-track-measurements) | The original 44 kg prototype reached 10.0171 m before braking and stopped at 10.7082 m. |
| Mission and mass budget | [Sizing](budgets.md) and [stability](stability-results.md) | Estimated the payload, drivetrain, battery and mass distribution. These are design calculations. |
| Sampling arm | [Arm checks](sample-return.md) | Modelled the shoulder, wrist and two-sided fork. Verified motion on a flat pad. |
| Open-ground transfer | [Soil and rock transfer](regolith.md) | Replaced the enclosed test bed with scattered particles, revised the fork and checked the downward pour. |
| Collector screening | [Five reference tools](scoops.md) and [four powered variants](fingers.md) | Compared nine mechanisms across three pilot packings. |
| Combined collector | [Talon + Sweep](hybrid.md) | Added two independent drives, a tenth tool and nine same-hardware control trials. |
| Energy and reliability | [100 matched packings](survey.md) | Compared three finalists on 300 attempts including load stops. The first three seeds are part of the 100. |

## Current decision

Use Talon as the baseline for an instrumented test. In [300 paired-study attempts](survey.md#results) it returned 49.72 g per attempt and 0.821 g per estimated joule. Sweep recovered slightly more rock. The hybrid returned 68.29 g per completed cycle but its 32 load stops pulled the all-attempt average down to 46.44 g. The failure-rate differences remain uncertain. The [38.2 s comparison](survey.md#comparison-movie) shows a mixed transfer, a load stop and all 100 outcomes for each tool.

## Open verification

- [ ] Measure motor current and gearbox losses on hardware. Check high-load transients and calibrate the particle model against a regolith simulant.
- [ ] Test repeated cuts into a disturbed surface. Retain 200 g of soil and 50 g of chips per site. Confirm three labelled bins close and remain isolated.
- [ ] Demonstrate a loaded 10° restart and controlled descent. Compare slip, travel time and braking with the flat run.
- [ ] Visit all three sites and return within 1 m of the lander. Verify payload, time and remaining battery against the [acceptance test](mission.md#proposed-acceptance-test).
