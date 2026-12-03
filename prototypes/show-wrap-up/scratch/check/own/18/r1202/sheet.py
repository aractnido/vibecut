"""Contact sheet: py sheet.py VIDEO BASE_SONG_TIME OUT.jpg t1 t2 ... (song times; 4 columns, labelled). Frames via ffmpeg (cuda decode)."""
import subprocess, sys, io
from PIL import Image, ImageDraw, ImageFont
vid, base, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
ts = [float(x) for x in sys.argv[4:]]
labels = [a for a in sys.argv[4:]]
tw, th = 960, 540; ims = []
for t in ts:
    p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t - base:.3f}", "-i", vid, "-frames:v", "1", "-vf", f"scale={tw}:{th}", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    im = Image.open(io.BytesIO(p.stdout)).convert("RGB") if p.stdout else Image.new("RGB", (tw, th))
    ims.append(im)
cols = 4; rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0)); d = ImageDraw.Draw(S)
f = ImageFont.truetype("arial.ttf", 30)
for k, (im, lab) in enumerate(zip(ims, labels)):
    x, y = (k % cols) * tw, (k // cols) * th; S.paste(im, (x, y))
    d.rectangle([x, y, x + 150, y + 40], fill=(0, 0, 0)); d.text((x + 8, y + 4), lab, fill=(255, 255, 0), font=f)
S.save(out, quality=88); print(out)
