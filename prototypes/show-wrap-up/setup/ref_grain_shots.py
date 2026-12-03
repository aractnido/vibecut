"""Grain per shot in the official Creep video (the band leader 2026-11-28: "not all the scenes have that [grain]").
GPU: NVDEC at the file's native size -> luma on CUDA. Per NEW frame (repeated frames skipped): residual = Y - gblur(Y, 1.2)
(the grain band); a flat-area mask = low gradient of gblur(Y, 3) and luma 0.12-0.75 (edges and clipped areas would count
as detail, not grain); grain = robust std (1.4826 x MAD) of the residual inside the mask, in 8-bit code values.
Per shot (metadata/reference/15-official.json): median grain, its luma, the mask share; plus a contact sheet of the
grainiest and the cleanest shots at 100 % crops.
Caveat: the file is a YouTube screen capture; compression smooths grain, so values are lower bounds and relative."""
import json, os, subprocess, sys
import numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import stage_text as STX
ROOT = r"$VIBECUT_SHOW_ROOT"
REF = os.path.join(ROOT, "_derived", "refs", "15-official")
SRC = os.path.join(REF, "creep full.mp4")
dev = "cuda"
W, H = 1380, 1072
z = np.load(os.path.join(REF, "scan.npz")); mad = z["mad"]
U = set([0] + [i for i in range(1, len(mad)) if mad[i] >= 0.002])
d = json.load(open(os.path.join(ROOT, "metadata", "reference", "15-official.json"), encoding="utf-8"))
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
        Y = nv[:H].float()[None, None] / 255                          # full-range capture
        Y = Y[..., 8:-8, 8:-8]
        r = Y - gb(Y, 1.2)
        sm = gb(Y, 3.0)
        gx = sm[..., :, 2:] - sm[..., :, :-2]; gy = sm[..., 2:, :] - sm[..., :-2, :]
        grad = torch.sqrt(F.pad(gx, (1, 1, 0, 0)) ** 2 + F.pad(gy, (0, 0, 1, 1)) ** 2)
        m = (grad < 0.012) & (sm > 0.12) & (sm < 0.75)
        n = int(m.sum())
        if n < 4000:
            per[k] = (None, float(Y.mean()), n / m.numel()); continue
        v = r[m]
        g = 1.4826 * float((v - v.median()).abs().median()) * 255
        per[k] = (g, float(Y.mean()), n / m.numel())
out = []
for s in shots:
    a, b = int(round(s["t0"] * fps)), int(round(s["t1"] * fps))
    vals = [per[k] for k in range(a, b) if k in per]
    gs = [v[0] for v in vals if v[0] is not None]
    s["grain"] = round(float(np.median(gs)), 2) if gs else None
    s["grain_flat_share"] = round(float(np.median([v[2] for v in vals])), 3) if vals else 0
    out.append((s["i"], s["t0"], s["t1"], s.get("subject"), s["people"]["size"], s["light"]["luma"], s["section"], s["grain"]))
json.dump(d, open(os.path.join(ROOT, "metadata", "reference", "15-official.json"), "w", encoding="utf-8"), indent=1)
g = np.array([o[7] for o in out if o[7] is not None])
print(f"shots with a measurable flat area: {len(g)} / {len(out)};  grain (8-bit sigma): p10 {np.percentile(g,10):.2f}  median {np.median(g):.2f}  p90 {np.percentile(g,90):.2f}")
lo, hi = np.percentile(g, 33), np.percentile(g, 67)
for lab, sel in (("CLEAN (lowest third)", lambda v: v <= lo), ("GRAINY (top third)", lambda v: v >= hi)):
    sub = [o for o in out if o[7] is not None and sel(o[7])]
    print(f"\n{lab}: {len(sub)} shots")
    import collections
    for key, idx in (("subject", 3), ("size", 4), ("section", 6)):
        print("  ", key, dict(collections.Counter(o[idx] for o in sub).most_common(6)))
    print("   mean luma", round(float(np.mean([o[5] for o in sub])), 3))
json.dump([dict(i=o[0], t0=o[1], t1=o[2], subject=o[3], size=o[4], luma=o[5], section=o[6], grain=o[7]) for o in out],
          open(os.path.join(ROOT, "_derived", "check", "ref15", "grain_per_shot.json"), "w"), indent=0)
# contact sheet: 8 cleanest and 8 grainiest, 100 % crops from the middle frame
from PIL import Image, ImageDraw, ImageFont
font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 20)
ok = sorted([o for o in out if o[7] is not None], key=lambda o: o[7])
pick = ok[:8] + ok[-8:]
tiles = []
for o in pick:
    t = (o[1] + o[2]) / 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (W, H), raw[:W * H * 3])
    full = im.resize((345, 268)); crop = im.crop((W // 2 - 172, H // 2 - 134, W // 2 + 173, H // 2 + 134))
    tile = Image.new("RGB", (690, 298), (16, 16, 18)); tile.paste(full, (0, 30)); tile.paste(crop, (345, 30))
    ImageDraw.Draw(tile).text((6, 4), f"#{o[0]} {o[1]:.1f}s {o[3]} {o[4]}  grain {o[7]:.2f}  luma {o[5]:.2f}", font=font, fill=(255, 230, 80))
    tiles.append(tile)
S = Image.new("RGB", (2 * 690, 8 * 298), (0, 0, 0))
for i, t_ in enumerate(tiles):
    S.paste(t_, ((i // 8) * 690, (i % 8) * 298))
S.save(os.path.join(ROOT, "_derived", "check", "ref15", "grain_clean_vs_grainy.jpg"), quality=90)
print("sheet: left column = cleanest 8, right column = grainiest 8 (full frame + 100 % centre crop)")
