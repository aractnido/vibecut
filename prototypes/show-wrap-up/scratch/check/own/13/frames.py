"""Test helper for layer_13: run the layer on single frames of the no-lyrics video (or of the final video with --final,
no layer) and build a labelled contact sheet.  py frames.py out.jpg [--final] [--full] t1 t2 ...   |   py frames.py --places"""
import importlib.util, subprocess, sys
import numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; W, H = 2560, 1440
SRC = R + "/_derived/ReviewCine-nolyrics/13-Separate Ways.mp4"; FIN = R + "/_derived/ReviewCine/13-Separate Ways.lyrics.mp4"
a = sys.argv[1:]
final = "--final" in a; full = "--full" in a


def layer():
    sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m.Layer("13")


if "--places" in a:
    L = layer()
    for p in L.pieces:
        print(f"{p.name:16s} {p.t0:7.2f}-{p.t1:7.2f}  " + (f"cx {p.cx:6.0f} cy {p.cy:6.0f} S {p.S:.2f} {getattr(p, 'how', 'manual')}" if p.cx is not None else "NO ROOM"))
    sys.exit()
out = a[0]; ts = [float(v) for v in a[1:] if not v.startswith("--")]
L = None if final else layer()
ims = []
for t in ts:
    k = round(t * 30); t = k / 30
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", FIN if final else SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(H, W, 3).cuda().permute(2, 0, 1).float() / 255
    if L:
        x = L.apply(x, t)
    im = Image.fromarray((x.clamp(0, 1).permute(1, 2, 0) * 255).byte().cpu().numpy())
    if full:
        im.save(out.replace(".jpg", f"_{t:07.2f}.jpg"), quality=88)
    im = im.resize((960, 540), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 150, 40], fill=(0, 0, 0)); d.text((8, 4), f"{t:.2f}", fill=(255, 255, 255), font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 28))
    ims.append(im)
cols = 4; rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * 960, rows * 540))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * 960, (i // cols) * 540))
sheet.save(out, quality=85); print("ok", out, len(ims))
