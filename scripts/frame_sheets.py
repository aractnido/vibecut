"""Numbered frame sheets for reviewing a render with the user (they answer "13-18 good, 10 bad, 11-12 really bad").
Modes:
  shot   N evenly spaced frames of a time range (default 16) - "give me the frames of that shot"
  new    EVERY new frame of a range (held frames of an old-video cadence skipped) - what the viewer sees change
  insert for each listed shot of a plan: the last frame before it, 4 frames of it, the first after (insert review)
Times are song times; --start is where the file starts in song time (0 for a full render, t0 for a test stretch).
The picture is cropped out of a pillarboxed frame (--picture X,W,H; default the 4:3 picture in 2560x1440).
Usage: python frame_sheets.py shot   file.mp4 out.jpg --t0 163.56 --t1 165.5 [--n 16] [--start 0]
       python frame_sheets.py new    file.mp4 out.jpg --t0 58.89 --t1 62.20
       python frame_sheets.py insert file.mp4 out.jpg --plan plan.json --shots 13,37,62"""
import argparse, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=["shot", "new", "insert"]); ap.add_argument("file"); ap.add_argument("out")
ap.add_argument("--t0", type=float); ap.add_argument("--t1", type=float); ap.add_argument("--n", type=int, default=16)
ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--plan"); ap.add_argument("--shots", default="")
ap.add_argument("--picture", default="320,1920,1440"); ap.add_argument("--fps", type=float, default=30)
ap.add_argument("--font", default=r"C:\Windows\Fonts\bahnschrift.ttf")
a = ap.parse_args()
px, pw, ph = [int(v) for v in a.picture.split(",")]
font = ImageFont.truetype(a.font, 24)


def grab(t, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % (t - a.start), "-i", a.file, "-frames:v", "1",
                          "-vf", f"crop={pw}:{ph}:{px}:0,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (w, h), raw[:w * h * 3]) if len(raw) >= w * h * 3 else Image.new("RGB", (w, h))


def label(im, txt, color=(255, 220, 60)):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, len(txt) * 12 + 8, 30), fill=(0, 0, 0)); d.text((5, 2), txt, font=font, fill=color); return im


mm = lambda t: "%d:%05.2f" % (int(t // 60), t % 60)
if a.mode == "shot":
    TW, TH = 480, int(480 * ph / pw); cols = 4; S = Image.new("RGB", (cols * TW, ((a.n + cols - 1) // cols) * TH))
    for i in range(a.n):
        t = a.t0 + 0.03 + (a.t1 - a.t0 - 0.08) * i / max(a.n - 1, 1)
        S.paste(label(grab(t, TW, TH), f"{i + 1}  {mm(t)}"), ((i % cols) * TW, (i // cols) * TH))
elif a.mode == "new":
    TW, TH = 320, int(320 * ph / pw)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a.t0 - a.start:.4f}", "-i", a.file, "-t", f"{a.t1 - a.t0:.4f}",
                          "-vf", f"crop={pw}:{ph}:{px}:0,scale={TW}:{TH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, TH, TW, 3)
    new = [0] + [i for i in range(1, len(fr)) if np.abs(fr[i].astype(int) - fr[i - 1].astype(int)).mean() > 0.6]
    cols = 8; S = Image.new("RGB", (cols * TW, ((len(new) + cols - 1) // cols) * TH), (10, 10, 12))
    for n, i in enumerate(new):
        S.paste(label(Image.fromarray(fr[i]), f"{n + 1}  {mm(a.t0 + i / a.fps)}"), ((n % cols) * TW, (n // cols) * TH))
    print(len(fr), "frames,", len(new), "new")
else:
    P = json.load(open(a.plan, encoding="utf-8"))["shots"]; ids = [int(v) for v in a.shots.split(",")]
    TW, TH = 320, int(320 * ph / pw); S = Image.new("RGB", (6 * TW, len(ids) * TH)); n = 0
    for r, i in enumerate(ids):
        s = P[i]; t0, t1 = s["start"], s["end"]
        ts = [t0 - 0.08] + [t0 + 0.04 + (t1 - t0 - 0.12) * k / 3 for k in range(4)] + [t1 + 0.08]
        for c, t in enumerate(ts):
            n += 1; tag = "before" if c == 0 else ("after" if c == 5 else f"#{i} {s['camera']}")
            S.paste(label(grab(t, TW, TH), f"{n} {mm(t)} {tag}", (255, 220, 60) if 0 < c < 5 else (170, 170, 170)), (c * TW, r * TH))
S.save(a.out, quality=88); print("ok", a.out)
