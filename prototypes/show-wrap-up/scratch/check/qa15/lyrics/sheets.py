import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\15-Creep.mp4"
L = json.load(open("resolved.json"))
plan = json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\15-plan.v3.json", encoding="utf-8"))
shots = plan["shots"]
cuts = [s["start"] for s in shots]
print("shots", len(shots), "end", shots[-1]["end"])
fl = [(s["start"], int(s.get("flash_frames") or 0), s.get("special")) for s in shots if s.get("flash_frames") or s.get("special")]
for l in L:
    inside = [c for c in cuts if l["t0"] < c < l["t1"]]
    fli = [(round(a,2), n, sp) for a, n, sp in fl if l["t0"] - 0.3 < a < l["t1"]]
    print(f"{l['t0']:.2f}-{l['t1']:.2f} {'/'.join(w for w,_,_ in l['words'])[:40]:40} cuts_inside={len(inside)} dur={l['t1']-l['t0']:.1f} flashes/special={fli}")
times = []
for l in L:
    times += [("full", l["words"][-1][1] + 0.25), ("pre-end", l["t1"] - 0.1), ("post", l["t1"] + 0.2)]
times += [("intro", t) for t in (2, 8, 14, 20, 23.5, 24.5)] + [("falsetto", t) for t in (177, 178.8, 180, 181.5, 183, 184.5, 185.9, 187.5)] + [("tail", t) for t in (233, 235, 237, 239, 240.5)]
times = sorted(set((k, round(t, 2)) for k, t in times), key=lambda x: x[1])
os.makedirs("f", exist_ok=True)
def grab(i_kt):
    i, (k, t) = i_kt
    o = f"f/{i:03d}.jpg"
    lab = f"{t:.2f} {k}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1", "-vf",
        f"crop=1920:1440:320:0,scale=800:600,drawtext=fontfile='C\:/Windows/Fonts/segoeuib.ttf':text='{lab}':fontsize=22:fontcolor=yellow:borderw=2:x=8:y=8", "-q:v", "3", o])
    return o
with ThreadPoolExecutor(8) as ex: fs = list(ex.map(grab, enumerate(times)))
n = 0
for q in range(0, len(fs), 12):
    grp = fs[q:q+12]
    while len(grp) % 4: grp.append(grp[-1])
    ins = sum((["-i", g] for g in grp), [])
    rows = len(grp)//4
    lay = "|".join(f"{(i%4)*800}_{(i//4)*600}" for i in range(len(grp)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", f"xstack=inputs={len(grp)}:layout={lay}", "-q:v", "4", f"sheet{n:02d}.jpg"]); n += 1
print("frames", len(fs), "sheets", n)
