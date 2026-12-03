"""06 I Was Made For Lovin' You: "emblems by meaning" (own layer, 2026-11-30).
Kept from the approved look (setup/made_layer.py, the band leader's choices): Die Nasty lettering in gold, colour by
meaning (magenta = love, red = passion, violet = the night), the starburst glint, the venue's lime for the shout.
New: each meaning now has a DRAWN emblem in its colour that acts the word out, and the song no longer prints every line.
  night    "tonight" (3 times): night falls on the picture, a violet crescent MOON rises, a field of STARS comes out and
           stays through the line (it follows the cut); a SHOOTING STAR crosses on the wish coming true (row 16)
  love     the mirrored pair (rows 8 / 9): a magenta HEART in two halves, split by a zigzag; one half arrives with the
           first line, the other with its twin, they lock on the last word and the heart beats on the kick. On the title
           rows (20, 24) and on the by-ear restart (3:40) the halves slam shut on the forged word.
  forge    the forged word is struck by a gold LIGHTNING BOLT (4 frames)
  passion  "enough" (row 13): a METER whose needle climbs word by word and is pinned, shaking, in the red; row 25: the
           word piles up echoes (approved look)
  hook     the wordless hook (by ear 27.78 and 3:25): four DANCE-FLOOR TILES light 1-2-3-4 on the kick (four on the
           floor), in gold / magenta / red / violet; the syllable itself is lettered once, in the first shot only
  shout    3:07-3:09 (by ear + vocal stem): the call in gold, the venue's name in its lime; the picture PUNCHES in
Words on screen: only confirmed rows of metadata/timing/06.json (0, 8, 9, 13, 14, 16, 20, 24, part of 25; rows 1 and 37
are confirmed by the machine but contradicted by ear / inside the guitar solo: not shown) and the band leader's by-ear
moments. Word times come from the timing file by row and word index; nothing is read from lines_06.json.
Every position below was chosen on frames of the no-lyrics video (free space of each shot; nothing on a face).
API: L = Layer("06"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, random, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
sys.path[:0] = [r"$VIBECUT_SHOW_ROOT\setup"]
import tilt_layer as TL
import made_layer as MD

R = "$VIBECUT_SHOW_ROOT"
ss = TL.ss
GOLD, COL = MD.GOLD, MD.COL
P = 70                                                         # sprite padding (room for glow)
TILE_COL = [GOLD, COL["love"], COL["passion"], COL["night"]]

# ---- text: (id, row or None, word indexes, rows of positions, box, role, {position: class}, on, off, size_max)
# by-ear moments have row None and carry their own words [(text, t0, t1)]
LINES = [
    ("r0", 0, [0, 1], [[0, 1]], [960, 150, 1640, 430], "", {}, 19.02, 21.6, 120),
    ("doo1", None, [("DOO", 27.78, 28.2), ("DOO", 27.78, 28.2), ("DOO", 27.78, 28.2)], [[0, 1, 2]], [125, 48, 725, 152], "hook", {}, 27.70, 29.95, 78),
    ("ton1", None, [("TONIGHT", 42.50, 43.6)], [[0]], [1780, 420, 2480, 760], "", {0: "night"}, 42.42, 46.5, 190),
    ("r8", 8, [0, 1, 2, 3, 4, 5, 6], [[0, 1], [2, 3], [4], [5, 6]], [1870, 60, 2490, 720], "pair", {4: "forge", 6: "love"}, 63.95, 67.3, 150),
    ("r9", 9, [0, 1, 2, 3, 4, 5, 6], [[0, 1, 2, 3], [4], [5, 6]], [230, 70, 1220, 480], "pair", {4: "forge", 6: "love"}, 67.62, 70.95, 150),
    ("r13", 13, [0, 1, 2, 3, 4, 5], [[0, 1, 2], [3, 4, 5]], [680, 30, 1800, 400], "chorus1", {3: "passion", 5: "love"}, 83.72, 86.0, 170),
    ("r14a", 14, [0], [[0]], [900, 150, 1600, 440], "", {0: "night"}, 87.68, 89.78, 190),
    ("r14b", 14, [1, 2, 3, 4, 5, 6, 7, 8], [[0, 1, 2, 3], [4, 5, 6], [7]], [50, 400, 830, 1040], "", {7: "eyes"}, 90.05, 93.5, 150),
    ("r16a", 16, [0, 1], [[0, 1]], [700, 210, 1420, 500], "", {1: "night"}, 101.8, 102.86, 170),
    ("r16b", 16, [2, 3, 4, 5, 6, 7, 8], [[0, 1, 2], [3, 4, 5, 6]], [70, 90, 950, 380], "", {5: "magic", 6: "magic"}, 104.92, 107.8, 140),
    ("r20", 20, [0, 1, 2, 3, 4, 5], [[0, 1], [2, 3], [4, 5]], [1780, 90, 2520, 700], "chorus2", {2: "forge", 4: "love", 5: "love"}, 121.2, 123.4, 150),
    ("r24", 24, [0, 1, 2, 3, 4, 5], [[0, 1], [2], [3, 4, 5]], [80, 150, 1120, 560], "chorus3", {2: "forge", 4: "love", 5: "love"}, 136.75, 139.2, 150),
    ("r25", 25, [4], [[0]], [100, 90, 760, 250], "chorus3", {0: "passion"}, 141.34, 143.6, 112),
    ("come", None, [("COME", 187.36, 187.8), ("ON", 187.36, 188.3)], [[0, 1]], [85, 440, 795, 800], "", {}, 187.3, 190.6, 190),
    ("lime", None, [("THE VENUE!", 188.62, 189.56)], [[0]], [1740, 440, 2480, 800], "", {0: "lime"}, 188.56, 190.6, 190),
    ("doo2", None, [("DOO", 205.84, 206.3), ("DOO", 205.84, 206.3), ("DOO", 205.84, 206.3)], [[0, 1, 2]], [760, 125, 1400, 262], "hook", {}, 205.84, 209.35, 100),
    ("made", None, [("MADE", 220.80, 221.6)], [[0]], [1840, 130, 2470, 520], "", {0: "forge"}, 220.77, 224.25, 300),
]
# ---- the night: (t0 word, t1, depth); sky segments per shot: (t0, t1, moon (x, y) or None, star regions, n stars)
NIGHT = [(42.50, 46.5, 0.60), (87.78, 93.3, 0.62), (102.14, 107.7, 0.62)]
SKY = [
    (42.50, 46.5, (2130, 245), [(50, 60, 830, 1380), (1740, 60, 2520, 1380)], 20),
    (87.78, 90.01, (470, 300), [(60, 130, 2500, 370)], 16),
    (90.01, 93.3, (2130, 420), [(50, 60, 830, 1380), (1740, 60, 2520, 1380)], 20),
    (102.14, 103.10, (2030, 330), [(680, 120, 2500, 440)], 14),
    (103.10, 107.7, (1560, 300), [(60, 30, 2150, 260)], 14),
]
SHOOT = (106.15, (2480, 40), (1150, 135))                       # the wish comes true: head from, to (0.75 s)
# ---- the heart: (kind, t_on, t_event, t_off, cx, cy, size); "wait" = an empty outline and the left half in it;
# "join" = the same after the cut, the right half drops in and locks at t_event[1]; "slam" = both halves shut at t_on
HEARTS = [
    ("wait", 65.22, None, 67.32, 2250, 880, 230),
    ("join", 67.56, (69.47, 69.83), 71.03, 1345, 265, 220),
    ("slam", 122.18, None, 123.42, 2270, 900, 220),
    ("slam", 137.08, None, 139.20, 1420, 300, 220),
    ("slam", 220.92, None, 224.25, 2250, 790, 250),
]
# ---- lightning: (from (x, y), text id whose forged word is hit, where it lands on the word: T top, L left end)
BOLTS = [((1835, 0), "r8", "L"), ((0, 430), "r9", "L"), ((1790, 0), "r20", "L"), ((0, 520), "r24", "L"), ((2480, 0), "made", "T")]
# ---- the meter of row 13: centre x, baseline y, width
METER = (83.72, 86.0, 1230, 710, 520)
# ---- the hook's dance floor per shot: (t0, t1, centre x, top y, front width, rows deep)
HOOK = [
    (27.70, 30.17, 425, 160, 620, 1), (30.17, 33.92, 1700, 110, 840, 3), (33.92, 37.65, 437, 560, 740, 3), (37.65, 41.25, 2090, 230, 800, 3),
    (205.84, 209.57, 1080, 282, 560, 2), (209.57, 213.30, 437, 560, 740, 3), (213.30, 217.04, 2125, 560, 740, 3), (217.04, 220.20, 425, 90, 680, 1),
]
HOOK_SPANS = [(27.70, 41.25), (205.84, 220.20)]
PUNCH = [(187.36, 0.030), (188.62, 0.050)]


def ink(m, top, bot, glow, ref, glow_k=1.0, seat=True, hot=True):
    """A mask drawn the way the lettering is: dark seat, coloured glow, vertical gradient, hot top edge."""
    out = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if seat:
        sh = Image.new("RGBA", m.size, (0, 0, 0, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(ref * 0.10)).point(lambda v: min(255, int(v * 1.5)))); out.alpha_composite(sh)
    if glow_k > 0:
        for rad, al in ((ref * 0.22, 0.55 * glow_k), (ref * 0.07, 0.85 * glow_k)):
            gl = Image.new("RGBA", m.size, tuple(glow) + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(rad)).point(lambda v, al=al: min(255, int(v * al * 1.6)))); out.alpha_composite(gl)
    out.alpha_composite(TL.grad_fill(m, top, bot))
    if hot:
        edge = m.filter(ImageFilter.GaussianBlur(1.2)); hi = Image.new("RGBA", m.size, (255, 255, 255, 0))
        hi.putalpha(Image.fromarray((np.asarray(edge, np.float32) * np.linspace(0.5, 0.0, m.size[1])[:, None]).astype(np.uint8))); out.alpha_composite(hi)
    return out


def aa(size, draw, k=3):
    """Draw on a k-times canvas and shrink: clean edges."""
    m = Image.new("L", (size[0] * k, size[1] * k), 0); draw(ImageDraw.Draw(m), k); return m.resize(size, Image.LANCZOS)


def heart_imgs(S):
    """The two halves of one heart (same canvas, so pasted at one point they fit) and the whole heart they become:
    gold rim, magenta body. The halves meet along an S-curve: two shapes made for each other, not a crack."""
    C = S + 2 * P; u = S / 34.0; ox, oy = C / 2, C / 2 - 2.5 * u
    pts = []
    for q in range(240):
        a = 2 * math.pi * q / 240
        pts.append((ox + u * 16 * math.sin(a) ** 3, oy - u * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))))
    curve = [(1.9 * math.sin(2 * math.pi * (q / 40)), -6 + 24 * q / 40) for q in range(41)]
    curve = [(0, -16)] + curve + [(0, 20)]
    full = aa((C, C), lambda d, k: d.polygon([(x * k, y * k) for x, y in pts], fill=255))
    left = aa((C, C), lambda d, k: d.polygon([(0, 0)] + [((ox + zx * u) * k, (oy + zy * u) * k) for zx, zy in curve] + [(0, C * k)], fill=255))
    out = []
    for half in (ImageChops.multiply(full, left), ImageChops.multiply(full, ImageChops.invert(left)), full, None):
        if half is None:                                       # the empty outline: the place the halves are made for
            inner = full.filter(ImageFilter.MinFilter(2 * max(2, int(S * 0.028)) + 1)).filter(ImageFilter.GaussianBlur(0.8))
            out.append(ink(ImageChops.subtract(full, inner), GOLD[0], GOLD[1], GOLD[2], S * 0.3, 0.5)); break
        inner = half.filter(ImageFilter.MinFilter(2 * max(2, int(S * 0.028)) + 1)).filter(ImageFilter.GaussianBlur(0.8))
        rim = ImageChops.subtract(half, inner)
        img = ink(half, COL["love"][0], COL["love"][1], COL["love"][2], S * 0.5, 0.9)
        img.alpha_composite(ink(rim, GOLD[0], GOLD[1], GOLD[2], S * 0.5, 0.0, seat=False))
        gm = aa((C, C), lambda d, k: d.ellipse([(ox - 11.5 * u) * k, (oy - 9.5 * u) * k, (ox - 4.5 * u) * k, (oy - 5.0 * u) * k], fill=150)).filter(ImageFilter.GaussianBlur(S * 0.03))
        gl = Image.new("RGBA", (C, C), (255, 235, 245, 0)); gl.putalpha(ImageChops.multiply(gm, inner)); img.alpha_composite(gl)     # a gloss on the lobe
        out.append(img)
    return out


def moon_img(r):
    C = int(2 * r + 2 * P); c = C / 2
    def dr(d, k):
        d.ellipse([(c - r) * k, (c - r) * k, (c + r) * k, (c + r) * k], fill=255)
        d.ellipse([(c - r * 0.50) * k, (c - r * 1.08) * k, (c + r * 1.34) * k, (c + r * 0.76) * k], fill=0)
    return ink(aa((C, C), dr), (245, 236, 255), (150, 100, 240), COL["night"][2], r * 1.2, 1.1)


def meter_imgs(W):
    """Dial (dark face, gold scale, red zone on the right) and its needle (a square sprite, pivot at its centre)."""
    Rr = W / 2; C = (int(W + 2 * P), int(Rr + 2 * P + Rr * 0.12)); cx, by = C[0] / 2, P + Rr
    def box(r, k):
        return [(cx - r) * k, (by - r) * k, (cx + r) * k, (by + r) * k]
    face = aa(C, lambda d, k: d.pieslice(box(Rr, k), 180, 360, fill=255))
    def gold(d, k):
        d.arc(box(Rr, k), 180, 360, fill=255, width=int(Rr * 0.045 * k))
        d.rectangle([(cx - Rr) * k, (by - Rr * 0.02) * k, (cx + Rr) * k, (by + Rr * 0.035) * k], fill=255)
        d.arc(box(Rr * 0.86, k), 192, 312, fill=255, width=int(Rr * 0.022 * k))
        for a in range(195, 312, 15):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            d.line([(cx + ca * Rr * 0.74) * k, (by + sa * Rr * 0.74) * k, (cx + ca * Rr * 0.90) * k, (by + sa * Rr * 0.90) * k], fill=255, width=int(Rr * 0.022 * k))
        d.ellipse(box(Rr * 0.085, k), fill=255)
    def red(d, k):
        d.arc(box(Rr * 0.905, k), 316, 351, fill=255, width=int(Rr * 0.17 * k))
    mg, mr = aa(C, gold), aa(C, red)
    dial = Image.new("RGBA", C, (0, 0, 0, 0))
    sh = Image.new("RGBA", C, (10, 6, 14, 0)); sh.putalpha(face.point(lambda v: int(v * 0.62))); dial.alpha_composite(sh)
    dial.alpha_composite(ink(mr, COL["passion"][0], COL["passion"][1], COL["passion"][2], Rr * 0.3, 0.5, seat=False, hot=False))
    dial.alpha_composite(ink(mg, GOLD[0], GOLD[1], GOLD[2], Rr * 0.3, 0.35, seat=False))
    hotz = ink(mr, (255, 200, 180), (255, 50, 40), (255, 40, 30), Rr * 0.9, 1.5, seat=False, hot=False)
    L_ = Rr * 0.80; N = int(2 * L_ + 2 * P); c = N / 2
    nm = aa((N, N), lambda d, k: d.polygon([((c - Rr * 0.030) * k, c * k), ((c + Rr * 0.030) * k, c * k), ((c + Rr * 0.008) * k, (c - L_) * k), ((c - Rr * 0.008) * k, (c - L_) * k)], fill=255))
    needle = ink(nm, (255, 255, 245), (255, 220, 130), (255, 120, 60), Rr * 0.25, 0.8)
    cap = ink(aa((N, N), lambda d, k: d.ellipse([(c - Rr * 0.085) * k, (c - Rr * 0.085) * k, (c + Rr * 0.085) * k, (c + Rr * 0.085) * k], fill=255)), GOLD[0], GOLD[1], GOLD[2], Rr * 0.2, 0.0, seat=False)
    return dial, hotz, needle, cap, (cx, by)


def floor_geom(wd, rows):
    """A patch of dance floor seen from the room: 4 tiles wide, `rows` deep, the far row smaller. Returns the height
    and each tile's corner points relative to the patch's top centre."""
    vb = {1: [0, 1], 2: [0, 0.42, 1], 3: [0, 0.24, 0.56, 1]}[rows]; back = {1: 0.92, 2: 0.76, 3: 0.66}[rows]; Hf = wd * {1: 0.13, 2: 0.24, 3: 0.34}[rows]
    def pt(u_, v_):
        return ((u_ - 0.5) * wd * (back + (1 - back) * v_), v_ * Hf)
    tiles = []
    for r in range(rows):
        for c in range(4):
            g = 0.02; gv = 0.035 * (vb[r + 1] - vb[r]) / (1.0 / rows)
            tiles.append((r, c, [pt(c / 4 + g, vb[r] + gv), pt((c + 1) / 4 - g, vb[r] + gv), pt((c + 1) / 4 - g, vb[r + 1] - gv), pt(c / 4 + g, vb[r + 1] - gv)]))
    return Hf, tiles


def tile_img(pts, col, ref):
    """One floor tile: dark glass with a thin gold rim when off (col None), lit from below in a colour when on.
    Returns the sprite and its centre relative to the patch's top centre."""
    x0, y0 = min(p[0] for p in pts) - P, min(p[1] for p in pts) - P; C = (int(max(p[0] for p in pts) - x0 + P), int(max(p[1] for p in pts) - y0 + P))
    m = aa(C, lambda d, k: d.polygon([((x - x0) * k, (y - y0) * k) for x, y in pts], fill=255))
    inner = m.filter(ImageFilter.MinFilter(2 * max(1, int(ref * 0.05)) + 1)).filter(ImageFilter.GaussianBlur(0.8)); rim = ImageChops.subtract(m, inner)
    if col is None:
        img = Image.new("RGBA", C, (0, 0, 0, 0)); f = Image.new("RGBA", C, (14, 10, 20, 0)); f.putalpha(m.point(lambda v: int(v * 0.58))); img.alpha_composite(f)
        dim = tuple(int(c * 0.55) for c in GOLD[1]); img.alpha_composite(ink(rim, dim, dim, GOLD[2], ref, 0.0, seat=False, hot=False))
    else:
        img = ink(m, col[0], col[1], col[2], ref * 1.4, 1.3); img.alpha_composite(ink(rim, (255, 255, 255), col[0], col[2], ref, 0.0, seat=False, hot=False))
    return img, (x0 + C[0] / 2, y0 + C[1] / 2)


def bolt_img(src, dst):
    """A jagged gold bolt from src to dst (tapering to the point it hits); returns the sprite and where its centre goes."""
    x0, y0 = min(src[0], dst[0]) - P - 60, min(src[1], dst[1]) - P - 60; C = (int(abs(dst[0] - src[0]) + 2 * P + 120), int(abs(dst[1] - src[1]) + 2 * P + 120))
    dx, dy = dst[0] - src[0], dst[1] - src[1]; L_ = math.hypot(dx, dy); ux, uy = dx / L_, dy / L_; px, py = -uy, ux
    n = 7; amp = min(46, L_ * 0.09); w0 = min(30, L_ * 0.06); a_side, b_side = [], []
    for q in range(n):
        f = q / (n - 1); off = 0 if q in (0, n - 1) else amp * (1 if q % 2 else -1) * (1 - 0.35 * f); wd = w0 * (1 - f) + 1.5
        cx, cy = src[0] + dx * f + px * off - x0, src[1] + dy * f + py * off - y0
        a_side.append((cx + px * wd + ux * wd * 0.9, cy + py * wd + uy * wd * 0.9)); b_side.append((cx - px * wd - ux * wd * 0.9, cy - py * wd - uy * wd * 0.9))
    m = aa(C, lambda d, k: d.polygon([(x * k, y * k) for x, y in a_side + b_side[::-1]], fill=255), 2)
    return ink(m, (255, 255, 245), (255, 222, 130), (255, 196, 70), 120, 1.3), (x0 + C[0] / 2, y0 + C[1] / 2)


def trail_img(src, dst, length=460):
    """The tail of a shooting star, drawn along its path; returned with the offset from the head to the sprite centre."""
    dx, dy = dst[0] - src[0], dst[1] - src[1]; L_ = math.hypot(dx, dy); ux, uy = dx / L_, dy / L_
    C = (int(abs(ux) * length + 2 * P), int(abs(uy) * length + 2 * P)); hx = P if ux < 0 else C[0] - P; hy = P if uy < 0 else C[1] - P
    m = Image.new("L", C, 0); d = ImageDraw.Draw(m)
    for q in range(90):
        f = q / 89; r = 1.2 + 8 * f ** 1.6; cx, cy = hx - ux * length * (1 - f), hy - uy * length * (1 - f)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(255 * f ** 1.8))
    return ink(m.filter(ImageFilter.GaussianBlur(1.0)), (255, 250, 255), (225, 205, 255), COL["night"][2], 40, 1.2, seat=False, hot=False), (C[0] / 2 - hx, C[1] / 2 - hy)


class Layer(MD.MadeLayer):
    def __init__(self, song="06", W=2560, H=1440):
        self.W, self.H = W, H; self.cache = {}
        T = {l["row"]: l for l in json.load(open(R + "/metadata/timing/06.json", encoding="utf-8"))["lines"]}
        D = json.load(open(R + "/metadata/dynamics/06.json", encoding="utf-8"))
        self.beats = np.array(D["beats"], float); bars = np.array(D["bars"], float)
        kb = np.clip(np.searchsorted(bars, self.beats + 0.05) - 1, 0, len(bars) - 2)
        self.beat_in_bar = np.clip(np.rint((self.beats - bars[kb]) / ((bars[kb + 1] - bars[kb]) / 4)).astype(int), 0, 3)
        self.ev = []; self.byid = {}
        for k, (eid, row, wi, rows, box, role, cls, on, off, smax) in enumerate(LINES):
            if row is None:
                ws = [dict(w=w, t0=a, t1=b) for w, a, b in wi]
            else:
                assert T[row]["status"] == "confirmed", row
                ws = [dict(w=T[row]["words"][j]["w"].replace("\u2019", "'").rstrip(",").upper(), t0=T[row]["words"][j]["start"], t1=T[row]["words"][j]["end"]) for j in wi]
            for j, w in enumerate(ws):
                w["cls"] = cls.get(j); w["key"] = j in cls
            if eid == "r24":                                    # its first two words are sung just before the cut: there when the shot opens
                ws[0]["t0"] = ws[1]["t0"] = on - 0.3
            e = dict(i=k, id=eid, role=role, on=on, off=off, t_end=ws[-1]["t1"], words=ws, box=box, rows=rows, size_max=smax)
            self.layout(e); self.ev.append(e); self.byid[eid] = e
        self.pulse = HOOK_SPANS
        r_ = random.Random(6); self.tw = [(r_.uniform(-0.6, 0.6), r_.uniform(-0.9, 0.9), r_.uniform(0, 6.28), r_.uniform(0.35, 0.7)) for _ in range(7)]   # twinkles of the magic words (as in the approved look)
        self.empty = (torch.zeros(3, 1, 1, device=TL.dev), torch.zeros(1, 1, 1, device=TL.dev))
        rnd = random.Random(1979); self.stars = []
        for t0, t1, moon, regs, n in SKY:                       # stars: seeded, clear of the text of that time and of the moon
            keep = [e["box"] for e in self.ev if e["on"] < t1 and e["off"] > t0] + ([[moon[0] - 150, moon[1] - 150, moon[0] + 150, moon[1] + 150]] if moon else [])
            pts = []
            for _ in range(4000):
                if len(pts) >= n:
                    break
                g = rnd.choice(regs); x, y = rnd.uniform(g[0], g[2]), rnd.uniform(g[1], g[3])
                if any(b[0] - 50 < x < b[2] + 50 and b[1] - 50 < y < b[3] + 50 for b in keep) or any(math.hypot(x - q[0], y - q[1]) < 120 for q in pts):
                    continue
                pts.append((x, y, rnd.choice([13, 16, 20, 26, 34]), rnd.uniform(0, 6.28), rnd.uniform(0.5, 1.3), rnd.uniform(0.1, 1.0)))
            self.stars.append(pts)
        self.bolts = []
        for src, eid, side in BOLTS:
            e = self.byid[eid]; w = next(q for q in e["words"] if q["cls"] == "forge"); tw = ImageFont.truetype(MD.DIE, w["size"]).getlength(w["w"])
            dst = (w["cx"], w["cy"] - w["size"] * 0.45) if side == "T" else (w["cx"] - tw / 2 - 14, w["cy"] - w["size"] * 0.1)
            self.bolts.append((w["t0"], src, dst))

    # ---- text: words are not printed ahead; each one arrives on its own time. A word never swells past CAP, so a
    # struck or shouted word cannot run into its neighbours or the frame edge.
    CAP = 1.08

    def line(self, x, e, t):
        self._cap = self.CAP
        try:
            return MD.MadeLayer.line(self, x, e, t)
        finally:
            self._cap = None

    def paste(self, x, sp, cx, cy, alpha=1.0, scale=1.0, rot=0.0, sx=1.0, blur=0.0, pivot_top=False):
        if getattr(self, "_cap", None) and scale > self._cap:
            scale = self._cap
        return TL.TiltLayer.paste(self, x, sp, cx, cy, alpha, scale, rot, sx, blur, pivot_top)

    def sprites(self, e, j):
        return MD.MadeLayer.sprites(self, e, j)[0], self.empty

    # ---- the picture
    def punch(self, x, t):
        z = 0.0
        for t0, amp in PUNCH:
            if 0 <= t - t0 < 0.5:
                z += amp * math.exp(-9 * (t - t0))
        if z < 0.0015:
            return x
        th = torch.tensor([[1 / (1 + z), 0.0, 0.0], [0.0, 1 / (1 + z), 0.0]], device=TL.dev)[None]
        return F.grid_sample(x[None], F.affine_grid(th, (1, 3, self.H, self.W), align_corners=False), mode="bilinear", padding_mode="border", align_corners=False)[0]

    def grade(self, x, t):
        f = 1.0
        for t0, t1, depth in NIGHT:                             # night falls with the word, day returns after the line
            if t0 - 0.05 <= t < t1 + 0.4:
                f = min(f, 1 - (1 - depth) * ss(t0 - 0.05, t0 + 0.35, t) * (1 - ss(t1, t1 + 0.4, t)))
        if any(a <= t < b for a, b in self.pulse):              # the disco pulse: a small lift on every kick of the hook
            f *= 1 + 0.05 * math.exp(-7 * self.beat_dt(t))
        return x if f == 1.0 else (x * f).clamp(0, 1)

    # ---- the night sky
    def sky(self, x, t):
        for k, (t0, t1, moon, regs, n) in enumerate(SKY):
            if not (t0 <= t < t1 + 0.4):
                continue
            first = not any(abs(s[1] - t0) < 0.02 for s in SKY)                     # a sky that continues after a cut is already out
            last = not any(abs(s[0] - t1) < 0.02 for s in SKY)
            if t >= t1 and not last:
                continue
            out = 1 - ss(t1, t1 + 0.4, t) if last else 1.0
            for px, py, sz, ph, hz, dl in self.stars[k]:
                a = ss(dl, dl + 0.35, t - t0) if first else 1.0
                x = self.star(x, px, py, sz, out * a * (0.55 + 0.45 * math.sin(2 * math.pi * hz * t + ph)), 0, (232, 218, 255))
            if moon:
                r = 78; sp = self.spr(("moon", r), lambda: moon_img(r))
                up = ss(0.0, 1.1, t - t0) if first else 1.0
                x = self.paste(x, sp, moon[0], moon[1] + 150 * (1 - up) ** 2, out * min(1.0, up * 1.6))
        d = t - SHOOT[0]
        if 0 <= d < 0.75:
            u = d / 0.75; u = 1 - (1 - u) ** 1.6; hx = SHOOT[1][0] + (SHOOT[2][0] - SHOOT[1][0]) * u; hy = SHOOT[1][1] + (SHOOT[2][1] - SHOOT[1][1]) * u
            tr, (ox, oy) = self.cache.get("trail") or self.cache.setdefault("trail", (lambda q: (TL.to_t(q[0]), q[1]))(trail_img(SHOOT[1], SHOOT[2])))
            a = math.sin(math.pi * min(1.0, d / 0.75)) ** 0.5
            x = self.paste(x, tr, hx + ox, hy + oy, a)
            x = self.star(x, hx, hy, 44, a, 40 * d, (255, 244, 220))
        return x

    # ---- the hook: four on the floor
    def hook(self, x, t):
        for t0, t1, cx, top, wd, rows in HOOK:
            if not (t0 <= t < t1):
                continue
            span = next(s for s in HOOK_SPANS if s[0] <= t < s[1] + 0.01)
            a = ss(span[0], span[0] + 0.15, t) * (1 - ss(span[1] - 0.25, span[1], t))
            k = int(np.searchsorted(self.beats, t + 1e-4)) - 1; dt = t - self.beats[k]; cur = int(self.beat_in_bar[k])
            Hf, tiles = self.cache.get(("floor", wd, rows)) or self.cache.setdefault(("floor", wd, rows), floor_geom(wd, rows))
            for r, c, pts in tiles:
                ref = Hf / rows
                off, oc = self.cache.get(("tile", wd, rows, r, c)) or self.cache.setdefault(("tile", wd, rows, r, c), (lambda q: (TL.to_t(q[0]), q[1]))(tile_img(pts, None, ref)))
                x = self.paste(x, off, cx + oc[0], top + oc[1], a)
                if (r + c + cur) % 2 == 0:                       # the checkerboard swaps on every kick, in the beat's colour
                    on, oc = self.cache.get(("tile", wd, rows, r, c, cur)) or self.cache.setdefault(("tile", wd, rows, r, c, cur), (lambda q: (TL.to_t(q[0]), q[1]))(tile_img(pts, TILE_COL[cur], ref)))
                    x = self.paste(x, on, cx + oc[0], top + oc[1], a * (0.30 + 0.70 * math.exp(-3.4 * dt)))
        return x

    # ---- the heart
    def heart(self, x, t):
        for kind, t_on, ev, t_off, cx, cy, S in HEARTS:
            if not (t_on <= t < t_off + 0.2):
                continue
            L_, R_, WH, OL = self.cache.get(("heart", S)) or self.cache.setdefault(("heart", S), tuple(TL.to_t(im) for im in heart_imgs(S)))
            a = 1 - ss(t_off, t_off + 0.2, t); beat = math.exp(-8 * self.beat_dt(t)); d = t - t_on
            if kind == "wait":                                   # the outline of a whole heart, and one half in its place
                a *= ss(0, 0.12, d)
                x = self.paste(x, OL, cx, cy, a * 0.8)
                x = self.paste(x, L_, cx - 260 * (1 - ss(0, 0.22, d)) ** 2, cy, a)
                continue
            if kind == "join":                                   # the twin drops into place on the last word
                t_in, t_lock = ev
                if t < t_lock:
                    x = self.paste(x, OL, cx, cy, a * 0.8); x = self.paste(x, L_, cx, cy, a)
                    if t >= t_lock - 0.36:                       # no hovering apart: two halves with a gap would read as a broken heart
                        u = ss(t_lock - 0.36, t_lock, t)
                        x = self.paste(x, R_, cx + 300 * (1 - u) ** 2, cy - 380 * (1 - u) ** 2, a * ss(0, 0.25, u))
                    continue
                d = t - t_lock
            else:                                                # slam: both halves shut on the forged word
                if d < 0.12:
                    off = 240 * (1 - ss(0, 0.12, d)) ** 2; a2 = a * ss(0, 0.06, d)
                    x = self.paste(x, L_, cx - off, cy, a2); x = self.paste(x, R_, cx + off, cy, a2); continue
                d -= 0.12
            sc = 1 + 0.30 * (1 - ss(0, 0.22, d)) + 0.11 * beat * ss(0.2, 0.3, d)
            x = self.paste(x, WH, cx, cy, a, sc)
            if d < 0.5:                                          # locked: the seam glints
                x = self.star(x, cx, cy, S * 0.62, a * math.sin(math.pi * d / 0.5), 30 * d)
        return x

    # ---- lightning on the forged word
    def lightning(self, x, t):
        for k, (t0, src, dst) in enumerate(self.bolts):
            fr = int(math.floor((t - t0) * 30 + 1e-6))
            if 0 <= fr < 5:
                sp, c = self.cache.get(("bolt", k)) or self.cache.setdefault(("bolt", k), (lambda q: (TL.to_t(q[0]), q[1]))(bolt_img(src, dst)))
                x = self.paste(x, sp, c[0], c[1], (1.0, 1.0, 0.35, 0.8, 0.3)[fr])
                if fr < 2:
                    x = (x + (0.10 if fr == 0 else 0.05) * (1 - x)).clamp(0, 1)
        return x

    # ---- the meter of "enough"
    def meter(self, x, t):
        t0, t1, cx, by, W = METER
        if not (t0 <= t < t1 + 0.2):
            return x
        dial, hotz, needle, cap, (ox, oy) = self.cache.get("meter") or self.cache.setdefault("meter", (lambda q: tuple(TL.to_t(im) for im in q[:4]) + (q[4],))(meter_imgs(W)))
        e = self.byid["r13"]; ws = e["words"]; a = ss(t0, t0 + 0.15, t) * (1 - ss(t1, t1 + 0.2, t))
        ang = -72.0
        for w, to in zip(ws[:3], (-38.0, -8.0, 22.0)):          # it climbs with each word
            ang += (to - ang) * ss(w["t0"], w["t0"] + 0.16, t) if t >= w["t0"] else 0
        te = ws[3]["t0"]; pin = 0.0
        if t >= te:                                              # pinned in the red, shaking
            d = t - te; ang = 22 + (66 - 22) * min(1.0, d / 0.07) + 9 * math.exp(-7 * d) * math.sin(2 * math.pi * 9 * d) + 2.2 * math.sin(2 * math.pi * 17 * t); pin = ss(0, 0.1, d)
        x = self.paste(x, dial, cx, by + (dial[1].shape[1] / 2 - oy), a)
        if pin > 0:
            x = self.paste(x, hotz, cx, by + (dial[1].shape[1] / 2 - oy), a * pin * (0.75 + 0.25 * math.sin(2 * math.pi * 6 * t)))
        x = self.paste(x, needle, cx, by, a, 1.0, -ang)
        x = self.paste(x, cap, cx, by, a)
        return x

    def apply(self, x, t):
        t = t + 0.012                                           # a shot's first frame can sit a few ms before its listed start
        x = self.punch(x, t)
        x = self.grade(x, t)
        x = self.sky(x, t)
        x = self.hook(x, t)
        x = self.meter(x, t)
        x = self.heart(x, t)
        for e in self.ev:
            if e["on"] <= t < e["off"] + 0.2:
                x = self.line(x, e, t)
        return self.lightning(x, t)
