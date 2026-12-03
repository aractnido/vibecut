"""recut sheet: for every shown line, a frame where it is fully up, and both sides of every cut within 1.5 s of it (video time)"""
import json, subprocess, os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; W = R + r"\_derived\check\own\14\work"; FR = W + r"\fr"; os.makedirs(FR, exist_ok=True)
vid = R + r"\_derived\ReviewCine\14-Come As You Are.lyrics.mp4"
P = json.load(open(R + r"\_derived\check\director\14-plan.json", encoding="utf-8")); S0 = P["start_at"]
cuts = [s["start"] for s in P["shots"]][1:]
B = json.load(open(W + r"\boxes.json"))
items = []
for b in B:
    last = b["on"] + 0.6 if b["off"] - b["on"] < 1.5 else b["off"] - 0.5
    items.append((last - S0, f"row {b['row']} up"))
    for c in cuts:
        if b["on"] - 1.5 <= c <= b["off"] + 1.5:
            items.append((c - S0 - 0.1, f"row {b['row']} | cut {c - S0:.2f} before")); items.append((c - S0 + 0.1, f"row {b['row']} | cut {c - S0:.2f} after"))
seen = set(); items = [x for x in sorted(items) if not (round(x[0], 2) in seen or seen.add(round(x[0], 2)))]
def grab(it):
    t, lab = it; p = FR + rf"\f{t:07.2f}.jpg"
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", vid, "-frames:v", "1", "-vf", "scale=640:-1", "-y", p])
    return p, t, lab
with ThreadPoolExecutor(16) as ex:
    res = list(ex.map(grab, items))
cols = 6; tw, th = 640, 360 + 26; rows = (len(res) + cols - 1) // cols
sh = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20)); d = ImageDraw.Draw(sh); f = ImageFont.truetype("arial.ttf", 18)
for k, (p, t, lab) in enumerate(res):
    x, y = (k % cols) * tw, (k // cols) * th
    if os.path.exists(p): sh.paste(Image.open(p), (x, y + 26))
    d.text((x + 6, y + 4), f"{int(t // 60)}:{t % 60:05.2f}  {lab}", fill=(255, 230, 120), font=f)
out = R + r"\_derived\check\own\14\recut-sheet.jpg"; sh.save(out, quality=85); print(out, len(res), "frames", sh.size)
