"""contact sheet: py mk_sheet.py <video> <out.jpg> <cols> <tile_w> t1 t2 ...   (labels each frame with its time)"""
import sys, subprocess, io
from PIL import Image, ImageDraw, ImageFont
v, out, cols, tw = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); ts = [float(a) for a in sys.argv[5:]]
th = tw * 9 // 16; rows = (len(ts) + cols - 1) // cols; S = Image.new("RGB", (cols * tw, rows * th)); f = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", max(14, tw // 28))
for i, t in enumerate(ts):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-vf", f"scale={tw}:{th}", "-f", "image2pipe", "-vcodec", "png", "-"], stdout=subprocess.PIPE).stdout
    if not b: continue
    im = Image.open(io.BytesIO(b)).convert("RGB"); d = ImageDraw.Draw(im); lab = f"{int(t // 60)}:{t % 60:05.2f}"
    d.rectangle([0, 0, f.getlength(lab) + 12, f.size + 8], fill=(0, 0, 0)); d.text((6, 3), lab, font=f, fill=(255, 235, 60))
    S.paste(im, ((i % cols) * tw, (i // cols) * th))
S.save(out, quality=90); print(out)
