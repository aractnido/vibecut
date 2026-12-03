"""Frames of a clip every STEP s (GPU decode), labelled with song time, tiled. Usage: strip.py FILE OFFSET OUT [STEP] [T0 T1]"""
import sys, subprocess, os
from PIL import Image, ImageDraw, ImageFont
f, off, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; step = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
t0 = float(sys.argv[5]) - off if len(sys.argv) > 5 else 0.0; t1 = float(sys.argv[6]) - off if len(sys.argv) > 6 else dur
tmp = out + "_tmp"; os.makedirs(tmp, exist_ok=True)
for q in os.listdir(tmp): os.remove(os.path.join(tmp, q))
subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(t0,0):.3f}", "-t", f"{t1-max(t0,0):.3f}", "-i", f, "-vf", f"fps=1/{step},scale=-2:480", os.path.join(tmp, "%04d.jpg")], check=True)
fs = sorted(os.listdir(tmp)); ims = [Image.open(os.path.join(tmp, q)) for q in fs]
w, h = ims[0].size; cols = 12 if w < h else 6; rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * w, rows * h), "black"); d = ImageDraw.Draw(sheet); ft = ImageFont.truetype("arial.ttf", 22)
for k, im in enumerate(ims):
    x, y = (k % cols) * w, (k // cols) * h; sheet.paste(im, (x, y))
    d.text((x + 6, y + 4), f"{max(t0,0) + off + k * step:.1f}", fill="yellow", font=ft, stroke_width=2, stroke_fill="black")
sheet.save(out, quality=85); print(out, len(ims), sheet.size)
