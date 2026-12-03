"""Planning sheet: no-lyrics frames (2 fps dump in nl/) at given times, heads (red) and people (blue) from people_10.json drawn."""
import sys, json
from PIL import Image, ImageDraw
R = "$VIBECUT_SHOW_ROOT"; D = R + "/_derived/check/own/10"
pm = json.load(open(R + "/_derived/overnight/people_10.json", encoding="utf-8"))
ts = [float(x) for x in sys.argv[2:]]; out = sys.argv[1]; s = 640 / 2560; cols = 4
rows = (len(ts) + cols - 1) // cols; sheet = Image.new("RGB", (cols * 640, rows * 380), (20, 20, 20)); d = ImageDraw.Draw(sheet)
for i, t in enumerate(ts):
    k = int(round(t * 2)) + 1
    im = Image.open(f"{D}/nl/f{k:04d}.jpg").convert("RGB"); dd = ImageDraw.Draw(im)
    f = min(pm["frames"], key=lambda f: abs(f["t"] - t))
    for b in f["people"]:
        dd.rectangle([v * s for v in b], outline=(60, 120, 255))
    for b in f["heads"]:
        dd.rectangle([v * s for v in b], outline=(255, 40, 40), width=2)
    for g in range(1, 8):
        dd.line([(g * 80, 0), (g * 80, 4)], fill=(255, 255, 0)); dd.line([(0, g * 45), (4, g * 45)], fill=(255, 255, 0))
    x, y = (i % cols) * 640, (i // cols) * 380; sheet.paste(im, (x, y)); d.text((x + 4, y + 362), f"{t:.2f}", fill=(255, 255, 0))
sheet.save(out, quality=85)
