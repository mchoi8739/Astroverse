"""Launch P10 with Isaac Sim's python.bat. Use --check for deterministic physics checks."""
import argparse
import math
from pathlib import Path
import sys

from isaacsim import SimulationApp


def check(stage):
    from omni.physx import get_physx_interface, get_physx_simulation_interface
    from pxr import PhysxSchema, PhysicsSchemaTools, UsdGeom
    from rover import ROOT, CHASSIS, WHEELS, command, set_motors

    sim = get_physx_interface()
    reports = get_physx_simulation_interface()
    chassis = UsdGeom.Xformable(stage.GetPrimAtPath(CHASSIS))
    expected = {ROOT + "/" + name for name in WHEELS}
    for path in expected | {CHASSIS}:
        PhysxSchema.PhysxContactReportAPI.Apply(stage.GetPrimAtPath(path)).CreateThresholdAttr(0)
    step = 0

    def advance(keys, count, until_finish=False):
        nonlocal step
        set_motors(stage, command(keys))
        contacts = set()
        simultaneous = False
        for _ in range(count):
            sim.update_simulation(1 / 60, step / 60)
            sim.update_transformations(True, True, True, False)
            step += 1
            headers, _data = reports.get_contact_report()
            touching = set()
            for h in headers:
                if h.num_contact_data:
                    paths = {str(PhysicsSchemaTools.intToSdfPath(i)) for i in (h.actor0, h.actor1)}
                    if "/World/Pad" in paths:
                        touching.update(paths - {"/World/Pad"})
            contacts.update(touching)
            simultaneous |= touching == expected
            if until_finish and chassis.GetLocalTransformation().ExtractTranslation()[0] >= 10:
                break
        transform = chassis.GetLocalTransformation()
        x, y, z = transform.ExtractTranslation()
        front = transform.GetRow3(0)
        yaw = math.degrees(math.atan2(front[1], front[0]))
        print(f"P10 {step/60:5.2f}s {keys or 'hold'} xyz=({x:.4f},{y:.4f},{z:.4f}) "
              f"yaw={yaw:.2f} contacts={sorted(contacts)}", flush=True)
        return x, y, z, yaw, contacts, simultaneous

    sim.start_simulation()
    try:
        rest = advance("", 120)
        forward = advance("W", 300)
        coast = advance("W", 420, until_finish=True)
        brake = advance("", 150)
        stopped = advance("", 60)
        reverse = advance("S", 180)
        start_turn = advance("", 120)
        left = advance("A", 90)
        middle = advance("", 90)
        right = advance("D", 90)
        final = advance("", 120)
        def delta(a, b):
            return (a[3] - b[3] + 180) % 360 - 180

        tests = {
            "four-wheel contact": rest[5] and forward[5],
            "stable spawn": math.hypot(*rest[:2]) < 0.05 and abs(rest[2] - 0.42) < 0.025,
            "forward": 2 < forward[0] < 6 and abs(forward[1]) < 0.3,
            "finish": 10 <= coast[0] < 10.05 and 10 < brake[0] < 13 and abs(brake[1]) < 0.4,
            "brake": abs(stopped[0] - brake[0]) < 0.04,
            "reverse": reverse[0] < stopped[0] - 1,
            "left": delta(left, start_turn) > 5,
            "right": delta(right, middle) < -5,
            "clearance": all(s[2] > 0.37 and CHASSIS not in s[4] for s in
                             (rest, forward, coast, brake, stopped, reverse, start_turn, left, middle, right, final)),
        }
        failed = [key for key, ok in tests.items() if not ok]
        if failed:
            raise RuntimeError(f"P10 failed: {failed}")
        print("P10_PHYSICS_OK", flush=True)
    finally:
        sim.reset_simulation()


def main(app, headless):
    import omni.usd
    from pxr import PhysxSchema
    from rover import OUTPUT

    ctx = omni.usd.get_context()
    if not ctx.open_stage(str(OUTPUT)):
        raise RuntimeError(f"Unable to open {OUTPUT}")
    for _ in range(10):
        app.update()
    stage = ctx.get_stage()
    scene = PhysxSchema.PhysxSceneAPI.Apply(stage.GetPrimAtPath("/World/Physics"))
    scene.CreateTimeStepsPerSecondAttr(60)
    scene.CreateEnableGPUDynamicsAttr(False)
    scene.CreateBroadphaseTypeAttr("MBP")
    if headless:
        check(stage)
    else:
        from controls import drive
        drive(app, ctx, stage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    sys.argv = sys.argv[:1]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    app = SimulationApp({"headless": args.check, "width": 1280, "height": 720})
    try:
        main(app, args.check)
    except Exception:
        import traceback
        traceback.print_exc()
        app.close(wait_for_replicator=False, exit_code=1)
        raise
    else:
        app.close()
