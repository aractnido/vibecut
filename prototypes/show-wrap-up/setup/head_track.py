"""the band leader's head and body per frame on every camera of a song (for face close-ups, framing and back-of-head control).

Input: _derived/people_full/<Cam>/<clip>.npz (every-frame YOLO11x-pose + ByteTrack, source px).
Identity: one seed per clip (time, track id), picked by eye on _derived/check/head15/seed_<Cam>.jpg; from there the
person is followed frame by frame: the detection nearest to the last head position, gated by distance (8 % of the
frame width per second of gap, at least 3 %) and size (0.6-1.6x). Gaps stay gaps (no invention).
Head: centre and size from nose/eyes/ears (conf > 0.3), else the top fifth of the box. Facing: "front" when both eyes
are visible and the nose sits between the ears/eyes, "side" with one eye, "back" with ears/shoulders but no face.
Smoothing for close-ups: centre and size low-passed over 0.6 s (Gaussian, gaps respected).
Out: _derived/head/<Cam>/<clip>.json  {fps, W, H, seed, frames: {f: [cx, cy, size, conf, facing, bx0, by0, bx1, by1]},
smooth: {f: [cx, cy, size]}}. Usage: python setup/head_track.py"""
import json, os
import numpy as np

ROOT = r"$VIBECUT_SHOW_ROOT"
SEEDS = {  # clip npz (relative to _derived/people_full) -> (seed time s in the file, track id)
    r"Nikon\15-Creep.npz": (24.3, 3),
    r"GoPro1\15-Creep.npz": (24.1, 2),   # 2026-11-30: re-tracked on the corrected GoPro1; he is track 2 (_derived/check/g1new/seed15.jpg)
    r"GoPro2\15-Creep.npz": (24.0, 202),
    r"Phone1\15-Creep-02.npz": (19.0, 1),
}
# Identity by track rule where nearest-person following swapped people (seen on _derived/check/head15/verify.jpg):
# GoPro2 sees the stage over the crowd: the band leader = the small stage tracks at x 0.52-0.66 (the guitarist ~0.32, Phone3 ~0.10;
# crowd boxes are tall). Phone1-02: ByteTrack kept him as id 1 (0-103.2 s), then id 219 (103.3-190.2 s).
ID_RULE = {
    r"GoPro2\15-Creep.npz": lambda cx, top, h, tid: 0.52 <= cx <= 0.66 and top < 0.43 and h < 0.30,
    r"Phone1\15-Creep-02.npz": lambda cx, top, h, tid: tid in (1, 219),
}


def head_of(kp, box):
    pts = kp[:5]; ok = pts[:, 2] > 0.3
    bw, bh = box[2] - box[0], box[3] - box[1]
    if ok.sum() >= 2:
        cx, cy = pts[ok, 0].mean(), pts[ok, 1].mean()
        size = max(np.ptp(pts[ok, 0]) * 2.2, bh * 0.12)
        conf = float(pts[ok, 2].mean())
    else:
        cx, cy, size, conf = (box[0] + box[2]) / 2, box[1] + bh * 0.1, bh * 0.14, 0.2
    eyes = int(kp[1, 2] > 0.3) + int(kp[2, 2] > 0.3)
    face = "front" if eyes == 2 and kp[0, 2] > 0.3 else "side" if eyes == 1 or kp[0, 2] > 0.3 else "back"
    return float(cx), float(cy), float(size), conf, face


for rel, (t_seed, tid) in SEEDS.items():
    z = np.load(os.path.join(ROOT, "_derived", "people_full", rel))
    fps, W, H = float(z["fps"]), int(z["frame_w"]), int(z["frame_h"])
    fi, ti, bx, kp = z["frame_idx"], z["track_id"], z["box"], z["kp"]
    order = np.argsort(fi, kind="stable")
    fi, ti, bx, kp = fi[order], ti[order], bx[order], kp[order]
    starts = np.searchsorted(fi, np.arange(fi.max() + 2))
    f_seed = int(round(t_seed * fps))
    cand = [i for i in range(starts[f_seed], starts[f_seed + 1]) if ti[i] == tid]
    if not cand:  # nearest frame where the seed track exists
        near = np.where(ti == tid)[0]
        i0 = near[np.argmin(abs(fi[near] - f_seed))]
    else:
        i0 = cand[0]
    frames = {}
    if rel in ID_RULE:
        rule = ID_RULE[rel]
        cxn = (bx[:, 0] + bx[:, 2]) / 2 / W; topn = bx[:, 1] / H; hn = (bx[:, 3] - bx[:, 1]) / H
        ok = np.array([rule(a, b, c, int(d)) for a, b, c, d in zip(cxn, topn, hn, ti)])
        last = None
        for f in np.unique(fi[ok]):
            js = [j for j in range(starts[f], starts[f + 1]) if ok[j]]
            if last is not None and len(js) > 1:
                js.sort(key=lambda j: float(np.hypot(*(np.array(head_of(kp[j], bx[j])[:2]) - last))))
            j = js[0]; h = head_of(kp[j], bx[j]); last = np.array(h[:2])
            frames[int(f)] = [round(h[0], 1), round(h[1], 1), round(h[2], 1), round(h[3], 2), h[4]] + [round(float(v), 1) for v in bx[j]]

    def run(direction):
        last_i, last_f = i0, int(fi[i0])
        last = head_of(kp[i0], bx[i0]); last_h = bx[i0][3] - bx[i0][1]
        f = last_f
        while 0 <= f + direction <= fi.max():
            f += direction
            js = range(starts[f], starts[f + 1])
            gap = abs(f - last_f) / fps
            gate = max(0.03, 0.08 * gap) * W
            best, bd = None, 1e9
            for j in js:
                h = head_of(kp[j], bx[j]); bh = bx[j][3] - bx[j][1]
                if not (0.6 < bh / max(last_h, 1) < 1.6):
                    continue
                d = np.hypot(h[0] - last[0], h[1] - last[1]) - (0.15 * W if ti[j] == ti[last_i] else 0)
                if d < bd:
                    best, bd = j, d
            if best is not None and bd < gate:
                h = head_of(kp[best], bx[best])
                frames[f] = [round(h[0], 1), round(h[1], 1), round(h[2], 1), round(h[3], 2), h[4]] + [round(float(v), 1) for v in bx[best]]
                last_i, last_f, last, last_h = best, f, h, bx[best][3] - bx[best][1]
            elif gap > 4.0:
                # lost for > 4 s: re-acquire the detection nearest the last position at any distance (same size band)
                pass
    if rel not in ID_RULE:
        run(+1); run(-1)
        h0 = head_of(kp[i0], bx[i0])
        frames[int(fi[i0])] = [round(h0[0], 1), round(h0[1], 1), round(h0[2], 1), round(h0[3], 2), h0[4]] + [round(float(v), 1) for v in bx[i0]]
    # smoothing (0.6 s Gaussian over present frames, gaps > 0.5 s split segments)
    fs = np.array(sorted(frames)); P = np.array([frames[f][:3] for f in fs], float)
    smooth = {}
    seg = np.split(np.arange(len(fs)), np.where(np.diff(fs) > fps * 0.5)[0] + 1)
    sig = 0.3 * fps
    for sgi in seg:
        if not len(sgi):
            continue
        ff = fs[sgi]; pp = P[sgi]
        for k, f in enumerate(ff):
            w = np.exp(-0.5 * ((ff - f) / sig) ** 2)
            v = (w[:, None] * pp).sum(0) / w.sum()
            smooth[int(f)] = [round(float(x), 1) for x in v]
    out = {"fps": fps, "W": W, "H": H, "seed": [t_seed, tid], "coverage": round(len(frames) / (fi.max() + 1), 3),
           "frames": {int(k): v for k, v in sorted(frames.items())}, "smooth": smooth}
    od = os.path.join(ROOT, "_derived", "head", os.path.dirname(rel)); os.makedirs(od, exist_ok=True)
    json.dump(out, open(os.path.join(od, os.path.basename(rel).replace(".npz", ".json")), "w"))
    faces = [v[4] for v in frames.values()]
    print(f"{rel}: coverage {out['coverage']:.0%} of frames, facing front {faces.count('front') / len(faces):.0%} "
          f"side {faces.count('side') / len(faces):.0%} back {faces.count('back') / len(faces):.0%}")
