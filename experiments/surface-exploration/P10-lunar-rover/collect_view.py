"""Isaac Sim camera cuts for the live contact-driven experiment."""
import omni.ui as ui
from omni.kit.viewport.utility import get_active_viewport_window


class View:
    def __init__(self, app):
        self.app = app
        viewport = get_active_viewport_window()
        self.camera = viewport.viewport_api
        self.active = ""
        self.frame = viewport.get_frame("astroverse.collect")
        with self.frame:
            with ui.VStack():
                ui.Spacer(height=42)
                with ui.HStack(height=94):
                    ui.Spacer(width=12)
                    with ui.ZStack(width=237):
                        ui.Rectangle(style={"background_color":0xEB241E17, "border_radius":5})
                        with ui.HStack():
                            ui.Spacer(width=12)
                            with ui.VStack():
                                ui.Spacer(height=7)
                                ui.Label("P10-SR    /    SAMPLE  01", height=20,
                                         style={"color":0xFF9CE8C2,"font_size":14})
                                self.phase = ui.Label("SETUP",height=21,style={"font_size":15})
                                self.bucket = ui.Label("",height=19,style={"font_size":13})
                                self.load = ui.Label("",height=19,style={"font_size":13})
                    ui.Spacer()
                ui.Spacer()
                with ui.HStack(height=32):
                    ui.Spacer()
                    with ui.ZStack(width=410):
                        ui.Rectangle(style={"background_color":0xEB241E17,"border_radius":4})
                        self.bin = ui.Label("",alignment=ui.Alignment.CENTER,style={"font_size":14})
                    ui.Spacer()
                ui.Spacer(height=30)

    def draw(self, phase, t, pose, captured, landed, load):
        if not self.app.is_running():
            raise SystemExit(0)
        if phase in ("ALIGN","CUT","BRAKE","CURL") or (phase=="LIFT" and pose[3][2]<.32):
            camera = "DigView"
        elif phase=="VERIFY":
            camera = "AuditView"
        elif phase in ("HOLD","POUR","DRAIN","CLEAR"):
            camera = "BinView"
        else:
            camera = "Profile"
        if camera != self.active:
            self.camera.camera_path = "/World/"+camera
            self.active = camera
        self.phase.text = f"{phase}    /    {t:05.1f} s"
        self.bucket.text = f"Scoop   {sum(captured):.1f} g"
        self.load.text = f"Vertical contact   {load:.2f} N"
        self.bin.text = f"BIN 01     /     Soil   {landed[0]:.1f} g       Rock   {landed[1]:.1f} g"
        self.app.update()

    def done(self, result):
        self.phase.text = "TRANSFER VERIFIED"
        self.bucket.text = f"Traced    {sum(result):.1f} g"
        self.load.text = "3 s retention test passed"
        self.bin.text = f"BIN 01     /     Soil   {result[0]:.1f} g       Rock   {result[1]:.1f} g"
        while self.app.is_running():
            self.app.update()
