"""Assemble synchronized RTX excerpts on Windows with FFmpeg."""

import os
from pathlib import Path
import shutil
import subprocess

from scoop_tools import ROOT, TOOLS, folder
from scoop_render import CLIPS
from scoops import packing, summarize

NAMES = ("Open scoop", "Excavator bucket", "Rock rake", "Hooded scoop", "Sliding gate")
PHASES = ("Tool geometry", "Cut and curl", "Lift", "Pour", "Inspect bin")
BG, CARD, INK, SUB, SUN = "0b1017", "17212c", "f2f4f6", "b0c0cf", "ffb756"


def assemble(seed, fingers=False, overview=False):
    if fingers:
        import finger_tools as ft
        tools = TOOLS+ft.TOOLS if overview else ft.TOOLS
    else:
        tools = TOOLS
    encoder = os.environ.get("FFMPEG_EXE") or shutil.which("ffmpeg")
    if not encoder:
        encoder = next((ROOT.parent/"video-tools/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"),None)
    if not encoder:
        raise FileNotFoundError("FFmpeg with drawtext and libx264 required")
    inputs, rows = [], []
    reference = packing(folder("original",seed)) if overview else None
    for tool in tools:
        path = folder(tool,seed)
        if overview and packing(path)!=reference:
            raise ValueError(f"Different initial conditions for {tool} at seed {seed}")
        movie = path/"Study.mp4"
        row = summarize(tool, seed)
        if (row["status"] != "complete" or not movie.exists()
                or movie.stat().st_mtime_ns < (path/"Regolith-replay.usdc").stat().st_mtime_ns):
            raise ValueError(f"Render a current, complete video for {tool} at seed {seed}")
        inputs.extend(["-i",str(movie)])
        rows.append(row)
    if fingers and not overview:
        from finger_movie import grid
        return grid(encoder, inputs, rows, seed)
    frames = sum(b-a for a,b in CLIPS)
    steps = [f"color=0x{BG}:s=1920x1080:r=20:d={frames/20}[v0]"]
    fonts = (Path(os.environ["WINDIR"])/"Fonts").as_posix().replace(":",r"\:")
    style = []

    def text(string,x,y,size,color=INK,font="segoeuib",when=""):
        style.append(f"drawtext=fontfile='{fonts}/{font}.ttf':text='{string}':"
                     f"x={x}:y={y}:fontsize={size}:fontcolor=0x{color}:text_shaping=1{when}")

    def rect(x,y,w,h,color,when=""):
        style.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=0x{color}:t=fill{when}")

    if overview:
        from finger_movie import NAMES as new_names, LIT
        text("ASTROVERSE    /    P10-SR",48,21,23,LIT,"consolab")
        text(f"Seed {seed}     /     Traced mass in bin 01",520,14,29)
        start = 0
        for phase,(a,b) in zip(PHASES,CLIPS):
            end = start+b-a
            text(phase,"1870-text_w",14,29,SUN,"segoeuib",f":enable='between(n,{start},{end-1})'")
            start = end
        for i,(name,row) in enumerate(zip(NAMES+new_names,rows)):
            x,y = 48+612*(i%3), 60+338*(i//3)
            steps.extend([f"[{i}:v]scale=600:338:flags=lanczos,setsar=1[t{i}]",
                          f"[v{i}][t{i}]overlay={x}:{y}:shortest=1[v{i+1}]"])
            rect(x,y+290,600,42,BG+"@0.90")
            rect(x,y+332,600,6,BG)
            rect(x,y+290,6,42,SUN if i<len(TOOLS) else LIT)
            text(name,x+18,y+296,26)
            text(f"{row['total_g']:.2f} g",f"{x+584}-text_w",y+296,26,LIT if row["mixed"] else INK)
        target = ft.ROOT/f"P10-SR-Nine-{seed}.mp4"
        return encode(encoder,inputs,steps,style,target,len(rows))

    rect(40,36,6,65,SUN)
    text("ASTROVERSE     /     P10-SR",64,33,20,SUN,"consolab")
    text("Lunar sampling",62,60,45)
    text(f"SEED  {seed}     /     1.62 m/s²     /     120 Hz", "1880-text_w",43,24,SUB,"consola")
    text("Final mass retained in bin 01", "1880-text_w",79,23,INK,"segoeui")
    for i,(name,row) in enumerate(zip(NAMES,rows)):
        x,y = 40+(i%3)*620, 146+(i//3)*454
        steps.extend([f"[{i}:v]scale=600:338:flags=lanczos,setsar=1[t{i}]",
                      f"[v{i}][t{i}]overlay={x}:{y}:shortest=1[v{i+1}]"])
        rect(x,y+338,600,88,CARD)
        text(f"0{i+1}",x+17,y+356,25,SUN,"consolab")
        text(name,x+67,y+353,28)
        text(f"{row['total_g']:.2f} g",f"{x+582}-text_w",y+353,28)
        text(f"Soil  {row['soil_g']:.2f} g     /     Rock  {row['rock_g']:.2f} g",
             x+67,y+392,19,SUB,"consola")
    rect(1280,600,600,426,CARD)
    text("OBSERVATION",1314,640,24,SUN,"consolab")
    start = 0
    for i,(label,(a,b)) in enumerate(zip(PHASES,CLIPS)):
        stop = start+b-a
        when = f":enable='between(n,{start},{stop-1})'"
        text(label,1310,695,52,INK,"segoeuib",when)
        text(f"Simulation time   {a/20:.2f} - {b/20:.2f} s",1314,776,24,SUB,"consola",when)
        rect(1314+i*108,849,96,6,"415062")
        rect(1314+i*108,849,96,6,SUN,when)
        start = stop
    text("Matched terrain and arm commands",1314,906,25,INK,"segoeui")
    text("Real-time excerpts   /   Isaac Sim RTX",1314,950,22,SUB,"segoeui")
    target = ROOT/f"P10-SR-Scoops-{seed}.mp4"
    encode(encoder,inputs,steps,style,target,len(rows))


def encode(encoder,inputs,steps,style,target,count):
    steps.append(f"[v{count}]"+",".join(style)+",format=yuv420p[final]")
    partial = target.with_suffix(".partial.mp4")
    subprocess.run([str(encoder),"-y","-v","error",*inputs,
                    "-filter_complex",";".join(steps),"-map","[final]","-an",
                    "-c:v","libx264","-threads","6","-crf","16","-preset","fast",
                    "-movflags","+faststart",str(partial)],check=True)
    partial.replace(target)
    print("Exported",target)
