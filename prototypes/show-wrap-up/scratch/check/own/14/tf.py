"""test frames: py tf.py <src video> <out prefix> <tile_w> t1 t2 ...  -> applies layer_14 to single frames, saves full jpgs + a sheet"""
import sys, subprocess, importlib.util, numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
src, pre, tw = sys.argv[1], sys.argv[2], int(sys.argv[3]); ts = [float(a) for a in sys.argv[4:]]
sp = importlib.util.spec_from_file_location("layer_14", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_14.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("14"); W, H = 2560, 1440; th = tw * 9 // 16; cols = 4; S = Image.new("RGB", (cols * tw, ((len(ts) + cols - 1) // cols) * th)); f = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 22)
if "--boxes" in sys.argv: pass
for i, t in enumerate(ts):
    t = round(t * 30) / 30
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE).stdout
    x = torch.frombuffer(bytearray(b), dtype=torch.uint8).view(H, W, 3).permute(2, 0, 1).float().cuda() / 255
    y = L.apply(x.clone(), t).clamp(0, 1)
    im = Image.fromarray((y.permute(1, 2, 0) * 255).byte().cpu().numpy()); im.save(f"{pre}_{t:07.2f}.jpg", quality=90)
    sm = im.resize((tw, th), Image.LANCZOS); d = ImageDraw.Draw(sm); d.rectangle([0, 0, 90, 28], fill=(0, 0, 0)); d.text((5, 2), f"{t:.2f}", font=f, fill=(255, 235, 60)); S.paste(sm, ((i % cols) * tw, (i // cols) * th))
S.save(pre + "_sheet.jpg", quality=90)
for e in L.tr: print("trace", round(e["t0"], 2), round(e["t1"], 2), e["kind"], e["box"], e["side"])
for e in L.lines: print("line", e["i"], round(e["on"], 2), round(e["off"], 2), e["shot"], [(w["txt"][:1], round(w["cx"] - w["w"] / 2), round(w["cx"] + w["w"] / 2)) for w in e["words"]])
