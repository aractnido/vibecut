"""layer test on single frames: <gpu py> still.py out.jpg cols scale t1 t2 ...  (decodes each frame of the no-lyrics video, applies layer_16)"""
import sys, subprocess, importlib.util, numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; V = R + "/_derived/ReviewCine-nolyrics/16-Don't Cry.mp4"
sp = importlib.util.spec_from_file_location("layer_16", R + "/setup/layers/layer_16.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("16")
out, cols, sc = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); ts = [float(a) for a in sys.argv[4:]]
if "--info" in out:
    for r in L.rows: print(r["n"], [round(v) for v in r["bbox"]], round(r["on"], 2), r["off"], )
    sys.exit()
import os
CR = [int(v) for v in os.environ.get('CROP', '0,0,2560,1440').split(',')]
TW, TH = int((CR[2] - CR[0]) * sc), int((CR[3] - CR[1]) * sc); rows = (len(ts) + cols - 1) // cols; S = Image.new("RGB", (cols * TW, rows * TH)); d = ImageDraw.Draw(S); f = ImageFont.truetype("arial.ttf", 24)
for k, t in enumerate(ts):
    t = round(t * 30) / 30
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.frombuffer(bytearray(b), dtype=torch.uint8).cuda().view(1440, 2560, 3).permute(2, 0, 1).float() / 255
    y = L.apply(x.clone(), t).clamp(0, 1)
    im = Image.fromarray((y.permute(1, 2, 0) * 255).byte().cpu().numpy()).crop(CR).resize((TW, TH), Image.LANCZOS)
    if "grid" in out:
        dd = ImageDraw.Draw(im); f2 = ImageFont.truetype("arial.ttf", 12)
        for gx in range(320, 2560, 320):
            dd.line([gx * sc, 0, gx * sc, TH], fill=(255, 255, 255), width=1); dd.text((gx * sc + 2, TH - 14), str(gx), font=f2, fill=(255, 255, 0))
        for gy in range(320, 1440, 320):
            dd.line([0, gy * sc, TW, gy * sc], fill=(200, 200, 200), width=1); dd.text((2, gy * sc + 1), str(gy), font=f2, fill=(255, 255, 0))
    S.paste(im, ((k % cols) * TW, (k // cols) * TH)); d.rectangle([(k % cols) * TW, (k // cols) * TH, (k % cols) * TW + 100, (k // cols) * TH + 30], fill=(0, 0, 0)); d.text(((k % cols) * TW + 4, (k // cols) * TH + 2), f"{t:.2f}", font=f, fill=(255, 255, 0))
S.save(out, quality=90)
