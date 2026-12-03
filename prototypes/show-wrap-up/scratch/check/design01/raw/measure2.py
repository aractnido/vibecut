import glob, json, os
import numpy as np
from PIL import Image, ImageFilter
from ultralytics import YOLO
D = os.path.dirname(os.path.abspath(__file__))
fs = sorted(glob.glob(os.path.join(D, "f", "*.jpg")))
m = YOLO(r"$VIBECUT_SHOW_ROOT\yolo11x-pose.pt")
out = []
for k in range(0, len(fs), 16):
    batch = fs[k:k + 16]
    for p, r in zip(batch, m(batch, device=0, verbose=False, conf=0.25)):
        n = int(os.path.basename(p)[:3])
        heads = []
        for q in r.keypoints.data.cpu().numpy():
            f = q[:5][q[:5, 2] > 0.3]
            if len(f) < 2: continue
            cx, cy = f[:, 0].mean() * 2, f[:, 1].mean() * 2
            span = max(30, (f[:, 0].max() - f[:, 0].min()) * 2)
            heads.append([round(cx - 1.1 * span), round(cy - 1.6 * span), round(cx + 1.1 * span), round(cy + 1.3 * span)])
        im = np.asarray(Image.open(p).convert("L"), np.float32)
        hf = np.abs(im - np.asarray(Image.fromarray(im.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), np.float32))
        col = hf[150:570].mean(0); row = hf[:, 200:1080].mean(1)
        def edge(v, lo, hi):
            ref = np.median(v[lo:hi]); s = np.convolve(v, np.ones(5) / 5, "same")
            return int(np.argmax(s > 0.45 * ref))
        out.append({"t": (n - 0.5) / 2, "heads": heads, "x0": edge(col, 300, 900) * 2, "y0": edge(row, 150, 550) * 2})
json.dump(out, open(os.path.join(D, "measure2.json"), "w"))
