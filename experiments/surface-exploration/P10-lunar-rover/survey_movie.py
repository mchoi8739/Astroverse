"""Three synchronized RTX views, two illustrative cuts and an all-packing scorecard."""
from collections import defaultdict
from itertools import groupby

import numpy as np

from drive_energy import signals
from hybrid_movie import Sheet, FRAMES, window, movie_file, WHITE, DIM, PANEL, TEAL, GOLD, BG
from survey import ROOT, TOOLS, SEEDS
from survey_clips import EXAMPLE, MOVIES, check_pilot

PILOT = 733
COLOURS = (TEAL,"9bbcff",GOLD)
RED = "ff897b"
END = 480
RECAP = 140


def series(tool,seed,frames):
    data = np.load(ROOT/str(seed)/tool/"drives.npy")
    power = signals(tool,data)[2].sum(axis=1)
    # Six 120 Hz measurements per displayed 20 Hz sample, ending at that pose.
    return [round(float(power[6*f-6:6*f].mean()),1) if 6*f<=len(power) else None for f in frames]


def clips(sheet,i,tool,x):
    check_pilot(PILOT,tool)
    sheet.inputs.extend([movie_file(tool,PILOT),MOVIES/tool/"Study.mp4"])
    # A single master clock keeps the switch at frame 360 and the stop badge
    # aligned to the first 20 Hz sample at or after the 120 Hz cutoff.
    a = i*2
    sheet.graph.extend([
        f"[{a}:v]scale=608:342:flags=lanczos,setsar=1,settb=1/20,setpts=N[a{i}]",
        f"[{a+1}:v]scale=608:342:flags=lanczos,setsar=1,settb=1/20,setpts=N+360[b{i}]",
        f"[v{a}][a{i}]overlay={x}:160:enable='lt(n,360)'[v{a+1}]",
        f"[v{a+1}][b{i}]overlay={x}:160:enable='between(n,360,479)'[v{a+2}]"])


def telemetry(sheet,x,tool,rows):
    # Each number is an electrical estimate for the displayed clip, including all motors.
    values = series(tool,PILOT,FRAMES)+series(tool,EXAMPLE,range(290,410))
    periods = defaultdict(list)
    for v,group in groupby(enumerate(values),key=lambda pair:pair[1]):
        times = [k for k,_ in group]
        periods[v].append(f"between(n,{times[0]},{times[-1]})")
    for value,pieces in periods.items():
        when = ":enable='"+"+".join(pieces)+"'"
        if value is None:
            sheet.label("STOPPED",x+22,552,34,RED,"consolab",when)
        else:
            sheet.label(f"{value:.1f} W",x+22,547,38,WHITE,"consolab",when)
    for seed,start,end in ((PILOT,0,360),(EXAMPLE,360,END)):
        r = next(v for v in rows if v["seed"]==seed)
        when = window(start,end)
        sheet.label("MOTOR EST.",x+22,516,20,DIM,"consolab",when)
        sheet.label("TRACED IN BIN",x+202,516,20,DIM,"consolab",when)
        sheet.label(f"{r['total_g']:.2f} g",x+202,547,36,WHITE,"segoeuib",when)
        sheet.label("PEAK LOAD",x+422,516,20,DIM,"consolab",when)
        sheet.label(f"{r['peak_N']:.2f} N",x+422,547,36,RED if r["status"]=="overload" else WHITE,
                    "segoeuib",when)
        if r["status"]=="overload":
            stop = start+(r["steps"]+5)//6-290
            when = window(stop,end)
            sheet.box(x,444,608,58,BG+"@0.92",when)
            sheet.label(f"Limit exceeded at {r['seconds']:.2f} s    /    frame held",
                        x+20,459,24,RED,"segoeuib",when)


def board(sheet,x,rows):
    """Keep the same ascending seed order in all three grids."""
    when = window(END,END+RECAP)
    sheet.box(x,160,608,446,PANEL,when)
    counts = [0,0,0,0]
    colours = (TEAL,GOLD,RED,"95a5b4")
    for i,r in enumerate(rows):
        index = 2 if r["status"]=="overload" else 3 if r["empty"] else 0 if r["mixed"] else 1
        counts[index] += 1
        sheet.box(x+25+i%10*56,175+i//10*27,50,21,colours[index],when)
    for j,(v,label) in enumerate(zip(counts,("Mixed sample","Single material","Load stop","Empty bin"))):
        xp,yp = x+26+(j%2)*282,477+j//2*56
        sheet.box(xp,yp+8,15,15,colours[j],when)
        sheet.label(label,xp+25,yp,23,WHITE,"segoeui",when)
        sheet.label(str(v),f"{xp+246}-text_w",yp,25,colours[j],"consolab",when)


def summary(sheet,x,r,accent,scale):
    sheet.box(x,680,608,363,PANEL)
    sheet.label("MASS PER ATTEMPT",x+22,702,20,DIM,"consolab")
    sheet.label("YIELD PER JOULE",x+323,702,20,DIM,"consolab")
    sheet.label(f"{r['mean_g']:.2f} g",x+20,736,43,WHITE)
    sheet.label(f"{r['g_per_J']:.3f} g/J",x+321,736,43,accent)
    sheet.box(x+22,803,562,10,"334753")
    sheet.box(x+22,803,round(562*r["g_per_J"]/scale),10,accent)
    for j,(label,val) in enumerate((
            ("Mean motor input",f"{r['motor_W']:.3f} W"),
            ("Energy per attempt",f"{r['J_per_attempt']:.2f} J"),
            ("Missed mixed sample",f"{r['mixed_fail_pct']:.0f}%"),
            ("95% Wilson interval",f"{r['low_pct']:.1f} to {r['high_pct']:.1f}%"))):
        y = 841+46*j
        sheet.label(label,x+22,y,26,DIM if j==3 else WHITE,"segoeui")
        sheet.label(val,f"{x+582}-text_w",y,26,DIM if j==3 else WHITE,"consolab")


def render(groups,summaries,*,preview=False):
    count = len(groups[TOOLS[0]])
    if not preview and count!=len(SEEDS):
        raise ValueError("A published scorecard needs all matched trials")
    sheet = Sheet(1920,1080,END+RECAP)
    sheet.label("ASTROVERSE   /   P10-SR",34,33,26,TEAL,"consolab")
    sheet.label("Lunar sample return",498,20,43)
    phases = [(0,"Inspect"),(40,"Cut"),(94,"Closure    /    0.25x"),(120,"Curl"),(160,"Lift"),
              (200,"Pour"),(320,"Inspect bin"),(360,"Cut"),(413,"Contact    /    0.25x"),
              (435,"15 N limit"),(480,"One square per packing")]
    for j,(a,name) in enumerate(phases):
        b = phases[j+1][0] if j+1<len(phases) else END+RECAP
        left = "731 to 830" if a>=END else "Seed "+str(PILOT if a<360 else EXAMPLE)
        sheet.label(left+"    /    "+name,"1888-text_w",29,30,GOLD,"segoeuib",window(a,b))
    label = "PREVIEW" if preview else "SURVEY"
    sheet.label(f"{label}     /     {count} matched packings     /     {3*count} attempts",
                33,628,24,TEAL,"consolab")
    sheet.label("Estimated electrical input    /    Stops count as zero yield","1887-text_w",624,24,DIM,"segoeui")
    scale = max(r["g_per_J"] for r in summaries)
    for i,(tool,title,colour) in enumerate(zip(TOOLS,("Talon","Sweep","Talon + Sweep"),COLOURS)):
        x = 32+i*624
        clips(sheet,i,tool,x)
        sheet.box(x,94,608,66,PANEL)
        sheet.box(x,94,6,66,colour)
        sheet.label(title,x+22,105,36,WHITE)
        sheet.label(f"0{i+1}",f"{x+583}-text_w",113,26,colour,"consolab")
        sheet.box(x,502,608,104,PANEL)
        telemetry(sheet,x,tool,groups[tool])
        board(sheet,x,groups[tool])
        summary(sheet,x,next(r for r in summaries if r["tool"]==tool),colour,scale)
    sheet.styles.extend(["settb=1/20","setpts='N+3*clip(N-94,0,26)+3*clip(N-413,0,22)'","fps=20"])
    target = "preview.mp4" if preview else "P10-SR-Survey-100.mp4"
    sheet.save(ROOT/target,extra_frames=144)
