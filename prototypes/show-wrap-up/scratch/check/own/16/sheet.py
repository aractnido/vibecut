"""contact sheet: py sheet.py video out.jpg cols t1 t2 ...   (frames via ffmpeg cuda decode)"""
import sys, subprocess, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
v, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]); ts = [float(x) for x in sys.argv[4:]]
TW, TH = 640, 360
def grab(t):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-vf", f"scale={TW}:{TH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombuffer("RGB", (TW, TH), b) if len(b) == TW * TH * 3 else Image.new("RGB", (TW, TH))
with ThreadPoolExecutor(16) as ex:
    ims = list(ex.map(grab, ts))
rows = (len(ts) + cols - 1) // cols; S = Image.new("RGB", (cols * TW, rows * TH)); d = ImageDraw.Draw(S); f = ImageFont.truetype("arial.ttf", 26)
for i, (t, im) in enumerate(zip(ts, ims)):
    x, y = (i % cols) * TW, (i // cols) * TH; S.paste(im, (x, y)); d.rectangle([x, y, x + 110, y + 32], fill=(0, 0, 0)); d.text((x + 6, y + 2), f"{t:.2f}", font=f, fill=(255, 255, 0))
S.save(out, quality=88)
