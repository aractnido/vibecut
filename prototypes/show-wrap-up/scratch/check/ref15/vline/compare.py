import subprocess, numpy as np, os
from PIL import Image, ImageDraw, ImageFont
D = r"$VIBECUT_SHOW_ROOT/_derived/check/ref15/vline"; OFF = r"$VIBECUT_SHOW_ROOT/_derived/refs/15-official/creep full.mp4"
OURS = os.path.join(D, "test_60_76.mp4")
def frames(src, w, h, vf, n=None, ss=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + ["-i", src] + (["-frames:v", str(n)] if n else []) + ["-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32) / 255
# ours: 4:3 picture = x 320..2240 of 2560x1440; scale to official 1380 px width for a like-for-like profile
o = frames(OURS, 1380, 1035, "crop=1920:1440:320:0,scale=1380:1035:flags=area,scale=in_range=tv:out_range=pc")
C = o.mean(1); mid = np.median(C[:, 500:880], 1, keepdims=True); rel = np.median(C / np.maximum(mid, 0.02), 0)
ref = np.load(os.path.join(D, "cols.npz"))["C"]; rmid = np.median(ref[:, 500:880], 1, keepdims=True); rrel = np.median(ref / np.maximum(rmid, 0.02), 0)
np.set_printoptions(precision=2, suppress=True, linewidth=200)
print("official cols 0..40 /4:", rrel[0:41:4]); print("ours     cols 0..40 /4:", rel[0:41:4])
# sheet: 4 official + 4 ours, left 220 px of the official scale (= 306 px of ours), 2x nearest for visibility
font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)
tiles = []
for lab, src, ts, crop in (("official", OFF, (22, 64, 120, 175), "crop=220:1072:0:0"),
                           ("ours", OURS, (61, 64.5, 69, 73), "crop=306:1440:320:0,scale=220:1035")):
    for t in ts:
        ss = t if lab == "official" else t - 60
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", src, "-frames:v", "1", "-vf", crop, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        h = len(raw) // (220 * 3); im = Image.frombytes("RGB", (220, h), raw).crop((0, 0, 220, 1000)).resize((440, 2000), Image.NEAREST).crop((0, 400, 440, 1600))
        tile = Image.new("RGB", (440, 1240), (20, 20, 22)); tile.paste(im, (0, 40)); ImageDraw.Draw(tile).text((8, 6), f"{lab} {t}s", font=font, fill=(255, 220, 60))
        tiles.append(tile)
S = Image.new("RGB", (440 * 8 + 70, 1240), (0, 0, 0))
for i, t_ in enumerate(tiles): S.paste(t_, (i * 440 + (70 if i >= 4 else 0), 0))
S.save(os.path.join(D, "edge_compare.jpg"), quality=90); print("sheet saved")
