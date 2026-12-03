"""Before/after stills: the old and new lyric_fx_01 drawn over real frames of the no-lyrics cut (GPU decode)."""
import importlib.util, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__))
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\01-Summer Of 69.mp4"
def load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
old = load("fx_old", os.path.join(D, "before", "lyric_fx_01.py"))
new = load("fx_new", r"$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_01.py")
TS = [float(x) for x in sys.argv[1:]]
def frame(t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, stdin=subprocess.DEVNULL)
    return Image.frombytes("RGB", (2560, 1440), r.stdout).convert("RGBA")
fr = dict(zip(TS, ThreadPoolExecutor(8).map(frame, TS)))
f = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 30)
for t in TS:
    tiles = []
    for lab, mod in (("before", old), ("after", new)):
        im = fr[t].copy(); im.alpha_composite(mod.draw(t, [], 650, 0, 0.5))
        crop = im.crop((200, 90, 1240, 700)).convert("RGB")   # the board and its surroundings, at full resolution
        ImageDraw.Draw(crop).text((10, 560), f"{lab} {t:.2f}", font=f, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        tiles.append(crop)
    out = Image.new("RGB", (tiles[0].width * 2 + 8, tiles[0].height))
    out.paste(tiles[0], (0, 0)); out.paste(tiles[1], (tiles[0].width + 8, 0))
    out.save(os.path.join(D, f"ba_{t:07.2f}.jpg"), quality=88)
print("ok", len(TS))
