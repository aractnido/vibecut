"""grab frames at times from a video (GPU decode) and build a labelled 4-column sheet.
usage: py grab.py VIDEO OUTDIR SHEET t1 t2 ..."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

vid, outd, sheet = sys.argv[1], sys.argv[2], sys.argv[3]
ts = [float(v) for v in sys.argv[4:]]
os.makedirs(outd, exist_ok=True)


def one(t):
    p = os.path.join(outd, f"f_{t:07.2f}.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", vid, "-frames:v", "1", "-q:v", "3", p], check=True)
    return p


with ThreadPoolExecutor(4) as ex:
    ps = list(ex.map(one, ts))
if sheet != "-":
    tw, th = 640, 360; cols = 4; rows = (len(ps) + cols - 1) // cols
    S = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0)); d = ImageDraw.Draw(S)
    f = ImageFont.truetype("arial.ttf", 22)
    for i, (p, t) in enumerate(zip(ps, ts)):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * th; S.paste(im, (x, y))
        d.rectangle([x, y, x + 110, y + 30], fill=(0, 0, 0)); d.text((x + 6, y + 4), f"{t:.2f}", fill=(255, 255, 0), font=f)
    S.save(sheet, quality=88)
print("ok", len(ps))
