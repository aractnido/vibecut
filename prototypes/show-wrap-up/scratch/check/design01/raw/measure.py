"""Heads (YOLO pose, GPU) and the sharp picture's bounds per second of the no-lyrics cut, upper-left quarter focus."""
import glob, json, os, sys
import numpy as np
from PIL import Image, ImageFilter
from ultralytics import YOLO

D = os.path.dirname(os.path.abspath(__file__))
fs = sorted(glob.glob(os.path.join(D, "f", "*.jpg")))
m = YOLO(r"$VIBECUT_SHOW_ROOT\yolo11x-pose.pt")
out = []
for k in range(0, len(fs), 16):
    batch = fs[k:k + 16]
    res = m(batch, device=0, verbose=False, conf=0.25)
    for p, r in zip(batch, res):
        n = int(os.path.basename(p)[:3])
        heads = []
        if r.keypoints is not None and len(r.keypoints):
            kp = r.keypoints.data.cpu().numpy()        # (n, 17, 3) at 1280x720
            bx = r.boxes.xyxy.cpu().numpy()
            for q, b in zip(kp, bx):
                pts = q[:5][q[:5, 2] > 0.3]
                if len(pts) == 0:
                    continue
                cx, cy = pts[:, 0].mean() * 2, pts[:, 1].mean() * 2
                hw = max(60, (pts[:, 0].max() - pts[:, 0].min()) * 2 * 1.6)
                top = min(b[1] * 2, cy - hw)
                heads.append([round(cx - hw), round(top), round(cx + hw), round(cy + hw * 0.9)])
        g = np.asarray(Image.open(p).convert("L").filter(ImageFilter.FIND_EDGES), np.float32)
        col = g[100:620].mean(0)
        row = g[:, 100:1180].mean(1)
        thr_c, thr_r = 0.35 * np.median(col[400:900]), 0.35 * np.median(row[200:500])
        x0 = int(np.argmax(col > thr_c)) * 2
        y0 = int(np.argmax(row > thr_r)) * 2
        out.append({"t": n - 1 + 0.5, "heads": heads, "pic_x0": x0, "pic_y0": y0})
json.dump(out, open(os.path.join(D, "measure.json"), "w"))
print(len(out))
