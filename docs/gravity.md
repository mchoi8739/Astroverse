# Experiment 01 · A four-metre drop

[Launch instructions](setup.md) · [First measurements](log/2026-12-17.md) · [Generator](../gravity.py) · [Viewer](../viewer.py) · [Tests](../test_gravity.py)

**Pause at frame 60.** After one second the sphere on the left has landed on Earth. The bottom of the middle sphere is still 2.145 m above the surface of Mars. On the right, the lunar sphere has 3.19 m left to fall.

## How the scenes run

```text
launch.cmd
  ├─ .venv / gravity.py
  │    ├─ Warp kernel → position samples → out/Comparison.usda
  │    └─ OpenUSD → initial state and physics properties → out/Moon.usda
  └─ Isaac Sim / python.bat viewer.py
       ├─ Kit → USD Stage → Overview camera → RTX viewport
       ├─ Comparison → Timeline loops the recorded positions
       └─ Moon → PhysX computes motion and contact at each step
```

| Feature | Comparison | Moon |
| --- | --- | --- |
| Position | Analytical solution sampled with Warp | PhysX evolves the initial state |
| Contact | Clamp clearance to zero | Rigid body collides with the pad |
| Time navigation | Select a recorded frame | Recompute the physical state |
| Change gravity | Edit `BODIES` and regenerate | Stop, edit Gravity Magnitude on `/World/Physics` and press Play |

## Analytical solution and GPU sampling

The sphere has radius $r=0.18$ m. Its **underside** starts at $h_0=4$ m above the pad, so its centre starts at 4.18 m. It begins at rest in uniform gravity without air resistance. In the comparison scene the sphere stops at contact. Clearance, centre height and time of impact are given by

$$
h(t)=\max(0,h_0-\tfrac12gt^2),\qquad z(t)=h(t)+r,\qquad
t_{\mathrm{impact}}=\sqrt{2h_0/g}.
$$

| Body | g (m/s²) | Analytical impact (s) | First grounded frame | Frame time (s) |
| --- | ---: | ---: | ---: | ---: |
| Earth | 9.81 | 0.9030 | 55 | 0.9167 |
| Mars | 3.71 | 1.4684 | 89 | 1.4833 |
| Moon | 1.62 | 2.2222 | 134 | 2.2333 |

Frames 0 through 180 provide 181 samples per body, spaced 1/60 s apart. Multiply the analytical time by 60 and round up to obtain the first grounded frame. The delay in each case is less than one frame.

In [gravity.py](../gravity.py), each thread of `fall` handles one body at one time. `wp.launch` computes 3 × 181 values and `result.numpy()` returns them to the CPU. The default device falls back to CPU when CUDA is unavailable. This small problem exercises the CUDA path. We did not measure a speedup.

```python
@wp.kernel
def fall(g: wp.array(dtype=float), height: float, fps: float,
         clearance: wp.array2d(dtype=float)):
    i, frame = wp.tid()
    t = float(frame) / fps
    clearance[i, frame] = wp.max(0.0, height - 0.5 * g[i] * t * t)
```

The uniform field approximates gravity near a surface. A binary star or cluster model would need to update acceleration from relative positions and masses and integrate the motion over time.

## Read the OpenUSD scene

The Stage represents the entire scene. A Prim is a scene element addressed by a path. Select one in the Stage panel and inspect its attributes in Property. The `.usda` format is human-readable text.

```text
/World
├─ Sky, Sun       Dome light and distant light
├─ Overview       Camera
├─ Pad            Landing surface
├─ Earth, Mars    Comparison only
├─ Moon           Both scenes
└─ Physics        Authored by the generator for the live Moon scene
```

Kit may add other prims at runtime. Z points up and one scene unit represents one metre. Compare `xformOp:translate` on `/World/Moon` across the two scenes to see where the position data comes from.

```python
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
ball = UsdGeom.Sphere.Define(stage, "/World/Moon")
ball.CreateRadiusAttr(0.18)
ball.CreateDisplayColorAttr([(0.86, 0.9, 1.0)])
```

For the comparison, `move = ball.AddTranslateOp()` creates a transform operation. The generator writes each sample with `move.Set((x, 0, float(z) + RADIUS), frame)`. Here the local variable `z` holds clearance. Adding the radius gives the centre height. The call to `stage.GetRootLayer().Export(str(path))` saves the result.

For live physics, the generator places the centre at (0, 0, 4.18) and authors these properties.

```python
physics = UsdPhysics.Scene.Define(stage, "/World/Physics")
physics.CreateGravityDirectionAttr((0, 0, -1))
physics.CreateGravityMagnitudeAttr(1.62)
UsdPhysics.CollisionAPI.Apply(base.GetPrim())
UsdPhysics.CollisionAPI.Apply(ball.GetPrim())
UsdPhysics.RigidBodyAPI.Apply(ball.GetPrim())
UsdPhysics.MassAPI.Apply(ball.GetPrim()).CreateMassAttr(1.0)
```

The pad is a static collider and the sphere is a 1 kg dynamic rigid body. Save a copy before experimenting with gravity. The automated check assumes the original lunar conditions.

## Isaac Sim and Kit execution

[launch.cmd](../launch.cmd) changes to the project root, runs the generator and passes control to [viewer.py](../viewer.py) through Isaac Sim's Python. The viewer removes its own arguments from `sys.argv` after parsing so Kit does not interpret them again.

| Call | Role |
| --- | --- |
| `SimulationApp({"headless": args.check})` | Initialize Kit and hide the window during checks |
| `omni.usd.get_context().open_stage(str(path))` | Load the scene before checking the camera after initial updates |
| `get_active_viewport()` | Retrieve the viewport through `omni.kit.viewport.utility` and set the camera to `/World/Overview` |
| `omni.timeline.get_timeline_interface()` | Call `set_looping(True)` and `play()` for Comparison |
| `while app.is_running()` | Call `app.update()` while the GUI is open |
| `omni.physx.get_physx_interface()` | Step physics directly in the headless lunar check |
| `app.close()` | Release Kit resources at shutdown |

The project uses Warp, CUDA, OpenUSD, Kit, PhysX, RTX and Timeline. We have yet to build experiments with custom Kit UI, Isaac Lab, Replicator, ROS 2 or Nucleus.

## Verification and error analysis

```powershell
.\.venv\Scripts\python.exe gravity.py --device cuda:0
.\.venv\Scripts\python.exe -m unittest -v
C:\isaacsim\python.bat viewer.py --check
```

1. **GPU selection.** Specify `cuda:0` to rule out a CPU fallback. Compare the first grounded times with the table above.
2. **Numerical check.** `test_positions` compares CPU and available CUDA results with the NumPy solution using `np.testing.assert_allclose` with `atol=1e-6` and its default relative tolerance.
3. **File check.** `test_stages` writes both scenes to a temporary directory and reopens them. It checks lunar gravity and rigid body properties, 181 samples per sphere and a final centre height of 0.18 m.
4. **Dynamics check.** `viewer.py --check` advances PhysX by 150 steps of 1/60 s and updates transforms. Both measured centre heights must be within 0.08 m of the expected values.

```text
Moon step 60: z=3.3565 m
Moon step 150: z=0.1800 m
ASTROVERSE_PHYSICS_OK
```

The analytical centre height at one second is 3.3700 m. The measured value was 0.0135 m lower. To estimate the effect of discretization, consider semi-implicit Euler integration with velocity updated first. Before contact, the height after $n$ steps under constant gravity satisfies

$$
z_n=z_0-\frac{g\Delta t^2}{2}n(n+1),\qquad
z(n\Delta t)-z_n=\frac{g t \Delta t}{2}.
$$

At $t=1$ s the difference is $1.62/(2\times60)=0.0135$ m. The figures agree, but we did not verify the internal integration method or establish the cause. A follow-up could halve the time step and compare errors at the same physical time. At 2.5 s the sphere was resting on the pad with its centre one radius above the surface.

Both headless checks passed and then logged `Unexpected reference count of 2 for UsdStage` at shutdown. Stage cleanup and the effect of repeated runs remain open questions. In the GUI we visually confirmed all three spheres, the Overview camera and active playback in the comparison scene.
