"""Run independent, matched P10-SR tool trials and audit each recorded transfer."""

import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess

from pxr import Usd
from audit_open import audit
from scoop_tools import GATE, ROOT, S, TOOLS, folder, generate

HERE = Path(__file__).resolve().parent
ISAAC = Path(os.environ.get("ISAACSIM_PATH", r"C:\isaacsim"))/"python.bat"
COLUMNS = ("seed", "tool", "profile", "status", "count", "peak_N", "stop_s", "cut_g",
           "lift_g", "hold_g", "soil_g", "rock_g", "total_g", "bin_g", "mixed",
           "wrist_mm", "chassis_mm", "shutter_mm")


def summarize(tool, seed, relief=False):
    """Never substitute a prior replay for an interrupted or overloaded run."""
    path = folder(tool, seed, relief)
    row = dict(seed=seed, tool=tool, profile="shallow" if relief else "standard")
    log = (path/"trial.log").read_text(encoding="utf-8", errors="replace")
    stop = re.search(r"Tool overload at (\w+) ([\d.]+)s: ([\d.]+) N", log)
    if stop:
        return dict(row, status="overload", peak_N=float(stop[3]), stop_s=float(stop[2]))
    if "TRIAL_COMPLETE" not in log:
        raise RuntimeError(f"Unfinished run in {path}")
    result = json.loads((path/"Regolith-check.json").read_text(encoding="utf-8"))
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
        found = [name for name,prim in signatures.items() if stage.GetPrimAtPath(prim)]
        if (found or ["original"]) != [tool]:
            raise ValueError("Wrong end effector in scene or replay")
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
    return row


def solve(tool, seed, relief=False):
    path = folder(tool, seed, relief)
    path.mkdir(exist_ok=True,parents=True)
    log = path/"trial.log"
    log.write_text("Preparing scene", encoding="utf-8")
    generate(tool, seed, relief)
    args = [str(ISAAC),"-B",str(HERE/"collect.py"),"--check","--trial",tool,"--seed",str(seed)]
    if relief:
        args.append("--relief")
    with log.open("w", encoding="utf-8") as stream:
        result = subprocess.run(args,stdout=stream,stderr=subprocess.STDOUT)
    if result.returncode and not re.search(r"Tool overload at (\w+) ([\d.]+)s: ([\d.]+) N",
                                           log.read_text("utf-8",errors="replace")):
        raise RuntimeError(f"Unexpected solver failure. See {log}")


def write_table(rows, filename):
    with filename.open("w", newline="", encoding="utf-8") as dst:
        writer = csv.DictWriter(dst, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[731])
    parser.add_argument("--tool", choices=TOOLS)
    parser.add_argument("--relief", action="store_true", help="Separate shallow-cut experiment")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--report", action="store_true", help="Audit existing runs only")
    mode.add_argument("--play", action="store_true", help="Play one completed trial")
    mode.add_argument("--stills", action="store_true", help="Render close-ups of a completed trial")
    mode.add_argument("--video", action="store_true", help="Export five real-time excerpts")
    mode.add_argument("--montage", action="store_true", help="Combine all five standard videos")
    args = parser.parse_args()
    if args.montage:
        if args.relief or args.tool or len(args.seeds) != 1:
            parser.error("Select one standard seed for a five-tool montage")
        from scoop_movie import assemble
        assemble(args.seeds[0])
        return
    if args.play or args.stills or args.video:
        if not args.tool or len(args.seeds)!=1:
            parser.error("Select one tool and one seed to render")
        if summarize(args.tool,args.seeds[0],args.relief)["status"] != "complete":
            parser.error("This trial stopped before transfer")
        from scoop_render import render
        render(folder(args.tool,args.seeds[0],args.relief), ISAAC, args.stills, args.video)
        return
    rows = []
    for seed in args.seeds:
        for tool in ([args.tool] if args.tool else TOOLS):
            if not args.report:
                solve(tool, seed, args.relief)
            row = summarize(tool,seed,args.relief)
            rows.append(row)
            print(seed, tool, row["status"], row.get("total_g","--"), "g", row["peak_N"], "N", flush=True)
    suffix = "-shallow" if args.relief else ""
    name = (args.tool or "comparison")+suffix+"-"+"-".join(map(str,args.seeds))+".csv"
    write_table(rows,ROOT/name)
    print("Saved", ROOT/name)


if __name__ == "__main__":
    main()
