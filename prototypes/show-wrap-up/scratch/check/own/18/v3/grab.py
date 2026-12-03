"""grab.py VIDEO T0 OUT.jpg t1 t2 ...  : frames at song times (video starts at song time T0), labelled, 2-col sheet (4-col if >8)."""
import subprocess, sys, io
from PIL import Image, ImageDraw, ImageFont
vid, T0, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; ts = [float(a) for a in sys.argv[4:]]
cols = 4 if len(ts) > 8 else 2; tw = 2560 // cols if cols == 2 else 960; th = tw * 9 // 16
ims = []
for t in ts:
    p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t - T0:.3f}", "-i", vid, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    im = Image.open(io.BytesIO(p.stdout)).convert("RGB").resize((tw, th), Image.LANCZOS)
    d = ImageDraw.Draw(im); f = ImageFont.truetype("arial.ttf", 22)
    d.rectangle([0, 0, 110, 30], fill=(0, 0, 0)); d.text((6, 3), f"{t:.2f}", fill=(255, 255, 0), font=f); ims.append(im)
rows = (len(ims) + cols - 1) // cols; S = Image.new("RGB", (cols * tw, rows * th))
for i, im in enumerate(ims):
    S.paste(im, ((i % cols) * tw, (i // cols) * th))
S.save(out, quality=88); print(out)
