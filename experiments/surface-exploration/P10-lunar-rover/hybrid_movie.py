"""Render the ten-tool field grid and a measured two-drive close-up from saved takes."""
import csv
from itertools import groupby
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from pxr import Usd, UsdGeom

from finger_control import link_state
from sr_model import BUCKET
from finger_tools import DRIVES, HYBRID_ROOT as ROOT, TOOLS as ACTIVE
from scoop_render import CLIPS
from scoop_tools import TOOLS, folder
from scoops import compare, summarize

NAMES = dict(original="Open scoop", excavator="Excavator", rake="Rake", hood="Hood",
             gate="Sliding gate", talon="Talon", weave="Weave", zipper="Zipper",
             sweep="Sweep", hybrid="Talon + Sweep")
BG, PANEL, DIM, WHITE, GOLD, TEAL = "08131b","132530","aec2cb","f3f8fa","ffc16b","64e2d0"
FRAMES = [f for a,b in CLIPS for f in range(a,b)]


def movie_file(tool,seed):
    path = folder(tool,seed)
    clip = path/"Study.mp4"
    if (not clip.is_file() or clip.stat().st_mtime_ns < (path/"Regolith-replay.usdc").stat().st_mtime_ns
            or summarize(tool,seed)["status"]!="complete"):
        raise ValueError(f"Render the completed {tool} trial on seed {seed} first")
    return clip


class Sheet:
    """Build a video filter graph. Keep long telemetry expressions off the Windows command line."""
    def __init__(self,w,h,frames=len(FRAMES)):
        self.inputs = []
        self.frames = frames
        self.graph = [f"color=c=0x{BG}:s={w}x{h}:r=20:d={frames/20}[v0]"]
        self.styles = []
        self.fonts = (Path(os.environ["WINDIR"])/"Fonts").as_posix().replace(":",r"\:")

    def clip(self,src,x,y,w,h,dry=False):
        n = len(self.inputs)
        self.inputs.append(src)
        source = f"{n}:v"
        if dry:
            # The unloaded sweep starts at frame 20, claw at 31 and release at 60.
            # Align with field frames 346, 357 and 893. The pour excerpt begins at 896.
            assert FRAMES[96]==346 and FRAMES[107]==357 and FRAMES[200]==896
            self.graph.append(f"[{source}]settb=1/20,setpts='N+76+61*gte(N,60)',"
                              "fps=20:start_time=0,tpad=stop=123:stop_mode=clone,setpts=N[synced]")
            source = "synced"
        self.graph.extend([f"[{source}]scale={w}:{h}:flags=lanczos,setsar=1[t{n}]",
                           f"[v{n}][t{n}]overlay={x}:{y}:shortest=1[v{n+1}]"])

    def label(self,text,x,y,size,color=WHITE,font="segoeuib",when=""):
        self.styles.append(f"drawtext=fontfile='{self.fonts}/{font}.ttf':expansion=none:"
                           f"text='{text}':x={x}:y={y}:fontsize={size}:fontcolor=0x{color}{when}")

    def box(self,x,y,w,h,color,when=""):
        if w>0:
            self.styles.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=0x{color}:t=fill{when}")

    def save(self,name,slow=False,*,extra_frames=0):
        encoder = os.environ.get("FFMPEG_EXE") or shutil.which("ffmpeg")
        if not encoder:
            encoder = next((ROOT.parent/"video-tools/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"),None)
        if not encoder:
            raise FileNotFoundError("Set FFMPEG_EXE to FFmpeg with libx264 and drawtext")
        if slow:
            # Repeat the same recorded frames four times in each inspection window.
            self.styles.extend(["settb=1/20","setpts='N+3*clip(N-94,0,26)+3*clip(N-200,0,20)'","fps=20"])
        self.graph.append(f"[v{len(self.inputs)}]"+",".join(self.styles)+",format=yuv420p[final]")
        target = ROOT/name
        temp = target.with_suffix(".partial.mp4")
        with tempfile.TemporaryDirectory(dir=target.parent) as d:
            script = Path(d)/"filter.txt"
            script.write_text(";\n".join(self.graph),encoding="utf-8")
            args = [a for src in self.inputs for a in ("-i",str(src))]
            process = subprocess.run([str(encoder),"-y","-v","error","-progress","pipe:1",*args,
                            "-/filter_complex",str(script),
                            "-map","[final]","-an","-c:v","libx264","-crf","16","-preset","fast",
                            "-threads","6","-movflags","+faststart",str(temp)],check=True,
                            stdout=subprocess.PIPE,text=True)
            counts = [int(s[6:]) for s in process.stdout.splitlines() if s.startswith("frame=")]
            if not counts or counts[-1]!=self.frames+extra_frames+(138 if slow else 0):
                raise ValueError("Incomplete video. Check all input durations and frame rates.")
        temp.replace(target)
        print("Exported", target)


def window(i,j):
    return f":enable='between(n,{i},{j-1})'"


def travel(seed):
    """Read joint travel from each recorded rigid body relative to its own moving pan."""
    take = Usd.Stage.Open(str(folder("hybrid",seed)/"Regolith-replay.usdc"))
    if take.GetTimeCodesPerSecond()!=20:
        raise ValueError("Expected a 20 Hz replay")
    pan = UsdGeom.Xformable(take.GetPrimAtPath(BUCKET))
    for spec in reversed(DRIVES["hybrid"]):
        link = UsdGeom.Xformable(take.GetPrimAtPath(spec.body))
        yield [round(100*link_state(spec,link.GetLocalTransformation(f)*
                                    pan.GetLocalTransformation(f).GetInverse())) for f in FRAMES]


def detail(seed):
    video = Sheet(1920,1080)
    trial = movie_file("hybrid",seed)
    dry = ROOT/"bench"/"hybrid"
    if (dry/"Study.mp4").stat().st_mtime_ns < (dry/"Motion.usdc").stat().st_mtime_ns:
        raise ValueError("Refresh the bench recording")
    results = summarize("hybrid",seed)
    video.clip(trial,32,102,1344,756)
    video.clip(dry/"Study.mp4",1392,102,496,280,dry=True)
    video.label("ASTROVERSE   /   P10-SR",36,39,26,TEAL,"consolab")
    video.label("Talon + Sweep",476,23,50)
    video.label(f"SEED {seed}     /     1.62 m/s²     /     120 Hz","1888-text_w",40,25,DIM,"consola")
    video.box(1392,382,496,476,PANEL)
    video.label("Unloaded reference",1416,398,29)
    video.label("Same command sequence",1417,444,23,DIM,"segoeui")
    video.label("MEASURED FIELD TRAVEL",1417,525,24,TEAL,"consolab")
    for y,title,values,color in zip((592,720),("Sweep","Talon"),travel(seed),(TEAL,GOLD)):
        video.label(title,1416,y,32)
        video.box(1416,y+63,448,12,"304957")
        for value,group in groupby(enumerate(values),key=lambda x:x[1]):
            indices = [k for k,_ in group]
            when = window(indices[0],indices[-1]+1)
            video.label(f"{value}%","1864-text_w",y,35,color,"consolab",when)
            video.box(1416,y+63,round(448*min(1,max(0,value/100))),12,color,when)
    video.box(32,876,1856,170,PANEL)
    video.label("FIELD PHASE",60,902,22,DIM,"consolab")
    phases = [(0,"Inspect"),(40,"Advance"),(94,"Sweep inward"),(107,"Close claw"),
              (120,"Curl"),(160,"Lift"),(200,"Reopen"),(220,"Pour"),(320,"Verify bin")]
    for i,(start,label) in enumerate(phases):
        end = phases[i+1][0] if i+1<len(phases) else len(FRAMES)
        when = window(start,end)
        slow = start in (94,107,200)
        video.label(label,58,953,46,WHITE,"segoeuib",when)
        video.label("0.25x" if slow else "1x",451,967,31,TEAL,"consolab",when)
    for x,key,title,color in [(728,"soil_g","SOIL",TEAL),(1100,"rock_g","ROCK",GOLD),
                              (1484,"total_g","TRACED IN BIN",WHITE)]:
        video.label(title,x,902,22,DIM,"consolab")
        video.label(f"{results[key]:.2f} g",x,953,46,color)
    video.save(f"P10-SR-Hybrid-{seed}.mp4",slow=True)


def overview(seed,seeds):
    if seed not in seeds:
        raise ValueError("Include the video seed in the mean")
    compare(seeds,hybrid=True)
    with (ROOT/("means-"+"-".join(map(str,seeds))+".csv")).open(newline="") as f:
        means = list(csv.DictReader(f))
    sheet = Sheet(2560,1440)
    sheet.label("ASTROVERSE    /    P10-SR",78,24,26,TEAL,"consolab")
    sheet.label(f"Ten collectors     /     Seed {seed}",664,12,43)
    start = 0
    for phase,(a,b) in zip(("Inspect","Cut and curl","Lift","Release","Inspect bin"),CLIPS):
        sheet.label(phase,"2482-text_w",18,36,GOLD,"segoeuib",window(start,start+b-a))
        start += b-a
    cells = [("hybrid",0,0),("talon",2,0),("sweep",3,0),("original",2,1),
             ("excavator",0,2),("rake",1,2),("hood",2,2),
             ("gate",0,3),("weave",1,3),("zipper",2,3)]
    if {t for t,_,_ in cells} != set(TOOLS+ACTIVE+("hybrid",)):
        raise ValueError("Incomplete layout")
    for tool,col,row in cells:
        x,y = 78+604*col,74+340*row
        large = tool=="hybrid"
        w,h = (1196,674) if large else (592,334)
        clip = movie_file(tool,seed)
        sheet.clip(clip,x,y,w,h)
        height = 66 if large else 48
        bar = y+h-height
        size = 38 if large else 28
        sheet.box(x,bar,w,height,BG+"@0.9")
        sheet.box(x,bar,6,height,TEAL if large else "597180")
        sheet.label(NAMES[tool],x+20,bar+8,size)
        grams = summarize(tool,seed)["total_g"]
        sheet.label(f"{grams:.2f} g",f"{x+w-16}-text_w",bar+8,size,TEAL if large else WHITE)
    x,y = 1890,414
    sheet.box(x,y,592,1014,PANEL)
    sheet.label(f"Mean over {len(seeds)} packings",x+25,y+22,36)
    sheet.label("SOIL",x+26,y+88,25,TEAL,"consolab")
    sheet.label("ROCK",x+126,y+88,25,GOLD,"consolab")
    sheet.label("GRAMS / ATTEMPT","2452-text_w",y+88,24,DIM,"consola")
    scale = 532/max(1,max(float(r["mean_total_g"]) for r in means))
    for i,r in enumerate(means):
        top = y+148+i*85
        shade = TEAL if r["tool"]=="hybrid" else WHITE
        sheet.label(NAMES[r["tool"]],x+26,top,29,shade)
        sheet.label(f"{float(r['mean_total_g']):.2f}","2452-text_w",top,28,shade,"consolab")
        soil = round(float(r["mean_soil_g"])*scale)
        rock = round(float(r["mean_rock_g"])*scale)
        sheet.box(x+26,top+46,532,10,"304957")
        sheet.box(x+26,top+46,soil,10,TEAL)
        sheet.box(x+26+soil,top+46,rock,10,GOLD)
    sheet.save(f"P10-SR-Ten-{seed}.mp4")
