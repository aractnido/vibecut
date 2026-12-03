"""no-lyrics frames with each block's box (yellow) and the people map's heads (red) / people (blue); song times."""
import importlib.util, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; W, H = 2560, 1440
sp = importlib.util.spec_from_file_location("layer_19", R + r"\setup\layers\layer_19.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("19"); SRC = R + r"\_derived\ReviewCine-nolyrics\19-Home Sweet Home.mp4"
ts = [float(a) for a in sys.argv[2:]]; out = sys.argv[1]
f = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 40); tiles = []
for t in ts:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t - L.S0:.3f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()); d = ImageDraw.Draw(im)
    for b in L.pm.people(t - L.S0 - 0.13, t - L.S0 + 0.13):
        d.rectangle(b, outline=(0, 120, 255), width=4)
    for b in L.pm.heads(t - L.S0 - 0.13, t - L.S0 + 0.13):
        d.rectangle(b, outline=(255, 0, 0), width=6)
    for b in L.blocks:
        if b["s0"] <= t < b["s1"] and t < b["out"]:
            d.rectangle(b["box"], outline=(255, 255, 0), width=8); d.text((b["box"][0], b["box"][1] - 45), str(b["lines"]), font=f, fill=(255, 255, 0))
    d.text((20, H - 60), f"{t:.2f}", font=f, fill=(255, 255, 0)); tiles.append(im.resize((960, 540)))
cols = 3; rows = (len(tiles) + cols - 1) // cols; s = Image.new("RGB", (cols * 960, rows * 540))
for i, im in enumerate(tiles):
    s.paste(im, ((i % cols) * 960, (i // cols) * 540))
s.save(out, quality=85); print("ok")
