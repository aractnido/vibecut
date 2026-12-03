"""Stills of lyric_fx_02 over REAL frames of the no-lyrics render (GPU decode), saved to _derived/check/design02."""
import os, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFont
import lyric_fx_02 as M

V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\02-Hit Me With Your Best Shot.mp4"
OUT = r"$VIBECUT_SHOW_ROOT\_derived\check\design02"
SHOTS = [(float(x.split("=")[1]), x.split("=")[0]) for x in sys.argv[1:]]
for t, name in SHOTS:
    t = round(t * 30) / 30
    b = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.4f}", "-i", V, "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (2560, 1440), b).convert("RGBA")
    t0 = time.time()
    ov = M.draw(t, [], 0, 0, 0.5)
    dt = time.time() - t0
    im.alpha_composite(ov)
    d = ImageDraw.Draw(im)
    d.text((20, 1380), f"{t:.3f}  {name}", fill=(255, 255, 0), font=ImageFont.truetype("segoeuib.ttf", 40))
    im.convert("RGB").save(os.path.join(OUT, f"{t:07.3f}_{name}.jpg"), quality=88)
    print(f"{t:.3f} {name} {dt:.2f}s")
