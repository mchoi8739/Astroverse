"""Drive P10-SR and operate its pitch joints from the Isaac Sim viewport."""
import carb.input
import carb.windowing
import omni.appwindow
import omni.physx
import omni.timeline
import omni.ui as ui
from omni.kit.viewport.utility import get_active_viewport_window

# Commands are shoulder elevation and wrist curl relative to the boom, in degrees.
SEQUENCE = (
    ("ALIGN", 0, 0, .65),
    ("APPROACH", -60, 0, .4),
    ("TOUCH", -66, 0, 1.0),
    ("LIFT", -25, 35, .3),
    ("TRANSFER", 150, 25, .2),
    ("OVER BIN", 180, 0, .4),
    ("TIP", 180, 90, 1.5),
    ("STOW", 180, 0, 1.0),
)


def panel(viewport, payload):
    frame = viewport.get_frame("astroverse.sr")
    with frame:
        with ui.VStack():
            ui.Spacer(height=41)
            with ui.HStack(height=95):
                ui.Spacer(width=12)
                with ui.ZStack(width=254):
                    ui.Rectangle(style={"background_color": 0xF0291E15, "border_radius": 6})
                    with ui.HStack():
                        ui.Spacer(width=12)
                        with ui.VStack():
                            ui.Spacer(height=7)
                            ui.Label(f"P10-SR    /    LUNA     +{payload:.2f} kg",
                                     height=20, style={"color": 0xFF98EEC2, "font_size": 14})
                            mode = ui.Label("Initialising", height=20, style={"font_size": 15})
                            angles = ui.Label("", height=20, style={"font_size": 13})
                            forces = ui.Label("", height=20, style={"font_size": 13})
                ui.Spacer()
            ui.Spacer()
            with ui.HStack(height=47):
                ui.Spacer()
                with ui.ZStack(width=500):
                    ui.Rectangle(style={"background_color": 0xF0291E15, "border_radius": 5})
                    with ui.VStack():
                        ui.Spacer()
                        ui.Label("WASD   Drive      I / K   Raise / Lower      J / L   Curl / Uncurl",
                                 alignment=ui.Alignment.CENTER, height=19, style={"font_size": 14})
                        ui.Label("G   Cycle / Cancel       F   Fold       C   Camera       R   Reset",
                                 alignment=ui.Alignment.CENTER, height=18,
                                 style={"font_size": 13, "color": 0xFF98EEC2})
                        ui.Spacer()
                ui.Spacer()
            ui.Spacer(height=30)
    return frame, mode, angles, forces


def interactive(app, ctx, rig):
    window = omni.appwindow.get_default_app_window()
    keyboard = window.get_keyboard()
    inputs = carb.input.acquire_input_interface()
    windows = carb.windowing.acquire_windowing_interface()
    keys = {k: getattr(carb.input.KeyboardInput, k) for k in "WASDRCIKJLFG"}
    viewport = get_active_viewport_window()
    camera = viewport.viewport_api
    camera.camera_path = "/World/StartView"
    near = True
    frame, mode, angles, forces = panel(viewport, rig.payload)
    original = ctx.get_stage_id()
    timeline = omni.timeline.get_timeline_interface()
    sub = omni.physx.get_physx_interface().subscribe_physics_step_events(rig.contacts)
    timeline.play()
    previous = set()
    cycle, wait = 0, 0.
    prev_time = timeline.get_current_time()
    had_trip = False
    print("SR_READY", flush=True)
    while app.is_running() and ctx.get_stage_id() == original:
        active = windows.is_window_focused(window.get_window())
        held = {k for k, v in keys.items() if active and inputs.get_keyboard_value(keyboard, v) > 0}
        pressed = held-previous
        previous = held
        if "C" in pressed:
            near = not near
            camera.camera_path = "/World/StartView" if near else "/World/Overview"
        if "R" in pressed:
            timeline.stop()
            app.update()
            app.update()
            rig.reset()
            cycle, wait, had_trip = None, 0., False
            near = True
            camera.camera_path = "/World/StartView"
            timeline.play()
        if "G" in pressed:
            cycle, wait = (0 if cycle is None else None), 0.
        if "F" in pressed:
            cycle, wait = 7, 0.
        if held & set("WASDIKJL"):
            cycle = None
        t = timeline.get_current_time()
        dt = max(0., min(t-prev_time, .05))
        prev_time = t
        pos, pitch, curl, tip = rig.pose()
        status = "MANUAL"
        if not timeline.is_playing():
            rig.wasd(set())
            status = "STOPPED"
        elif rig.trip:
            rig.wasd(set())
            status = "FORCE LIMIT  /  RETRACT"
            if not had_trip:
                print(f"SR_LIMIT {rig.peak:.2f} N", flush=True)
                had_trip = True
            rig.move(-52, 0, dt)
            if pitch > -53 and rig.force < .1:
                rig.trip = had_trip = False
                if cycle is not None:
                    cycle, wait = 3, 0.
        elif cycle is not None:
            rig.wasd(set())
            status, a, b, dwell = SEQUENCE[cycle]
            rig.move(a, b, dt)
            if rig.a == a and rig.b == b:
                wait += dt
                if wait >= dwell:
                    print(f"SR_CYCLE {status} actual={pitch:.1f}/{curl:.1f} tipZ={tip[2]:.3f} "
                          f"peak={rig.peak:.2f}", flush=True)
                    cycle = cycle+1 if cycle+1 < len(SEQUENCE) else None
                    wait = 0.
        else:
            rig.wasd(held)
            if held & set("IKJL"):
                a = 180 if "I" in held else -66 if "K" in held else rig.a
                b = 90 if "J" in held else -90 if "L" in held else rig.b
                rig.move(a, b, dt)
            if rig.a < -43:
                status = "LOW ARM  /  BRAKE"
            elif held & set("WASD"):
                status = "DRIVE    " + "".join(sorted(held & set("WASD")))
        if near and (abs(pos[0]) > 1.0 or abs(pos[1]) > .8):
            near = False
            camera.camera_path = "/World/Overview"
        mode.text = f"{status}    {pos[0]:.2f} m"
        angles.text = f"Shoulder  {pitch:.1f}°    Wrist  {curl:.1f}°"
        forces.text = f"Tool  {rig.force:.1f} N    Peak  {rig.peak:.1f} N"
        app.update()
    sub = None
    if app.is_running():
        frame.clear()
        while app.is_running():
            app.update()
