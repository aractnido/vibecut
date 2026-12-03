"""Stills of lyric_fx_01 over the real frames of the no-lyrics cut (GPU decode). Usage: stills.py t1 t2 ..."""
import subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import lyric_annot as LA
import lyric_fx_01 as FX
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\01-Summer Of 69.mp4"
OUT = os.path.dirname(os.path.abspath(__file__))
ev = LA.holds(LA.events("01"), 0.5)
for a in sys.argv[1:]:
    name, t = (a.split("=") + [None])[:2] if "=" in a else (None, a)
    t = float(t)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    fr = Image.frombytes("RGB", (2560, 1440), raw[:2560 * 1440 * 3]).convert("RGBA")
    fr.alpha_composite(FX.draw(t, ev, 0, 0, 0.44))
    im = fr.convert("RGB")
    lab = f"{t:07.2f}" + (f"-{name}" if name else "")
    ImageDraw.Draw(im).text((2380, 1390), f"{t:.2f}", fill=(255, 255, 0), font=ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 36))
    im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, lab + ".jpg"), quality=88)
    im.crop((0, 0, 1280, 720)).save(os.path.join(OUT, "crop", lab + ".jpg"), quality=90)
    print(lab, flush=True)
