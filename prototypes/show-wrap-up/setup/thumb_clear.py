"""Nikon frames with the four band faces AND nobody from the audience standing in the square (pose boxes that reach the bottom
of the frame inside the square = someone in front). One sheet, numbered; squares saved for thumb_make.py.
Usage: python setup/thumb_clear.py"""
import glob, json, os, subprocess
from itertools import combinations
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/thumb"; C = []
for p in sorted(glob.glob(f"{R}/_derived/people/Nikon/*.npz")):
    nm = os.path.basename(p)[:-4]; Z = np.load(p, allow_pickle=True); fw, fh, fps = int(Z["frame_w"]), int(Z["frame_h"]), float(Z["fps"]); kp, fi, box = Z["kp"], Z["frame_idx"], Z["box"]
    face = kp[:, :3, 2].min(1); nose = kp[:, 0, :2]; eye = np.abs(kp[:, 1, 0] - kp[:, 2, 0]); hh = box[:, 3] - box[:, 1]
    band = (face > 0.6) & (hh > 0.07 * fh) & (nose[:, 1] < 0.52 * fh) & (box[:, 3] < 0.86 * fh)
    crowd = (box[:, 3] > 0.80 * fh) & ~band
    best = {}
    for f in np.unique(fi[band]):
        idx = np.where(band & (fi == f))[0]
        if len(idx) < 4:
            continue
        for c in combinations(idx[np.argsort(-eye[idx])][:5], 4):
            c = list(c); xs = nose[c, 0]
            if xs.max() - xs.min() > 0.42 * fw or xs.max() - xs.min() < 0.2 * fw:
                continue
            cx = (xs.min() + xs.max()) / 2; l = min(max(cx - fh / 2, 0), fw - fh)
            cr = np.where(crowd & (fi == f))[0]; ov = 0.0
            for j in cr:                                        # how much of the band's zone (the middle of the square, above the stage front) someone covers
                a0, a1 = max(box[j, 0], l + 0.06 * fh), min(box[j, 2], l + 0.94 * fh); b0, b1 = max(box[j, 1], 0.30 * fh), min(box[j, 3], 0.80 * fh)
                ov += max(0, a1 - a0) * max(0, b1 - b0)
            sc = float(face[c].min() * eye[c].min() / fh * 1000) - 400 * ov / fh ** 2; sec = int(f / fps) // 6
            if sc > best.get(sec, (-9,))[0]:
                best[sec] = (sc, float(f / fps), float(l / fw), float(ov / fh ** 2))
    C += [dict(clip=nm, t=round(b[1], 2), score=round(b[0], 2), l=b[2], ov=round(b[3], 4)) for b in best.values() if b[3] < 0.05]; print(nm, len(best), sorted(round(b[3], 3) for b in best.values())[:6])
C.sort(key=lambda d: -d["score"]); pick = []; per = {}
for d in C:
    if per.get(d["clip"], 0) < 4 and all(not (q["clip"] == d["clip"] and abs(q["t"] - d["t"]) < 12) for q in pick):
        pick.append(d); per[d["clip"]] = per.get(d["clip"], 0) + 1
    if len(pick) >= 18:
        break
print(len(C), "clear candidates;", len(pick), "on the sheet"); S = 600; f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 40); sh = Image.new("RGB", (6 * S, 3 * S))
for k, d in enumerate(pick):
    src = f"{R}/_derived/media/Nikon/{d['clip']}.mp4"; o = f"{O}/clear_{k + 1:02d}.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-hwaccel", "cuda", "-ss", f"{d['t']:.3f}", "-i", src, "-frames:v", "1", "-vf", f"crop=2160:2160:{int(d['l'] * 3840)}:0", o], check=True)
    json.dump(dict(cam="Nikon", clip=d["clip"], t=d["t"], src=src, box=[int(d["l"] * 3840), 0, 2160]), open(f"{O}/clear_{k + 1:02d}.json", "w"))
    th = Image.open(o).convert("RGB").resize((S, S), Image.LANCZOS); ImageDraw.Draw(th).text((12, 6), f"{k + 1}  {d['clip'][:2]} @{d['t']:.0f}", font=f, fill=(255, 220, 90), stroke_width=3, stroke_fill=(0, 0, 0))
    sh.paste(th, ((k % 6) * S, (k // 6) * S))
sh.save(O + "/clear.jpg", quality=88)
