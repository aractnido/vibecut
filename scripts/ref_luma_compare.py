"""Tones of a reference video vs our render, measured the same way (objective answer to "too dark?" / "too washed?"):
luma mean and percentiles, shares (near-black / dark / mid / bright / near-white), per-frame mean spread, saturation of lit
pixels, hue shares of coloured pixels, the average colour (tint) of shadows / mids / highlights, and the same by time
sections. GPU decode at 4 fps; the picture area of each file is given as a crop (pillarbox removed).
IMPORTANT: a screen capture of a reference is usually FULL range and our render LIMITED range; pass --range per file
(a first measurement with the wrong range said the reference was much brighter than it is).
Usage: python ref_luma_compare.py --a ref.mp4 --a-range full --a-crop 1380:1072:0:0 --b ours.mp4 --b-range tv --b-crop 1920:1440:320:0
          [--sections 0,60,125,175,999]"""
import argparse, subprocess
import numpy as np, torch
ap = argparse.ArgumentParser()
for k in ("a", "b"):
    ap.add_argument(f"--{k}"); ap.add_argument(f"--{k}-range", default="tv"); ap.add_argument(f"--{k}-crop", default=None)
ap.add_argument("--sections", default="0,60,125,175,999")
a = ap.parse_args()
W, H = 460, 358
BINS = [("red", 345, 15), ("orange", 15, 40), ("yellow", 40, 70), ("green", 70, 160), ("cyan", 160, 200), ("blue", 200, 260), ("violet", 260, 290), ("magenta", 290, 345)]


def stats(path, rng, crop):
    vf = (f"crop={crop}," if crop else "") + f"fps=4,scale={W}:{H}:in_range={'pc' if rng == 'full' else 'tv'}:out_range=pc"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", path, "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.from_numpy(np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).copy()).cuda().float().permute(0, 3, 1, 2)[:, :, 6:-6, 6:-6] / 255
    r, g, b = x[:, 0], x[:, 1], x[:, 2]; Y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mx = x.max(1).values; mn = x.min(1).values; c = mx - mn; s = c / mx.clamp(min=1e-4)
    h = torch.where(mx == r, ((g - b) / c.clamp(min=1e-4)) % 6, torch.where(mx == g, (b - r) / c.clamp(min=1e-4) + 2, (r - g) / c.clamp(min=1e-4) + 4)) * 60
    return x, Y, s, h


def report(name, x, Y, s, h):
    q = torch.quantile(Y.flatten()[::13], torch.tensor([0.05, 0.25, 0.5, 0.75, 0.95], device="cuda")).cpu().numpy()
    sh = [float(v.float().mean()) * 100 for v in (Y < 0.08, (Y >= 0.08) & (Y < 0.25), (Y >= 0.25) & (Y < 0.6), Y >= 0.6, Y > 0.9)]
    lit = Y > 0.12; sel = lit & (s > 0.2); hv = h[sel]
    print(f"== {name}: {x.shape[0]} frames | luma mean {float(Y.mean()):.3f}  p5 {q[0]:.3f} p25 {q[1]:.3f} median {q[2]:.3f} p75 {q[3]:.3f} p95 {q[4]:.3f}")
    print("   shares: near-black %.0f%% | dark %.0f%% | mid %.0f%% | bright %.0f%% | near-white %.1f%%" % tuple(sh))
    print("   saturation of lit pixels: median %.2f; hue shares: %s" % (float(s[lit].median()), "  ".join(
        f"{n} {100 * float(((((hv >= lo) | (hv < hi)) if lo > hi else ((hv >= lo) & (hv < hi)))).float().mean()):.0f}%" for n, lo, hi in BINS)))
    for nm, m in (("shadows", (Y > 0.05) & (Y < 0.25)), ("mids", (Y >= 0.25) & (Y < 0.6)), ("highlights", (Y >= 0.6) & (Y < 0.92))):
        print(f"   tint of {nm:10s}: R {float(x[:, 0][m].mean()):.3f} G {float(x[:, 1][m].mean()):.3f} B {float(x[:, 2][m].mean()):.3f}")
    secs = [float(v) for v in a.sections.split(",")]
    print("   by section (mean luma | near-black):", "  ".join(f"{s0:.0f}-{s1:.0f}s {float(Y[int(s0 * 4):int(s1 * 4)].mean()):.3f}|{100 * float((Y[int(s0 * 4):int(s1 * 4)] < 0.08).float().mean()):.0f}%"
                                                         for s0, s1 in zip(secs, secs[1:]) if int(s0 * 4) < Y.shape[0]))


for k in ("a", "b"):
    p = getattr(a, k)
    if p:
        report(k.upper() + " " + p, *stats(p, getattr(a, f"{k}_range"), getattr(a, f"{k}_crop")))
