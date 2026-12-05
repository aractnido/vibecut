"""Thumbnail candidates: frames of the Nikon / the vertical phone where FOUR people on stage show their faces (nose + both eyes
seen by the pose model; the audience faces away) and fit in one square. Pose tracks: _derived/people/<cam>/*.npz (10 fps).
Usage: python setup/thumb_find.py -> _derived/check/thumb/candidates.json + a table"""
import glob, json, os
import numpy as np
R = "$VIBECUT_SHOW_ROOT"; out = []
for cam in ("Nikon", "Phone1"):
    for p in sorted(glob.glob(f"{R}/_derived/people/{cam}/*.npz")):
        nm = os.path.basename(p)[:-4]
        if nm.startswith("00"):
            continue
        Z = np.load(p, allow_pickle=True); fw, fh, fps = int(Z["frame_w"]), int(Z["frame_h"]), float(Z["fps"]); kp, fi, box = Z["kp"], Z["frame_idx"], Z["box"]
        face = kp[:, :3, 2].min(1); nose = kp[:, 0, :2]; eye = np.abs(kp[:, 1, 0] - kp[:, 2, 0]); hh = box[:, 3] - box[:, 1]
        ok = (face > 0.6) & (hh > 0.12 * fh) & (eye > 0.006 * fh)
        best = {}
        for f in np.unique(fi[ok]):
            m = ok & (fi == f)
            if m.sum() < 4:
                continue
            idx = np.where(m)[0]; idx = idx[np.argsort(-eye[idx])][:6]            # biggest faces first
            # the 4 with the smallest spread among the biggest
            from itertools import combinations
            for c in combinations(idx, 4):
                c = list(c); xs, ys = nose[c, 0], nose[c, 1]; span = max(xs.max() - xs.min(), ys.max() - ys.min())
                side = min(fw, fh)
                if span > 0.80 * side:
                    continue
                sc = float(face[c].min() * eye[c].min() / fh * 1000 * (1.2 - span / side))
                sec = int(f / fps) // 4
                if sc > best.get(sec, (0,))[0]:
                    best[sec] = (sc, float(f / fps), [float(xs.min() / fw), float(xs.max() / fw), float(ys.min() / fh), float(ys.max() / fh)], float(eye[c].min() / fh), float(face[c].min()))
        for sec, b in best.items():
            out.append(dict(cam=cam, clip=nm, t=round(b[1], 2), score=round(b[0], 3), noses=[round(v, 3) for v in b[2]], eye=round(b[3], 4), conf=round(b[4], 2), fw=fw, fh=fh))
out.sort(key=lambda d: -d["score"]); json.dump(out, open(R + "/_derived/check/thumb/candidates.json", "w"), indent=0)
print(len(out), "candidates")
for cam in ("Nikon", "Phone1"):
    seen = {}; n = 0
    for d in out:
        if d["cam"] != cam or seen.get(d["clip"], 0) >= 3:
            continue
        seen[d["clip"]] = seen.get(d["clip"], 0) + 1; n += 1
        print(cam, d["clip"][:34], d["t"], d["score"], d["noses"], d["eye"], d["conf"], d["fw"], d["fh"])
        if n >= 22:
            break
