import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\15-Creep.mp4"
L = json.load(open("resolved.json"))
T = set()
for l in L:
    T |= {round(l["words"][-1][1] + 0.25, 2), round(l["t1"] - 0.1, 2), round(l["t1"] + 0.2, 2)}
T |= {25.0, 26.0, 27.3, 27.6, 72.0, 73.3, 74.2, 74.4, 148, 150, 152.6, 155, 157.5, 159.5, 160.6, 163, 166.0, 166.95, 167.0, 167.2, 168.22, 168.26, 168.4, 169.5, 172, 175, 177.2, 178.8, 180, 181.5, 183, 184.5, 185.9, 187.5, 188.9, 189.3, 194.0, 194.3, 195.3, 2, 12, 22, 231, 234, 238}
T = sorted(T)
def grab(i_t):
    i, t = i_t; o = f"r2/{i:03d}.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1", "-vf",
        f"crop=1920:1440:320:0,scale=800:600,drawtext=fontfile='C\:/Windows/Fonts/segoeuib.ttf':text='{t:.2f}':fontsize=22:fontcolor=yellow:borderw=2:x=8:y=8", "-q:v", "3", o]); return o
with ThreadPoolExecutor(8) as ex: fs = list(ex.map(grab, enumerate(T)))
n = 0
for q in range(0, len(fs), 16):
    g = fs[q:q+16]
    while len(g) % 4: g.append(g[-1])
    ins = sum((["-i", x] for x in g), [])
    lay = "|".join(f"{(i%4)*800}_{(i//4)*600}" for i in range(len(g)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", f"xstack=inputs={len(g)}:layout={lay},scale=2400:-2", "-q:v", "4", f"r2/sheet{n:02d}.jpg"]); n += 1
print(len(fs), n)
