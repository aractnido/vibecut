"""Test stills for layer_18: decode single frames of the no-lyrics video, apply the layer, save a sheet.
Usage: <gpu python> stills.py name t1 t2 ...   [--full] (also save each frame at full size)   [--final] (read the lyrics video, no layer)"""
import subprocess, sys, importlib.util, numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/own/18/"
args = [a for a in sys.argv[1:] if not a.startswith("--")]; name = args[0]; ts = [float(a) for a in args[1:]]
full = "--full" in sys.argv; final = "--final" in sys.argv
src = R + ("/_derived/ReviewCine/18-Smells Like Teen Spirit.lyrics.mp4" if final else "/_derived/ReviewCine-nolyrics/18-Smells Like Teen Spirit.mp4")
if not final:
    sp = importlib.util.spec_from_file_location("layer_18", R + "/setup/layers/layer_18.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    L = m.Layer("18")
S0 = 2.3          # both videos start at song time 2.3 s (plan "start_at")
W, H = 2560, 1440; cols = 4; tw, th = 960, 540
sheet = Image.new("RGB", (tw * cols, th * ((len(ts) + cols - 1) // cols)))
f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
for i, t in enumerate(ts):
    t = round(t * 30) / 30
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(0, t - S0 - 0.0167):.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
    if not final:
        x = torch.from_numpy(a.copy()).cuda().permute(2, 0, 1).float() / 255
        y = L.apply(x, t).clamp(0, 1)
        a = (y.permute(1, 2, 0) * 255).byte().cpu().numpy()
    im = Image.fromarray(a)
    if full:
        im.save(O + f"{name}_{t:07.2f}.jpg", quality=88)
    s = im.resize((tw, th), Image.LANCZOS); d = ImageDraw.Draw(s); d.rectangle([0, 0, 150, 44], fill=(0, 0, 0)); d.text((8, 4), f"{t:.2f}", font=f, fill=(255, 255, 0))
    sheet.paste(s, (tw * (i % cols), th * (i // cols)))
sheet.save(O + name + ".jpg", quality=85)
print("ok", O + name + ".jpg")
