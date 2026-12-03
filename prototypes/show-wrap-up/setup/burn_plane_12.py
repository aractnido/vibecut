"""Burn song 12's last HERE I AM into the Nikon clip on the band leader's stage plane (2026-11-27: "just Here i am would look
cool like that"). His angle (metadata/planes/12.json "here_i_am" params) raised above the heads, right of the BAND sign
(x 2380, y 660, width 1220 in 4K source px) -> saved as plane "here_i_am_final". Words slam on Phone3's timing
(HERE 252.567, I 252.97, AM 253.11; scale 1.25 -> 0.94 -> 1.0 + flash), hold to the line's cut 254.26.
Out: _derived/burned/Nikon/12-Rock you like a Hurricane.mp4 (same frames/timebase; GPU decode + NVENC)."""
import json, os, subprocess, sys
import numpy as np, cv2
sys.path[:0] = [r"$VIBECUT_STAGING\scripts", r"$VIBECUT_SHOW_ROOT\lyric_fx"]
from PIL import Image, ImageEnhance
import lyric_fx_12 as M, stage_plane as SP
SRC = r"$VIBECUT_SHOW_ROOT\_derived\media\Nikon\12-Rock you like a Hurricane.mp4"
OUT = r"$VIBECUT_SHOW_ROOT\_derived\burned\Nikon\12-Rock you like a Hurricane.mp4"
PJ = r"$VIBECUT_SHOW_ROOT\metadata\planes\12.json"
OFF = 37.434
LAND = {"HERE": 252.567, "I": 252.97, "AM": 253.11}
END = 254.26
W, H = 3840, 2160
db = json.load(open(PJ))
base = [p for p in db["planes"] if p["name"] == "here_i_am"][0]
# the band leader's plane, saved in the tool (2026-11-27, his screenshot): HERE I AM low across the stage front. Used EXACTLY as
# saved ("here_i_am_final" quad + params). The text is mapped the way the tool previews it: the full-line chrome sprite
# fills the quad. Each word is then drawn as its own whole sprite at its place inside that line (so it slams whole about
# its centre), on a canvas padded by PAD for the slam's overshoot: H = H_quad . T(-PAD, -PAD).
SIZE, PAD = 300, 160
ALPHA = 0.70        # slightly translucent (the band leader 2026-11-27): the stage shows through; no "is it in front of them?"
plane = [x_ for x_ in db["planes"] if x_["name"] == "here_i_am_final"][0]
q = plane["quad"]
words = list(LAND)
fsp = M.sprite("HERE I AM", "chrome", SIZE)
fimg = M.compose(fsp)[0]
FW, FH = fimg.size
Hq = cv2.getPerspectiveTransform(np.float32([[0, 0], [FW, 0], [FW, FH], [0, FH]]), np.float32(q))
Hm = Hq @ np.array([[1, 0, -PAD], [0, 1, -PAD], [0, 0, 1]], np.float64)
CW, CH = FW + 2 * PAD, FH + 2 * PAD
place = {}
pre = ""
for w in words:
    sp = M.sprite(w, "chrome", SIZE)
    im = M.compose(sp)[0]
    tx = fsp["x0"] + M.text_w(pre, "chrome", SIZE) + M.text_w(w, "chrome", SIZE) / 2   # word centre in the line
    place[w] = (im, tx - sp["cx"], fsp["cy"] - sp["cy"], sp["cx"], sp["cy"])           # offset of its image
    pre += w + " "
fps = 30000 / 1001


def layer(t):
    can = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    for w in words:
        tl = LAND[w]
        if t < tl:
            continue
        f = int(round((t - tl) * 30))
        im, dx, dy, cx, cy = place[w]
        if f < 3:                                         # slam about the word's centre: 1.25 -> 0.94 -> 1.0 + flash
            sc = (1.25, 0.94, 1.0)[f]
            big = ImageEnhance.Brightness(im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)).enhance(1 + (0.6, 0.4, 0.2)[f])
            can.alpha_composite(big, (int(round(PAD + dx + cx - cx * sc)), int(round(PAD + dy + cy - cy * sc))))
        else:
            can.alpha_composite(im, (int(round(PAD + dx)), int(round(PAD + dy))))
    a = np.array(can)
    a[..., 3] = (a[..., 3].astype(np.float32) * ALPHA).astype(np.uint8)
    return cv2.warpPerspective(a, Hm, (W, H), flags=cv2.INTER_LINEAR)


os.makedirs(os.path.dirname(OUT), exist_ok=True)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30000/1001",
                        "-i", "-", "-i", SRC, "-map", "0:v", "-map", "1:a?", "-c:v", "hevc_nvenc", "-preset", "p6", "-cq", "16",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", OUT], stdin=subprocess.PIPE)
k = n_burn = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    t = k / fps + OFF
    if LAND["HERE"] - 0.01 <= t < END:
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
        L = layer(t).astype(np.float32); a = L[..., 3:4] / 255
        buf = (fr * (1 - a) + L[..., :3] * a).astype(np.uint8).tobytes(); n_burn += 1
    enc.stdin.write(buf); k += 1
enc.stdin.close(); enc.wait(); dec.wait()
print(f"{k} frames, {n_burn} burned -> {OUT}")
