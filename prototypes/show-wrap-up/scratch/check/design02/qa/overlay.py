import subprocess, sys, numpy as np
from PIL import Image, ImageDraw
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\02-Hit Me With Your Best Shot.mp4"
dx, dy = int(sys.argv[1]), int(sys.argv[2])
ts = [float(x) for x in sys.argv[3].split(",")]
tiles = []
for t in ts:
    b = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", str(t), "-i", V, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (2560, 1440), b)
    d = ImageDraw.Draw(im)
    R = 158 * 1.12
    d.ellipse([1536 + dx - R, 255 + dy - R, 1536 + dx + R, 255 + dy + R], outline=(255, 0, 0), width=5)
    d.rectangle([840 + dx, 80 + dy, 1335 + dx, 440 + dy], outline=(0, 255, 0), width=5)
    d.rectangle([1745 + dx, 80 + dy, 2115 + dx, 380 + dy], outline=(0, 255, 255), width=5)
    for k, x in enumerate((1790, 1880, 1970, 2060)):
        y = 425 if k % 2 == 0 else 435
        d.ellipse([x + dx - 42, y + dy - 29, x + dx + 42, y + dy + 29], outline=(255, 0, 255), width=5)
    d.rectangle([830 + dx, 78 + dy, 2120 + dx, 470 + dy], outline=(255, 255, 0), width=3)
    d.text((20, 20), f"{t}", fill=(255, 255, 255))
    tiles.append(im.crop((600, 0, 2560, 760)).resize((980, 380)))
n = len(tiles); cols = 3; rows = (n + cols - 1) // cols
S = Image.new("RGB", (cols * 980, rows * 380))
for i, tl in enumerate(tiles):
    ImageDraw.Draw(tl).text((10, 350), str(ts[i]), fill=(255, 255, 0))
    S.paste(tl, ((i % cols) * 980, (i // cols) * 380))
S.save(sys.argv[4])
