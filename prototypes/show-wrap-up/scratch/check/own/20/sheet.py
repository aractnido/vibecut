"""Labelled contact sheet from a video: py sheet.py video out.jpg offset t1 t2 ... (labels = offset + t)."""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
v, out, off = sys.argv[1], sys.argv[2], float(sys.argv[3]); ts = [float(a) for a in sys.argv[4:]]
cols, tw, th = 4, 640, 360; ims = []
for t in ts:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-vf", f"scale={tw}:{th}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (tw, th), raw); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 110, 30], fill=(0, 0, 0)); d.text((6, 4), f"{off + t:.2f}", fill=(255, 255, 0), font=ImageFont.truetype("arial.ttf", 22))
    ims.append(im)
rows = (len(ims) + cols - 1) // cols; S = Image.new("RGB", (cols * tw, rows * th))
for k, im in enumerate(ims):
    S.paste(im, ((k % cols) * tw, (k // cols) * th))
S.save(out, quality=88)
