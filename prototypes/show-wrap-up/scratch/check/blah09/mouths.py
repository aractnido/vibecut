"""RTMW whole-body landmarks (rtmlib, ONNX on the GPU) for the two friends in Sweet Caroline's GoPro2 shot:
mouth centre and lip opening per frame (30 fps), song 69.3-72.6, in 2560x1440 output px -> mouths.json."""
import json, subprocess, numpy as np
from rtmlib import Wholebody
G2 = r"$VIBECUT_SHOW_ROOT\_derived\corrected\GoPro2\09-Sweet Caroline.mp4"
G2_OFF, A, B, W, H, FPS = 3.8499, 69.3, 72.6, 2560, 1440, 30
wb = Wholebody(mode="performance", backend="onnxruntime", device="cuda")
seeds = {"L": np.array([1056.0, 775.0]), "R": np.array([1920.0, 873.0])}   # noses at song 71.6
n = round((B - A) * FPS)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{A + G2_OFF:.3f}", "-i", G2, "-frames:v",
                        str(n), "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                       stdout=subprocess.PIPE)
prev = {k: v.copy() for k, v in seeds.items()}
out = []
for k in range(n):
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    img = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    kps, sc = wb(img)
    rec = {"t": round(A + k / FPS, 4)}
    for who, p in prev.items():
        if len(kps) == 0:
            continue
        j = int(np.argmin([np.linalg.norm(kp[0] - p) for kp in kps]))
        if np.linalg.norm(kps[j][0] - p) > 150:
            continue
        kp, s = kps[j], sc[j]
        mouth = kp[71:91]                                   # 68-pt face 48-67 = lips (outer + inner)
        face = np.linalg.norm(kp[23 + 36] - kp[23 + 45]) + 1e-6   # outer eye corners
        if face < 40:                                       # profile: eye corners collapse; use nose-ear
            face = max(face, np.linalg.norm(kp[0] - kp[3]), np.linalg.norm(kp[0] - kp[4]))
        openv = (np.linalg.norm(kp[23 + 66] - kp[23 + 62]) + np.linalg.norm(kp[23 + 57] - kp[23 + 51])) / 2 / face
        rec[who] = {"mouth": [round(float(x), 1) for x in mouth.mean(0)], "open": round(float(openv), 4),
                    "conf": round(float(s[71:91].mean()), 3), "nose": [round(float(x), 1) for x in kp[0]]}
        prev[who] = kp[0]
    out.append(rec)
json.dump(out, open("mouths.json", "w"), indent=0)
for r in out[::3]:
    print(r["t"], *(f'{w}: m={r[w]["mouth"]} open={r[w]["open"]:.3f} c={r[w]["conf"]:.2f}' for w in ("L", "R") if w in r))
