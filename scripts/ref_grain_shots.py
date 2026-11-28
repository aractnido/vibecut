"""Grain per shot in a reference video (after ref_video_scan.py + ref_video_synth.py): "not all the scenes have grain".
GPU: NVDEC at the file's native size -> luma on CUDA. Per NEW frame (repeated frames skipped, from scan.npz): residual =
Y - gblur(Y, 1.2) (the grain band); a flat-area mask = low gradient of gblur(Y, 3) and luma 0.12-0.75 (edges and clipped
areas would count as detail, not grain); grain = robust sigma (1.4826 x MAD) of the residual inside the mask, in 8-bit
code values. Per shot: median grain and the flat-area share, written into the reference JSON's shots; a summary by
subject / size / section; a contact sheet of the 8 cleanest and 8 grainiest shots at 100 % crops.
Caveat: a reference that is a screen capture is compressed, and compression smooths grain: values are lower bounds,
use them RELATIVELY (which shots are grainier), and measure your own render the same way (grain_out.py) before
deciding amounts.
Usage: python ref_grain_shots.py <refdir> <reference.json> <video file name in refdir> [--range full|limited]"""
import collections, json, os, subprocess, sys
import numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_text as STX
REF, RJ, NAME = sys.argv[1:4]
FULL = "--range" not in sys.argv or sys.argv[sys.argv.index("--range") + 1] == "full"     # captures are usually full range
SRC = os.path.join(REF, NAME); dev = "cuda"
r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", SRC],
                   capture_output=True, text=True).stdout.split()[0].strip(",").split(",")
W, H = int(r[0]), int(r[1])
mad = np.load(os.path.join(REF, "scan.npz"))["mad"]
U = set([0] + [i for i in range(1, len(mad)) if mad[i] >= 0.002])
d = json.load(open(RJ, encoding="utf-8"))
shots = d["shots"]; fps = float(d["fps_file"])


def gb(x, s):
    k = int(s * 3) * 2 + 1; t = torch.arange(k, device=dev) - k // 2; g = torch.exp(-t ** 2 / (2 * s * s)); g /= g.sum()
    x = F.conv2d(F.pad(x, (k // 2, k // 2, 0, 0), mode="reflect"), g.view(1, 1, 1, k))
    return F.conv2d(F.pad(x, (0, 0, k // 2, k // 2), mode="reflect"), g.view(1, 1, k, 1))


rd = STX.NV12Reader(SRC, 0, int(d["duration"] * fps) + 2, W, H)
per = {}
with torch.inference_mode():
    for k, nv in enumerate(rd):
        if k not in U:
            continue
        Y = nv[:H].float()[None, None]
        Y = (Y / 255) if FULL else ((Y - 16) / 219).clamp(0, 1)
        Y = Y[..., 8:-8, 8:-8]
        res = Y - gb(Y, 1.2); sm = gb(Y, 3.0)
        gx = sm[..., :, 2:] - sm[..., :, :-2]; gy = sm[..., 2:, :] - sm[..., :-2, :]
        grad = torch.sqrt(F.pad(gx, (1, 1, 0, 0)) ** 2 + F.pad(gy, (0, 0, 1, 1)) ** 2)
        m = (grad < 0.012) & (sm > 0.12) & (sm < 0.75)
        nm = int(m.sum())
        if nm < 4000:
            per[k] = (None, float(Y.mean()), nm / m.numel()); continue
        v = res[m]
        per[k] = (1.4826 * float((v - v.median()).abs().median()) * 255, float(Y.mean()), nm / m.numel())
out = []
for s in shots:
    a, b = int(round(s["t0"] * fps)), int(round(s["t1"] * fps))
    vals = [per[k] for k in range(a, b) if k in per]
    gs = [v[0] for v in vals if v[0] is not None]
    s["grain"] = round(float(np.median(gs)), 2) if gs else None
    s["grain_flat_share"] = round(float(np.median([v[2] for v in vals])), 3) if vals else 0
    out.append((s["i"], s["t0"], s["t1"], s.get("subject"), (s.get("people") or {}).get("size"), (s.get("light") or {}).get("luma"),
                s.get("section"), s["grain"]))
json.dump(d, open(RJ, "w", encoding="utf-8"), indent=1)
g = np.array([o[7] for o in out if o[7] is not None])
print(f"shots with a flat area: {len(g)} / {len(out)};  grain (8-bit sigma): p10 {np.percentile(g, 10):.2f}  median {np.median(g):.2f}  p90 {np.percentile(g, 90):.2f}")
by = collections.defaultdict(list)
for o in out:
    if o[7] is not None:
        by[o[3]].append(o[7])
for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
    print(f"  {str(k):18s} n={len(v):2d}  median {np.median(v):.2f}  p75 {np.percentile(v, 75):.2f}")
from PIL import Image, ImageDraw
ok = sorted([o for o in out if o[7] is not None], key=lambda o: o[7]); pick = ok[:8] + ok[-8:]; tiles = []
for o in pick:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{(o[1] + o[2]) / 2:.3f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (W, H), raw[:W * H * 3])
    tile = Image.new("RGB", (690, 298), (16, 16, 18))
    tile.paste(im.resize((345, 268)), (0, 30)); tile.paste(im.crop((W // 2 - 172, H // 2 - 134, W // 2 + 173, H // 2 + 134)), (345, 30))
    ImageDraw.Draw(tile).text((6, 6), f"#{o[0]} {o[1]:.1f}s {o[3]} grain {o[7]:.2f}", fill=(255, 230, 80)); tiles.append(tile)
S = Image.new("RGB", (2 * 690, 8 * 298))
for i, t_ in enumerate(tiles):
    S.paste(t_, ((i // 8) * 690, (i % 8) * 298))
S.save(os.path.join(REF, "grain_clean_vs_grainy.jpg"), quality=90)
print("sheet: left = cleanest 8, right = grainiest 8 (full frame + 100 % centre crop) ->", os.path.join(REF, "grain_clean_vs_grainy.jpg"))
