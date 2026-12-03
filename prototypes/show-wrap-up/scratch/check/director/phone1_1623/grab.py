"""grab.py SONG CAM SONG_T OUT [rect ...]: one frame (GPU decode) of a camera at a song time, rects drawn (x0,y0,x1,y1 comma-separated)."""
import sys, json, subprocess
from PIL import Image, ImageDraw
R = r"$VIBECUT_SHOW_ROOT"; n, cam, t, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
C = json.load(open(R + rf"\_derived\overnight\cams_{n}.json", encoding="utf-8"))["cams"][cam]
p, off = next(((x[0], x[1]) for x in C if x[2] <= t < x[3]), (C[-1][0], C[-1][1]))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t - off:.3f}", "-i", p, "-frames:v", "1", out + ".png"], check=True)
im = Image.open(out + ".png").convert("RGB"); d = ImageDraw.Draw(im)
cols = ["yellow", "cyan", "lime", "red", "magenta", "orange"]
for k, r in enumerate(sys.argv[5:]):
    q = [float(v) for v in r.split(",")]; d.rectangle(q, outline=cols[k % 6], width=8); d.text((q[0] + 10, q[1] + 10), str(k), fill=cols[k % 6])
im.thumbnail((1600, 1600)); im.save(out, quality=85); print(out, im.size)
