import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
import lyric_fx_02 as M
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\02-Hit Me With Your Best Shot.mp4"
OUT = r"$VIBECUT_SHOW_ROOT\_derived\check\qa02r2\fix"
for a in sys.argv[1:]:
    t = round(float(a) * 30) / 30
    b = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.4f}", "-i", V, "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (2560, 1440), b).convert("RGBA")
    im.alpha_composite(M.draw(t, [], 0, 0, 0.5))
    ImageDraw.Draw(im).text((20, 1380), f"{t:.3f}", fill=(255, 255, 0), font=ImageFont.truetype("segoeuib.ttf", 40))
    im.convert("RGB").save(os.path.join(OUT, f"fix_{float(a):07.2f}.jpg"), quality=88)
    print(t)
