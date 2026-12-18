# P10 · Lunar rover

[Surface exploration](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/README.md)

**Can a rover drive ten metres and stop reliably in lunar gravity?**

Try [scooping soil and rock chips](regolith.md) on open ground. Watch the grains scatter as the blade advances, then follow the cutting edge down through the fork above bin 1. Run `.\launch.cmd Regolith` for live physics or `.\launch.cmd Lunar` for the recorded RTX close-ups.

Run `.\launch.cmd SR` to try the [P10-SR sampling arm](sample-return.md) for the [rock and regolith sample-return mission](mission.md). See the [component and motor budgets](budgets.md) for its sizing estimates. The separate flat-track prototype below still uses the original 44 kg model.

Review the [placement analysis](stability.md) and [mass properties, wheel loads and tipping results](stability-results.md) before fitting the battery and sample bins.

## Drive the rover

Run this from the [configured Windows checkout](../../../docs/setup.md) in an ordinary PowerShell session.

```powershell
.\launch.cmd Rover
```

The launcher builds `out/P10_Rover.usda` and starts an Isaac Sim window with live controls. Look for **P10 / LUNAR ROVER**. Opening the USD alone loads the model without the keyboard controller. Save custom scenes separately because the launcher regenerates its output.

| Input | Action |
| --- | --- |
| W / S | Hold to drive forward or reverse |
| A / D | Pivot left or right. Combine with W or S to arc |
| Release | Command zero wheel speed. Allow room to stop |
| C | Toggle the fixed start and track views near the start |
| R | Stop and restart the simulation at the start |

Keep the Isaac Sim window focused and the timeline playing. The HUD shows the current command and chassis position in metres. The view switches to the fixed overview when the rover leaves the start area. The green line is X = 0 m, the orange line is X = 10 m. The track has open edges. Use R to recover after driving off.

## Model

The [generator](rover.py) mounts four 3 kg wheels on a 32 kg chassis using independent Y-axis revolute joints. Each wheel has a 0.24 m rolling radius and a force drive with a 2.5 N·m torque limit. Straight travel commands ±250°/s. A turn at rest sets opposite wheel speeds of 135°/s. [Keyboard control](controls.py) mixes commands and brakes on release or focus loss. PhysX computes chassis motion from contact forces.

The model uses a flat rigid surface, uniform gravity and a simple friction material. Static and dynamic coefficients of 1.0 and 0.85 are test parameters. The treads, solar cells and mast are visual details. Only the chassis box and wheel cylinders collide with the pad. No suspension, soil deformation or active sensors are modelled.

### Why 44 kg?

We chose a simple, symmetric test vehicle for the first driving experiment. The 32 kg chassis and four identical 3 kg wheel assemblies are provisional inputs. They do not come from a flight vehicle, a parts inventory or material densities. The mast, battery housing and solar panels have no individual mass or collision shapes. Changing their appearance alone will not move the model's centre of mass.

The hull collision box measures 1.12 × 0.83 × 0.27 m. Wheel centres are 0.84 m apart fore to aft and 1.10 m apart across the vehicle. On level ground, the nominal static weight is 44 × 1.62 = 71.28 N. Equal load sharing would give 17.82 N per wheel. The contact checks establish simultaneous contact, not equal loads. A calibrated model would require component masses, centres of mass and moments of inertia.

## Test and reproduce

```powershell
.\.venv\Scripts\python.exe .\experiments\surface-exploration\P10-lunar-rover\test_rover.py -v
.\launch.cmd Rover --check
```

The [unit tests](test_rover.py) exercise input mixing and round-trip the USD model. The [Isaac Sim check](drive.py) uses CPU PhysX at 60 Hz and reads contact reports. It checks simultaneous four-wheel contact during settling and straight travel, forward displacement, braking, reverse, both yaw directions and chassis clearance. Look for `P10_PHYSICS_OK`.

### Flat-track measurements

After two seconds of settling, the chassis reached X = 10.0171 m after 10.23 s of driving. Applying the brake at that sample brought it to X = 10.7082 m. The extra 0.6911 m is measured from the brake command. X stayed unchanged to four decimal places for the next second. See the [run record](../../../docs/log/2026-12-17.md) for the full sequence and warnings.

### Generate the empty course

Use the [four-metre drop](../../../docs/gravity.md) as a reference for gravity and units. To inspect the course alone, run [build_track.py](build_track.py) from the repository root. Save manual edits separately.

```powershell
.\.venv\Scripts\python.exe .\experiments\surface-exploration\P10-lunar-rover\build_track.py
```

In Isaac Sim, choose **File → Open** and select `out/P10_Track.usda`. Switch the viewport to **Overview**. The green start line is at X = 0 m and the orange finish line at X = 10 m. Edge ticks mark metres. The pad extends from −2 m to +14 m, leaving 4 m for braking. Only the pad has collision geometry.

## Remaining milestones

The flat driving prototype covers steps 1–5. The wider roadmap still calls for a chase camera and a slope comparison. Record ground speed and wheel angular speeds on both courses to compare travel time, slip and stopping distance.

---

Next · [P16 · Pilot a lunar lander](../../surface-exploration/P16-lunar-lander/README.md)
