"""preview.py name t1 t2 ...  -> applies layer_10 to single frames of a video and writes a labelled sheet (4 columns).
--final uses the rendered lyrics video as is (no layer)."""
import sys, subprocess, numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/own/10/"
final = "--final" in sys.argv; args = [a for a in sys.argv[1:] if a != "--final"]; name = args[0]; ts = [float(a) for a in args[1:]]
V = R + ("/_derived/ReviewCine/10-You Give Love A Bad Name.lyrics.mp4" if final else "/_derived/ReviewCine-nolyrics/10-You Give Love A Bad Name.mp4")
if not final:
    sys.path.insert(0, R + "/setup/layers"); import layer_10 as L; lay = L.Layer("10")
cols = 4 if len(ts) > 3 else len(ts); tw, th = 1280, 720; f = ImageFont.truetype("arialbd.ttf", 40)
sheet = Image.new("RGB", (cols * tw, -(-len(ts) // cols) * th))
for k, t in enumerate(ts):
    fr = round(t * 30); t = fr / 30
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t - 0.001):.4f}", "-i", V, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(1440, 2560, 3)
    if not final:
        x = torch.from_numpy(a.copy()).cuda().permute(2, 0, 1).float() / 255
        a = (lay.apply(x, t).clamp(0, 1).permute(1, 2, 0) * 255).byte().cpu().numpy()
    im = Image.fromarray(a); im.save(O + f"full_{name}_{t:.2f}.jpg", quality=90)
    im = im.resize((tw, th), Image.LANCZOS); ImageDraw.Draw(im).text((14, 8), f"{t:.2f}", font=f, fill=(255, 255, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
sheet.save(O + f"{name}.jpg", quality=88); print("ok", O + f"{name}.jpg")
