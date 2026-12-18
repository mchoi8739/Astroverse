# P10-SR · Drive the sampling arm

[Project](README.md) · [Mission](mission.md) · [Mass ledger](budgets.md) · [Stability model](stability.md) · [Run history](../../../docs/log/README.md)

## Run the demonstration

For loose material, an open hopper and a recorded RTX view, run the [separate collection experiment](regolith.md). It uses an extended wrist range and a different set of hull colliders.

Use a configured Windows checkout with [Isaac Sim 6.2](../../../docs/setup.md). From the repository root in PowerShell, run one command at a time.

```powershell
.\launch.cmd SR
.\launch.cmd SR --payload 0.75
.\launch.cmd SR --payload 1
```

The [launcher](sample-return.cmd) generates `out/P10_SR.usda` and starts a new Isaac Sim application. Look for **P10-SR / LUNA** at the upper left of the viewport. The first cycle starts automatically. Watch the wrist during transfer and the front wheel contact during the cut. Opening the generated USD alone gives access to geometry and joints, without the controller. Save edits separately. The original `.\launch.cmd Rover` remains available.

| Key | Action |
| --- | --- |
| G | Start the automatic cycle or cancel it at the current targets |
| I / K | Raise or lower the boom. From the folded position, use K to return toward horizontal. |
| J / L | Curl or uncurl the scoop relative to the boom |
| F | Fold the boom over the chassis and straighten the wrist |
| W / S | Drive forward or backward |
| A / D | Turn by differential wheel speed |
| C | Switch between the start and track cameras near the start |
| R | Reset physics, clear the force latch and return to manual control |

Keep the window focused. A manual driving or joint command cancels the automatic sequence. Losing focus brakes manual driving. The automatic arm sequence can continue without focus. Drive targets are set to zero below a commanded shoulder elevation of −43° or during automatic motion. Release the keys to brake or hold the joint target.

## What moves

The [generator](sr_model.py) starts with the existing track and wheel assembly. The redesigned deck exposes a battery at (390, −100, 380) mm and three bins on a tray centred at (40, 0, 445) mm, using the ground datum. Twin camera posts clear the centreline. Lighting and the camera pods are visual fixtures. The chassis begins 5 mm above its settled pose.

The 25-row ledger supplies seven independent rigid bodies. Structural and fixed components belong to the chassis. Each wheel carries its own drum, web and hub. The shoulder motor stays on the chassis, while the wrist drive rides on the 650 mm boom. The open 100 mm scoop moves independently. Each body receives its own mass, local centre of mass, principal inertias and principal axes. The assembly mass is 39.227 kg empty and 40.227 kg at maximum payload. The 20% growth allowance appears only in sizing calculations.

| Axis | Command | Output torque limit |
| --- | --- | ---: |
| Four wheel hinges | ±47.75°/s for 0.20 m/s nominal rolling speed on the pad | 2.357 N·m each |
| Shoulder | 10°/s target slew, reducing to 1°/s on final descent | 25.72 N·m |
| Wrist | 20°/s target slew | 3.17 N·m |

The shoulder display uses elevation above the forward horizontal. Joint angle is 60° minus elevation, with a biased local frame to avoid wrapping during the sweep. The wrist display uses positive curl. The drive torque limits represent geared outputs. This model does not simulate windings, motor controllers, battery discharge or heating.

## Automatic cycle

1. Align the tool. Lower the boom to −60° and approach the pad slowly.
2. Sum the absolute vertical components of the scoop-to-pad contact impulses per physics step and divide by the step duration. At 15 N, latch a withdrawal command to −52°. The measured peak can overshoot the trigger.
3. Lift and curl, transfer the scoop above the chassis, align with the first bin and tip. The last pose folds the boom and straightens the wrist.
4. Inspect the HUD for measured joint angles, current force and the peak since reset.

The [interactive controller](sr_ui.py) runs a kinematic task sequence through torque-limited PhysX drives. The trip is a simulation guard, not a validated hardware limit. The cup contacts a rigid pad. Its geometry contains no loose particles. The three fixed bins receive equal preset masses from `--payload` in kg, between 0 and 1. The tip alignment is geometric. Excavation, material transfer, seals, indexing and sampling success remain untested.

## Verification

```powershell
$dir = "experiments/surface-exploration/P10-lunar-rover"
.\.venv\Scripts\python.exe -B -m unittest discover -s $dir -p "test_*.py" -v
.\launch.cmd SR --check
.\launch.cmd SR --check --payload 1
```

The [USD tests](test_sr.py) reassemble the vehicle from the exported link properties at four poses for 0, 0.75 and 1 kg. They check joint alignment and compare mass, centre of mass and the combined tensor with the placement model. The reference treats the wrist bracket as a fixed-axis box. The physical bracket rotates with the boom, so the non-horizontal comparisons allow a 0.00003 kg·m² absolute tensor tolerance.

The [headless check](sr_drive.py) uses a separate `out/P10_SR_check.usda`. Run one check at a time. It exercises the same drives in a diagnostic order over 87 simulated seconds. It requires total resting wheel force within 5% of lunar weight and front axle load within 1 N of the analytical prediction, pitch and curl within 2° at settled targets, lip projection within 40 mm of the first opening centre and above 520 mm, and a six-second forward displacement between 1.05 and 1.25 m. It also requires continuous four-wheel contact after the first second, a triggered withdrawal below 20 N peak and more than 60 mm of nominal tip clearance afterward.

| Measurement on the flat pad, CPU PhysX at 120 Hz | Empty | 1 kg |
| --- | ---: | ---: |
| Mean total wheel force, horizontal arm, seconds 1–2 | 63.548 N | 65.168 N |
| Mean front axle force in the same interval | 39.420 N | 40.306 N |
| Front axle force at the withdrawal trigger | 14.499 N | 15.178 N |
| Upward tool force at trigger | 15.029 N | 15.180 N |
| Forward displacement in 6 s | 1.1746 m | 1.1742 m |
| Additional travel during 2 s braking | 0.0266 m | 0.0274 m |
| Nominal lip centre height in the tip pose | 0.578 m | 0.578 m |

Both runs printed `SR_PHYSICS_OK`. The parked and trigger rows use different arm poses. Their difference includes both arm motion and contact loading. They do not measure a tipping threshold. Frame timing in the GUI also differs from the step-by-step check.
