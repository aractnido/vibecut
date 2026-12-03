"""Contact sheet of a video at given times (labelled), for checking real frames (redo 2026-12-02).
Usage: py setup/redo_sheet.py VIDEO OUT.jpg t1 t2 ... [--cols 4] [--w 640] [--offset S]
--offset: subtract S from every time before seeking (a plan with start_at: label = song time, seek = video time)."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont

a = sys.argv[1:]; opt = {}
for k in ("--cols", "--w", "--offset"):
    if k in a:
        i = a.index(k); opt[k] = float(a[i + 1]); del a[i:i + 2]
video, out, ts = a[0], a[1], [float(x) for x in a[2:]]
cols, W, off = int(opt.get("--cols", 4)), int(opt.get("--w", 640)), opt.get("--offset", 0.0)
H = W * 9 // 16


def grab(t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t - off):.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={W}:{H}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.fromarray(np.frombuffer(r, np.uint8).reshape(H, W, 3)) if len(r) == W * H * 3 else Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im); f = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 24)
    d.rectangle([0, 0, 110, 32], fill=(0, 0, 0)); d.text((6, 3), f"{t:.2f}", font=f, fill=(255, 230, 0))
    return im


with ThreadPoolExecutor(16) as ex:
    ims = list(ex.map(grab, ts))
rows = (len(ims) + cols - 1) // cols; sh = Image.new("RGB", (cols * W, rows * H))
for k, im in enumerate(ims):
    sh.paste(im, ((k % cols) * W, (k // cols) * H))
sh.save(out, quality=88); print(out, len(ims))
