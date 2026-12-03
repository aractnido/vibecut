"""Bass player's movement per bar (Nikon pose, 10 fps): body keypoints speed normalised by box height."""
import json, numpy as np
R = "$VIBECUT_SHOW_ROOT"
d = np.load(R + "/_derived/people/Nikon/21-Zombie.npz")
fi, box, kp = d["frame_idx"], d["box"], d["kp"]; fps = float(d["fps"]); OFF = 4.785
cx = (box[:, 0] + box[:, 2]) / 2; h = box[:, 3] - box[:, 1]
sel = (cx > 1000) & (cx < 1800) & (h > 250)
n = fi.max() + 1
P = np.full((n, 17, 2), np.nan); C = np.full((n, 17), 0.0); HH = np.full(n, np.nan)
for i in np.where(sel)[0]:
    f = fi[i]
    if np.isnan(HH[f]) or h[i] > HH[f]:
        P[f] = kp[i, :, :2]; C[f] = kp[i, :, 2]; HH[f] = h[i]
J = [0, 5, 6, 7, 8, 9, 10, 11, 12]   # head, shoulders, elbows, wrists, hips
v = np.full(n, np.nan)
for f in range(1, n):
    ok = (C[f, J] > 0.4) & (C[f - 1, J] > 0.4)
    if ok.sum() >= 4:
        dd = np.linalg.norm(P[f, J] - P[f - 1, J], axis=1)[ok]
        v[f] = np.median(dd) / HH[f] * fps        # body heights per second
# also torso sway (hips+shoulders centre)
dyn = json.load(open(R + "/metadata/dynamics/21.json"))
bars = dyn["bars"]
bars = [b if isinstance(b, (int, float)) else b.get("t", b.get("t0")) for b in bars]
out = []
for a, b in zip(bars, bars[1:]):
    f0, f1 = int((a - OFF) * fps), int((b - OFF) * fps)
    seg = v[max(f0, 0):max(f1, 0)]
    m = float(np.nanmean(seg)) if np.isfinite(seg).sum() > 3 else None
    out.append((round(a, 2), round(b, 2), m))
json.dump(out, open(R + "/_derived/check/own/21/bass_motion.json", "w"))
for a, b, m in out:
    print(f"{a:7.2f} {b:7.2f} {'' if m is None else f'{m:.3f}'} {'#' * int((m or 0) * 100)}")
