"""Contact sheet from a video: py sheet.py video out.jpg [--boxes] t1 t2 ...   (GPU decode; labels = time; optional head boxes)"""
import sys, subprocess, json, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
v, out = sys.argv[1], sys.argv[2]; args = sys.argv[3:]; boxes = "--boxes" in args; cols = 4
if "--cols" in args: cols = int(args[args.index("--cols") + 1]); del args[args.index("--cols"):args.index("--cols") + 2]
ts = [float(a) for a in args if not a.startswith("--")]
P = json.load(open("$VIBECUT_SHOW_ROOT/_derived/overnight/people_06.json")) if boxes else None
tmp = os.path.join(os.path.dirname(out), "_fr"); os.makedirs(tmp, exist_ok=True)
def grab(t):
    f = os.path.join(tmp, f"{t:07.2f}.jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-vf", "scale=1280:720", "-q:v", "3", f], check=True); return f
with ThreadPoolExecutor(6) as ex: fs = list(ex.map(grab, ts))
W, H = 1280 if cols <= 2 else 960, 720 if cols <= 2 else 540
rows = (len(ts) + cols - 1) // cols; S = Image.new("RGB", (cols * W, rows * H)); fnt = ImageFont.truetype("arialbd.ttf", 34)
for k, (t, f) in enumerate(zip(ts, fs)):
    im = Image.open(f).convert("RGB"); d = ImageDraw.Draw(im)
    if boxes:
        fr = min(P["frames"], key=lambda q: abs(q["t"] - t))
        for b in fr["people"]: d.rectangle([c / 2 for c in b], outline=(0, 255, 0), width=2)
        for b in fr["heads"]: d.rectangle([c / 2 for c in b], outline=(255, 0, 0), width=3)
    im = im.resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 190, 44], fill=(0, 0, 0)); d.text((8, 2), f"{k+1}: {t:.2f}", font=fnt, fill=(255, 255, 0))
    S.paste(im, ((k % cols) * W, (k // cols) * H))
S.save(out, quality=88); print(out, S.size)
