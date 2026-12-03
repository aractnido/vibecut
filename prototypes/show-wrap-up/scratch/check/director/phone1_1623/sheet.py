"""Contact sheet: one frame (from the rendered review video) from the middle of every shot that differs from the pre-phone1 plan.
Usage: sheet.py NN"""
import sys, json, glob, subprocess, os
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; n = sys.argv[1]; D = R + r"\_derived\check\director"
P = json.load(open(rf"{D}\{n}-plan.json", encoding="utf-8")); B = json.load(open(rf"{D}\{n}-plan.pre-phone1.json", encoding="utf-8"))
key = lambda s: (round(s["start"], 2), round(s["end"], 2), s["camera"], json.dumps(s.get("rect_start_px")), json.dumps(s.get("rect_end_px")), json.dumps(s.get("panels")))
old = {key(s) for s in B["shots"]}
ch = [s for s in P["shots"] if key(s) not in old]
vid = glob.glob(rf"{R}\_derived\ReviewCine-nolyrics\{n}-*.mp4"); vid = [v for v in vid if v.endswith(".mp4")][0]
S0 = float(P.get("start_at", 0)); tmp = rf"{D}\phone1_1623\sheet_{n}"; os.makedirs(tmp, exist_ok=True)
ims = []
for s in ch:
    t = (s["start"] + s["end"]) / 2 - S0; o = rf"{tmp}\{s['i']:03d}.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", vid, "-frames:v", "1", "-vf", "scale=640:360", o], check=True)
    im = Image.open(o).convert("RGB"); d = ImageDraw.Draw(im); ft = ImageFont.truetype("arial.ttf", 20)
    d.text((8, 6), f"{s['start']:.2f}-{s['end']:.2f}  {s['camera']}  {s.get('subject','')}", fill="yellow", font=ft, stroke_width=2, stroke_fill="black")
    ims.append(im)
cols = 4; rows = (len(ims) + cols - 1) // cols; sh = Image.new("RGB", (cols * 640, rows * 360))
for k, im in enumerate(ims): sh.paste(im, ((k % cols) * 640, (k // cols) * 360))
out = rf"{D}\{n}-phone1-sheet.jpg"; sh.save(out, quality=85); print(out, len(ims), "changed shots")
