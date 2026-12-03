"""render chosen song times through the layer (GPU) -> jpgs + a labelled sheet. usage: frames.py out.jpg t1 t2 ..."""
import importlib.util, subprocess, sys, math, numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r"$VIBECUT_REPO\scripts"); import stage_text as STX
sp = importlib.util.spec_from_file_location("l14", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_14.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("14"); V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\14-Come As You Are.mp4"; W, H = 2560, 1440
out = sys.argv[1]; ts = [float(a) for a in sys.argv[2:]]; tiles = []
for t in ts:
    f = round((t - L.S0) * 30)            # the video frame shown at song time t
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{f / 30:.4f}", "-i", V, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE).stdout
    x = torch.from_numpy(np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()).cuda().permute(2, 0, 1).float() / 255
    tt = L.S0 + f / 30
    y = L.apply(x.clone(), tt)
    im = Image.fromarray((y.clamp(0, 1) * 255).byte().permute(1, 2, 0).cpu().numpy())
    im.save(out.replace(".jpg", f"_{tt:.2f}.jpg"), quality=90)
    th = im.resize((854, 480)); d = ImageDraw.Draw(th); d.rectangle([0, 0, 150, 30], fill=(0, 0, 0)); d.text((6, 4), f"{tt:.2f} (v {tt - L.S0:.2f})", fill=(255, 255, 0), font=ImageFont.truetype("arial.ttf", 18))
    tiles.append(th)
cols = 4; rows = math.ceil(len(tiles) / cols); sheet = Image.new("RGB", (cols * 854, rows * 480))
for i, th in enumerate(tiles):
    sheet.paste(th, ((i % cols) * 854, (i // cols) * 480))
sheet.save(out, quality=88); print("ok", out, len(tiles))
