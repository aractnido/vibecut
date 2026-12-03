"""grab.py SONG FILE OFFSET T0 T1 STEP OUT.jpg : contact sheet of a camera file at song times (labels), autorotated."""
import sys, subprocess, numpy as np, io
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
song, f, off, t0, t1, step, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6]), sys.argv[7]
ts = list(np.arange(t0, t1 + 1e-6, step))
def g(t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(0,t-off):.3f}", "-i", f, "-frames:v", "1", "-vf", "scale=-2:480", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True)
    try: return Image.open(io.BytesIO(r.stdout)).convert("RGB")
    except Exception: return Image.new("RGB", (270, 480))
with ThreadPoolExecutor(6) as ex: ims = list(ex.map(g, ts))
w = max(i.width for i in ims); h = 480; cols = max(1, min(len(ims), 2400 // w))
rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (cols * w, rows * h), (20, 20, 20)); d = ImageDraw.Draw(S); fnt = ImageFont.truetype("arial.ttf", 22)
for k, (t, im) in enumerate(zip(ts, ims)):
    x, y = (k % cols) * w, (k // cols) * h; S.paste(im, (x, y)); d.text((x + 6, y + 6), f"{t:.1f}", fill=(255, 255, 0), font=fnt)
S.save(out, quality=85); print(out, S.size)
