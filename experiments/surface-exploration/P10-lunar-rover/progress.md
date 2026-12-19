# P10 · Rover progress

[Project](README.md) · [Project roadmap](../../../docs/roadmap.md) · [Mission criteria](mission.md) · [Research log](../../../docs/log/README.md)

**Simulated return completed.** The [mission report](sortie.md) records 903.87 g delivered in three closed wells. All three met the physical bin thresholds. Under stricter path tracking, soil yields at A and C were 190.59 and 187.71 g. Physical validation remains open.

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

## Verification status

- [x] [Refine the grain distribution and couple tool reaction to a compliant shoulder](sortie.md#control-and-grain-experiments). This is a local perturbation test.
- [x] [Separate boom relief and claw delay](sortie.md#control-and-grain-experiments) on 12 fresh packings, diagnose the nine lost mixed returns and estimate withdrawal energy.
- [x] [Repeat cuts in disturbed material](sortie.md#what-returned) and verify three closed 0.5 L bins by retained mass, identity and isolation.
- [x] [Restart with 1 kg at 10° and descend under control](sortie.md#mobility-under-full-load). Compare slip, speed and braking on the flat pad.
- [x] [Return to the handoff](sortie.md) and check payload, timing and the battery allocation twice.
- [x] [Investigate the 12 IDs missed by the centre check](sortie.md#what-happened-at-the-lip). The independent volume and hopper check accounted for all 206 returned bodies.
- [ ] Establish margin to the bin limit on independent beds and test active tray indexing.
- [ ] Measure cohesion, friction and contamination on graded simulant. Test the latch, closing force and vibration on a physical fixture.
- [ ] Measure motor current and gearbox losses on hardware. Check high-load transients and calibrate the particle model against a regolith simulant.
