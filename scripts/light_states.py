"""Calibration layer 0, step 1: the stage light's colour over a song, measured on the reference camera (a static wide).
GPU: NVDEC -> scale_cuda 480x270 at 4 fps -> RGB/HSV on CUDA. The light = saturated, lit pixels of the UPPER part of the
frame (stage, curtain, haze; the crowd below excluded). Per sample: share of those pixels per hue class; per second the
dominant class, its purity and the lit share. Classes (deg): red 345-15, orange 15-40, yellow 40-70, green 70-160,
cyan 160-200, blue 200-260, violet 260-290, magenta 290-345.
Feeds calib_per_light.py (cameras matched per light class), calib_sheets.py (one moment per light) and the renderer.
Usage: python light_states.py <reference clip> <offset_s song->file> <out.json> [--upper 0.55] [--fps 4]"""
import argparse, collections, json, subprocess, sys, os
import numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_text as STX
ap = argparse.ArgumentParser()
ap.add_argument("clip"); ap.add_argument("offset", type=float); ap.add_argument("out")
ap.add_argument("--upper", type=float, default=0.55); ap.add_argument("--fps", type=float, default=4)
a = ap.parse_args()
W, H = 480, 270
p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", a.clip,
                    "-vf", f"fps={a.fps},scale_cuda=w={W}:h={H}:format=nv12,hwdownload,format=nv12", "-f", "rawvideo", "-"], capture_output=True)
buf = np.frombuffer(p.stdout, np.uint8); fs = W * H * 3 // 2; n = len(buf) // fs
CL = [("red", 345, 15), ("orange", 15, 40), ("yellow", 40, 70), ("green", 70, 160), ("cyan", 160, 200), ("blue", 200, 260),
      ("violet", 260, 290), ("magenta", 290, 345)]
rows = []
with torch.inference_mode():
    for i in range(n):
        x = STX.nv12_to_rgb(torch.from_numpy(buf[i * fs:(i + 1) * fs].copy()).cuda().view(H * 3 // 2, W), W, H, False)[:, : int(H * a.upper)]
        mx, _ = x.max(0); mn, _ = x.min(0); c = mx - mn; s = c / mx.clamp(min=1e-4); r, g, b = x
        h = torch.where(mx == r, ((g - b) / c.clamp(min=1e-4)) % 6, torch.where(mx == g, (b - r) / c.clamp(min=1e-4) + 2, (r - g) / c.clamp(min=1e-4) + 4)) * 60
        m = (s > 0.35) & (mx > 0.18); hv = h[m]; tot = max(int(m.sum()), 1)
        sh = {nm: round(int((((hv >= lo) | (hv < hi)) if lo > hi else ((hv >= lo) & (hv < hi))).sum()) / tot, 3) for nm, lo, hi in CL}
        rows.append(dict(t=round(i / a.fps + a.offset, 2), lit_share=round(tot / m.numel(), 3), share=sh))
sec = []
for s0 in range(int(rows[-1]["t"]) + 1):
    rr = [r for r in rows if s0 <= r["t"] < s0 + 1 and r["lit_share"] > 0.02]
    if not rr:
        continue
    avg = {k: float(np.mean([r["share"][k] for r in rr])) for k in rr[0]["share"]}
    dom = max(avg, key=avg.get)
    sec.append(dict(t=s0, dominant=dom, purity=round(avg[dom], 3), lit=round(float(np.mean([r["lit_share"] for r in rr])), 3),
                    shares={k: round(v, 3) for k, v in avg.items()}))
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
json.dump(dict(per_second=sec), open(a.out, "w"), indent=0)
print("seconds per dominant light:", dict(collections.Counter(s["dominant"] for s in sec).most_common()))
