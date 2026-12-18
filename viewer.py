"""Open a generated stage with the Isaac Sim workstation Python runtime."""
import argparse
import sys
from pathlib import Path

from isaacsim import SimulationApp

parser = argparse.ArgumentParser()
parser.add_argument("stage", choices=["Moon", "Comparison"], default="Moon", nargs="?")
parser.add_argument("--check", action="store_true", help="Run the Moon physics test headlessly")
args = parser.parse_args()
sys.argv = sys.argv[:1]  # Keep viewer arguments out of the Kit command line.
if args.check and args.stage != "Moon":
    parser.error("--check uses the dynamic Moon scene")
path = Path(__file__).resolve().parent / "out" / (args.stage + ".usda")
if not path.exists():
    parser.error("Run gravity.py first")

app = SimulationApp({"headless": args.check})
try:
    import omni.usd
    from pxr import UsdGeom

    context = omni.usd.get_context()
    if not context.open_stage(str(path)):
        raise RuntimeError(f"Could not open {path}")
    for _ in range(10):
        app.update()
    if not context.get_stage().GetPrimAtPath("/World/Overview"):
        raise RuntimeError("Camera not found")

    if args.check:
        import omni.physx

        sim = omni.physx.get_physx_interface()
        ball = UsdGeom.Xformable(context.get_stage().GetPrimAtPath("/World/Moon"))
        sim.start_simulation()
        try:
            for step in range(150):
                sim.update_simulation(1.0 / 60, step / 60)
                sim.update_transformations(True, True, True, False)
                if step in (59, 149):
                    z = ball.GetLocalTransformation().ExtractTranslation()[2]
                    expected = 3.37 if step == 59 else 0.18
                    print(f"Moon step {step + 1}: z={z:.4f} m", flush=True)
                    if abs(z - expected) > 0.08:
                        raise RuntimeError(f"Unexpected position, expected {expected} m")
        finally:
            sim.reset_simulation()
            del ball
        print("ASTROVERSE_PHYSICS_OK", flush=True)
    else:
        from omni.kit.viewport.utility import get_active_viewport

        view = get_active_viewport()
        if view:
            view.camera_path = "/World/Overview"
        if args.stage == "Comparison":
            import omni.timeline

            timeline = omni.timeline.get_timeline_interface()
            timeline.set_looping(True)
            timeline.play()
        while app.is_running():
            app.update()
finally:
    app.close()
