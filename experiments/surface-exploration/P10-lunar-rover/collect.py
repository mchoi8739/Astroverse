"""Reproducible, contact-driven soil collection in Isaac Sim. No particle pose writes."""
from pathlib import Path
import argparse
import json
import sys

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


def run(app, stage, gui, trial=None, held_open=False, disable=None, survey=None):
    import omni.physx
    from pxr import PhysxSchema, PhysicsSchemaTools, UsdPhysics, UsdGeom
    from sr_drive import Rig, CUTOFF
    from sr_model import CHASSIS, BUCKET, BOOM, OUT
    from wrist_clearance import WristGuard
    from rover import set_motors
    from regolith import BIN_X, FLOOR, RIM, HALF, GRAINS, BIAS
    from scoop_tools import captures, GATE, SLIDE, ANCHOR, STROKE, shutter_target
    tool = trial.name if trial else "original"
    controller = getattr(survey,"controller",None)
    observe = getattr(survey,"observe",None)
    station = getattr(survey,"program",None)
    output = trial or OUT
    relief = bool(trial and stage.GetRootLayer().customLayerData.get("shallowCut", False))
    if controller and (tool!="talon" or relief or held_open or disable):
        raise ValueError("Only standard Talon can use adaptive control")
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
    tools = {scoop_id}
    slide = None
    active = None
    if stage.GetRootLayer().customLayerData.get("activeTool"):
        from finger_control import FingerControl
        active = FingerControl(stage,tool)
        tools.update(active.ids)
    if tool == "gate":
        door = stage.GetPrimAtPath(GATE)
        PhysxSchema.PhysxContactReportAPI.Apply(door).CreateThresholdAttr(0)
        door_api = PhysxSchema.PhysxRigidBodyAPI.Apply(door)
        door_api.CreateSolverPositionIterationCountAttr(24)
        door_api.CreateSolverVelocityIterationCountAttr(4)
        door_api.CreateSleepThresholdAttr(0.)
        tools.add(PhysicsSchemaTools.sdfPathToInt(GATE))
        slide = UsdPhysics.DriveAPI.Get(stage.GetPrimAtPath(SLIDE), "linear").GetTargetPositionAttr()
        shutter = UsdGeom.Xformable(door)
    touched, lifted, carried, delivered = set(), set(), set(), set()
    retained = set(parts)
    peak, tick = 0., 0
    prev_a = prev_p = 0.
    history = []
    if survey:
        survey.bind(simulation,rig,active,parts,radii)
    elif gui:
        from collect_view import View
        view = View(app)
    else:
        from regolith_replay import Take
        take = Take(stage,HZ/6)

    def masses(items):
        return tuple(round(1000*sum(parts[k][1] for k in items if k.startswith(t)),2)
                     for t in ("Soil","Rock"))

    def inspect():
        if survey:
            return survey.inspect(touched)
        tin = rig.poses[CHASSIS].GetLocalTransformation().GetInverse()
        scoop = rig.poses[BUCKET].GetLocalTransformation().GetInverse()
        inside, captured = set(), set()
        for name, (location, _, rock) in parts.items():
            xyz = location.Get()
            u, v, w = scoop.Transform(xyz)
            if captures(tool, u, v, w):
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
        for label, duration, goal_a, goal_p, speed in (station() if station else STEPS):
            if station and label=="DEPLOY":
                guard = WristGuard(stage)
                retained = set(parts)
                lifted.clear()
                carried.clear()
                delivered.clear()
            if relief and label in ("ALIGN", "CUT"):
                goal_a = -64.8
            if relief and label == "BRAKE":
                goal_a = -64.5
            count = round(duration*HZ)
            set_motors(stage, (speed, speed))
            for i in range(count):
                t = (i+1)/count
                if station:
                    survey.actuate(label,t)
                a = prev_a+(goal_a-prev_a)*t
                pitch = prev_p+(goal_p-prev_p)*t
                if controller:
                    a,jaw = controller.command(label,t,a)
                rig.write(a, pitch-a+BIAS)
                if slide is not None:
                    slide.Set(shutter_target(label,t))
                if controller:
                    active.goal = jaw
                    active.targets[0].Set(active.links[0].target(jaw))
                elif active and not held_open:
                    active.command(label,t,disable)
                simulation.update_simulation(1/HZ,tick/HZ)
                if survey:
                    simulation.update_transformations(False,False,False,False)
                    survey.sample(a,pitch,speed)
                else:
                    simulation.update_transformations(True,True,True,False)
                tick += 1
                guard.check(rig.poses[BUCKET].GetLocalTransformation() *
                            rig.poses[BOOM].GetLocalTransformation().GetInverse(),label)
                if active:
                    active.measure(label)
                if slide is not None:
                    frame = rig.poses[BUCKET].GetLocalTransformation().GetInverse()
                    offset = (shutter.GetLocalTransformation()*frame).ExtractTranslation()-ANCHOR
                    travel = -offset[2]
                    if max(abs(offset[0]),abs(offset[1])) > .001 or not -.001 < travel < STROKE+.001:
                        raise RuntimeError(f"Shutter left its guides at step {tick}")
                headers, data = rig.reports.get_contact_report()
                force = 0.
                for h in headers:
                    if h.num_contact_data and {h.actor0,h.actor1} == {boom_id,hull_id}:
                        raise RuntimeError(f"Boom hit hopper at {tick/HZ:.3f} s")
                    if not h.num_contact_data or (h.actor0 not in tools and h.actor1 not in tools):
                        continue
                    other = int(h.actor1 if h.actor0 in tools else h.actor0)
                    if other in tools:
                        raise RuntimeError(f"Tool self-contact at {label} step {tick}")
                    if other == boom_id:
                        raise RuntimeError(f"Boom contact with scoop at {tick/HZ:.3f} s")
                    if other == hull_id:
                        raise RuntimeError(f"Scoop hit rover or hopper at {tick/HZ:.3f} s")
                    if other in names:
                        touched.add(names[other])
                    start = h.contact_data_offset
                    force += sum(abs(data[j].impulse[2]) for j in range(start,start+h.num_contact_data))*HZ
                peak = max(peak,force)
                if observe:
                    observe(label,tick,force)
                if station and force>CUTOFF and label in ("CUT","BRAKE","CURL"):
                    set_motors(stage,(0.,0.))
                    survey.interrupt(label,force,tick)
                    break
                if force > CUTOFF and not (station and label=="WITHDRAW"):
                    if survey:
                        survey.finish("overload",peak,label)
                        return
                    raise RuntimeError(f"Tool overload at {label} {tick/HZ:.3f}s: {force:.2f} N, "
                                       f"tip={rig.pose()[3]}, touched={len(touched)}")
                # The survey inspects touched IDs at the same scoring ticks as a full take.
                # Outside the trace phases only the final diagnostic sample is needed.
                if survey and label not in ("LIFT","TRANSFER","FOLD","HOLD","VERIFY") and i!=count-1:
                    continue
                if i%12==0 or i==count-1 or label=="VERIFY":
                    captured, inside = inspect()
                    if label=="LIFT":
                        lifted |= {k for k in captured & touched if
                                   (survey.heights[k] if survey else parts[k][0].Get()[2]) > .29}
                    if label=="TRANSFER":
                        carried |= captured & lifted
                    if label in ("FOLD","HOLD"):
                        delivered |= captured & carried
                    if label=="VERIFY":
                        retained &= inside
                if gui and tick%6==0:
                    view.draw(label,tick/HZ,rig.pose(),masses(captured),masses(inside & delivered),force)
                elif not gui and not survey and tick%6==0:
                    take.sample()
            if station and survey.tripped and label!="WITHDRAW":
                prev_a,prev_p = a,pitch
                continue
            prev_a,prev_p = goal_a,goal_p
            if station and label=="VERIFY":
                survey.checkpoint(guard.report(),delivered,retained,tick)
            pos, actual, curl, tip = rig.pose()
            # Rig.pose unwraps negative angles for the original SR shoulder display.
            curl = curl-360 if curl>100 else curl
            history.append(dict(phase=label, time_s=tick/HZ, x_m=pos[0], shoulder_deg=actual,
                                relative_curl_deg=curl,
                                tip_z_m=tip[2], scoop_g=masses(captured), bin_g=masses(inside),
                                peak_N=peak, inside=sorted(inside)))
            if trial:
                history[-1]["in_scoop"] = sorted(captured)
                if active:
                    history[-1].update(active.snapshot())
                if slide is not None:
                    history[-1]["shutter_travel_mm"] = travel*1000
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
        if trial:
            summary["tool"] = tool
            if active:
                summary["held_open"] = held_open
                if tool=="hybrid":
                    summary["disable"] = disable
                summary["mechanism"] = active.report()
            summary["shallow_cut"] = relief
            summary["both_materials"] = all(masses(final))
        if survey:
            survey.finish("complete",peak,label,summary)
            return
        (output/name).write_text(json.dumps(summary,indent=2), encoding="utf-8")
        tin = rig.poses[CHASSIS].GetLocalTransformation().GetInverse()
        for key in sorted(delivered):
            x,y,z = tin.Transform(parts[key][0].Get())
            print(f"PART {key} {x:.3f} {y:.3f} {z+.42:.3f} {key in retained}",flush=True)
        print(f"RESULT soil/rock g={masses(final)} retained={sorted(final)}",flush=True)
        if not trial and not all(masses(final)):
            raise RuntimeError("No verified transfer of both material classes")
        if not gui:
            take.save(output/"Regolith-replay.usdc")
        print("TRIAL_COMPLETE" if trial else "REGOLITH_OK",flush=True)
        if gui:
            view.done(masses(final))
    finally:
        simulation.reset_simulation()


def main(app, gui, trial=None, held_open=False, disable=None, survey=None):
    import omni.usd
    from sr_model import OUT
    ctx = omni.usd.get_context()
    path = (trial or OUT) / ("Regolith.usda" if gui else "Regolith_check.usda")
    if not ctx.open_stage(str(path)):
        raise RuntimeError(str(path))
    for _ in range(6):
        app.update()
    stage = ctx.get_stage()
    stage.SetEditTarget(stage.GetSessionLayer())
    run(app,stage,gui,trial,held_open,disable,survey)


if __name__ == "__main__":
    from isaacsim import SimulationApp
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--trial", help="A named comparison tool, validated by folder()")
    parser.add_argument("--seed", type=int, default=731)
    parser.add_argument("--relief", action="store_true")
    parser.add_argument("--held-open", action="store_true")
    parser.add_argument("--disable", choices=("talon","sweep","both"))
    args = parser.parse_args()
    if args.trial and not args.check:
        parser.error("Comparison trials require --check")
    sys.argv = sys.argv[:1]
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    app = SimulationApp({"headless": args.check})
    try:
        from scoop_tools import folder
        trial = folder(args.trial, args.seed, args.relief, args.held_open, args.disable) if args.trial else None
        main(app, not args.check, trial, args.held_open, args.disable)
    except Exception:
        import traceback
        traceback.print_exc()
        app.close(wait_for_replicator=False,exit_code=1)
        raise
    else:
        app.close()
