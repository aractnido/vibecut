"""Contact sheet of real frames from a rendered video: py sheet.py <video> <out.jpg> <cols> t1 t2 ... (labels = m:ss.ss)"""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
vid, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]); ts = [float(a) for a in sys.argv[4:]]
TW, TH = 640, 360
fnt = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 26)
ims = []
for t in ts:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", vid, "-frames:v", "1",
                          "-vf", f"scale={TW}:{TH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (TW, TH), raw[:TW * TH * 3]) if len(raw) >= TW * TH * 3 else Image.new("RGB", (TW, TH))
    d = ImageDraw.Draw(im); lab = f"{int(t // 60)}:{t % 60:05.2f}"
    d.rectangle([0, 0, 150, 32], fill=(0, 0, 0)); d.text((6, 2), lab, font=fnt, fill=(255, 255, 0))
    ims.append(im)
rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (cols * TW + (cols - 1) * 4, rows * TH + (rows - 1) * 4), (40, 40, 40))
for k, im in enumerate(ims):
    S.paste(im, ((k % cols) * (TW + 4), (k // cols) * (TH + 4)))
S.save(out, quality=88)
print(out, len(ims))
