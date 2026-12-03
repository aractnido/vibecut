import glob, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; n = sys.argv[1]
P = json.load(open(rf"{R}\_derived\check\director\{n}-plan.json", encoding="utf-8")); S0 = float(P.get("start_at", 0))
vid = [p for p in glob.glob(rf"{R}\_derived\ReviewCine-nolyrics\{n}-*.mp4")][0]
sh = [s for s in P["shots"] if s.get("tripod_fix")]
W = rf"{R}\_derived\check\director\tripod_1318\{n}_frames"; os.makedirs(W, exist_ok=True)
def grab(s):
    t = (s["start"] + s["end"]) / 2 - S0; o = os.path.join(W, f"{s['i']:03d}.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", vid, "-frames:v", "1", "-vf", "scale=640:360", o], check=True); return o
with ThreadPoolExecutor(4) as ex: outs = list(ex.map(grab, sh))
cols = 5; rows = (len(sh) + cols - 1) // cols; im = Image.new("RGB", (cols * 640, rows * 400), (20, 20, 20)); d = ImageDraw.Draw(im)
f = ImageFont.truetype("arial.ttf", 20)
for k, (s, o) in enumerate(zip(sh, outs)):
    x, y = (k % cols) * 640, (k // cols) * 400; im.paste(Image.open(o), (x, y))
    tm = (s["start"] + s["end"]) / 2; cam = "panels" if s.get("panels") else s["camera"]
    lab = f"#{s['i']} {int(tm//60)}:{tm%60:04.1f} {cam} {s['subject']} ({'moved' if 'moved' in s['tripod_fix'] else 'switched'})"
    d.text((x + 6, y + 365), lab, fill=(255, 255, 255), font=f)
out = rf"{R}\_derived\check\director\{n}-tripod-sheet.jpg"; im.save(out, quality=85); print(out, len(sh), vid)
