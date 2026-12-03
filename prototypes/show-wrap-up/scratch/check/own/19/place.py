"""Suggest 'at' for every block of layer_19: free of heads/people (padded) for the block's whole time, inside the
picture (4:3 pillars, portrait panels), 40 px margins; prefers lit haze and the upper part of the frame."""
import sys, subprocess, importlib.util, json
import numpy as np, torch
R = r"$VIBECUT_SHOW_ROOT"; W, H = 2560, 1440
SRC = R + r"\_derived\ReviewCine-nolyrics\19-Home Sweet Home.mp4"
sp = importlib.util.spec_from_file_location("layer_19", R + r"\setup\layers\layer_19.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("19")
only = [int(a) for a in sys.argv[1:]]
res = {}
for bi, b in enumerate(L.blocks):
    if only and bi not in only:
        continue
    ax, ay = b["at"]; bx0, by0, bx1, by1 = b["box"]
    rel = (bx0 - ax, by0 - ay, bx1 - ax, by1 - ay)
    t0 = max(b["s0"], min(w["t0"] for w in b["words"]) - 0.1); t1 = b["out"]
    tm = (t0 + t1) / 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{tm:.3f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.from_numpy(np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()).cuda().permute(2, 0, 1).float() / 255
    L.hz = None; hz, _ = L.haze(x, tm); hz = hz[0].cpu().numpy()
    asp = L.aspect.get(b["s0"], "16:9")
    xl, xr = (320 + 40, 2240 - 40) if asp == "4:3" else (40, W - 40)
    portrait = asp == "9:16"
    heads = L.pm.heads(t0, t1); people = L.pm.people(t0, t1)
    best = None
    for y in range(60, 1000, 20):
        for xx in range(0, W, 20):
            X0, Y0, X1, Y1 = xx + rel[0], y + rel[1], xx + rel[2], y + rel[3]
            if X0 < xl or X1 > xr or Y0 < 40 or Y1 > H - 40:
                continue
            if portrait and not (X1 < 820 or X0 > 1740):
                continue
            bad = any(X0 - 60 < h[2] and X1 + 60 > h[0] and Y0 - 60 < h[3] and Y1 + 60 > h[1] for h in heads)
            if bad:
                continue
            ov = sum(max(0, min(X1, p[2]) - max(X0, p[0])) * max(0, min(Y1, p[3]) - max(Y0, p[1])) for p in people)
            area = (X1 - X0) * (Y1 - Y0)
            hzm = hz[int(Y0 / 4):int(Y1 / 4), int(X0 / 4):int(X1 / 4)].mean()
            score = hzm * 1.0 - ov / area * 2.0 - y / 1440 * 0.35
            if best is None or score > best[0]:
                best = (score, xx, y, hzm, ov / area)
    res[bi] = best
    print(bi, f"shot {b['s0']:.2f} {asp}", "rows", sorted({w['key'][0] for w in b['words']}), "now", b["at"], "->", None if best is None else (best[1], best[2]), "haze %.2f people %.2f" % (best[3], best[4]) if best else "", flush=True)
