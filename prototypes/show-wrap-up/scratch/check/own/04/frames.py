"""Test frames: apply layer_04 to single frames of the local no-lyrics video. usage: py frames.py t1 t2 ..."""
import sys, subprocess, importlib.util, numpy as np, torch
from PIL import Image, ImageDraw
SRC = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\04-When I Come Around.mp4"
sp = importlib.util.spec_from_file_location("l4", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_04.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("04"); outs = []
for ts in sys.argv[1:]:
    t = float(ts)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.from_numpy(np.frombuffer(raw, np.uint8).reshape(1440, 2560, 3).copy()).cuda().permute(2, 0, 1).float() / 255
    y = L.apply(x.clone(), t)
    im = Image.fromarray((y.clamp(0, 1).permute(1, 2, 0).cpu().numpy() * 255).astype(np.uint8))
    im.save(rf"$VIBECUT_SHOW_ROOT\_derived\check\own\04\f_{t:.2f}.jpg", quality=90); outs.append((t, im))
c = 3; Wt, Ht = 853, 480; S = Image.new("RGB", (Wt * c, Ht * ((len(outs) + c - 1) // c)))
for i, (t, im) in enumerate(outs):
    s = im.resize((Wt, Ht)); ImageDraw.Draw(s).text((10, 10), f"{t:.2f}", fill="yellow"); S.paste(s, ((i % c) * Wt, (i // c) * Ht))
S.save(r"$VIBECUT_SHOW_ROOT\_derived\check\own\04\test_sheet.jpg", quality=88)
