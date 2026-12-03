"""Song 13, Nikon: when does the bass player MOVE? (band leader 12-03: "more of myself, usually when i move, i look cool"). YOLO11x-pose on the
Nikon at 5 fps (GPU decode, scaled to 1920x1080). The bass player is the person on the right half of the stage whose track is the longest;
per sample: body centre (shoulders + hips), box height, and how fast shoulders, hips, wrists and the head travel (in body heights per second).
Out: _derived/check/own/13/bass_motion_nikon.json: per-second scores, and the windows (>= 2.5 s) where he moves most, with his box in SOURCE
pixels so a framing can be built around him. Usage: <gpu python> setup/bass_motion_13.py"""
import json, subprocess
import numpy as np
from ultralytics import YOLO
R = "$VIBECUT_SHOW_ROOT"; SRC = R + "/_derived/media/Nikon/13-Separate Ways.mp4"; OFF = 4.617; W, H, FPS = 1920, 1080, 5; SC = 3840 / W; DUR = 334.0
p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{OFF:.3f}", "-t", f"{DUR:.1f}", "-i", SRC, "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
m = YOLO(R + "/yolo11x-pose.pt"); S = []; i = 0
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3:
        break
    f = np.frombuffer(b, np.uint8).reshape(H, W, 3); r = m(f, imgsz=1280, device=0, verbose=False)[0]; best = None
    if r.keypoints is not None and len(r.boxes):
        for bx, k, c in zip(r.boxes.xyxy.cpu().numpy(), r.keypoints.xy.cpu().numpy(), r.keypoints.conf.cpu().numpy()):
            cx = (bx[0] + bx[2]) / 2; hgt = bx[3] - bx[1]
            if 1900 < cx * SC < 3300 and 480 < hgt * SC < 1050 and bx[3] * SC < 1800 and 580 < bx[1] * SC < 1000 and (best is None or hgt > best[1]):      # ON STAGE right of the band sign (the people near the camera are larger and lower in the picture)
                best = (bx, hgt, k, c)
    S.append(None if best is None else dict(t=i / FPS, box=(best[0] * SC).round(1).tolist(), k=(best[2] * SC).tolist(), c=best[3].tolist())); i += 1
    if i % 250 == 0:
        print("frames", i, flush=True)
n = len(S); sp = np.zeros(n); cxs = np.full(n, np.nan)
for j in range(1, n):
    a, b = S[j - 1], S[j]
    if a and b:
        ka, kb, ca, cb = np.array(a["k"]), np.array(b["k"]), np.array(a["c"]), np.array(b["c"]); idx = [0, 5, 6, 9, 10, 11, 12]; ok = [q for q in idx if ca[q] > 0.4 and cb[q] > 0.4]
        hgt = (a["box"][3] - a["box"][1] + b["box"][3] - b["box"][1]) / 2
        if ok:
            sp[j] = float(np.mean(np.linalg.norm(kb[ok] - ka[ok], axis=1))) * FPS / hgt
    if b:
        cxs[j] = (b["box"][0] + b["box"][2]) / 2
sec = int(n / FPS); score = np.array([np.mean(sp[s * FPS:(s + 1) * FPS]) for s in range(sec)]); found = np.array([np.mean([x is not None for x in S[s * FPS:(s + 1) * FPS]]) for s in range(sec)])
home = float(np.nanmedian(cxs)); away = np.array([np.nanmean(np.abs(cxs[s * FPS:(s + 1) * FPS] - home)) if np.isfinite(cxs[s * FPS:(s + 1) * FPS]).any() else 0.0 for s in range(sec)])
sm = np.convolve(score, np.ones(3) / 3, mode="same"); thr = float(np.percentile(sm[found > 0.6], 65)); wins = []; s = 0
while s < sec:
    if sm[s] >= thr and found[s] > 0.6:
        e = s
        while e + 1 < sec and sm[e + 1] >= thr * 0.8 and found[e + 1] > 0.6:
            e += 1
        if e - s + 1 >= 3:
            bx = np.array([x["box"] for x in S[s * FPS:(e + 1) * FPS] if x]); wins.append(dict(t0=s, t1=e + 1, score=round(float(sm[s:e + 1].mean()), 3), away_px=round(float(away[s:e + 1].mean())),
                                                                                         box=[round(float(bx[:, 0].min())), round(float(bx[:, 1].min())), round(float(bx[:, 2].max())), round(float(bx[:, 3].max()))]))
        s = e + 1
    else:
        s += 1
json.dump(dict(note="Nikon, song seconds; score = body-heights per second travelled by head / shoulders / wrists / hips (3 s mean); away_px = distance of his body centre from his usual place (source px); box = his extent over the window (source px)",
               home_x=round(home), threshold=round(thr, 3), per_second=[dict(t=s, score=round(float(sm[s]), 3), found=round(float(found[s]), 2), away_px=round(float(away[s]))) for s in range(sec)], windows=wins),
          open(R + "/_derived/check/own/13/bass_motion_nikon.json", "w"), indent=1)
print("found in", round(100 * float(np.mean([x is not None for x in S]))), "% of samples | home x", round(home), "| threshold", round(thr, 3), "| windows", len(wins), "total s", sum(w["t1"] - w["t0"] for w in wins))
for w in sorted(wins, key=lambda w: -w["score"])[:25]:
    print(w)
