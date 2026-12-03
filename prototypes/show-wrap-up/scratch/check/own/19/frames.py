"""Test frames of layer_19 on the no-lyrics video: py frames.py out_prefix t1 t2 ... -> out_prefix_<t>.jpg + sheet.
Each frame is computed with the layer warmed up over the preceding 1.2 s (so smoothing state is realistic)."""
import sys, os, subprocess, importlib.util
import numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; W, H = 2560, 1440
SRC = R + r"\_derived\ReviewCine-nolyrics\19-Home Sweet Home.mp4"
sp = importlib.util.spec_from_file_location("layer_19", R + r"\setup\layers\layer_19.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("19")
pre = sys.argv[1]; ts = [float(a) for a in sys.argv[2:]]


def grab(t, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", SRC, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


outs = []
for t in ts:
    t0 = max(0.0, t - 0.4); n = int(round((t - t0) * 30)) + 1
    fr = grab(t0, n)
    for k in range(len(fr)):
        x = torch.from_numpy(fr[k].copy()).cuda().permute(2, 0, 1).float() / 255
        y = L.apply(x, t0 + k / 30)
    im = Image.fromarray((y.clamp(0, 1).permute(1, 2, 0).cpu().numpy() * 255).astype(np.uint8))
    p = f"{pre}_{t:.2f}.jpg"; im.save(p, quality=90); outs.append((t, im))
cols = 3; w, h = 853, 480; rows = (len(outs) + cols - 1) // cols
sh = Image.new("RGB", (cols * w, rows * h))
f = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 24)
for i, (t, im) in enumerate(outs):
    s = im.resize((w, h)); d = ImageDraw.Draw(s); d.rectangle([0, 0, 110, 32], fill=(0, 0, 0)); d.text((6, 3), f"{t:.2f}", font=f, fill=(255, 255, 0))
    sh.paste(s, ((i % cols) * w, (i // cols) * h))
sh.save(f"{pre}_sheet.jpg", quality=88)
print("ok", len(outs))
