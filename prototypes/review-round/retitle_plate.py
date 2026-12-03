"""New opening title over an old-pipeline (cine-3) cut whose burnt-in title box cannot be removed (its source fragment
was cleaned up and the lights change under it). The band leader 12-01 (song 12): "just update the title at the
beginning and then publish". A dark lower-third plate, opaque over the old box while the old box is visible (it holds to
4.0 s and fades to 4.5 s), carries the new title; the plate fades 4.5-5.0 s. Only the first 5.2 s are re-encoded into a
new file; picture after that and the whole sound are the existing video's (one encode pass, NVENC as the old renders).
Usage: <venv python> setup/retitle_plate.py NN "<Title>" <year> <font.ttf> <size> r,g,b"""
import glob, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R = os.environ.get("VIBECUT_SHOW_ROOT", "."); sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
os.environ.setdefault("VIBECUT_SHOW_ROOT", R); os.chdir(R)
import render_2k as RK  # noqa: E402  (the encoder settings the old renders used)

n, TITLE, YEAR, FONT, SIZE, COL = sys.argv[1:7]; SIZE = int(SIZE); COL = np.array([float(c) for c in COL.split(",")], np.float32)
vid = [p for p in glob.glob(os.path.join(R, "_derived", "ReviewCine-nolyrics", f"{n}-*.mp4")) if p.count(".") == 1][0]
W, H, FPS, HEAD = 2560, 1440, 30, 156          # 5.2 s
raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", vid, "-frames:v", str(HEAD), "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"],
                     capture_output=True, check=True).stdout
head = np.frombuffer(raw, np.uint16).reshape(-1, H, W, 3).astype(np.float32) / 65535

# plate: opaque core over the old box (x 30-1050, y 1300-1420 measured on the frame), soft top and right edges
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
core = np.clip((xx - 1240) / -160, 0, 1) * np.clip((yy - 1060) / 180, 0, 1)        # 1 left of x 1080 and below y 1240
plate = core[..., None]
PCOL = np.array([0.035, 0.04, 0.055], np.float32)
im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
f1 = ImageFont.truetype(FONT, SIZE); d.text((110, 1150), TITLE, font=f1, fill=255)
d.text((116, 1150 + int(SIZE * 1.3)), YEAR, font=ImageFont.truetype(FONT, int(SIZE * 0.5)), fill=255)
T = np.asarray(im, np.float32)[..., None] / 255; TS = np.asarray(im.filter(ImageFilter.GaussianBlur(8)), np.float32)[..., None] / 255
grad = np.clip((yy - 1150) / SIZE, 0, 1)[..., None]                                 # steel: lighter at the top of the letters
TC = COL * (1.08 - 0.25 * grad)
for k in range(HEAD):
    t = k / FPS
    pa = 1.0 if t < 4.5 else max(0.0, 1 - (t - 4.5) / 0.5)                          # plate: covers the old box until it is gone
    ta = min(max((t - 0.35) / 0.5, 0), 1) * pa                                      # title: in at 0.35-0.85 s, out with the plate
    f = head[k] * (1 - pa * plate) + pa * plate * PCOL
    f = f * (1 - 0.6 * ta * TS); head[k] = f + ta * T * (TC - f)
out = vid[:-4] + ".retitled.mp4"
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-hwaccel", "cuda", "-i", vid,
                        "-filter_complex", f"[0:v]format=yuv420p10le,setpts=PTS-STARTPTS[h];[1:v]trim=start_frame={HEAD},setpts=PTS-STARTPTS,format=yuv420p10le[t];[h][t]concat=n=2:v=1:a=0[v]",
                        "-map", "[v]", "-map", "1:a", "-c:a", "copy"] + RK.NVENC + ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out],
                       stdin=subprocess.PIPE)
enc.stdin.write((np.clip(head, 0, 1) * 65535).astype(np.uint16).tobytes()); enc.stdin.close(); enc.wait()
print("wrote", out, "rc", enc.returncode)
