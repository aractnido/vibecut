"""grab.py src out.jpg cols t1 t2 ... : contact sheet of frames (GPU decode), each labelled with its time and shot."""
import sys, subprocess, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
src, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]); ts = [float(v) for v in sys.argv[4:]]
cuts = [s["start"] for s in json.load(open("$VIBECUT_SHOW_ROOT/_derived/check/director/11-plan.json"))["shots"]]
tw, th = 2560 // cols, 1440 // cols; f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", max(18, 60 // cols + 8))
im = Image.new("RGB", (tw * cols, th * ((len(ts) + cols - 1) // cols)))
for i, t in enumerate(ts):
    t = round(t * 30) / 30 - 0.001
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    g = Image.frombytes("RGB", (2560, 1440), r.stdout[:2560 * 1440 * 3]).resize((tw, th), Image.LANCZOS)
    d = ImageDraw.Draw(g); sh = int(np.searchsorted(cuts, t + 0.0015)) - 1
    lab = f"{int(t // 60)}:{t % 60:05.2f}  s{sh}"
    d.rectangle([0, th - f.size - 14, 14 + f.getlength(lab), th], fill=(0, 0, 0)); d.text((7, th - f.size - 8), lab, font=f, fill=(255, 230, 0))
    im.paste(g, ((i % cols) * tw, (i // cols) * th))
im.save(out, quality=88)
