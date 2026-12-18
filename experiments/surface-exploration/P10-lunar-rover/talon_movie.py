"""Compare measured Talon poses, load and control signals on a common clock."""
from collections import defaultdict
from itertools import groupby

import numpy as np

from hybrid_movie import Sheet, FRAMES, window, WHITE, DIM, PANEL, TEAL, GOLD, BG
from talon_clips import EXAMPLES, checked_movie
from talon_report import PROGRAM
from talon_study import dest, ROOT, MODES

RED = "ff8275"
TRACK = "344956"
CUT = FRAMES[40:160]
# Master frame, displayed source poses, beginning and end of 4x inspection window.
CASES = ((0,FRAMES,88,110),(360,FRAMES[40:],410,432),(680,CUT,714,736))
END = 800
RECAP = 160
MOVIE = ROOT/"P10-SR-Talon-Adaptive.mp4"


def place(sheet,mode,seed,x,row,start,frames):
    """Trim the stop pose inclusively and hold that exact frame until the next case."""
    i = len(sheet.inputs)
    sheet.inputs.append(checked_movie(mode,seed))
    cut_only = row["status"]=="overload" or seed==EXAMPLES[-1]
    src = CUT if cut_only else FRAMES
    first = src.index(frames[0])
    count = len(frames)
    if row["status"]=="overload":
        count = frames.index((row["steps"]+5)//6)+1
    sheet.graph.extend([
        f"[{i}:v]trim=start_frame={first}:end_frame={first+count},scale=896:504:flags=lanczos,"
        f"setsar=1,settb=1/20,setpts=N+{start}[case{i}]",
        f"[v{i}][case{i}]overlay={x}:162:repeatlast=1{window(start,start+len(frames))}[v{i+1}]"])


def series(mode,seed,frames):
    path = dest(mode,seed)
    contact = np.load(path/"contact.npy")
    drives = np.load(path/"drives.npy")
    for f in frames:
        end = min(f*6,len(contact))
        load = contact[(f-1)*6:end,0]
        force = float(load.max()) if len(load) else float(contact[-1,0])
        offset = max(0.,-drives[end-1,5]-PROGRAM[end-1][2])
        actual = contact[end-1,2]*100
        yield round(force,1),round(offset,2),round(actual)


def instruments(sheet,x,values,accent):
    when = window(0,END)
    sheet.box(x,666,896,137,PANEL,when)
    for index,(dx,label,fmt) in enumerate(((20,"CONTACT   /   50 ms MAX","{:.1f} N"),
                                           (409,"BOOM OFFSET","{:.2f} deg"),
                                           (683,"CLAW CLOSED","{}%"))):
        sheet.label(label,x+dx,682,21,DIM,"consolab",when)
        periods = defaultdict(list)
        for v,g in groupby(enumerate(values),key=lambda pair:pair[1][index]):
            ticks = [k for k,_ in g]
            periods[v].append(f"between(n,{ticks[0]},{ticks[-1]})")
        if index==0:
            sheet.box(x+20,773,334,7,TRACK,when)
        for v,pieces in periods.items():
            show = ":enable='"+"+".join(pieces)+"'"
            color = RED if index==0 and v>15 else accent if index==1 and v>0 else WHITE
            sheet.label(fmt.format(v),x+dx,718,41,color,"consolab",show)
            if index==0:
                sheet.box(x+20,773,round(334*min(v/15,1)),7,RED if v>15 else accent,show)


def outcome(row):
    if row["status"]=="overload":
        return 2
    return 0 if row["mixed"] else 3 if row["empty"] else 1


def board(sheet,x,rows,other,accent):
    when = window(END,END+RECAP)
    sheet.box(x,162,896,641,PANEL,when)
    sheet.label("SEEDS    731   >   830",x+26,192,24,DIM,"consolab",when)
    sheet.label("OUTCOMES",x+530,192,24,DIM,"consolab",when)
    colors = (TEAL,GOLD,RED,DIM)
    counts = [0]*4
    for i,r in enumerate(rows):
        j = outcome(r)
        counts[j] += 1
        px,py = x+26+(i%10)*46,246+(i//10)*44
        sheet.box(px,py,39,36,colors[j],when)
        if r["mixed"]!=other[i]["mixed"]:
            sheet.box(px+15,py+13,9,9,BG,when)
    for j,(count,text) in enumerate(zip(counts,("Soil + rock","Single material","Load stop","Empty transfer"))):
        y = 260+64*j
        sheet.box(x+531,y+9,16,16,colors[j],when)
        sheet.label(text,x+562,y,26,WHITE,"segoeui",when)
        sheet.label(str(count),f"{x+864}-text_w",y,29,colors[j],"consolab",when)
    sheet.label("MIXED SAMPLE",x+531,566,23,DIM,"consolab",when)
    sheet.label(f"{counts[0]} / 100",x+530,605,49,accent,"segoeuib",when)
    sheet.label("Black dots mark pairs with a change in mixed-sample success.",
                x+26,732,26,WHITE,"segoeui",when)


def score(sheet,x,r,accent):
    sheet.box(x,835,896,161,PANEL)
    sheet.box(x,835,896,4,accent)
    for j,(title,value) in enumerate((
            ("MIXED / 100",str(r["mixed"])),("STOPS",str(r["overloads"])),
            ("g / TRY",f"{r['mean_g']:.2f}"),("MEAN W",f"{r['motor_W']:.3f}"),
            ("g / J",f"{r['g_per_J']:.3f}"))):
        dx = x+24+j*177
        sheet.label(title,dx,868,22,DIM,"consolab")
        sheet.label(value,dx,910,40,accent if j in (0,4) else WHITE,"consolab")


def render(groups,summary):
    sheet = Sheet(1920,1080,END+RECAP)
    sheet.label("P10-SR    /    TALON",44,30,34,TEAL)
    sheet.label("100 paired packings    /    15 N cutoff    /    motor input estimated across all attempts",
                45,1025,25,DIM,"segoeui")
    sheet.label("ASTROVERSE     /     LUNAR ROBOTICS", "1874-text_w",1027,22,DIM,"consolab")
    for n,(seed,(start,frames,slow,normal)) in enumerate(zip(EXAMPLES,CASES)):
        end = start+len(frames)
        when = window(start,end)
        sheet.label(f"0{n+1}    /    PACKING   {seed}",480,35,26,WHITE,"consolab",when)
        for name,g in groupby(enumerate(frames),key=lambda p:
                "TOOL" if p[1]<80 else "CUT AND CLOSE" if p[1]<410 else
                "LIFT" if p[1]<540 else "RELEASE" if p[1]<1016 else "BIN CHECK"):
            ticks = [t+start for t,_ in g]
            sheet.label(name,1130,35,26,WHITE,"consolab",window(ticks[0],ticks[-1]+1))
        for a,b,speed in ((start,slow,"1.00x"),(slow,normal,"0.25x"),(normal,end,"1.00x")):
            sheet.label(speed,"1872-text_w",33,29,GOLD if a==slow else DIM,"consolab",window(a,b))
    gained = sum(a["mixed"]>f["mixed"] for f,a in zip(*groups.values()))
    lost = sum(a["mixed"]<f["mixed"] for f,a in zip(*groups.values()))
    sheet.label(f"ALL 100 PAIRS    /    Adaptive control gained {gained} mixed returns and lost {lost}",
                478,34,29,WHITE,"segoeuib",window(END,END+RECAP))
    for i,(mode,x,accent,title) in enumerate(zip(MODES,(44,980),(GOLD,TEAL),("Fixed Talon","Adaptive Talon"))):
        rows = groups[mode]
        sheet.box(x,89,896,73,PANEL)
        sheet.box(x,89,6,73,accent)
        sheet.label(title,x+21,105,36,accent)
        values = []
        for seed,(start,frames,_,_) in zip(EXAMPLES,CASES):
            end = start+len(frames)
            row = next(r for r in rows if r["seed"]==seed)
            place(sheet,mode,seed,x,row,start,frames)
            values.extend(series(mode,seed,frames))
            sheet.label(f"FINAL BIN    {row['total_g']:.2f} g",f"{x+873}-text_w",112,
                        27,WHITE,"consolab",window(start,end))
            if row["status"]=="overload":
                trip = start+frames.index((row["steps"]+5)//6)
                when = window(trip,end)
                sheet.box(x,596,896,70,BG+"@0.94",when)
                sheet.label(f"STOP   /   {row['peak_N']:.2f} N at {row['seconds']:.3f} s      FRAME HELD",
                            x+21,616,28,RED,"consolab",when)
        instruments(sheet,x,values,accent)
        board(sheet,x,rows,groups[MODES[1-i]],accent)
        score(sheet,x,summary[i],accent)
    extra = sum(3*(b-a) for _,_,a,b in CASES)
    warp = "".join(f"+3*clip(N-{a},0,{b-a})" for _,_,a,b in CASES)
    sheet.styles.extend(["settb=1/20",f"setpts='N{warp}'","fps=20"])
    sheet.save(MOVIE,extra_frames=extra)
