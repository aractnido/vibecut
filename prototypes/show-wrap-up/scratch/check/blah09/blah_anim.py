"""Sweet Caroline, version 2 of the BAH moment (the band leader 2026-11-27): for the duration of the BAH BAH BAH board
(song 69.66-72.23) show GoPro2's full landscape view of Haydee and Maribel, no board, with animated "blah" words
coming out of their mouths (mouths tracked from the GoPro2 pose data). Output: a 12 s review clip (song 64-76) =
the published with-lyrics video around it, with this segment replacing the vertical slice.
Usage: python blah_anim.py"""
import math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

NOLYR = r"$VIBECUT_ARCHIVE/Videos/09-Sweet Caroline.mp4"
PUB = r"$VIBECUT_ARCHIVE\Videos.WithLyrics\09-Sweet Caroline.mp4"
G2 = r"$VIBECUT_SHOW_ROOT\_derived\corrected\GoPro2\09-Sweet Caroline.mp4"
NPZ = r"$VIBECUT_SHOW_ROOT\_derived\people\GoPro2\09-Sweet Caroline.npz"
OUT_SEG = r"$VIBECUT_SHOW_ROOT\_derived\check\blah09\seg_blah.mp4"
OUT = r"$VIBECUT_SHOW_ROOT\_derived\check\blah09\09-Sweet Caroline - blah blah v3c (1m04-1m16).mp4"
T0, T1 = 70.40, 72.23            # T0: cut in the vocal dip after the held "Caroliiine" (the band leader: the mom's shot was cut
                                 # too early), just before the first BAH shout 70.59; T1 = the board's off
BOARD_ON = 69.60                 # the board fades in at 69.65: hide it on the mom's shot with the no-lyrics panel
SEG_END = 72.50                  # the published shot's cut: the board's fade-out ran 8 frames past T1 (the band leader: remove)
G2_OFF = 3.8499                  # GoPro2 clip time = song time + this (timeline.json starts)
W, H, FPS = 2560, 1440, 30
SC = W / 1920                    # pose space (1920x1080) -> output
FONT = r"C:\Windows\Fonts\comicbd.ttf"
WHITE, VENUE, AMBER = (250, 250, 245), (201, 242, 75), (255, 176, 40)

# ---- mouths: RTMW whole-body face landmarks (mouths.py -> mouths.json), 30 fps, output px ----
import json
MO = json.load(open(r"$VIBECUT_SHOW_ROOT/_derived/check/blah09/mouths.json"))
_T = {w: np.array([r["t"] for r in MO if w in r]) for w in "LR"}
_M = {w: np.array([r[w]["mouth"] for r in MO if w in r]) for w in "LR"}
_O = {w: np.array([r[w]["open"] for r in MO if w in r]) for w in "LR"}
for w in "LR":                                              # 5-frame smoothing of the landmark jitter
    k = np.ones(5) / 5
    _M[w] = np.stack([np.convolve(np.pad(_M[w][:, i], 2, mode="edge"), k, "valid") for i in range(2)], 1)


def mouth(w, t):
    return np.array([np.interp(t, _T[w], _M[w][:, 0]), np.interp(t, _T[w], _M[w][:, 1])])


# ---- words where each friend's lips open (local peaks of the opening), lowercase "blah" only ----
WORDS = []
# v4 (the band leader 2026-11-27): a conversation -- the left friend talks first, Maribel on the right answers later
TURN = {"L": (T0 - 0.05, T1 - 0.3, 0.9), "R": (T0 - 0.05, T1 - 0.3, 0.9)}   # v3 (approved): both, by lips     # (from, to, peak threshold x median)
for w in "LR":
    v = np.convolve(_O[w], np.ones(3) / 3, "same"); t = _T[w]; med = np.median(v)
    lo, hi, th = TURN[w]
    last = -9
    for i in range(1, len(v) - 1):
        if v[i] >= v[i - 1] and v[i] > v[i + 1] and v[i] > th * med and lo <= t[i] <= hi and t[i] - last >= 0.3:
            WORDS.append((float(t[i]), w))
            last = t[i]
WORDS.sort()
STY = [("blah", 84, WHITE), ("blah", 96, VENUE), ("blah blah", 92, AMBER), ("blah", 88, WHITE), ("blah blah", 88, VENUE)]
WORDS = [(ts, w) + STY[j % len(STY)] for j, (ts, w) in enumerate(WORDS)]
print("words:", [(round(a, 2), b) for a, b, *_ in WORDS])
LIFE = 1.0
_cache = {}


def sprite(text, size, col):
    key = (text, size, col)
    if key not in _cache:
        f = ImageFont.truetype(FONT, size)
        b = f.getbbox(text)
        w, h = b[2] - b[0] + 60, b[3] - b[1] + 60
        t = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((30 - b[0], 30 - b[1]), text, font=f, fill=col + (255,),
                               stroke_width=max(4, size // 12), stroke_fill=(20, 12, 30, 255))
        sh = Image.new("RGBA", t.size, (0, 0, 0, 0))
        sh.putalpha(t.split()[3].filter(ImageFilter.GaussianBlur(7)).point(lambda a: int(a * 0.55)))
        _cache[key] = (t, sh)
    return _cache[key]


def ease_out(u):
    return 1 - (1 - u) ** 3


def draw(img, t):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    end_fade = min(1.0, (SEG_END - t) / 0.12)
    for j, (ts, who, text, size, col) in enumerate(WORDS):
        age = t - ts
        if age < 0 or age > LIFE:
            continue
        u = age / LIFE
        m = mouth(who, ts)                                  # born at the mouth, then floats free
        sgn = 1 if who == "L" else -1                       # towards the other friend, and up
        lane = sum(1 for x in WORDS[:j] if x[1] == who) % 3
        dist = 330 * ease_out(u)
        ang = math.radians((-22, -52, -82)[lane])
        x = m[0] + sgn * (55 + dist * math.cos(ang))
        y = m[1] - 10 + dist * math.sin(ang)
        grow = 0.3 + 0.7 * ease_out(min(1.0, age / 0.2))
        alpha = min(1.0, age / 0.06) * (1 - max(0.0, (u - 0.72) / 0.28)) * end_fade
        rot = sgn * (6 * math.sin(age * 9 + j) + 8)
        spr, sh = sprite(text, size, col)
        sz = (max(1, int(spr.width * grow)), max(1, int(spr.height * grow)))
        s2 = spr.resize(sz, Image.BICUBIC).rotate(rot, Image.BICUBIC, expand=True)
        h2 = sh.resize(sz, Image.BICUBIC).rotate(rot, Image.BICUBIC, expand=True)
        if alpha < 1:
            a = s2.split()[3].point(lambda v: int(v * alpha)); s2.putalpha(a)
            a = h2.split()[3].point(lambda v: int(v * alpha)); h2.putalpha(a)
        lay.alpha_composite(h2, (int(x - h2.width / 2 + 6), int(y - h2.height / 2 + 8)))
        lay.alpha_composite(s2, (int(x - s2.width / 2), int(y - s2.height / 2)))
    # little breath puffs at each mouth while someone just spoke
    dr = ImageDraw.Draw(lay)
    for who in ("L", "R"):
        last = max([ts for ts, w, *_ in WORDS if w == who and ts <= t], default=None)
        if last is None or t - last > 0.35:
            continue
        m = mouth(who, t)
        sgn = 1 if who == "L" else -1
        k = 1 - (t - last) / 0.35
        for q, r in ((1, 6), (2, 9)):
            cx, cy = m[0] + sgn * (14 + 16 * q), m[1] - 6 * q
            rr = r * k
            dr.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=WHITE + (int(230 * k * end_fade),),
                       outline=(20, 12, 30, int(255 * k * end_fade)), width=2)
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")


# ---- render the segment: GPU decode -> PIL -> NVENC ----
n = round((SEG_END - T0) * FPS)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{T0 + G2_OFF:.3f}", "-i", G2,
                        "-frames:v", str(n), "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                        "-r", str(FPS), "-i", "-", "-c:v", "hevc_nvenc", "-preset", "p6", "-cq", "16",
                        "-pix_fmt", "yuv420p", OUT_SEG], stdin=subprocess.PIPE)
for k in range(n):
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    img = Image.frombytes("RGB", (W, H), buf)
    enc.stdin.write(draw(img, T0 + k / FPS).tobytes())
enc.stdin.close(); enc.wait(); dec.wait()
print("segment frames:", n)

# ---- review clip: published 64-76 with the segment laid over 69.66-72.23 (hard cuts, the published audio) ----
A = 64.0
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{A}", "-t", "12", "-i", PUB, "-itsoffset", f"{T0 - A:.3f}",
                "-i", OUT_SEG, "-ss", f"{A}", "-t", "12", "-i", NOLYR, "-filter_complex",
                f"[2:v]crop=870:1440:1690:0[nl];"
                f"[0:v][nl]overlay=1690:0:enable='between(t,{BOARD_ON - A:.3f},{T0 - A - 0.001:.3f})'[b];"
                f"[b][1:v]overlay=0:0:eof_action=pass:enable='between(t,{T0 - A:.3f},{SEG_END - A - 0.001:.3f})'[v]",
                "-map", "[v]", "-map", "0:a", "-c:v", "av1_nvenc", "-preset", "p6", "-cq", "28",
                "-pix_fmt", "p010le", "-c:a", "aac", "-b:a", "320k", OUT], check=True)
print("wrote", OUT)
