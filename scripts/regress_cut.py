"""No-regression check between two cuts of a song (the user already loves the approved cut; a fix round must not move
anything it did not mean to).
Per shot of the NEW plan: mean luma of each cut, luma difference, and picture similarity (correlation of 160x128 grey
thumbnails with a light blur so grain doesn't count; the left edge strip excluded), at 3 points per shot. Shots whose
camera is in --expect-cameras, or whose plan "why" contains --expect-tag, are labelled expected; anything else that
moved is FLAGGED. A flag that is a planned re-timing (a shot that now starts a beat earlier) is fine -- read each one.
GPU decode (ffmpeg -hwaccel cuda); tiny CPU math on thumbnails.
Usage: python regress_cut.py OLD.mp4 NEW.mp4 PLAN.json [--expect-cameras CamA,CamB] [--expect-tag "[v4]"] [--picture X,W,H]"""
import argparse, json, subprocess
import numpy as np
ap = argparse.ArgumentParser()
ap.add_argument("old"); ap.add_argument("new"); ap.add_argument("plan")
ap.add_argument("--expect-cameras", default=""); ap.add_argument("--expect-tag", default=None)
ap.add_argument("--picture", default="320,1920,1440", help="x,w,h of the picture inside the frame")
a = ap.parse_args()
px, pw, ph = [int(v) for v in a.picture.split(",")]
EXPC = set(filter(None, a.expect_cameras.split(",")))
Pl = json.load(open(a.plan, encoding="utf-8"))["shots"]


def thumbs(path, ts):
    out = []
    for t in ts:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", "%.3f" % t, "-i", path, "-frames:v", "1",
                              "-vf", f"crop={pw - 120}:{ph}:{px + 120}:0,scale=160:128,gblur=sigma=1.2,format=gray", "-f", "rawvideo", "-"],
                             capture_output=True).stdout
        out.append(np.frombuffer(raw, np.uint8).astype(np.float32) / 255 if len(raw) == 160 * 128 else None)
    return out


rows = []
for s in Pl:
    if s["dur"] < 0.35:
        continue
    ts = [s["start"] + s["dur"] * q for q in (0.25, 0.5, 0.75)]
    pairs = [(x, y) for x, y in zip(thumbs(a.old, ts), thumbs(a.new, ts)) if x is not None and y is not None and x.std() > 1e-3 and y.std() > 1e-3]
    if not pairs:
        continue
    la = float(np.mean([x.mean() for x, _ in pairs])); lb = float(np.mean([y.mean() for _, y in pairs]))
    r = float(np.mean([np.corrcoef(x, y)[0, 1] for x, y in pairs]))
    exp = "camera" if s["camera"] in EXPC else ("planned" if a.expect_tag and a.expect_tag in s.get("why", "") else "")
    rows.append((s["i"], s["start"], s["camera"], s.get("framing", ""), la, lb, r, exp))
flag = [x for x in rows if not x[7] and (x[6] < 0.90 or abs(x[5] - x[4]) > 0.03)]
print(f"{len(rows)} shots compared; flagged (unexpected: similarity < 0.90 or luma moved > 0.03): {len(flag)}")
for x in rows:
    mark = "FLAG" if x in flag else ("exp " if x[7] else "    ")
    if mark != "    " or x[6] < 0.95:
        print(f"{mark} #{x[0]:3d} {int(x[1] // 60)}:{x[1] % 60:05.2f} {x[2]:14s} {x[3]:14s} luma {x[4]:.3f}->{x[5]:.3f}  sim {x[6]:.3f}  {x[7]}")
same = [x[6] for x in rows if not x[7]]
if same:
    print(f"unchanged shots: similarity median {np.median(same):.3f}, min {min(same):.3f}")
