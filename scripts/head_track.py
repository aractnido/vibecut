"""The lead performer's head and body per frame on one camera (for face close-ups that follow him through a zoom, framing
and back-of-head control), from track_pose_full.py output.

Identity, one of:
  --seed T,TRACK   pick the person by eye on a contact sheet (time in the file, track id); from there follow frame by
                   frame: the detection nearest the last head position, gated by distance (8 % of the frame width per
                   second of gap, at least 3 %) and size (0.6-1.6x). Gaps stay gaps (no invention).
  --rule JSON      where nearest-person following swaps people (a crowd view, a phone that re-numbers tracks), choose
                   by rule: {"cx": [0.52, 0.66], "top_max": 0.43, "h_max": 0.30} (box centre x, top and height as
                   fractions of the frame) and/or {"track_ids": [1, 219]}.
Head: centre and size from nose/eyes/ears (conf > 0.3), else the top fifth of the box. Facing: "front" (both eyes and
the nose), "side" (one eye), "back" (no face). Smoothed over 0.6 s (Gaussian, gaps > 0.5 s split segments).
Verify on a sheet (every few seconds, the box drawn) before rendering: identity swaps are the classic failure.
Out (.json): {fps, W, H, seed, coverage, frames: {f: [cx, cy, size, conf, facing, bx0, by0, bx1, by1]}, smooth: {f: [cx, cy, size]}}
Usage: python head_track.py <tracks.npz> <out.json> (--seed 24.3,3 | --rule '{"track_ids": [1]}')"""
import argparse, json, os
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("tracks"); ap.add_argument("out")
ap.add_argument("--seed", default=None); ap.add_argument("--rule", default=None)
a = ap.parse_args()


def head_of(kp, box):
    pts = kp[:5]; ok = pts[:, 2] > 0.3
    bh = box[3] - box[1]
    if ok.sum() >= 2:
        cx, cy = pts[ok, 0].mean(), pts[ok, 1].mean()
        size = max(np.ptp(pts[ok, 0]) * 2.2, bh * 0.12)
        conf = float(pts[ok, 2].mean())
    else:
        cx, cy, size, conf = (box[0] + box[2]) / 2, box[1] + bh * 0.1, bh * 0.14, 0.2
    eyes = int(kp[1, 2] > 0.3) + int(kp[2, 2] > 0.3)
    face = "front" if eyes == 2 and kp[0, 2] > 0.3 else "side" if eyes == 1 or kp[0, 2] > 0.3 else "back"
    return float(cx), float(cy), float(size), conf, face


def rec(h, b):
    return [round(h[0], 1), round(h[1], 1), round(h[2], 1), round(h[3], 2), h[4]] + [round(float(v), 1) for v in b]


z = np.load(a.tracks)
fps, W, H = float(z["fps"]), int(z["frame_w"]), int(z["frame_h"])
o = np.argsort(z["frame_idx"], kind="stable")
fi, ti, bx, kp = z["frame_idx"][o], z["track_id"][o], z["box"][o], z["kp"][o]
starts = np.searchsorted(fi, np.arange(fi.max() + 2))
frames = {}
if a.rule:
    R = json.loads(a.rule)
    cxn = (bx[:, 0] + bx[:, 2]) / 2 / W; topn = bx[:, 1] / H; hn = (bx[:, 3] - bx[:, 1]) / H
    ok = np.ones(len(fi), bool)
    if "cx" in R: ok &= (cxn >= R["cx"][0]) & (cxn <= R["cx"][1])
    if "top_max" in R: ok &= topn < R["top_max"]
    if "h_max" in R: ok &= hn < R["h_max"]
    if "track_ids" in R: ok &= np.isin(ti, R["track_ids"])
    last = None
    for f in np.unique(fi[ok]):
        js = [j for j in range(starts[f], starts[f + 1]) if ok[j]]
        if last is not None and len(js) > 1:
            js.sort(key=lambda j: float(np.hypot(*(np.array(head_of(kp[j], bx[j])[:2]) - last))))
        j = js[0]; h = head_of(kp[j], bx[j]); last = np.array(h[:2]); frames[int(f)] = rec(h, bx[j])
    seed = R
else:
    t_seed, tid = a.seed.split(","); t_seed, tid = float(t_seed), int(tid)
    f_seed = int(round(t_seed * fps))
    cand = [i for i in range(starts[f_seed], starts[f_seed + 1]) if ti[i] == tid]
    if cand:
        i0 = cand[0]
    else:
        near = np.where(ti == tid)[0]; i0 = near[np.argmin(abs(fi[near] - f_seed))]

    def run(direction):
        last_i, last_f = i0, int(fi[i0]); last = head_of(kp[i0], bx[i0]); last_h = bx[i0][3] - bx[i0][1]; f = last_f
        while 0 <= f + direction <= fi.max():
            f += direction
            gap = abs(f - last_f) / fps; gate = max(0.03, 0.08 * gap) * W
            best, bd = None, 1e9
            for j in range(starts[f], starts[f + 1]):
                h = head_of(kp[j], bx[j]); bh = bx[j][3] - bx[j][1]
                if not (0.6 < bh / max(last_h, 1) < 1.6):
                    continue
                dd = np.hypot(h[0] - last[0], h[1] - last[1]) - (0.15 * W if ti[j] == ti[last_i] else 0)
                if dd < bd:
                    best, bd = j, dd
            if best is not None and bd < gate:
                h = head_of(kp[best], bx[best]); frames[f] = rec(h, bx[best])
                last_i, last_f, last, last_h = best, f, h, bx[best][3] - bx[best][1]
    run(+1); run(-1)
    frames[int(fi[i0])] = rec(head_of(kp[i0], bx[i0]), bx[i0])
    seed = [t_seed, tid]
fs = np.array(sorted(frames)); Pp = np.array([frames[f][:3] for f in fs], float)
smooth = {}; sig = 0.3 * fps
for sg in np.split(np.arange(len(fs)), np.where(np.diff(fs) > fps * 0.5)[0] + 1):
    if not len(sg):
        continue
    ff, pp = fs[sg], Pp[sg]
    for f in ff:
        wgt = np.exp(-0.5 * ((ff - f) / sig) ** 2); smooth[int(f)] = [round(float(x), 1) for x in (wgt[:, None] * pp).sum(0) / wgt.sum()]
out = {"fps": fps, "W": W, "H": H, "seed": seed, "coverage": round(len(frames) / (fi.max() + 1), 3),
       "frames": {int(k): v for k, v in sorted(frames.items())}, "smooth": smooth}
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
json.dump(out, open(a.out, "w"))
faces = [v[4] for v in frames.values()]
print(f"coverage {out['coverage']:.0%} of frames, facing front {faces.count('front') / max(len(faces), 1):.0%} "
      f"side {faces.count('side') / max(len(faces), 1):.0%} back {faces.count('back') / max(len(faces), 1):.0%} -> {a.out}")
