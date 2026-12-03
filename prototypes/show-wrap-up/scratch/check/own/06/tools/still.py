"""Layer stills: py still.py out.jpg [--cols N] t1 t2 ...  (frames of the no-lyrics video, GPU decode, the layer applied)"""
import sys, subprocess, importlib.util, time
import numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
sys.path[:0] = [r"$VIBECUT_SHOW_ROOT\setup"]
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\06-I Was Made For Lovin' You.mp4"
sp = importlib.util.spec_from_file_location("layer_06", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_06.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("06"); args = sys.argv[2:]; cols = 4
if "--cols" in args: cols = int(args[args.index("--cols") + 1]); del args[args.index("--cols"):args.index("--cols") + 2]
ts = [float(a) for a in args]; W, H = (1280, 720) if cols <= 2 else (960, 540)
S = Image.new("RGB", (cols * W, ((len(ts) + cols - 1) // cols) * H)); fnt = ImageFont.truetype("arialbd.ttf", 30); t0 = time.time()
for k, t in enumerate(ts):
    t = round(t * 30) / 30
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.4f}", "-i", V, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(1440, 2560, 3).cuda().permute(2, 0, 1).float() / 255
    y = L.apply(x, t).clamp(0, 1)
    im = Image.fromarray((y.permute(1, 2, 0) * 255).byte().cpu().numpy()).resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 170, 40], fill=(0, 0, 0)); d.text((6, 2), f"{k+1}: {t:.2f}", font=fnt, fill=(255, 255, 0)); S.paste(im, ((k % cols) * W, (k // cols) * H))
S.save(sys.argv[1], quality=90); print(sys.argv[1], f"{time.time()-t0:.0f}s")
