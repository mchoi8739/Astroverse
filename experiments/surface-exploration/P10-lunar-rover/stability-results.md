# P10-SR · Placement results

[Methods and assumptions](stability.md) · [Implementation](stability.py)

Evaluated 27,756 layouts against 480 states each. All positions are in the rover frame. Coordinates below use millimetres.

| Layout | Battery X, Y, Z | Tray X, Y, Z | Worst moment (N·m) | Lightest corner (N) | Upward tip force (N) |
| --- | --- | --- | ---: | ---: | ---: |
| Reference | -300.0, 0.0, 450.0 | 20, 0, 445 | 3.123 | 1.715 | 22.35 |
| Selected | 390.0, -100.0, 380.0 | 40, 0, 445 | 5.538 | 3.284 | 24.18 |

Worst restoring moment improved by 77.3%. At first cut, the theoretical vertical thresholds are 24.18 N upward and 43.82 N downward. The upward threshold divided by 1.5 is 16.12 N.

## Centres of mass and locked-body tipping angles

Angles refer to a static incline with no braking or tool force, even for the cut posture. They exclude slip, tool interference and surface deformation.

| Pose | kg | X, Y, Z (mm) | Nose down | Nose up | Left down | Right down |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Empty / parked | 39.227 | 44.0, -0.4, 394.7 | 43.61° | 49.62° | 54.36° | 54.32° |
| First site / 250 g | 39.477 | 43.5, -0.4, 394.8 | 43.64° | 49.57° | 54.35° | 54.30° |
| Two sites / 500 g | 39.727 | 43.7, 0.0, 395.0 | 43.61° | 49.57° | 54.31° | 54.31° |
| Goal / 750 g | 39.977 | 43.9, -0.4, 395.2 | 43.58° | 49.57° | 54.32° | 54.28° |
| Full / 1 kg | 40.227 | 43.9, -0.4, 395.6 | 43.55° | 49.54° | 54.29° | 54.25° |
| Raised / last scoop | 40.144 | 75.9, -0.4, 429.4 | 38.71° | 49.11° | 52.04° | 52.00° |
| Extended / last scoop | 40.144 | 108.3, -0.4, 397.1 | 38.14° | 53.07° | 54.19° | 54.15° |
| Cut / no load | 39.227 | 84.6, -0.4, 368.8 | 42.29° | 53.84° | 56.18° | 56.14° |

## Reactions and limiting edge

Wheel loads in N assume equal vertical stiffness. CoP coordinates are in mm. The last two columns show the minimum signed edge moment in N·m for each layout.

| Case | FL | FR | RL | RR | CoP X, Y | Selected edge | Reference | Selected |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: |
| Empty / parked | 17.54 | 17.56 | 14.21 | 14.24 | 44.0, -0.4 | front | 26.310 | 23.895 |
| First site / 250 g | 17.63 | 17.66 | 14.32 | 14.35 | 43.5, -0.4 | front | 26.504 | 24.081 |
| Two sites / 500 g | 17.76 | 17.76 | 14.42 | 14.42 | 43.7, 0.0 | front | 26.650 | 24.219 |
| Goal / 750 g | 17.87 | 17.90 | 14.49 | 14.51 | 43.9, -0.4 | front | 26.796 | 24.356 |
| Full / 1 kg | 17.98 | 18.01 | 14.58 | 14.60 | 43.9, -0.4 | front | 26.958 | 24.510 |
| Full / uphill start | 14.48 | 14.50 | 17.59 | 17.61 | -40.7, -0.4 | rear | 21.879 | 24.340 |
| Full / downhill brake | 20.94 | 20.97 | 11.12 | 11.15 | 128.5, -0.4 | front | 21.066 | 18.706 |
| Full / left downhill | 19.74 | 15.70 | 16.39 | 12.35 | 43.9, 69.3 | front | 26.548 | 24.138 |
| Raised / last scoop | 19.18 | 19.21 | 13.31 | 13.33 | 75.9, -0.4 | front | 24.815 | 22.378 |
| Extended / last scoop | 20.44 | 20.46 | 12.06 | 12.08 | 108.3, -0.4 | front | 22.711 | 20.274 |
| Cut / no load | 19.07 | 19.10 | 12.67 | 12.70 | 84.6, -0.4 | front | 23.730 | 21.314 |
| Cut / upward 20 N | 3.28 | 3.31 | 18.46 | 18.49 | -292.8, -0.6 | rear | 3.123 | 5.538 |
| Cut / downward 20 N | 34.86 | 34.89 | 6.88 | 6.91 | 281.3, -0.3 | front | 14.002 | 11.587 |

## Sensitivity to the tool load

Excluding all upward tool loads changes the optimal placement. The same grid then selects battery (-390.0, -160.0, 380.0) mm and tray X = -140 mm. Its limiting moment is 14.48 N·m in that narrower set. Its empty upward tipping threshold is 21.85 N.

Signed values below zero indicate a violated support assumption. Do not interpret them as physical tensile ground reactions.

| Upward force (N) | Rear-edge moment (N·m) | Minimum corner estimate (N) |
| ---: | ---: | ---: |
| 0 | 32.066 | 12.675 |
| 15 | 12.170 | 7.232 |
| 20 | 5.538 | 3.284 |
| 24 | 0.233 | 0.126 |
| 25 | -1.094 | -0.664 |
| 30 | -7.726 | -4.611 |

## Inertia tensors at the instantaneous centre of mass

Rows and columns follow X, Y, Z in kg·m². Principal moments are in ascending order.

### Empty / parked

```text
[[ 5.52806  0.15859 -0.28978]
 [ 0.15859  6.20616 -0.04911]
 [-0.28978 -0.04911  9.47480]]
```

Principal moments are 5.47420, 6.23774, 9.49708 kg·m².

### First site / 250 g

```text
[[ 5.52843  0.15859 -0.28913]
 [ 0.15859  6.20829 -0.04911]
 [-0.28913 -0.04911  9.47676]]
```

Principal moments are 5.47474, 6.23980, 9.49893 kg·m².

### Two sites / 500 g

```text
[[ 5.53001  0.15796 -0.28941]
 [ 0.15796  6.20900 -0.04965]
 [-0.28941 -0.04965  9.47849]]
```

Principal moments are 5.47652, 6.24025, 9.50073 kg·m².

### Goal / 750 g

```text
[[ 5.53157  0.15859 -0.28969]
 [ 0.15859  6.20969 -0.04912]
 [-0.28969 -0.04912  9.48021]]
```

Principal moments are 5.47774, 6.24127, 9.50247 kg·m².

### Full / 1 kg

```text
[[ 5.53332  0.15859 -0.28963]
 [ 0.15859  6.21144 -0.04913]
 [-0.28963 -0.04913  9.48202]]
```

Principal moments are 5.47949, 6.24302, 9.50426 kg·m².

### Raised / last scoop

```text
[[ 7.08507  0.15497 -1.31404]
 [ 0.15497  8.30648 -0.05277]
 [-1.31404 -0.05277 10.02512]]
```

Principal moments are 6.57420, 8.31073, 10.53173 kg·m².

### Extended / last scoop

```text
[[ 5.55285  0.15135 -1.01375]
 [ 0.15135  8.90705 -0.04915]
 [-1.01375 -0.04915 12.15790]]
```

Principal moments are 5.39499, 8.91134, 12.31148 kg·m².

### Cut / no load

```text
[[ 5.50688  0.15353  0.04113]
 [ 0.15353  7.27494 -0.04588]
 [ 0.04113 -0.04588 10.56475]]
```

Principal moments are 5.49325, 7.28763, 10.56569 kg·m².
