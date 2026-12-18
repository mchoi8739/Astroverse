"""Run a separate unloaded close, hold and release on each P10 wrist in Isaac Sim."""
from pathlib import Path
import json
import sys

from isaacsim import SimulationApp


def cycle(app, tool):
    from pxr import Gf, PhysxSchema, UsdGeom, UsdPhysics, UsdLux
    import omni.physx
    import omni.usd
    import sr_model as sr
    from regolith import BIAS
    from sr_drive import Rig
    from finger_control import FingerControl
    from finger_tools import ROOT, HYBRID_ROOT
    from regolith_replay import Take
    from scoop_render import STUDY_CAM
    import lunar_look as look
    import lunar_view

    folder = (HYBRID_ROOT if tool=="hybrid" else ROOT)/"bench"/tool
    ctx = omni.usd.get_context()
    if not ctx.open_stage(str(folder/"Fixture.usda")):
        raise RuntimeError("Cannot open fixture")
    for _ in range(6):
        app.update()
    stage = ctx.get_stage()
    stage.SetEditTarget(stage.GetSessionLayer())
    scene = PhysxSchema.PhysxSceneAPI.Apply(stage.GetPrimAtPath("/World/Physics"))
    scene.CreateTimeStepsPerSecondAttr(120)
    scene.CreateEnableGPUDynamicsAttr(False)
    scene.CreateBroadphaseTypeAttr("MBP")
    rig = Rig(stage,report_paths={sr.BUCKET,sr.BOOM})
    for p in stage.Traverse():
        if p.HasAPI(UsdPhysics.CollisionAPI):
            PhysxSchema.PhysxCollisionAPI.Apply(p).GetContactOffsetAttr().Set(.00065)
    motion = FingerControl(stage,tool)
    sim = omni.physx.get_physx_interface()
    take = Take(stage,20)
    samples = {}
    sim.start_simulation()
    try:
        tick = 0
        cycle_steps = (("ALIGN",.5),("CLOSE",1.5),("FOLD",1.),("HOLD",1.5),("END",.5))
        if tool=="hybrid":
            cycle_steps = (("ALIGN",1.),("CUT",.55),("BRAKE",.45),("FOLD",1.),("HOLD",1.),("END",1.))
        for label, duration in cycle_steps:
            n = int(duration*120)
            for i in range(n):
                t = (i+1)/n
                rig.write(0,BIAS)
                if label=="CUT":
                    motion.command(label,.89+.11*t)
                elif label=="CLOSE":
                    motion.goal=t
                    for spec,attr in zip(motion.links,motion.targets):
                        attr.Set(spec.target(t))
                else:
                    motion.command(label,t)
                sim.update_simulation(1/120,tick/120)
                sim.update_transformations(True,True,True,False)
                motion.measure(label)
                tick += 1
                if tick%6==0:
                    take.sample()
            samples[label] = motion.snapshot()
    finally:
        sim.reset_simulation()
    if min(samples["FOLD"]["actual_close"])<.98 or max(samples["END"]["actual_close"])>.02:
        raise RuntimeError(f"Incomplete bench cycle {tool} {samples}")
    if samples["FOLD"].get("engagement_mm",1)<=0:
        raise RuntimeError(f"No unloaded comb overlap for {tool}")
    if tool=="hybrid":
        jaw, brush = samples["CUT"]["actual_close"]
        if abs(jaw)>.02 or brush<.90:
            raise RuntimeError("Hybrid must sweep before closing")
    summary = dict(tool=tool,poses=samples,guard=motion.report())
    print("BENCH_OK",tool,samples["FOLD"],motion.report()["min_gap_mm"],flush=True)
    (folder/"results.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    take.save(folder/"Motion.usdc")
    replay = take.stage
    look.hardware(replay,look.palette(replay))
    light = UsdLux.DistantLight.Define(replay,"/World/Key")
    light.CreateIntensityAttr(1650)
    light.AddRotateXYZOp().Set((15,45,0))
    cam = UsdGeom.Camera.Define(replay,STUDY_CAM)
    cam.CreateHorizontalApertureAttr(.36)
    cam.CreateVerticalApertureAttr(.2025)
    cam.CreateFocalLengthAttr(.39)
    cam.CreateClippingRangeAttr((.003,500.))
    pose = cam.AddTransformOp()
    target = Gf.Vec3d(1.304,0,.702)
    if tool=="hybrid":
        target += Gf.Vec3d(.004,0,.014)
    for frame in range(101):
        eye = target+Gf.Vec3d(.24,-.194+.0017*frame,.165)
        if tool=="hybrid":
            eye = target+Gf.Vec3d(.168+.001*frame,-.257+.0015*frame,.124)
        pose.Set(Gf.Matrix4d(1).SetLookAt(eye,target,Gf.Vec3d.ZAxis()).GetInverse(),frame)
        cam.CreateFocusDistanceAttr().Set((eye-target).GetLength(),frame)
    cam.CreateFStopAttr(24.)
    if not replay.GetRootLayer().Export(str(folder/"Lunar-Open.usdc")):
        raise RuntimeError("Bench recording export failed")
    lunar_view.run(app,False,True,folder)


if __name__=="__main__":
    hybrid = "--hybrid" in sys.argv[1:]
    sys.argv=sys.argv[:1]
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    app = SimulationApp({"headless":True,"hide_ui":True,"width":1920,"height":1080,
                         "renderer":"RealTimePathTracing","anti_aliasing":3})
    try:
        from finger_tools import TOOLS
        for name in (("hybrid",) if hybrid else TOOLS):
            cycle(app,name)
    except Exception:
        import traceback
        traceback.print_exc()
        app.close(wait_for_replicator=False,exit_code=1)
        raise
    app.close()
