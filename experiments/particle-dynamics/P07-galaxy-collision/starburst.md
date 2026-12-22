# P07 · Gas collisions, star birth and dust

[Collisionless baseline](README.md) · [Windows setup](../../../docs/setup.md) · [Run log](../../../docs/log/2026-12-21.md#p07-gas-collisions-star-formation-and-dust-attenuation)

How much more stellar mass forms when the same two gas disks encounter each other? Over 1.2 billion years the pair converted 10.305 billion solar masses of gas into stars. The two isolated controls together converted 2.311 billion. **The ratio was 4.46 for this realization.** Unresolved clouds and the absence of stellar feedback limit any prediction for real galaxies.

## Watch the two films

Play the [gas encounter](README.md#gas-and-star-formation) and the [four-panel comparison](README.md#four-panel-comparison) on the project page. Both run at 30 frames per second with 1 Myr per frame. Local runs write both files to `out/galaxy/starburst/`.

- **P07-Starburst.mp4** covers 0–1,200 Myr. At 00:10.7 a dark lane crosses the two bulges. At 00:14 the tidal arms wrap around them. The cores pass close again and the view widens to follow the debris.
- **P07-Layers.mp4** shows 250–849 Myr at a closer scale. The upper views share the same camera and intrinsic light. The left includes dust and the right bypasses extinction. The lower views isolate viscous energy loss in orange and populations younger than 50 Myr in blue. At 00:02.4 compare the dust lane with the interacting gas. At 00:14.7 inspect how much of the central burst the dust hides. The lower panels use separate brightness scales.

## Run and verify

All three [P07 production models](README.md#omniverse-stack) use one GeForce RTX 5070 Ti. For this run [starburst.py](starburst.py) selects `cuda:0` for the physics, tracer paths and image kernels. The four-panel film reprojects the same saved gas encounter. NumPy prepares the inputs and assembles the panels on the CPU. FFmpeg uses libx264 for CPU encoding. See the [recorded device checks](../../../docs/log/2026-12-21.md#p07-single-gpu-execution-and-physical-limits).

Use the [baseline environment](README.md#reproduce-the-film) with CUDA and FFmpeg with libx264 and drawtext. The comparison uses the Windows Segoe UI Bold font. Reserve about 6 GB of additional space. The baseline data is independent. From the checkout root run

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s experiments/particle-dynamics/P07-galaxy-collision -v
.\launch.cmd Galaxy gas
```

To reproduce individual stages use `.\launch.cmd Galaxy gas --stage NAME`. Rerun dependent stages when changing inputs.

| Stage | Computation and outputs |
| --- | --- |
| `pair` | `mass.npy` stores all positions every 0.5 Myr. `clouds.npy` stores gas density and specific viscous work per Myr. `birth.npy` stores birth time or −1. `pair.csv` records diagnostics. |
| `controls` | `isolated-0.csv`, `isolated-1.csv` and `pair-refined.csv` |
| `stars` | `light.npy` follows 262,144 passive old disk tracers in the newly calculated field. |
| `film` | Full encounter MP4 and nine PNG frames |
| `compare` | Four-panel MP4 and `transmission.csv` |
| `audit` | Check masses, birth times, active gas, loss, cross-disk dissipation, orbit tolerances and the comparison data. |

## Physical assumptions

**Gravity and initial conditions.** Start with the aligned [P07 pair](README.md#model-and-sources) at 84 kpc separation. Transfer 20% of each disk to 8,192 equal gas particles of 976,562.5 solar masses each, preserving total mass, centre of mass and momentum. Gas positions follow the same radial distribution with 0.48 times the vertical scale. We estimate rotational support in 45 annuli from the sampled azimuthal velocities and dispersion. All 49,152 massive particles source gravity including the converted stars. The isolated runs use the same disk samples and random clocks. Massive galaxy seeds are 712 and 713, with 812 and 813 for the additional disk sampling.

**Colliding gas.** The [SPH and gravity approach in Springel (2005)](https://arxiv.org/abs/astro-ph/0505010) and [Wendland kernels in Dehnen & Aly (2012)](https://arxiv.org/abs/1204.2471) motivate the model. Our implementation uses direct softened gravity and fixed smoothing length h = 0.42 kpc. Between gravity half kicks, four 0.125 Myr substeps evaluate smoothed particle hydrodynamics (SPH) with a 3D Wendland C2 kernel supported to 2h. The pressure is P = ρ c² + G (3h)² ρ² / (2π), with effective sound speed c = 0.016 kpc/Myr and an added pressure floor to limit unresolved collapse. Approaching pairs experience Monaghan artificial viscosity with coefficients 1 and 2. The gas is approximately isothermal. Dissipation is removed without evolving a thermal energy reservoir.

**Star formation.** Following the density and free-fall prescription discussed by [Aoyama et al.](https://academic.oup.com/mnras/article/466/1/105/2608764), gas at ρ ≥ 3.46 × 10⁷ solar masses/kpc³ accumulates 0.01 Δt / tff per gravity step, where tff = √(3π / (32 G ρ)). Each particle has an independent unit exponential threshold (seed 1707). Crossing it converts the entire particle into a stellar population while retaining mass, position and velocity. It then moves collisionlessly. A shock can increase the density. We do not trigger births directly from dissipation, a separate possibility investigated by [Barnes (2004)](https://arxiv.org/abs/astro-ph/0402248).

**Dust and light.** Dust follows the remaining gas at a fixed abundance. Each gas parcel contributes a Gaussian column with σ = 0.16 kpc, truncated transversely at 3σ. For each emitter we integrate only the part toward the observer using the Gaussian error function. Adopt [visual extinction per hydrogen nucleus](https://iopscience.iop.org/article/10.3847/0004-637X/819/2/152) of 5.3 × 10⁻²² mag cm², with 1.4 hydrogen masses of gas per nucleus. RGB intensities scale by exp(−k τV) with illustrative k = (0.78, 1, 1.33). Blue young light and pink nebular emission decay on 45 and 5 Myr scales. Shock emission tracks the most recent Myr of dissipation. Colors, brightness, background stars, point spread and camera are illustrative. We omit radiative feedback, supernovae, explicit cooling chemistry, grain growth, scattering and infrared re-emission.

## Results and limits

| Quantity | Measured result |
| --- | ---: |
| First approach, sampled every Myr | 322 Myr at 9.210 kpc |
| Peak inter-disk viscous loss, one Myr bin ending at | 692 Myr |
| Highest mean star formation rate over 50 Myr | 20.12 solar masses/year from 714 to 764 Myr |
| Stellar populations formed in pair | 10,552 |
| Final pair gas mass | 5,695,312,500 solar masses |
| Peak relative angular momentum error in pair | 0.00148% |
| Peak centre of mass drift in pair | 0.00229 kpc |

The pair and controls passed the 0.5% angular momentum and 0.03 kpc drift limits. At 500 Myr, changing only the gas substep from 0.125 to 0.0625 Myr changed new stellar mass from 1,932,617,187.5 to 1,943,359,375 solar masses (+0.56%). This checks early time resolution only. The late burst needs further tests of feedback, smoothing length, mass resolution and random seeds.

In the CSVs `loss` and `cross_loss` record viscous work over the previous Myr in solar masses × (kpc/Myr)². The latter counts interactions between gas particles from different disks. `mechanical_change` is the change in kinetic plus gravitational energy divided by the initial absolute mechanical energy. It reached −15.89% at the end. Dissipation and pressure work preclude a collisionless conservation test. `transmission.csv` reports the summed attenuated light divided by intrinsic light per channel over all simulated sources before cropping and tone mapping. Different source colors and depths can change the ordering of these totals.
