"""Calibration layer 0, step 1: the stage light's colour over the song, measured on the Nikon (the reference, a static wide).
GPU: NVDEC -> scale_cuda 480x270 at 4 fps -> RGB/HSV on CUDA. The light = saturated, lit pixels of the UPPER 55 % of the
frame (stage, curtain, haze; the crowd below is excluded). Per sample: share of those pixels per hue class; per second the
dominant class and its purity. Classes (deg): red 345-15, orange 15-40, yellow 40-70, green 70-160, cyan 160-200,
blue 200-260, violet 260-290, magenta 290-345.
Out: _derived/check/calib/light_states_NN.json. Usage: <gpu python> light_index.py NN   (generic copy of light_states.py, which is the Creep run)"""
import json, subprocess, sys
import numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO/scripts")
import stage_text as STX
N_ = sys.argv[1]; _c = json.load(open(rf"$VIBECUT_SHOW_ROOT/_derived/overnight/cams_{N_}.json", encoding="utf-8"))["cams"]["Nikon"][0]
SRC = _c[0]; OFF = float(_c[1]); W, H, FPS = 480, 270, 4      # song t = file t + OFF
p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", SRC,
                    "-vf", f"fps={FPS},scale_cuda=w={W}:h={H}:format=nv12,hwdownload,format=nv12", "-f", "rawvideo", "-"], capture_output=True)
buf = np.frombuffer(p.stdout, np.uint8); fs = W * H * 3 // 2; n = len(buf) // fs
CL = [("red", 345, 15), ("orange", 15, 40), ("yellow", 40, 70), ("green", 70, 160), ("cyan", 160, 200), ("blue", 200, 260),
      ("violet", 260, 290), ("magenta", 290, 345)]
rows = []
with torch.inference_mode():
    for i in range(n):
        x = STX.nv12_to_rgb(torch.from_numpy(buf[i * fs:(i + 1) * fs].copy()).cuda().view(H * 3 // 2, W), W, H, False)[:, : int(H * 0.55)]
        mx, _ = x.max(0); mn, _ = x.min(0); c = mx - mn; s = c / mx.clamp(min=1e-4)
        r, g, b = x
        h = torch.where(mx == r, ((g - b) / c.clamp(min=1e-4)) % 6, torch.where(mx == g, (b - r) / c.clamp(min=1e-4) + 2, (r - g) / c.clamp(min=1e-4) + 4)) * 60
        m = (s > 0.35) & (mx > 0.18)
        hv = h[m]; tot = max(int(m.sum()), 1)
        sh = {}
        for nm, a, bb in CL:
            sel = ((hv >= a) | (hv < bb)) if a > bb else ((hv >= a) & (hv < bb))
            sh[nm] = round(int(sel.sum()) / tot, 3)
        rows.append(dict(t=round(i / FPS + OFF, 2), lit_share=round(tot / m.numel(), 3), share=sh, luma=round(float((0.2126 * r + 0.7152 * g + 0.0722 * b).mean()), 3)))
sec = []
for s0 in range(int(rows[-1]["t"]) + 1):
    rr = [r for r in rows if s0 <= r["t"] < s0 + 1 and r["lit_share"] > 0.02]
    if not rr: continue
    avg = {k: float(np.mean([r["share"][k] for r in rr])) for k in rr[0]["share"]}
    dom = max(avg, key=avg.get)
    sec.append(dict(t=s0, dominant=dom, purity=round(avg[dom], 3), lit=round(float(np.mean([r["lit_share"] for r in rr])), 3), shares={k: round(v, 3) for k, v in avg.items()}))
json.dump(dict(per_second=sec), open(rf"$VIBECUT_SHOW_ROOT/_derived/check/calib/light_states_{N_}.json", "w"), indent=0)
import collections
print("seconds per dominant light:", dict(collections.Counter(s["dominant"] for s in sec).most_common()))
for k in [c[0] for c in CL]:
    best = sorted([s for s in sec if s["dominant"] == k and True], key=lambda s: -s["purity"])[:4]
    print(f"  {k:8s}", [(s['t'], s['purity']) for s in best])
