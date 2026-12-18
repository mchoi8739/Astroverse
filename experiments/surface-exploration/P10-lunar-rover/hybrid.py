"""Run a Talon + Sweep trial or compare saved results against the nine P10 tools."""
import argparse

from finger_tools import HYBRID_ROOT
from scoop_tools import folder
from scoops import ISAAC, compare, solve, summarize, write_table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[733])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--compare", action="store_true", help="Audit all ten standard tools")
    mode.add_argument("--bench", action="store_true", help="Render a cycle without soil")
    mode.add_argument("--overview", type=int, metavar="SEED",
                      help="Combine ten field videos from SEED with means over --seeds")
    mode.add_argument("--detail", action="store_true", help="Overlay drive travel and an empty reference")
    mode.add_argument("--video", action="store_true", help="Render a recorded hybrid trial")
    mode.add_argument("--play", action="store_true", help="Open a recorded hybrid trial in Isaac Sim")
    mode.add_argument("--report", action="store_true", help="Audit saved trials without solving")
    parser.add_argument("--disable", choices=("talon","sweep","both"),
                        help="Hold the selected drive targets open on the same hybrid hardware")
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        parser.error("Select distinct seeds")
    if args.disable and (args.compare or args.overview is not None or args.bench or args.detail):
        parser.error("Controls are separate from the standard comparison and bench")
    if args.compare:
        compare(args.seeds, hybrid=True)
        return
    if args.bench:
        from finger_movie import bench
        bench(ISAAC, hybrid=True)
        return
    if args.overview is not None:
        from hybrid_movie import overview
        overview(args.overview,args.seeds)
        return
    if args.detail:
        from hybrid_movie import detail
        for seed in args.seeds:
            detail(seed)
        return
    if args.video or args.play:
        if len(args.seeds)!=1:
            parser.error("Choose one seed to watch")
        seed = args.seeds[0]
        if summarize("hybrid",seed,disable=args.disable)["status"]!="complete":
            parser.error("No complete recording")
        from scoop_render import render
        render(folder("hybrid",seed,disable=args.disable), ISAAC, False, args.video)
        return

    rows = []
    for seed in args.seeds:
        if args.disable and not (folder("hybrid",seed)/"Regolith_check.usda").exists():
            parser.error("Run the standard hybrid trial before its controls")
        if not args.report:
            solve("hybrid",seed,disable=args.disable)
        row = summarize("hybrid",seed,disable=args.disable)
        rows.append(row)
        print(seed,row["profile"],row["status"],row.get("total_g","--"),"g",row["peak_N"],"N")
    name = rows[0]["profile"]+"-"+"-".join(map(str,args.seeds))+".csv"
    write_table(rows, HYBRID_ROOT/name)


if __name__=="__main__":
    main()
