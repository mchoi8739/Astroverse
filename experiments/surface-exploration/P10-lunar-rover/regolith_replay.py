"""Record a separate, non-physical USD take from measured PhysX transforms."""
from pxr import Usd, UsdPhysics


class Take:
    def __init__(self, source, fps):
        self.stage = Usd.Stage.Open(source.Flatten())
        self.stage.SetTimeCodesPerSecond(fps)
        self.stage.SetFramesPerSecond(fps)
        self.stage.SetStartTimeCode(0)
        self.tracks = []
        self.frame = 0
        remove = []
        for prim in self.stage.Traverse():
            if prim.IsA(UsdPhysics.Joint) or prim.IsA(UsdPhysics.Scene):
                remove.append(prim.GetPath())
                continue
            if prim.HasAPI(UsdPhysics.RigidBodyAPI):
                body = source.GetPrimAtPath(prim.GetPath())
                for key in ("xformOp:translate","xformOp:orient"):
                    self.tracks.append((body.GetAttribute(key),prim.GetAttribute(key)))
                prim.RemoveAPI(UsdPhysics.RigidBodyAPI)
            if prim.HasAPI(UsdPhysics.CollisionAPI):
                prim.RemoveAPI(UsdPhysics.CollisionAPI)
        for path in remove:
            self.stage.RemovePrim(path)
        self.sample()

    def sample(self):
        for src,dest in self.tracks:
            dest.Set(src.Get(),self.frame)
        self.frame += 1

    def save(self, path):
        self.stage.SetEndTimeCode(self.frame-1)
        if not self.stage.GetRootLayer().Export(str(path)):
            raise RuntimeError("Could not export the recorded take")
        print(f"Recorded {self.frame} frames in {path.name}", flush=True)
