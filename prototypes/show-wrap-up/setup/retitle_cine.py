"""Replace the opening title of a song cut by the old cine-3 pipeline (render_cinematic) without changing the cut.
The band leader 12-01 (song 12): "just update the title at the beginning and then publish".
How: the title was burnt into the first fragment (cache/fragcine, spec json). That fragment is rebuilt WITHOUT a title
from the same spec (same source, crop keys, frames), the new title is drawn on its first 5.4 s in the look render_song.py
uses (fade 0.7-1.3 s in, 4.4-5.2 s out), and those frames replace the start of the video; the rest of the picture and
the whole sound are the existing video's. A check compares the rebuilt fragment with the video after the title is gone.
Usage: py setup/retitle_cine.py NN <fragment-key> "<Title>" <year> <font.ttf> <size> r,g,b [--check-only]"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R = r"$VIBECUT_SHOW_ROOT"; S = r"$VIBECUT_STAGING\scripts"
n, key, TITLE, YEAR, FONT, SIZE, COL = sys.argv[1:8]; SIZE = int(SIZE); COL = np.array([float(c) for c in COL.split(",")], np.float32)
os.environ.setdefault("VIBECUT_SHOW_ROOT", R); sys.path.insert(0, S); os.chdir(R)
import cinematic_test as C, render_2k as RK  # noqa: E402

spec = json.load(open(os.path.join(R, "_derived", "cache", "fragcine", key + ".mp4.json"), encoding="utf-8"))
src = next((p for p in __import__("glob").glob(os.path.join(R, "_derived", "corrected", "gopro1", f"{n}-*.mp4")) if os.path.normcase(p) == spec["src"]), None) or __import__("glob").glob(os.path.join(R, "_derived", "media", "GoPro1", f"{n}-*.mp4"))[0]   # the corrected file was cleaned up: same straightened GoPro1 under media
HEAD = 162                                                  # 5.4 s at 30 fps: the title is gone by then
seg = dict(clip_file=src, local_start=spec["in"], local_end=spec["out"], source=spec["src_kind"])
frag = os.path.join(R, "_derived", "scratch", f"{n}-untitled-head.mp4")
C.gopro_fragment(seg, [(u, f) for u, f in spec["keys"]], HEAD + 60, frag, vertical=spec["vertical"])

vid = [p for p in __import__("glob").glob(os.path.join(R, "_derived", "ReviewCine-nolyrics", f"{n}-*.mp4")) if p.count(".") == 1][0]
W, H = 2560, 1440
def frames(p, k0, k):
    cmd = ["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", p, "-vf", f"select='between(n\\,{k0}\\,{k0 + k - 1})'", "-vsync", "0",
           "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"]
    b = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint16).reshape(-1, H, W, 3).astype(np.float32) / 65535
# check: after the title the rebuilt fragment must equal the video
a = frames(frag, HEAD + 10, 3); b = frames(vid, HEAD + 10, 3); err = float(np.abs(a - b).mean() * 255)
print(f"rebuilt vs video after the title: mean abs diff {err:.2f} (8-bit levels)")
if err > 2.0 or "--check-only" in sys.argv:
    sys.exit(0 if err <= 2.0 else 1)

im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
d.text((110, H - 330), TITLE, font=ImageFont.truetype(FONT, SIZE), fill=255)
d.text((118, H - 330 + int(SIZE * 1.46)), YEAR, font=ImageFont.truetype(FONT, int(SIZE * 0.5)), fill=255)
T = np.asarray(im, np.float32)[..., None] / 255; TS = np.asarray(im.filter(ImageFilter.GaussianBlur(10)), np.float32)[..., None] / 255
head = frames(frag, 0, HEAD)
for k in range(HEAD):
    tt = k / 30; al = min(max((tt - 0.7) / 0.6, 0), 1) * min(max((5.2 - tt) / 0.8, 0), 1)
    if al > 0:
        f = head[k] * (1 - 0.7 * al * TS); head[k] = f + al * T * (COL - f)
out = vid[:-4] + ".retitled.mp4"
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                        "-hwaccel", "cuda", "-i", vid,
                        "-filter_complex", f"[0:v]format=yuv420p10le,setpts=PTS-STARTPTS[h];[1:v]trim=start_frame={HEAD},setpts=PTS-STARTPTS,format=yuv420p10le[t];[h][t]concat=n=2:v=1:a=0[v]",
                        "-map", "[v]", "-map", "1:a", "-c:a", "copy"] + RK.NVENC + ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out],
                       stdin=subprocess.PIPE)
enc.stdin.write((np.clip(head, 0, 1) * 65535).astype(np.uint16).tobytes()); enc.stdin.close(); enc.wait()
print("wrote", out, "rc", enc.returncode)
