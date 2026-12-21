"""Build offline playback from the validated P01 trajectory file."""
import json
from pathlib import Path

import numpy as np
from pxr import Gf, Usd, UsdGeom, Vt

from solar import AU, CHECK, HERE, KEEP, NAMES, OUT, SAMPLE, YEAR, norm

COLORS = ["#b7a99d", "#f0c788", "#6fb6ff", "#ff9269",
          "#e0ad80", "#ffda8e", "#77e1d7", "#8f98ff"]


def write_usd(path: Path, full, periods):
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, AU * 1000)
    stage.SetTimeCodesPerSecond(24)
    stage.SetFramesPerSecond(24)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(len(full) - 1)
    root = UsdGeom.Xform.Define(stage, "/Solar")
    stage.SetDefaultPrim(root.GetPrim())
    sun = UsdGeom.Sphere.Define(stage, "/Solar/Sun")
    sun.CreateRadiusAttr(0.12)
    sun.CreateDisplayColorAttr([(1, 0.7, 0.2)])
    for i, name in enumerate(NAMES[1:]):
        color = Gf.Vec3f(*(x / 255 for x in bytes.fromhex(COLORS[i][1:])))
        body = UsdGeom.Sphere.Define(stage, "/Solar/" + name)
        body.CreateRadiusAttr(0.05 if i < 4 else 0.23)
        body.CreateDisplayColorAttr([color])
        translate = body.AddTranslateOp()
        for frame, point in enumerate(full[:, i]):
            translate.Set(Gf.Vec3d(*point), frame)
        orbit = UsdGeom.BasisCurves.Define(stage, "/Solar/" + name + "Path")
        orbit.CreateTypeAttr("linear")
        curve = full[:int(periods[i] / SAMPLE) + 1, i]
        orbit.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(curve, np.float32)))
        orbit.CreateCurveVertexCountsAttr([len(curve)])
        orbit.CreateWidthsAttr([0.01 if i < 4 else 0.025])
        orbit.SetWidthsInterpolation("constant")
        orbit.CreateDisplayColorAttr([color])
    stage.GetRootLayer().Save()


def verify_usd(path, full):
    stage = Usd.Stage.Open(str(path))
    for i, name in enumerate(NAMES[1:]):
        op = stage.GetPrimAtPath("/Solar/" + name).GetAttribute("xformOp:translate")
        if op.GetNumTimeSamples() != len(full):
            raise ValueError(f"Missing samples for {name}")
        for frame in (0, CHECK, len(full) - 1):
            np.testing.assert_allclose(op.Get(frame), full[frame, i], atol=1e-12, rtol=0)


def build():
    with np.load(OUT / "tracks.npz") as data:
        full, control, time = data["full_au"], data["control_au"], data["day"]
    report = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    if not all(report["checks"].values()):
        raise ValueError("Run solar.py successfully before playback")
    periods = [report["periods"][n]["days"] for n in NAMES[1:]]
    path = OUT / "solar.usdc"
    write_usd(path, full, periods)
    verify_usd(path, full)
    planets = []
    for i, name in enumerate(NAMES[1:]):
        track = full[:, i]
        item = dict(name=name, color=COLORS[i], days=periods[i], xy=track[:, :2].round(8).tolist())
        if i + 1 in KEEP:
            other = control[:, list(KEEP[1:]).index(i + 1)]
            distances = norm(track - other) * AU
            np.testing.assert_allclose(distances[CHECK], report["shifts"][name]["year10_km"])
            angle = np.arctan2(norm(np.cross(track, other)), (track * other).sum(axis=1))
            item.update(other=other[:, :2].round(8).tolist(), km=distances.round(2).tolist(),
                        radial=((norm(track) - norm(other)) * AU).round(2).tolist(),
                        angle=np.degrees(angle).round(6).tolist())
        planets.append(item)
    payload = dict(planets=planets, sample=SAMPLE, year=YEAR, check=CHECK, count=len(time))
    template = (HERE / "view.html").read_text(encoding="utf-8")
    page = template.replace("/* DATA */", json.dumps(payload, separators=(",", ":"), allow_nan=False))
    (OUT / "solar.html").write_text(page, encoding="utf-8")
    print(f"Verified {len(time)} USD samples per planet and three epochs. Built {OUT.name}/solar.html")


if __name__ == "__main__":
    build()
