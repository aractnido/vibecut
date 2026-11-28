"""Match cameras to each other by measurement, so a multicam edit "feels like the same set of cameras".
Same subject, same light, same moments: the lead performer's tracked body box (head_track.py) on every camera at the same
song times. Per camera: black floor (p0.5 of frame luma), then mean LINEAR RGB of the upper body (top 55 % of the box)
after floor removal; the gains that bring each camera to the reference camera, median over the sample times; plus
saturation and local contrast (box luma p90/p10; a camera with ~3x the reference's contrast wants a gamma in ref_look).
GPU decode (NVDEC), torch.
Config (.json): {"reference": "main", "times": [start, end, step], "out": "metadata/cameras/match_NN.json",
                 "cameras": {"main": {"path": ..., "offset": song->file s, "head_track": ...}, ...}}
These numbers are a starting point, not the answer: grade each camera to the TARGET look (it may need its own exposure
metering, grain scale or palette strength), then compare frames side by side with the user.
Usage: python match_cameras.py config.json   (paths relative to VIBECUT_SHOW_ROOT or the current directory)"""
import json, os, subprocess, sys
import numpy as np, torch
ROOT = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd())
P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
C = json.load(open(sys.argv[1], encoding="utf-8"))
CAMS = {k: (P(v["path"]), float(v["offset"]), P(v["head_track"])) for k, v in C["cameras"].items()}
REF = C["reference"]; T = np.arange(*C["times"])


def grab(path, t):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                       capture_output=True, text=True).stdout.split()[0].strip(",").split(",")
    W, H = int(r[0]), int(r[1])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-noautorotate", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1",
                          "-vf", "format=rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    return torch.frombuffer(bytearray(raw[:W * H * 3]), dtype=torch.uint8).cuda().view(H, W, 3).permute(2, 0, 1).float() / 255


lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
res = {c: [] for c in CAMS}
heads = {c: json.load(open(CAMS[c][2])) for c in CAMS}
for t in T:
    row = {}
    for c, (path, off, _) in CAMS.items():
        h = heads[c]; f = str(int(round((t - off) * h["fps"])))
        if f not in h["frames"]:
            row = None; break
        x0, y0, x1, y1 = [int(v) for v in h["frames"][f][5:9]]
        img = grab(path, t - off)
        Y = 0.2126 * img[0] + 0.7152 * img[1] + 0.0722 * img[2]
        fl = float(torch.quantile(Y.flatten()[::37], 0.005))
        bx = img[:, y0:int(y0 + 0.55 * (y1 - y0)), x0:x1]
        if bx.numel() < 3 * 400:
            row = None; break
        b = ((bx - fl) / (1 - fl)).clamp(0, 1); L = lin(b)
        Yb = 0.2126 * L[0] + 0.7152 * L[1] + 0.0722 * L[2]
        mx, _ = b.max(0); mn, _ = b.min(0)
        row[c] = dict(rgb=L.mean((1, 2)).cpu().numpy(), fl=fl, sat=float(((mx - mn) / (mx + 1e-4))[mx > 0.08].mean()),
                      con=float(torch.quantile(Yb.flatten(), 0.9) / (torch.quantile(Yb.flatten(), 0.1) + 1e-4)))
    if row:
        for c in CAMS:
            res[c].append(row[c])
n = len(res[REF]); print("sample times with the subject on every camera:", n)
out = {}
ref = np.array([r["rgb"] for r in res[REF]]); w = np.array([0.2126, 0.7152, 0.0722])
for c in CAMS:
    rgb = np.array([r["rgb"] for r in res[c]])
    g = np.median(ref / np.maximum(rgb, 1e-5), 0)
    out[c] = dict(black_floor=round(float(np.median([r["fl"] for r in res[c]])), 4), gains=[round(float(v), 3) for v in g],
                  exposure_stops_vs_reference=round(float(np.log2(np.median((ref @ w) / np.maximum(rgb @ w, 1e-5)))), 2),
                  sat=round(float(np.median([r["sat"] for r in res[c]])), 3), contrast_p90_p10=round(float(np.median([r["con"] for r in res[c]])), 1))
    print(c, out[c])
o = P(C["out"]); os.makedirs(os.path.dirname(o), exist_ok=True)
json.dump({"reference": REF, "samples": n, "method": "lead's upper-body box, same song times, linear RGB after black floor",
           "cameras": out}, open(o, "w"), indent=1)
