"""Interactive driving and two fixed inspection cameras for the P10 scene."""
import carb.input
import carb.windowing
import omni.appwindow
import omni.timeline
import omni.ui as ui
from omni.kit.viewport.utility import get_active_viewport_window
from pxr import UsdGeom

from rover import CHASSIS, command, set_motors


def drive(app, ctx, stage):
    window = omni.appwindow.get_default_app_window()
    keyboard = window.get_keyboard()
    inputs = carb.input.acquire_input_interface()
    windows = carb.windowing.acquire_windowing_interface()
    keys = {k: getattr(carb.input.KeyboardInput, k) for k in "WASDRC"}
    viewport = get_active_viewport_window()
    if viewport is None:
        raise RuntimeError("A visible viewport is required")
    camera = viewport.viewport_api
    camera.camera_path = "/World/StartView"
    near = True
    frame = viewport.get_frame("astroverse.p10")
    with frame:
        with ui.VStack():
            ui.Spacer(height=42)
            with ui.HStack(height=54):
                ui.Spacer(width=12)
                with ui.ZStack(width=330):
                    ui.Rectangle(style={"background_color": 0xEB231810, "border_radius": 5})
                    with ui.HStack():
                        ui.Spacer(width=12)
                        with ui.VStack():
                            ui.Spacer()
                            ui.Label("P10    /    LUNAR ROVER       1.62 m/s²",
                                     height=19, style={"color": 0xFF85EBC6, "font_size": 14})
                            telemetry = ui.Label("Ready", height=20, style={"font_size": 14})
                            ui.Spacer()
                ui.Spacer()
            ui.Spacer()
            with ui.HStack(height=33):
                ui.Spacer()
                with ui.ZStack(width=510):
                    ui.Rectangle(style={"background_color": 0xEB231810, "border_radius": 6})
                    ui.Label("W / S   Drive       A / D   Steer       Release   Brake       C   View       R   Reset",
                             alignment=ui.Alignment.CENTER, style={"font_size": 14})
                ui.Spacer()
            ui.Spacer(height=28)

    timeline = omni.timeline.get_timeline_interface()
    chassis = UsdGeom.Xformable(stage.GetPrimAtPath(CHASSIS))
    original = ctx.get_stage_id()
    previous = set()
    last_targets = None
    timeline.play()
    print("P10_DRIVE_READY", flush=True)
    while app.is_running() and ctx.get_stage_id() == original:
        active = windows.is_window_focused(window.get_window())
        held = {k for k, code in keys.items()
                if active and inputs.get_keyboard_value(keyboard, code) > 0}
        pressed = held - previous
        previous = held
        if "C" in pressed:
            near = not near
            camera.camera_path = "/World/StartView" if near else "/World/Overview"
        if "R" in pressed:
            set_motors(stage, (0, 0))
            timeline.stop()
            app.update()
            app.update()
            near = True
            camera.camera_path = "/World/StartView"
            last_targets = None
            timeline.play()
            print("P10_RESET", flush=True)
        playing = timeline.is_playing()
        targets = command(held) if playing else (0, 0)
        if targets != last_targets:
            set_motors(stage, targets)
            last_targets = targets
            print(f"P10_INPUT {sorted(held)} {targets}", flush=True)
        pos = chassis.GetLocalTransformation().ExtractTranslation()
        if near and (abs(pos[0]) > 1.1 or abs(pos[1]) > 0.9):
            near = False
            camera.camera_path = "/World/Overview"
        status = "".join(sorted(held & set("WASD"))) or "BRAKE"
        if not playing:
            status = "STOPPED"
        elif pos[2] < 0:
            status = "OFF TRACK  /  R"
        elif pos[0] >= 10:
            status = "FINISH"
        telemetry.text = f"{status}      X  {pos[0]:.2f} m      Y  {pos[1]:.2f} m"
        app.update()
    if app.is_running():
        frame.clear()
        # A different stage belongs to the user. Leave the editor running.
        while app.is_running():
            app.update()
