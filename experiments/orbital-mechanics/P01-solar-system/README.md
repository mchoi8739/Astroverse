# P01 · Solar System

[Orbital mechanics](../README.md) · [Roadmap](../../../docs/roadmap.md) · [Setup](../../../docs/setup.md) · [Research log](../../../docs/log/2026-12-21.md#p01-solar-system-and-jupiters-influence)

**How much does Jupiter shift another planet's trajectory?**

After ten years, Saturn's positions in the two runs were **19.45 million km apart**. The corresponding Earth–Moon separation between runs was **207,306 km**. All eight mean periods agreed with the JPL values to within 0.017%.

## Explore the orbits

[Compare the measurements](#measurements) or [build the local replays](#reproduce-the-experiment). In `out/solar/solar.html`, follow Saturn and switch from **Year 10** to **End**. Watch how far the ring moves from the planet while both stay near the same orbital path. For the full model in 3D, open `out/solar/solar.usdc` in an OpenUSD viewer.

## Omniverse stack

**OpenUSD for 3D playback.** The [CPU solver](solar.py) integrates both systems with NumPy in double precision. The [exporter](playback.py) reads the saved trajectories and uses OpenUSD (`usd-core` 26.11) to write `solar.usdc`. It animates `UsdGeom.Sphere` positions with time samples, draws each orbit with `UsdGeom.BasisCurves` and reopens the stage to check the positions.

The [browser comparison](view.html) runs independently of USD. The [verified run](../../../docs/log/2026-12-21.md#p01-solar-system-and-jupiters-influence) used no Warp, PhysX or Omniverse Kit runtime. Isaac Sim is an optional viewer for the USD file. Playback there remains untested.

## Reproduce the experiment

Use the [pinned Windows environment](../../../docs/setup.md) with NumPy and usd-core. Run these PowerShell commands individually from the repository root. The [serial runner](../../../tools/serial_run.py) requires nvidia-smi on this shared machine. If it returns 75, wait for the current job and retry that line. The model uses the CPU. The saved inputs work offline.

```powershell
$py = '.\.venv\Scripts\python.exe'
$p = 'experiments/orbital-mechanics/P01-solar-system'
.\.venv\Scripts\python.exe -B tools/serial_run.py $py -B -m unittest discover -s $p -v
.\.venv\Scripts\python.exe -B tools/serial_run.py $py -B "$p/solar.py"
.\.venv\Scripts\python.exe -B tools/serial_run.py $py -B "$p/playback.py"
```

Stop on a failed check. Repeating the second Python command overwrites the run in **out/solar/**. Compare results.json, tracks.npz and separation.csv across runs. The JSON records unrounded metrics, reference values, software versions and pass flags. The archive contains day, full_au and control_au (sample × planet × xyz) with matching name arrays. The CSV gives elapsed days and 3D separations in km.

Open **out/solar/solar.html** locally. Select a planet, then click **Start**, **Year 10**, **Go to peak** or the chart. The ring marks the control. An overlap on the projected map can hide a measurable separation. Inner and outer views have different scales. **Play** advances one sample per tick in the inner view and 16 in the outer view.

For 3D playback, open **out/solar/solar.usdc** in an OpenUSD viewer and frame the Solar root. The full run has Z up, one au per scene unit, 2.5 days per frame and 24 frames/s. Each coloured line traces the first mean period. The spheres are enlarged markers. Positions between samples are display interpolations. Close the viewer after inspection.

## Initial conditions and references

[Horizons snapshot](horizons.csv) contains geometric Solar System barycentric vectors from the [JPL Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html), returned as DE441. The J2000 ecliptic is fixed in the ICRF convention used by Horizons. JD 2451545.0 TDB initializes the model. JD 2455197.5 TDB supplies a held-out position comparison at ten Julian years. Both vectors come from the same ephemeris.

To audit the CSV, query https://ssd.jpl.nasa.gov/api/horizons.api once per COMMAND, in order 10, 1, 2, 3, 4, 5, 6, 7, 8. Use these parameters and compare both rows between $$SOE and $$EOE, dropping the calendar string and trailing empty field. The first column stores the requested ID. Horizons reports Mercury and Venus as 199 and 299.

```text
format=text&COMMAND='10'&CENTER='500@0'&EPHEM_TYPE=VECTORS&TLIST='2451545.0,2455197.5'&TIME_TYPE=TDB&REF_PLANE=ECLIPTIC&REF_SYSTEM=ICRF&OUT_UNITS=KM-S&VEC_CORR=NONE&VEC_TABLE=2&CSV_FORMAT=YES&OBJ_DATA=NO
```

- [Park et al. (2021)](https://doi.org/10.3847/1538-3881/abd414) describe how DE440 and DE441 fit observations. Here the Sun moves freely and each planet represents its system barycentre. Earth includes the Moon.
- [JPL astrodynamic parameters](https://ssd.jpl.nasa.gov/astro_par.html) supply DE440 GM values, with Earth and Moon summed, 149,597,870.7 km/au, 86,400 s/day and 365.25 days/Julian year. [JPL planetary physical parameters](https://ssd.jpl.nasa.gov/planets/phys_par.html) supply sidereal periods in years, reference B.
- The [sim.warp_nbody example](https://github.com/Charbel199/sim.warp_nbody) in the [research survey](../../../docs/related-work.md) demonstrates all-pairs gravity in Omniverse. With nine bodies, a direct float64 CPU calculation makes it practical to repeat every comparison at half step.

## Method and acceptance criteria

[solar.py](solar.py) sums GMⱼ (rⱼ − rᵢ) / |rⱼ − rᵢ|³ over other bodies. It composes drift-kick-drift maps with coefficients w, 1 − 2w, w where w = 1 / (2 − 2^(1/3)), following [Yoshida (1990)](https://doi.org/10.1016/0375-9601(90)90092-3). All steps are deterministic. The full and control integrations each cover 170 Julian years including one complete Neptune orbit. The main step is 0.25 day, compared with 0.5 day. Diagnostics use the same 2.5-day grid in all runs.

1. Check the same solver on two masses with solar and Earth-system GM at a separation of 1 au. Set angular frequency to √((GM₁ + GM₂)/a³), start in circular motion about the barycentre and use 512 steps per period. Require relative-position vector error below 10⁻⁶ au at each quarter turn. P02 remains separate.
2. Subtract the Sun, unwrap atan2(y,x) and interpolate the time of the last complete turn relative to the starting longitude. Divide by the number of turns. Require each mean period within 1% of the tabulated sidereal value and relative change below 10⁻⁴ on refinement. Require all eight full-model heliocentric residuals below 25,000 km at year 10.
3. Omit Jupiter without adjusting any remaining initial vector. At each sample subtract the moving Sun in each run, then subtract the control vector from the full vector. Take the Euclidean norm in 3D. Require exact initial agreement and a positive peak for each planet. The maximum norm of the fine minus coarse displacement vectors must be below 1% of that planet's fine peak.
4. Require maximum sampled |ΔE|/|E₀| below 10⁻⁷ and |ΔL|/|L₀| below 10⁻¹⁰ in all four runs. Use total Newtonian energy and the angular momentum vector about the original inertial origin.

These are experiment tolerances. Step refinement tests numerical sensitivity. The ten-year check tests short-term agreement with the source. Neither certifies long-term ephemeris accuracy. The model omits relativity, oblateness, resolved satellites, minor bodies and non-gravitational forces. No softening or collision handling is used. Removing Jupiter changes both direct forces and the motion of the Sun and other planets. The result depends on the epoch, duration and initial states. The separation includes phase drift, so it cannot be read as a change in orbital radius.

## Measurements

Two runs on 2026-12-21 gave identical SHA-256 digests for each of the three numerical outputs. See the [run record](../../../docs/log/2026-12-21.md#p01-solar-system-and-jupiters-influence). The table uses the 0.25-day integration. Residuals compare the full model with the second Horizons epoch.

| System | Turns | Mean period (d) | JPL (d) | Error (%) | Year 10 residual (km) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mercury | 705 | 87.96922 | 87.96926 | −0.000039 | 855.85 |
| Venus | 276 | 224.70078 | 224.70080 | −0.000009 | 878.44 |
| Earth–Moon | 169 | 365.25649 | 365.25636 | +0.000036 | 562.37 |
| Mars | 90 | 686.98199 | 686.97959 | +0.000350 | 342.78 |
| Jupiter | 14 | 4,332.86885 | 4,332.82013 | +0.001125 | 67.84 |
| Saturn | 5 | 10,756.49676 | 10,755.69864 | +0.007420 | 20.28 |
| Uranus | 2 | 30,682.17158 | 30,687.15300 | −0.016233 | 3.47 |
| Neptune | 1 | 60,199.44422 | 60,190.02963 | +0.015641 | 2.97 |

### Heliocentric separation after removing Jupiter

Each row compares 24,838 matched samples. The last column is the largest vector change under step refinement divided by the sampled peak. A peak on the last day may be exceeded in a longer run.

| System | Year 10 (km) | Year 170 (km) | Peak (km) | Peak day | Refinement / peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mercury | 1,459 | 41,990 | 50,194 | 61,755 | 7.74 × 10⁻³ |
| Venus | 3,550 | 49,967 | 61,678 | 61,122.5 | 5.04 × 10⁻⁵ |
| Earth–Moon | 207,306 | 3,458,498 | 3,458,498 | 62,092.5 | 4.52 × 10⁻⁶ |
| Mars | 94,370 | 984,116 | 2,051,452 | 60,405 | 2.34 × 10⁻⁷ |
| Saturn | 19,449,190 | 363,190,895 | 363,190,895 | 62,092.5 | 1.37 × 10⁻¹¹ |
| Uranus | 4,303,699 | 102,232,717 | 104,062,657 | 60,415 | 3.89 × 10⁻¹¹ |
| Neptune | 4,622,429 | 50,309,789 | 51,520,009 | 60,677.5 | 3.85 × 10⁻¹¹ |

Saturn showed the largest separation. At year 170 its two position vectors subtended **14.05°** at the Sun. Saturn was **20,991,337 km closer** to the Sun in the full model. Most of the 363 million km gap therefore came from the difference in direction. The [playback generator](playback.py) calculates the angle from the cross and dot products and the signed radial difference from the two vector lengths.

Mercury had the largest numerical sensitivity. At year 10 its 856 km full-model residual is substantial beside its 1,459 km control separation. The latter describes a model comparison. The refinement threshold applies to the peak over the entire window and gives no pointwise accuracy guarantee.

---

Previous · [P02 · Binary stars](../P02-binary-stars/README.md)

Next · [P03 · Three-body problem](../P03-three-body/README.md)
