"""Run independent, matched P10-SR tool trials and audit each recorded transfer."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from statistics import mean

from pxr import Usd, UsdGeom
from audit_open import audit
from scoop_tools import GATE, ROOT, S, TOOLS, folder, generate
import finger_tools as ft

HERE = Path(__file__).resolve().parent
ISAAC = Path(os.environ.get("ISAACSIM_PATH", r"C:\isaacsim"))/"python.bat"
COLUMNS = ("seed", "tool", "profile", "status", "count", "peak_N", "stop_s", "cut_g",
           "lift_g", "hold_g", "soil_g", "rock_g", "total_g", "bin_g", "mixed",
           "wrist_mm", "chassis_mm", "shutter_mm")
MOTION = ("fold_close_pct", "hold_close_pct", "comb_overlap_mm", "broom_stroke_mm",
          "moving_gap_mm", "moving_fork_mm", "engaged_pct")
PAIR = ("claw_fold_pct", "brush_fold_pct", "claw_hold_pct", "brush_hold_pct",
        "brush_at_cut_mm")


def audit_hybrid(take, phases, disable):
    """Check both command channels and the independently recorded relative poses."""
    from math import isclose
    from finger_control import link_state
    from sr_model import BUCKET
    pan = UsdGeom.Xformable(take.GetPrimAtPath(BUCKET))
    if not {"CUT","BRAKE","LIFT","FOLD","HOLD"}.issubset(phases):
        raise ValueError("Incomplete hybrid sequence")
    for label,phase in phases.items():
        frame = round(phase["time_s"]*take.GetTimeCodesPerSecond())
        inverse = pan.GetLocalTransformation(frame).GetInverse()
        expected = ft.hybrid_targets(label,1.,disable)
        for spec,target,command,measured in zip(ft.DRIVES["hybrid"],expected,
                phase["target_close"],phase["actual_close"],strict=True):
            if not isclose(target,command,abs_tol=1e-6):
                raise ValueError("Hybrid joint command mismatch at "+label)
            link = UsdGeom.Xformable(take.GetPrimAtPath(spec.body))
            q = link_state(spec,link.GetLocalTransformation(frame)*inverse)
            if not isclose(q,measured,abs_tol=1e-5):
                raise ValueError("Hybrid replay mismatch at "+label)


def summarize(tool, seed, relief=False, held_open=False, disable=None):
    """Never substitute a prior replay for an interrupted or overloaded run."""
    path = folder(tool, seed, relief, held_open, disable)
    row = dict(seed=seed, tool=tool, profile="open" if held_open else "shallow" if relief else "standard")
    if disable:
        row["profile"] = "disable-"+disable
        original = folder(tool,seed)/"Regolith_check.usda"
        if original.read_bytes() != (path/"Regolith_check.usda").read_bytes():
            raise ValueError("Control must use the same fixture and packing as the standard run")
    log = (path/"trial.log").read_text(encoding="utf-8", errors="replace")
    stop = re.search(r"Tool overload at (\w+) ([\d.]+)s: ([\d.]+) N", log)
    if stop:
        return dict(row, status="overload", peak_N=float(stop[3]), stop_s=float(stop[2]))
    if "TRIAL_COMPLETE" not in log:
        raise RuntimeError(f"Unfinished run in {path}")
    result = json.loads((path/"Regolith-check.json").read_text(encoding="utf-8"))
    if result.get("held_open",False)!=held_open or result.get("disable")!=disable:
        raise ValueError("Wrong control mode")
    if (result["tool"], result["seed"], result.get("shallow_cut",False)) != (tool, seed, relief):
        raise ValueError("Tool, seed or cut profile mismatch")
    scene = Usd.Stage.Open(str(path/"Regolith_check.usda"))
    take = Usd.Stage.Open(str(path/"Regolith-replay.usdc"))
    for stage in (scene,take):
        if not stage:
            raise ValueError("Missing scene or replay")
        meta = stage.GetRootLayer().customLayerData
        if meta["seed"] != seed or meta.get("shallowCut",False) != relief:
            raise ValueError("Scene and report do not match")
        signatures = {"excavator": S+"Tooth0", "rake": S+"Tine0",
                      "hood": S+"PanelHood", "gate": GATE}
        signatures.update({name:drives[0].body for name,drives in ft.DRIVES.items()})
        found = [name for name,prim in signatures.items() if stage.GetPrimAtPath(prim)]
        if (found or ["original"]) != [tool]:
            raise ValueError("Wrong end effector in scene or replay")
        if tool in ft.DRIVES and (meta.get("activeTool")!=tool or
                not all(stage.GetPrimAtPath(d.body) for d in ft.DRIVES[tool])):
            raise ValueError("Missing moving link")
    if result["wrist"]["steps"] != 7830 or result["hz"] != 120:
        raise ValueError("Incomplete run")
    checks = audit(scene, take, result, comparison=True)
    phases = {p["phase"]: p for p in result["phases"]}
    ids = set(result["verified"])
    if ids != (set(result["over_bin"]) & set(result["retained"])):
        raise ValueError("Trace and retained sets disagree")
    soil, rock = result["verified_g"]
    if abs(sum(result["mass_kg"][k] for k in ids)*1000 - soil - rock) > .011:
        raise ValueError("Trace mass mismatch")
    row.update(status="complete", count=result["count"], peak_N=round(phases["VERIFY"]["peak_N"],3),
               soil_g=soil, rock_g=rock, total_g=round(soil+rock,2),
               bin_g=round(sum(result["retained_g"]),2), mixed=bool(soil and rock),
               wrist_mm=round(result["wrist"]["min_gap_mm"],3),
               chassis_mm=min(value for key,value in checks.items() if "gap_mm" in key))
    for phase in ("CUT","LIFT","HOLD"):
        row[phase.lower()+"_g"] = round(sum(phases[phase]["scoop_g"]),2)
    if tool == "gate":
        row["shutter_mm"] = round(phases["FOLD"]["shutter_travel_mm"],2)
    if tool in ft.DRIVES:
        stats = result["mechanism"]
        if (stats["steps"]!=7830 or stats["min_gap_mm"]<=0 or stats["min_fork_mm"]<5
                or stats["carry_steps"]!=2976):
            raise ValueError("Moving-link guard coverage or clearance failed")
        fold = phases["FOLD"]
        row.update(fold_close_pct=round(100*min(fold["actual_close"]),2),
                   hold_close_pct=round(100*max(phases["HOLD"]["actual_close"]),2),
                   moving_gap_mm=round(stats["min_gap_mm"],3),
                   moving_fork_mm=round(stats["min_fork_mm"],3))
        if tool=="hybrid":
            audit_hybrid(take, phases, disable)
            for i,link in enumerate(("claw","brush")):
                for phase in ("FOLD","HOLD"):
                    row[f"{link}_{phase.lower()}_pct"] = round(100*phases[phase]["actual_close"][i],2)
            row["brush_at_cut_mm"] = round(phases["ALIGN"]["broom_x_mm"]-phases["CUT"]["broom_x_mm"],2)
        if tool in ("sweep","hybrid"):
            row["broom_stroke_mm"] = round(phases["ALIGN"]["broom_x_mm"]-fold["broom_x_mm"],2)
        if tool!="sweep":
            row["comb_overlap_mm"] = round(fold["engagement_mm"],2)
            row["engaged_pct"] = round(100*stats["engaged_steps"]/stats["carry_steps"],2)
    return row


def solve(tool, seed, relief=False, held_open=False, disable=None):
    path = folder(tool, seed, relief, held_open, disable)
    path.mkdir(exist_ok=True,parents=True)
    log = path/"trial.log"
    log.write_text("Preparing scene", encoding="utf-8")
    generate(tool, seed, relief, held_open, disable)
    args = [str(ISAAC),"-B",str(HERE/"collect.py"),"--check","--trial",tool,"--seed",str(seed)]
    if relief:
        args.append("--relief")
    if held_open:
        args.append("--held-open")
    if disable:
        args.extend(["--disable",disable])
    with log.open("w", encoding="utf-8") as stream:
        result = subprocess.run(args,stdout=stream,stderr=subprocess.STDOUT)
    if result.returncode and not re.search(r"Tool overload at (\w+) ([\d.]+)s: ([\d.]+) N",
                                           log.read_text("utf-8",errors="replace")):
        raise RuntimeError(f"Unexpected solver failure. See {log}")


def write_table(rows, filename):
    with filename.open("w", newline="", encoding="utf-8") as dst:
        motion = any(row["tool"] in ft.DRIVES for row in rows)
        pair = any(row["tool"]=="hybrid" for row in rows)
        writer = csv.DictWriter(dst, fieldnames=COLUMNS + (MOTION if motion else ()) + (PAIR if pair else ()))
        writer.writeheader()
        writer.writerows(rows)


def packing(path):
    """Hash the physical substrate and every initial grain, independent of the tool."""
    from regolith import GROUND, GRAINS
    stage = Usd.Stage.Open(str(path/"Regolith_check.usda"))
    surface = UsdGeom.Mesh.Get(stage,GROUND)
    digest = hashlib.sha256()
    for attr in (surface.GetPointsAttr(),surface.GetFaceVertexIndicesAttr()):
        digest.update(bytes(attr.Get()))
    for p in stage.GetPrimAtPath(GRAINS).GetChildren():
        digest.update(p.GetName().encode())
        for field in ("xformOp:translate","xformOp:orient","xformOp:scale","radius","physics:mass"):
            digest.update(str(p.GetAttribute(field).Get()).encode())
    return digest.digest()


def compare(seeds, hybrid=False):
    """Score the saved trials only. Never regenerate the reference tools implicitly."""
    if len(set(seeds))!=len(seeds):
        raise ValueError("Duplicate seeds would double-count attempts")
    tools = TOOLS + ft.TOOLS + (("hybrid",) if hybrid else ())
    base = ft.HYBRID_ROOT if hybrid else ft.ROOT
    rows = []
    for seed in seeds:
        reference = packing(folder("original",seed))
        for tool in tools:
            if packing(folder(tool,seed))!=reference:
                raise ValueError(f"Different initial conditions for {tool} at seed {seed}")
            rows.append(summarize(tool,seed))
    tag = "-".join(map(str,seeds))
    write_table(rows,base/f"all-tools-{tag}.csv")
    totals = []
    for tool in tools:
        group = [r for r in rows if r["tool"]==tool]
        item = dict(tool=tool,attempts=len(group),
                    complete=sum(r["status"]=="complete" for r in group),
                    mixed=sum(bool(r.get("mixed")) for r in group))
        for key in ("total_g","soil_g","rock_g","bin_g"):
            item["mean_"+key] = round(mean(r.get(key,0.) for r in group),2)
        totals.append(item)
    totals.sort(key=lambda row:row["mean_total_g"],reverse=True)
    with (base/f"means-{tag}.csv").open("w",newline="",encoding="utf-8") as dst:
        writer = csv.DictWriter(dst,fieldnames=list(totals[0]))
        writer.writeheader()
        writer.writerows(totals)
    for row in totals:
        print(row["tool"],row["mean_total_g"],"g per attempt, mixed",row["mixed"],"/",len(seeds))


def main():
    fingers = "--fingers" in sys.argv[1:]
    choices = ft.TOOLS if fingers else TOOLS
    root = ft.ROOT if fingers else ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fingers", action="store_true")
    parser.add_argument("--seeds", type=int, nargs="+", default=[733 if fingers else 731])
    parser.add_argument("--tool", choices=choices)
    parser.add_argument("--relief", action="store_true", help="Separate shallow-cut experiment")
    parser.add_argument("--held-open", action="store_true", help="Keep the auxiliary drive targets open")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--report", action="store_true", help="Audit existing runs only")
    mode.add_argument("--play", action="store_true", help="Play one completed trial")
    mode.add_argument("--stills", action="store_true", help="Render close-ups of a completed trial")
    mode.add_argument("--video", action="store_true", help="Export five real-time excerpts")
    mode.add_argument("--montage", action="store_true", help="Combine videos for one packing")
    mode.add_argument("--overview", action="store_true", help="Show nine synchronized runs in one video")
    mode.add_argument("--bench", action="store_true", help="Cycle the four powered tools unloaded")
    mode.add_argument("--compare", action="store_true", help="Audit nine previously run tools")
    args = parser.parse_args()
    if args.compare:
        if not fingers or args.tool or args.held_open or args.relief:
            parser.error("Use Fingers --compare with standard runs of all nine tools")
        compare(args.seeds)
        return
    if args.bench:
        if not fingers or args.tool or args.relief or args.held_open:
            parser.error("Use Fingers --bench without a tool or field controls")
        from finger_movie import bench
        bench(ISAAC)
        return
    if args.held_open and (not fingers or args.relief or args.montage):
        parser.error("--held-open is a separate Fingers control run")
    if args.overview and (not fingers or args.held_open):
        parser.error("Use Fingers --overview with the nine standard videos")
    if args.montage or args.overview:
        if args.relief or args.tool or len(args.seeds) != 1:
            parser.error("Select one standard seed for the montage")
        from scoop_movie import assemble
        assemble(args.seeds[0], fingers=fingers, overview=args.overview)
        return
    if args.play or args.stills or args.video:
        if not args.tool or len(args.seeds)!=1:
            parser.error("Select one tool and one seed to render")
        if summarize(args.tool,args.seeds[0],args.relief,args.held_open)["status"] != "complete":
            parser.error("This trial stopped before transfer")
        from scoop_render import render
        path = folder(args.tool,args.seeds[0],args.relief,args.held_open)
        render(path, ISAAC, args.stills, args.video)
        return
    rows = []
    for seed in args.seeds:
        for tool in ([args.tool] if args.tool else choices):
            if not args.report:
                solve(tool, seed, args.relief, args.held_open)
            row = summarize(tool,seed,args.relief,args.held_open)
            rows.append(row)
            print(seed, tool, row["status"], row.get("total_g","--"), "g", row["peak_N"], "N", flush=True)
    suffix = "-open" if args.held_open else "-shallow" if args.relief else ""
    name = (args.tool or "comparison")+suffix+"-"+"-".join(map(str,args.seeds))+".csv"
    write_table(rows,root/name)
    print("Saved", root/name)


if __name__ == "__main__":
    main()
