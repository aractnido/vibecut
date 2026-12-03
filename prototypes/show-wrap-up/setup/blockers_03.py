"""GoPro2 blockers on 03: YOLO person boxes (GPU, 2 fps); a crowd person blocks a band member when a NEAR box (height >
0.30 frame) covers >= 40 % of the member's upper-body box. Member boxes are fixed (static camera, corrected frame)."""
import json, subprocess, numpy as np
from ultralytics import YOLO
F = r"$VIBECUT_SHOW_ROOT\_derived\corrected\GoPro2\03-Just Like Heaven.mp4"; W, H = 2150, 1208
M = {"keys": (.09, .44, .15, .60), "guitar": (.31, .40, .38, .55), "drums": (.38, .40, .43, .55), "bass": (.54, .40, .61, .58)}
raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", F, "-vf", "fps=2,scale=1075:604", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, 604, 1075, 3); print(len(fr), "frames")
y = YOLO(r"$VIBECUT_SHOW_ROOT\yolo11x-pose.pt")
out = []
for i in range(0, len(fr), 16):
    for j, r in enumerate(y(list(fr[i:i + 16]), classes=[0], verbose=False, device=0)):
        b = r.boxes.xyxyn.cpu().numpy() if r.boxes is not None else np.zeros((0, 4))
        blk = []
        for name, (x0, y0, x1, y1) in M.items():
            for bx in b:
                if bx[3] - bx[1] < 0.30: continue
                ix = max(0, min(x1, bx[2]) - max(x0, bx[0])); iy = max(0, min(y1, bx[3]) - max(y0, bx[1]))
                if ix * iy >= 0.4 * (x1 - x0) * (y1 - y0): blk.append(name); break
        out.append({"t": round((i + j) / 2 + 0.3, 2), "blocked": blk})
json.dump(out, open(r"$VIBECUT_SHOW_ROOT\_derived\check\heaven_ref\blockers_03_gopro2.json", "w"))
s = ""
for k in range(0, len(out), 2):
    n = len(out[k]["blocked"]); s += "." if n == 0 else str(n)
print("per second (song time, '.' = clear, n = members blocked):")
for k in range(0, len(s), 60): print(f"{k:3d}s {s[k:k+60]}")
