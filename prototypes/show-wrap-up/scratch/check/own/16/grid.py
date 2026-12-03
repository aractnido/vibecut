"""grid sheet: py grid.py video out.jpg cols t1 t2 ... : tiles 853x480 with a 320 px grid of the 2560x1440 frame"""
import sys, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
v, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]); ts = [float(x) for x in sys.argv[4:]]
TW, TH = 853, 480
def grab(t):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-vf", f"scale={TW}:{TH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombuffer("RGB", (TW, TH), b) if len(b) == TW * TH * 3 else Image.new("RGB", (TW, TH))
with ThreadPoolExecutor(16) as ex:
    ims = list(ex.map(grab, ts))
rows = (len(ts) + cols - 1) // cols; S = Image.new("RGB", (cols * TW, rows * TH)); d = ImageDraw.Draw(S); f = ImageFont.truetype("arial.ttf", 22); f2 = ImageFont.truetype("arial.ttf", 13)
for i, (t, im) in enumerate(zip(ts, ims)):
    x, y = (i % cols) * TW, (i // cols) * TH; S.paste(im, (x, y))
    for gx in range(320, 2560, 320):
        d.line([x + gx / 3, y, x + gx / 3, y + TH], fill=(255, 255, 255) if gx % 640 == 0 else (150, 150, 150), width=1); d.text((x + gx / 3 + 2, y + TH - 16), str(gx), font=f2, fill=(255, 255, 0))
    for gy in range(320, 1440, 320):
        d.line([x, y + gy / 3, x + TW, y + gy / 3], fill=(150, 150, 150), width=1); d.text((x + 2, y + gy / 3 + 1), str(gy), font=f2, fill=(255, 255, 0))
    d.rectangle([x, y, x + 100, y + 28], fill=(0, 0, 0)); d.text((x + 4, y + 2), f"{t:.2f}", font=f, fill=(255, 255, 0))
S.save(out, quality=85)
