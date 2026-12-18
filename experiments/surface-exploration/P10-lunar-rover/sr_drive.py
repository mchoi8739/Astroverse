"""P10-SR physics validation and interactive deployment via Isaac Sim 6.2."""
import argparse
import math
from pathlib import Path
import sys

from isaacsim import SimulationApp

HZ = 120
CUTOFF = 15.0


def toward(value, goal, amount):
    return value + min(amount, max(-amount, goal-value))


class Rig:
    def __init__(self, stage, report_paths=None):
        from pxr import UsdGeom, UsdPhysics, PhysxSchema, PhysicsSchemaTools
        from omni.physx import get_physx_simulation_interface
        from sr_model import (CHASSIS, BOOM, BUCKET, SHOULDER_J, WRIST_J, ROOT, WHEELS,
                              WHEEL_SPEED, ORIGINS)
        self.stage = stage
        self.payload = float(stage.GetRootLayer().customLayerData["payloadKg"])
        self.chassis, self.boom, self.scoop = CHASSIS, BOOM, BUCKET
        self.wheels = {ROOT+"/"+name for name in WHEELS}
        self.paths = {PhysicsSchemaTools.sdfPathToInt(p): p for p in [*ORIGINS, "/World/Pad"]}
        self.reports = get_physx_simulation_interface()
        self.speed = WHEEL_SPEED
        self.poses = {}
        for path in ORIGINS:
            prim = stage.GetPrimAtPath(path)
            self.poses[path] = UsdGeom.Xformable(prim)
            if report_paths is None or path in report_paths:
                PhysxSchema.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0)
            api = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
            api.CreateSolverPositionIterationCountAttr(24)
            api.CreateSolverVelocityIterationCountAttr(4)
            api.CreateSleepThresholdAttr(0.)
        for prim in stage.Traverse():
            if prim.HasAPI(UsdPhysics.CollisionAPI):
                PhysxSchema.PhysxCollisionAPI.Apply(prim).CreateContactOffsetAttr(.002)
        self.targets = [UsdPhysics.DriveAPI.Get(stage.GetPrimAtPath(p), "angular")
                        .GetTargetPositionAttr() for p in (SHOULDER_J, WRIST_J)]
        self.reset()

    def reset(self):
        self.a = self.b = self.peak = self.force = 0.
        self.trip = False
        self.drive = None
        self.touching = set()
        self.support = {}
        self.write(0, 0)
        self.wasd(set())

    def pose(self):
        from pxr import Gf
        base, link, tool = [self.poses[p].GetLocalTransformation()
                            for p in (self.chassis, self.boom, self.scoop)]
        def pitch(relative):
            x = relative.GetRow3(0)
            deg = math.degrees(math.atan2(x[2], x[0]))
            return deg+360 if deg < -120 else deg
        return (base.ExtractTranslation(), pitch(link*base.GetInverse()),
                pitch(tool*link.GetInverse()), tool.Transform(Gf.Vec3d(.1, 0, 0)))

    def write(self, a, b):
        self.a, self.b = a, b
        self.targets[0].Set(60-a)
        self.targets[1].Set(-b)

    def move(self, a, b, dt):
        if self.trip:
            a, b = -52, 0
        # Reduce final approach speed for contact on a rigid surface.
        rate = 1.0 if self.a < -60 and a < self.a else 10.
        self.write(toward(self.a, a, rate*dt), toward(self.b, b, 20*dt))

    def wasd(self, held):
        from rover import command, set_motors
        mixed = command(held) if self.a >= -43 and not self.trip else (0, 0)
        pair = tuple(max(-1, min(1, v/250))*self.speed for v in mixed)
        if pair != self.drive:
            set_motors(self.stage, pair)
            self.drive = pair
            print(f"SR motors {pair}", flush=True)

    def contacts(self, dt):
        headers, data = self.reports.get_contact_report()
        self.touching = set()
        self.support = {}
        for h in headers:
            if not h.num_contact_data:
                continue
            actor = [self.paths.get(int(i)) for i in (h.actor0, h.actor1)]
            if "/World/Pad" not in actor:
                continue
            path = actor[1-actor.index("/World/Pad")]
            self.touching.add(path)
            start = h.contact_data_offset
            impulse = sum(abs(data[j].impulse[2]) for j in range(start, start+h.num_contact_data))
            self.support[path] = self.support.get(path, 0.) + impulse/dt
        self.force = self.support.get(self.scoop, 0.)
        self.peak = max(self.peak, self.force)
        if self.force >= CUTOFF:
            self.trip = True


def validate(rig):
    from omni.physx import get_physx_interface
    from stability import State, balance, properties, Case
    from sr_model import DESIGN, ROOT, WHEELS
    sim = get_physx_interface()
    tick = 0
    all_down = False
    touch = False
    lost = 0
    failures = []
    ordered = [ROOT+"/"+name for name in WHEELS]
    def wheel_loads():
        return [rig.support.get(p, 0.) for p in ordered]

    def run(label, secs, a, b=0, keys=""):
        nonlocal tick, all_down, touch, lost
        loads = []
        rig.wasd(keys)
        for _ in range(round(secs*HZ)):
            rig.move(a, b, 1/HZ)
            sim.update_simulation(1/HZ, tick/HZ)
            sim.update_transformations(True, True, True, False)
            tick += 1
            tripped = rig.trip
            rig.contacts(1/HZ)
            if rig.trip and not tripped:
                print(f"SR cutoff t={tick/HZ:.3f} force={rig.force:.3f} "
                      f"FL FR RL RR={[round(x,3) for x in wheel_loads()]}", flush=True)
            if rig.wheels <= rig.touching:
                all_down = True
            elif tick > HZ:
                lost += 1
            if rig.scoop in rig.touching and rig.force > .01:
                touch = True
            if rig.chassis in rig.touching or rig.boom in rig.touching:
                raise RuntimeError("Unintended chassis or boom contact")
            if label == "park" and tick > HZ:
                loads.append(wheel_loads())
        pos, pitch, curl, tip = rig.pose()
        print(f"SR {label} t={tick/HZ:.2f} xyz={tuple(round(v,4) for v in pos)} "
              f"pitch={pitch:.3f} curl={curl:.3f} tip={tuple(round(v,4) for v in tip)} "
              f"force={rig.force:.2f} peak={rig.peak:.2f} trip={rig.trip} lost={lost}", flush=True)
        if loads:
            state = State(0, (rig.payload/3,)*3)
            expected, _, _, corners = balance(*properties(DESIGN,state)[:2], Case("park",state))
            measured = [sum(values)/len(values) for values in zip(*loads)]
            print(f"SR normal={sum(measured):.3f} expected={expected:.3f} "
                  f"FL FR RL RR={[round(x,3) for x in measured]}", flush=True)
            # Axle sums follow moment balance. The split within each axle is
            # sensitive to contact compliance and is intentionally not prescribed.
            if (abs(sum(measured)-expected) > .05*expected or
                    abs(sum(measured[:2])-sum(corners[:2])) > 1.0):
                failures.append("load")
        if abs(pos[2]-.42) > .025:
            failures.append(label+" clearance")
        if label != "contact" and (abs(pitch-a) > 2 or abs(curl-b) > 2):
            failures.append(label+" pose")
        return pos, tip

    sim.start_simulation()
    try:
        run("park", 2, 0)
        run("raised", 10, 90)
        run("fold", 10, 180)
        _, lip = run("pour", 5.5, 180, 90)
        body = rig.poses[rig.chassis].GetLocalTransformation()
        local_lip = body.GetInverse().Transform(lip)
        if math.hypot(local_lip[0]+.04, local_lip[1]) > .04 or local_lip[2]+.42 < .52:
            failures.append("bin alignment")
        run("stow", 5.5, 180)
        p0, _ = run("before", 1, 180)
        p1, _ = run("forward", 6, 180, keys="W")
        p2, _ = run("brake", 2, 180)
        if not (1.05 < p1[0]-p0[0] < 1.25 and abs(p2[0]-p1[0]) < .18):
            failures.append("drive")
        run("extend", 19, 0)
        run("approach", 7, -60)
        run("contact", 9, -66)
        if not touch or not all_down or lost:
            failures.append("contact")
        if not rig.trip or rig.peak >= 20:
            failures.append("cutoff")
        if rig.trip:
            _, restored = run("withdraw", 2, -52)
            if restored[2] < .06 or rig.force > .1:
                failures.append("withdraw")
            rig.trip = False
        run("recover", 8, 0)
        if failures:
            raise RuntimeError(f"SR failed {failures}")
        print("SR_PHYSICS_OK", flush=True)
    finally:
        sim.reset_simulation()


def main(app, check):
    import omni.usd
    from pxr import PhysxSchema
    from sr_model import OUT
    ctx = omni.usd.get_context()
    path = OUT / ("P10_SR_check.usda" if check else "P10_SR.usda")
    if not ctx.open_stage(str(path)):
        raise RuntimeError(f"Unable to open {path}")
    for _ in range(10):
        app.update()
    stage = ctx.get_stage()
    stage.SetEditTarget(stage.GetSessionLayer())
    scene = PhysxSchema.PhysxSceneAPI.Apply(stage.GetPrimAtPath("/World/Physics"))
    scene.CreateTimeStepsPerSecondAttr(HZ)
    scene.CreateEnableGPUDynamicsAttr(False)
    scene.CreateBroadphaseTypeAttr("MBP")
    rig = Rig(stage)
    if check:
        validate(rig)
    else:
        from sr_ui import interactive
        interactive(app, ctx, rig)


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
