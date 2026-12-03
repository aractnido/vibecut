import importlib.util, subprocess, os, glob
from PIL import Image, ImageDraw, ImageFont
D = r"$VIBECUT_SHOW_ROOT\_derived\check\own\04"
VID = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\04-When I Come Around.lyrics.mp4"
sp = importlib.util.spec_from_file_location("l4", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_04.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("04")
fr = {64, 615, 616, 657, 2040, 3790, 714, 740, 1488, 1530, 1557, 2052, 2067, 2069, 3714, 3747, 3776, 3810, 3836, 3839}   # drawn moments + cut checks
for l in L.lines:
    last = max(i["t0"] for i in l["blk"].items)
    t = min(l["off"] - 0.25, max(l["on"] + 0.3, last + 0.25))
    fr.add(int(t * 30))
fr = sorted(fr)
os.makedirs(D + r"\qa", exist_ok=True)
for f in glob.glob(D + r"\qa\*"):
    os.remove(f)
expr = "+".join(f"eq(n\\,{n})" for n in fr)
subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", VID, "-vf", f"select='{expr}'", "-vsync", "0", D + r"\qa\q_%03d.png"], check=True)
fs = sorted(glob.glob(D + r"\qa\q_*.png"))
W, H, c = 640, 360, 4; S = Image.new("RGB", (W * c, H * ((len(fs) + c - 1) // c)), "black"); f = ImageFont.truetype("arial.ttf", 22)
for i, (p, n) in enumerate(zip(fs, fr)):
    t = n / 30; im = Image.open(p).convert("RGB"); im.save(D + rf"\qa\t_{t:07.3f}.jpg", quality=92); os.remove(p)
    s = im.resize((W, H)); d = ImageDraw.Draw(s); d.rectangle([0, H - 30, 190, H], fill="black"); d.text((6, H - 27), f"{t:.2f} s (f{n})", fill="yellow", font=f)
    S.paste(s, ((i % c) * W, (i // c) * H))
S.save(D + r"\sheet.jpg", quality=85); print(len(fs), "frames")
