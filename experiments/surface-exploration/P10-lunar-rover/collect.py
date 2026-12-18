"""Reproducible, contact-driven soil collection in Isaac Sim. No particle pose writes."""
from pathlib import Path
import argparse
import json
import sys

from isaacsim import SimulationApp

HZ = 120
# Seconds, final boom pitch, final absolute scoop pitch, wheel speed in deg/s.
STEPS = [
    ("SETTLE", 1.5, 0, 0, 0),
    ("BACK", 1.7, 0, 0, -17),
    ("STOP", .45, 0, 0, 0),
    ("LOWER", 6.2, -60, -7, 0),
    ("ALIGN", 3.0, -65.8, -7, 0),
    ("CUT", 5.0, -65.8, -7, 10.5),
    ("BRAKE", .45, -65.0, 1, 0),
    ("CURL", 1.55, -64.5, 22, 0),
    ("LIFT", 6.6, 0, 22, 0),
    ("TRANSFER", 10, 99, 22, 0),
    ("FOLD", 8.2, 180, 22, 0),
    ("HOLD", 1., 180, 22, 0),
    ("POUR", 4.4, 180, -62, 0),
    ("DRAIN", 2., 180, -62, 0),
    ("CLEAR", 4.7, 165, 8, 0),
    ("RETRACT", 5.5, 112, 8, 0),
    ("VERIFY", 3., 112, 8, 0),
]


def run(app, stage, gui):
    import omni.physx
    from pxr import PhysxSchema, PhysicsSchemaTools, UsdPhysics, UsdGeom
    from sr_drive import Rig, CUTOFF
    from sr_model import CHASSIS, BUCKET, BOOM, OUT
    from wrist_clearance import WristGuard
    from rover import set_motors
    from regolith import BIN_X, FLOOR, RIM, HALF, GRAINS, BIAS
    simulation = omni.physx.get_physx_interface()
    scene = PhysxSchema.PhysxSceneAPI.Apply(stage.GetPrimAtPath("/World/Physics"))
    scene.CreateTimeStepsPerSecondAttr(HZ)
    scene.CreateEnableGPUDynamicsAttr(False)
    scene.CreateBroadphaseTypeAttr("MBP")
    rig = Rig(stage, report_paths={BUCKET,BOOM})
    guard = WristGuard(stage)
    boom_id = PhysicsSchemaTools.sdfPathToInt(BOOM)
    hull_id = PhysicsSchemaTools.sdfPathToInt(CHASSIS)
    for p in stage.Traverse():
        if p.HasAPI(UsdPhysics.CollisionAPI):
            PhysxSchema.PhysxCollisionAPI.Apply(p).GetContactOffsetAttr().Set(.00065)
    parts = {}
    radii = {}
    for prim in stage.GetPrimAtPath(GRAINS).GetChildren():
        rock = prim.GetName().startswith("Rock")
        if not rock:
            radii[prim.GetName()] = UsdGeom.Sphere(prim).GetRadiusAttr().Get()
            PhysxSchema.PhysxRigidBodyAPI.Apply(prim).CreateAngularDampingAttr(24.)
        parts[prim.GetName()] = (prim.GetAttribute("xformOp:translate"),
                                 UsdPhysics.MassAPI(prim).GetMassAttr().Get(),
                                 UsdGeom.Xformable(prim) if rock else None)
    scoop_id = PhysicsSchemaTools.sdfPathToInt(BUCKET)
    touched, lifted, carried, delivered = set(), set(), set(), set()
    retained = set(parts)
    peak, tick = 0., 0
    prev_a = prev_p = 0.
    history = []
    if gui:
        from collect_view import View
        view = View(app)
    else:
        from regolith_replay import Take
        take = Take(stage,HZ/6)

    def masses(items):
        return tuple(round(1000*sum(parts[k][1] for k in items if k.startswith(t)),2)
                     for t in ("Soil","Rock"))

    def inspect():
        tin = rig.poses[CHASSIS].GetLocalTransformation().GetInverse()
        scoop = rig.poses[BUCKET].GetLocalTransformation().GetInverse()
        inside, captured = set(), set()
        for name, (location, _, rock) in parts.items():
            xyz = location.Get()
            u, v, w = scoop.Transform(xyz)
            if .031 < u < .10 and abs(v)<.054 and -.021 < w < .026:
                captured.add(name)
            if xyz[2] < .29:
                continue
            x, y, z = tin.Transform(xyz)
            if rock:
                # Half extents of the scaled, rotated chip in the chassis frame.
                rel = rock.GetLocalTransformation()*tin
                rx,ry,rz = [sum(abs(rel[i][j]) for i in range(3))/2 for j in range(3)]
            else:
                rx=ry=rz=radii[name]
            if (abs(x-BIN_X)+rx <= HALF+.0005 and abs(y)+ry <= HALF+.0005
                    and FLOOR-.0005 <= z+.42-rz and z+.42+rz <= RIM):
                inside.add(name)
        return captured, inside

    names = {PhysicsSchemaTools.sdfPathToInt(GRAINS+"/"+key): key for key in parts}
    simulation.start_simulation()
    try:
        for label, duration, goal_a, goal_p, speed in STEPS:
            count = round(duration*HZ)
            set_motors(stage, (speed, speed))
            for i in range(count):
                t = (i+1)/count
                a = prev_a+(goal_a-prev_a)*t
                pitch = prev_p+(goal_p-prev_p)*t
                rig.write(a, pitch-a+BIAS)
                simulation.update_simulation(1/HZ,tick/HZ)
                simulation.update_transformations(True,True,True,False)
                tick += 1
                guard.check(rig.poses[BUCKET].GetLocalTransformation() *
                            rig.poses[BOOM].GetLocalTransformation().GetInverse(),label)
                headers, data = rig.reports.get_contact_report()
                force = 0.
                for h in headers:
                    if h.num_contact_data and {h.actor0,h.actor1} == {boom_id,hull_id}:
                        raise RuntimeError(f"Boom hit hopper at {tick/HZ:.3f} s")
                    if not h.num_contact_data or scoop_id not in (h.actor0,h.actor1):
                        continue
                    other = int(h.actor1 if h.actor0 == scoop_id else h.actor0)
                    if other == boom_id:
                        raise RuntimeError(f"Boom contact with scoop at {tick/HZ:.3f} s")
                    if other == hull_id:
                        raise RuntimeError(f"Scoop hit rover or hopper at {tick/HZ:.3f} s")
                    if other in names:
                        touched.add(names[other])
                    start = h.contact_data_offset
                    force += sum(abs(data[j].impulse[2]) for j in range(start,start+h.num_contact_data))*HZ
                peak = max(peak,force)
                if force > CUTOFF:
                    raise RuntimeError(f"Tool overload at {label} {tick/HZ:.3f}s: {force:.2f} N, "
                                       f"tip={rig.pose()[3]}, touched={len(touched)}")
                if i%12==0 or i==count-1 or label=="VERIFY":
                    captured, inside = inspect()
                    if label=="LIFT":
                        lifted |= {k for k in captured & touched if parts[k][0].Get()[2] > .29}
                    if label=="TRANSFER":
                        carried |= captured & lifted
                    if label in ("FOLD","HOLD"):
                        delivered |= captured & carried
                    if label=="VERIFY":
                        retained &= inside
                if gui and tick%6==0:
                    view.draw(label,tick/HZ,rig.pose(),masses(captured),masses(inside & delivered),force)
                elif not gui and tick%6==0:
                    take.sample()
            prev_a,prev_p = goal_a,goal_p
            pos, actual, curl, tip = rig.pose()
            # Rig.pose unwraps negative angles for the original SR shoulder display.
            curl = curl-360 if curl>100 else curl
            history.append(dict(phase=label, time_s=tick/HZ, x_m=pos[0], shoulder_deg=actual,
                                relative_curl_deg=curl,
                                tip_z_m=tip[2], scoop_g=masses(captured), bin_g=masses(inside),
                                peak_N=peak, inside=sorted(inside)))
            print(f"RUN {label} t={tick/HZ:.2f} x={pos[0]:.3f} z={pos[2]:.3f} "
                  f"arm={actual:.1f} curl={curl:.1f} tip={tip[0]:.3f},{tip[2]:.3f} "
                  f"peak={peak:.2f} touched={len(touched)} cup={masses(captured)} "
                  f"bin={masses(inside)} traced={masses(inside & delivered)}",flush=True)
        final = delivered & retained
        summary = dict(seed=stage.GetRootLayer().customLayerData["seed"], hz=HZ,
                       count=len(parts), columns=["soil_g","rock_g"], phases=history,
                       wrist=guard.report(),
                       touched=sorted(touched), lifted=sorted(lifted), carried=sorted(carried),
                       over_bin=sorted(delivered), retained=sorted(retained), verified=sorted(final),
                       retained_g=masses(retained), verified_g=masses(final),
                       mass_kg={k: mass for k, (_, mass, _) in parts.items()})
        name = "Regolith-live.json" if gui else "Regolith-check.json"
        print("Wrist",summary["wrist"],flush=True)
        (OUT/name).write_text(json.dumps(summary,indent=2), encoding="utf-8")
        tin = rig.poses[CHASSIS].GetLocalTransformation().GetInverse()
        for key in sorted(delivered):
            x,y,z = tin.Transform(parts[key][0].Get())
            print(f"PART {key} {x:.3f} {y:.3f} {z+.42:.3f} {key in retained}",flush=True)
        print(f"RESULT soil/rock g={masses(final)} retained={sorted(final)}",flush=True)
        if not all(masses(final)):
            raise RuntimeError("No verified transfer of both material classes")
        if not gui:
            take.save(OUT/"Regolith-replay.usdc")
        print("REGOLITH_OK",flush=True)
        if gui:
            view.done(masses(final))
    finally:
        simulation.reset_simulation()


def main(app, gui):
    import omni.usd
    from sr_model import OUT
    ctx = omni.usd.get_context()
    path = OUT / ("Regolith.usda" if gui else "Regolith_check.usda")
    if not ctx.open_stage(str(path)):
        raise RuntimeError(str(path))
    for _ in range(6):
        app.update()
    stage = ctx.get_stage()
    stage.SetEditTarget(stage.GetSessionLayer())
    run(app,stage,gui)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    sys.argv = sys.argv[:1]
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    app = SimulationApp({"headless": args.check})
    try:
        main(app, not args.check)
    except Exception:
        import traceback
        traceback.print_exc()
        app.close(wait_for_replicator=False,exit_code=1)
        raise
    else:
        app.close()
