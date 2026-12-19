# P10-SR · Return rock chips and regolith to the lander

[Prototype](README.md) · [Calculated budgets](budgets.md) · [Calculator](sizing.py) · [Research log](../../../docs/log/README.md)

**Mission choice:** collect loose rock fragments and regolith, keep the sites separate and return the samples to the lander. The numerical requirements below are a proposed first design for simulation. They are open to revision after testing. Delivery ends at the lander, with the bins still aboard. No drilling, breaking bedrock, ascent or Earth return is assumed.

## Proposed acceptance test

| Measure | Pass condition |
| --- | --- |
| Route | Start beside a stationary lander, visit three marked sites within 100 m and return. Limit total driven distance to 240 m including detours. |
| Sampling | At each site retain at least 200 g of regolith and 50 g of loose chips, with a site ID and before/after photographs. Total return ≥750 g and ≤1 kg. |
| Closure | One closed 0.5 L bin per site. Verify identity, retained mass and closure at return. |
| Mobility | Travel at 0.20 m/s on the reference segment. Demonstrate a loaded 10° uphill restart and controlled descent. Sample on level patches only. |
| Delivery | Stop within 1 m of a marked handoff point, with all bins present and no lander contact. |
| Time and power | Finish within 120 min in one daylight sortie. Plan for 30 min travel, 45 min sampling and 45 min of inspection, handling and contingency. Budget 20% extra energy. No solar credit. |

The [P10-SR arm demonstrator](sample-return.md) retains the wheel radius, track width and wheelbase of the original 44 kg model. The [segmented return test](sortie.md) met the simulated delivery criteria using the mass inside each sealed bin. Sites A and C fell short under an additional full-path trace check. The procedures below describe the design concept. The test used mixed bites, rolling feed and independent scenes joined by the sample inventory.

## Vehicle layout and sample flow

The [placement study](stability.md) specifies a candidate layout. Its [results](stability-results.md) show why an upward tool reaction limits the first cut. Keep the proposed vertical cutoff separate from the horizontal cutting load used below.

Mount a two-axis arm on the front centreline. Use rover yaw for alignment, shoulder pitch for reach and wrist pitch for curling a 150 mL scoop. Select loose chips small enough to fit the opening. Stow the arm during travel. Keep the battery low and the three bins close to the vehicle centre. Use an indexed bin tray with passive closures as a design concept. The drive and latch mechanism still need a detailed design.

1. Photograph the site, inspect the slope, engage all four wheel brakes and open the assigned bin.
2. Take shallow bites and curl the scoop. Estimate retained mass after each pass. Collect loose chips separately at the same station and deposit them in the same bin.
3. Close and label the bin, verify retention and stow the arm before driving. Loss of traction, an obstructed arm or low return energy should interrupt sampling. Return partial loads and record the failed objectives.

The nominal loose fill is 60% of 0.15 L at an assumed 1.2 kg/L. Two passes give 216 g per site. A separate 50 g of rock brings the nominal three-site delivery to 798 g. The two-pass estimate has little headroom. At 40% fill each pass yields only 72 g, so budget a third pass. Use a mass cutoff of one third of the 1 kg capacity per bin. The [NASA soil review](https://ntrs.nasa.gov/citations/19910017790) reports variable in-place bulk densities. Scooped material needs its own calibration. In simulation, count retained particle mass by type and site. A hardware weighing method, contamination limit and scoop-to-bin clearance remain open.

## How to reproduce the calculation

From the project root, run the following commands. The first rewrites only `budgets.md`. Both use the Python standard library.

```powershell
$dir = "experiments/surface-exploration/P10-lunar-rover"
.\.venv\Scripts\python.exe -B "$dir/sizing.py"
.\.venv\Scripts\python.exe -B "$dir/test_sizing.py" -v
```

### Structure and payload

The [mass ledger](budgets.md) separates geometry estimates, reference part masses and unverified allocations. For example, a 7.5 m total length of square aluminium tube gives $2700 \times 7.5 (0.030^2-0.026^2)=4.536$ kg. Wheel skins use circumference × width × thickness. Reference geometry is provisional and has not passed a stiffness or impact check. The dry estimate includes the entire battery, arm, tray and empty bins. The mass used for uphill sizing is $1.20m_{dry}+1$ kg. The 20% growth allowance is design headroom, never a physical component. At simulation time, attach physical masses to their own links and vary the sample fill separately.

### Wheel drive

Use lunar gravity $g=1.62$ m/s², four driven wheels, radius $r=0.24$ m and forward acceleration $a=0.06$ m/s². Baseline rolling resistance $C_{rr}=0.12$, available traction coefficient $\mu=0.55$ and slip $s=0.20$ are independent scenario inputs. They are not calibrated lunar properties. The flat prototype's friction coefficients do not reproduce this terrain model.

$$
F=m[g(\sin\theta+C_{rr}\cos\theta)+a],\quad F_{max}=\mu m g\cos\theta,\quad
\omega_w=\frac{v}{r(1-s)},\quad \alpha_w=\frac{a}{r(1-s)}.
$$

Approximate the wheel as a thin ring to bound its inertia. With wheel inertia $J_w$, reduction $N$, gearbox efficiency $\eta$ and combined input inertia $J_i$,

$$
T_w=Fr/4+J_w\alpha_w,\qquad T_m=T_w/(N\eta)+J_iN\alpha_w.
$$

Use 126:1 and a working efficiency of 60%, below the 72% catalog maximum. Apply a factor of 1.5 to calculated torque for sizing. Distinguish wheel output from motor shaft torque. A 24 V motor needs speed and current control. Using catalog constants in SI units except for rpm/V, estimate $I=T_m/K_t+I_0$ and $V=n_m/K_v+IR$. The no-load current is an approximation at reduced speed. Divide terminal power by 0.90 for controller efficiency. The 45 W drive allowance covers extra losses and manoeuvres provisionally.

The current motor reference is common to all six axes to simplify the first budget. The wheel drives use only part of its catalog capability. A smaller drive motor can reduce mass if it meets measured steering and thermal loads. The 126:1 gearhead can deliver 15 N·m continuously by catalog rating. A dedicated wheel bearing must react lateral loads. Mechanical interfaces, lubrication and speed-dependent efficiencies need verification.

**Why traction matters:** the loose-soil scenario fails even before applying the torque margin. Limit wheel commands when slipping and reroute. Straight-line sizing cannot validate skid steering, downhill braking, wheel unloading, obstacle impacts or sinkage. Measure wheel speed, ground speed, normal loads and drawbar force in simulation. See [NASA's terramechanics study](https://ntrs.nasa.gov/citations/20220010732) for wheel-soil model inputs.

### Sampler and holding brakes

Assume a 20 N cutting reaction at a 0.75 m shoulder moment arm and 0.10 m wrist arm, a 0.65 m link and 250 g tool load. These are provisional worst aligned moment bounds. The shoulder torque includes link mass at half reach, the wrist at 0.65 m and loaded scoop at 0.75 m. The wrist calculation includes the loaded scoop. The approximate shoulder output is

$$
T_s = 0.75 F_{cut} + g(0.325m_{link}+0.65m_{wrist}+0.75m_{tool}).
$$

Use a 5:1 final stage at 85% efficiency after the 126:1 reducer on the shoulder only. This keeps the factored 20 N design point below 80% of nominal motor torque. A 30 N cut fails the factored motor check. A shallow cut or an abort is preferable to raising the motor current limit. Ground holding is a separate horizontal-force check on a level, empty rover. At $\mu=0.35$ even a 20 N cut lacks the requested 1.5× holding margin. Verify tip stability, joint travel, tool reaction direction and centre-of-mass migration before testing a loaded arm. No impact or dynamic joint sizing is included.

### Battery and engineering limits

Use the minimum reference energy per cell and maximum cell mass. Assume 80% allowable depth of discharge and another 80% usable capacity after environmental and ageing losses. Reserve 20% on top of the load estimate before rounding up to whole parallel strings. A nominal 25.2 V pack would require regulation for a 24 V bus. The budget assumes warm cells and a 2 h mission without overnight survival. The available headroom is sensitive to heater loads. A 10 W continuous increase alone adds 20 Wh before reserve. Validate peak currents, operating temperatures, thermal rejection, radiation, dust and vacuum performance separately.

## Input sources

| Input | Evidence and use |
| --- | --- |
| Aluminium | [ASM / MatWeb 6061](https://asm.matweb.com/search/SpecificMaterial.asp?bassnum=MA6061T91), density 2700 kg/m³ only |
| Motor | [maxon DCX 32 L, 24 V](https://www.maxongroup.com/maxon/view/product/motor/dcmotor/DCX/DCX32/DCX32L01GBKL511), 325 g, nominal 112 mN·m, 4.26 A, 27.3 mN·m/A, 350 rpm/V, 0.331 Ω, 164 mA no-load current and 72.8 g·cm² rotor inertia |
| Gearhead | [maxon GP 42 C 203127](https://www.maxongroup.com/maxon/view/product/gear/planetary/gp42/203127), 460 g, 126:1, 14 g·cm² input inertia, 8000 rpm continuous input limit |
| Cell | [Molicel INR-21700-P45B data sheet](https://www.molicel.com/wp-content/uploads/INR21700P45B_1.4_Product-Data-Sheet-of-INR-21700-P45B-80109.pdf), 3.6 V, 15.5 Wh minimum and 70 g maximum |

These commercial specifications are comparison points for a simulation study. No purchase recommendation, mechanical fit check or flight qualification is implied.
