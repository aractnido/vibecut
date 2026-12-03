"""No-regression check between two Creep cuts (the band leader 2026-11-28: "I'm already happy with the video ... don't regress it").
Per shot of the NEW plan: mean luma of each cut, luma difference, and picture similarity (correlation of 160x120 grey
thumbnails, edge strip excluded, a light blur so grain doesn't count), sampled at 3 points per shot. Expected changes
(GoPro2 shots and the v4 inserts) are labelled; anything else that moved is flagged.
GPU decode via ffmpeg -hwaccel cuda; tiny CPU math on thumbnails.
Usage: py -3.12 regress_cut.py OLD.mp4 NEW.mp4 PLAN.json"""
import json, subprocess, sys
import numpy as np

old, new, plan = sys.argv[1:4]
P = json.load(open(plan, encoding="utf-8"))["shots"]


def thumbs(path, ts):
    out = []
    for t in ts:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", "%.3f" % t, "-i", path, "-frames:v", "1",
                              "-vf", "crop=1800:1440:440:0,scale=160:128,gblur=sigma=1.2,format=gray", "-f", "rawvideo", "-"],
                             capture_output=True).stdout
        out.append(np.frombuffer(raw, np.uint8).astype(np.float32) / 255 if len(raw) == 160 * 128 else None)
    return out


rows = []
for s in P:
    if s["dur"] < 0.35:
        continue
    ts = [s["start"] + s["dur"] * q for q in (0.25, 0.5, 0.75)]
    a, b = thumbs(old, ts), thumbs(new, ts)
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if not pairs:
        continue
    la = float(np.mean([x.mean() for x, _ in pairs])); lb = float(np.mean([y.mean() for _, y in pairs]))
    r = float(np.mean([np.corrcoef(x, y)[0, 1] for x, y in pairs]))
    exp = "GoPro2" if s["camera"] == "GoPro2" else ("v4 insert" if "[v4]" in s.get("why", "") else "")
    rows.append((s["i"], s["start"], s["camera"], s["framing"], la, lb, r, exp))
flag = [x for x in rows if not x[7] and (x[6] < 0.90 or abs(x[5] - x[4]) > 0.03)]
print(f"{len(rows)} shots compared; flagged (unexpected change: similarity < 0.90 or luma moved > 0.03): {len(flag)}")
for x in rows:
    mark = "FLAG" if x in flag else ("exp " if x[7] else "    ")
    if mark != "    " or x[6] < 0.95:
        print(f"{mark} #{x[0]:3d} {int(x[1]//60)}:{x[1]%60:05.2f} {x[2]:14s} {x[3]:14s} luma {x[4]:.3f}->{x[5]:.3f}  sim {x[6]:.3f}  {x[7]}")
same = [x[6] for x in rows if not x[7]]
print(f"unchanged shots: similarity median {np.median(same):.3f}, min {min(same):.3f}; luma diff median {np.median([x[5]-x[4] for x in rows if not x[7]]):+.4f}")
