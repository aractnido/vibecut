"""Finish sheet: rows of frames (GPU decode), each row with a caption."""
import subprocess, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
V = "$VIBECUT_SHOW_ROOT/_derived/ReviewCine/11-We're Not Gonna Take It.lyrics.mp4"
OUT = "$VIBECUT_SHOW_ROOT/_derived/check/own/11/finish-sheet.jpg"
cuts = [round(s["start"] * 30) / 30 for s in json.load(open("$VIBECUT_SHOW_ROOT/_derived/check/director/11-plan.json"))["shots"]]
ROWS = [("1:44 dimmer (s38): creep up, slam on the bar 1:45.52, B&W two beats, ripped off left 1:46.31-1:46.71, colour back; cut 1:47.10",
         [103.97, 104.8, 105.47, 105.6, 106.27, 106.43, 106.6, 106.8, 107.07, 107.1]),
        ("1:27.5 tube dies on WON'T: now hangs on into s29, sparks + swing play out, line carries over the cut (cut 1:27.97)",
         [87.5, 87.73, 87.93, 87.97, 88.13, 88.4, 88.7, 89.53, 89.57, 89.6]),
        ("3:05.2 tube dies on TAKE: now hangs on into s69 at the same spot, swing settles (cut 3:05.67)",
         [185.2, 185.4, 185.63, 185.67, 185.83, 186.1, 186.5, 187.23, 187.27, 187.3]),
        ("1:15 NOT A THING FROM YOU: YOU (sung 1:14.98-1:15.32) now stays over the cut, fades 1:16.02 (cut 1:15.20)",
         [74.97, 75.17, 75.2, 75.4, 75.8, 76.07, 76.2, 76.73, 76.77, 76.8]),
        ("lines that leave with their shot now end on the cut (no fade spilling into the next shot); cuts 0:20.47, 0:42.97, 1:43.93, 3:13.70; + 1-frame leak fixed 1:21.57",
         [20.43, 20.47, 42.93, 42.97, 103.9, 103.93, 193.67, 193.7, 81.53, 81.57])]
cols, tw, th = 10, 384, 216; cap = 34
f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 16); fc = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20)
im = Image.new("RGB", (cols * tw, len(ROWS) * (th + cap)), (16, 16, 18)); d0 = ImageDraw.Draw(im)
for r, (caption, ts) in enumerate(ROWS):
    y0 = r * (th + cap); d0.text((8, y0 + 7), caption, font=fc, fill=(230, 255, 160))
    for i, t in enumerate(ts):
        t = round(t * 30) / 30
        out = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t - 0.001:.3f}", "-i", V, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        g = Image.frombytes("RGB", (2560, 1440), out[:2560 * 1440 * 3]).resize((tw, th), Image.LANCZOS)
        d = ImageDraw.Draw(g); sh = int(np.searchsorted(cuts, t + 0.0015)) - 1; lab = f"{int(t // 60)}:{t % 60:05.2f} s{sh}"
        d.rectangle([0, th - 24, 10 + f.getlength(lab), th], fill=(0, 0, 0)); d.text((5, th - 21), lab, font=f, fill=(255, 230, 0))
        im.paste(g, (i * tw, y0 + cap))
im.save(OUT, quality=88); print(OUT)
