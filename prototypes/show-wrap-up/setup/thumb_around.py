"""More frames around a thumbnail candidate: the same square, every STEP s over +-SPAN s (one sequential GPU decode), numbered.
Usage: python setup/thumb_around.py 6 [--span 5 --step 0.5]"""
import argparse, glob, json, os, subprocess
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser(); ap.add_argument("i", type=int); ap.add_argument("--span", type=float, default=5.0); ap.add_argument("--step", type=float, default=0.5); a = ap.parse_args()
O = "$VIBECUT_SHOW_ROOT/_derived/check/thumb"; J = json.load(open(f"{O}/sq_{a.i:02d}.json")); l, t, s = J["box"]; D = f"{O}/around_{a.i:02d}"; os.makedirs(D, exist_ok=True)
for p in glob.glob(D + "/f_*.png"):
    os.remove(p)
t0 = J["t"] - a.span; n = int(round(2 * a.span / a.step)) + 1
subprocess.run(["ffmpeg", "-y", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t0:.3f}", "-i", J["src"], "-vf", f"fps={1 / a.step},crop={s}:{s}:{l}:{t}", "-frames:v", str(n), D + "/f_%02d.png"], check=True)
fs = sorted(glob.glob(D + "/f_*.png")); S = 540; cols = 7; rows = -(-len(fs) // cols); f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 40)
sh = Image.new("RGB", (cols * S, rows * S))
for k, p in enumerate(fs):
    th = Image.open(p).convert("RGB").resize((S, S), Image.LANCZOS); ImageDraw.Draw(th).text((12, 6), f"{k + 1}", font=f, fill=(255, 220, 90), stroke_width=3, stroke_fill=(0, 0, 0))
    sh.paste(th, ((k % cols) * S, (k // cols) * S))
sh.save(f"{O}/around_{a.i:02d}.jpg", quality=88); json.dump(dict(t0=t0, step=a.step, n=len(fs)), open(D + "/index.json", "w")); print(len(fs), "frames from", round(t0, 2))
