"""Rock You Like a Hurricane at the venue: "Red Hot Chrome" (kinetic-typography spec metadata/specs/12.md, 2026-11-27,
its OVERRIDES included). Type only, on the dark curtain and in the haze: HERE I AM is airbrushed 80s chrome on the left,
HURRICANE is red-hot metal on the right, hotter each chorus (heat 1 -> 2 -> 3, white-gold at the end, a sting spur
growing on its E). Verse words are steel with a faint ember underglow; BURNING / DESIRE are embers. Verse 1 is the
cool morning after, then a door hanger flips DO NOT DISTURB to TIME FOR A SHOW; verse 2 holds LUST IN CAGES small and
still until BREAKS slams in its place and LOOSE bursts apart, a wolf's amber eyes blink once, one stinger slash cuts
STING. Chorus 2 adds the chrome star sparkle and READY charges letter by letter before HERE I AM answers. The solo is
the eye (no text). The final chorus puts HERE I AM on both sides, HURRICANE goes white-gold, and the last HERE I AM is
the biggest and freezes with the band at 253.50.

Every frame is a pure function of t, the annotation (metadata/lyric_annotations/12.json via lyric_annot), the song-map
bars and fixed seeds. No lyric is typed here: every word comes from the annotation cfg rows (spec cfg block verbatim),
landing on cfg "at" (spec landings, snapped to the vocal stem where they sat in stem silence; see the builder
_derived/check/qa12/build_annot_12.py). The spec's "hold"/"exit" are "cut_at" (the base library owns those names).

Implementation notes (2026-11-27):
- Zones are fixed per SHOT, measured on the cine-3 cut (YOLO pose head boxes of every 0.25 s frame + the BAND sign),
  not the spec's coordinates: in this cut the Nikon wide has the sign at x ~590-1200 (by shot) and the heads from
  y ~260-450, so the spec's NL / NR (y 150-600) sat on the guitarist, the sign and the band leader. L zones are the left haze left of
  the sign, R zones the curtain band above the heads right of the sign; G1 / G2 keep the spec boxes, trimmed.
  A row narrower than 70 % of its size after the width fit wraps at a word into two rows when that is bigger.
- The show has no metadata/lyric_eq: the 14-band reactivity reads zeros (implemented: per-letter lift / vertical
  grow / glow gain through a column warp, also used for the heat shimmer).
- Shear sign: positive leans the tops right (forward); the SLAM kick is -0.10 (frame 0) -> +0.03 -> 0.
- "fx": "rule" (RUNS THE SHOW) = the hanger's 3 px red rule drawing under SHOW over 3 frames (not specified further).
- READY's "?" slams when the last letter has heated, at the latest 0.25 s before the line's cut (chorus 2's eighth
  rate cannot reach BABY's letters before the cut)."""
import json
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
import lyric_fx_triste as T
import lyric_eq as EQ

try:
    import cv2
except Exception:                                         # PIL fallbacks for the dilations and blurs
    cv2 = None

NUM = "12"
OW, OH, FPS = T.OW, T.OH, T.FPS
FONTS = T.FONTS
F_HEAVY, F_LEAD, F_LABEL = "FRAHVIT.TTF", "FRADMIT.TTF", "bahnschrift.ttf"


def hx(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------- palette (spec "Fonts and type treatments")
INK, LEADFILL, WHITE = hx("#14141A"), hx("#E9EDF5"), (255, 255, 255)
RED, EMBER, CORE, HOT_STROKE, UNDERGLOW = hx("#FF2E18"), hx("#FF8C1E"), hx("#FFECBE"), hx("#460600"), hx("#FF5A1E")
CHROME_STOPS = [(0, "#FFFFFF"), (0.42, "#B0BAC8"), (0.52, "#2E323E"), (0.62, "#788296"), (1.0, "#F0F4FF")]
STEEL_STOPS = [(0, "#FFFFFF"), (0.48, "#C9D1DE"), (0.50, "#59616F"), (0.53, "#AEB7C6"), (1.0, "#EEF2F8")]
HOT_G1 = [(0, "#FF2E18"), (0.35, "#FF8C1E"), (0.55, "#FFECBE"), (0.75, "#FF8C1E"), (1.0, "#FF2E18")]
HOT_G3 = [(0, "#FF8C1E"), (0.25, "#FFECBE"), (0.5, "#FFFFFF"), (0.75, "#FFECBE"), (1.0, "#FF8C1E")]
PLATE = hx("#05040A")
HEAT = {1: 0.6, 2: 0.85, 3: 1.0}
EMBER_H, BREAK_H = 0.5, 0.9
FEATURE = ("chrome", "steel", "steel2", "hot", "ember")

# ---------------------------------------------------------------- shots and zones (render time = song time)
# Shots are read at import from the with-lyrics render sidecar (_derived/ReviewCine/12-...mp4.json; its lyric-safe pass
# moves cuts), falling back to the no-lyrics one. Class from source + mode: gopro1 G1, nikon land N, vertical V,
# split SPLIT, gopro2 G2. The zone key is the hand-measured shot (HAND, cine-3 times) overlapping it most.
# Nothing is carried over a cut: a line is re-laid into the new shot's zone on its side (no re-slam).
HAND = [(0.0, 42.733, "g1a"), (42.733, 50.4, None), (50.4, 88.733, "n3"), (88.733, 148.767, "n5"),
        (148.767, 164.0, "g1b"), (164.0, 171.733, None), (171.733, 176.467, "n10"), (176.467, 184.1, None),
        (184.1, 191.7, "n10"), (191.7, 221.967, "g1c"), (221.967, 248.733, "n12"), (248.733, 252.567, None),
        (252.567, 1e9, "n14")]
NIKON_ONLY = (50.4, 148.767)        # the band leader 2026-11-27: no GoPro2 once the Nikon is on (88.733-101.333 is Nikon)
SIDECARS = [os.path.join(T.W_, "_derived", "ReviewCine", "12-Rock you like a Hurricane.mp4.json"),
            os.path.join(T.W_, "_derived", "ReviewCine-nolyrics", "12-Rock you like a Hurricane.mp4.json")]


def _load_shots():
    for p in SIDECARS:
        if os.path.exists(p):
            sh = json.load(open(p, encoding="utf-8"))["shots"]
            break
    else:
        raise FileNotFoundError("no render sidecar for song 12")
    out = []
    for s in sh:
        a, b = float(s["render_time_start"]), float(s["render_time_end"])
        src, mode = s.get("source", ""), s.get("mode", "")
        if mode == "vertical":
            cls_ = "V"
        elif mode.startswith("split"):
            cls_ = "SPLIT"
        elif src == "gopro1":
            cls_ = "G1"
        elif src == "gopro2":
            cls_ = "N" if NIKON_ONLY[0] <= (a + b) / 2 < NIKON_ONLY[1] else "G2"
        else:
            cls_ = "N"
        best = max(HAND, key=lambda h: min(b, h[1]) - max(a, h[0]))
        key = best[2] if cls_ in ("G1", "N", "G2") else None
        if cls_ == "N" and key and key.startswith("g"):
            key = "n5"
        if cls_ == "G2":
            key = "g2"
        if out and out[-1][1] == cls_ and out[-1][2] == key:
            continue                                      # same room on both sides of the cut: no re-lay
        out.append((a, cls_, key))
    return out


SHOTS = _load_shots()
TIER_CUTS = tuple(t0 for t0, _, _ in SHOTS[1:])
# Per shot: side -> (box x0, y0, x1, y1, row centres {top, bot, mid} or None = centred). Measured 2026-11-27 on the
# cine-3 cut: head boxes (pose, 4 fps, padded) and the BAND sign; every box ends >= 20 px clear of them while text is up.
_G1A = ((330, 100, 1500, 430), {"top": 190, "bot": 345, "mid": 265})
_G1B = ((330, 120, 1500, 330), {"top": 175, "bot": 245, "mid": 215})
_G1C = ((330, 150, 1500, 330), {"top": 195, "bot": 270, "mid": 220})
ZONES = {
    "g1a": {"L": _G1A, "R": _G1A},
    "g1b": {"L": _G1B, "R": _G1B},
    "g1c": {"L": _G1C, "R": _G1C},
    "g2": {"L": ((60, 230, 900, 500), None), "R": ((1280, 330, 2080, 540), None)},
    "n3": {"L": ((40, 50, 540, 410), {"top": 150, "bot": 310, "mid": 230}), "R": ((900, 40, 2520, 270), None),
           "HANG": (2160, 100, 2490, 640)},
    "n5": {"L": ((40, 40, 500, 285), {"top": 115, "bot": 215, "mid": 162}), "R": ((1100, 40, 2520, 290), None)},
    "n10": {"L": ((40, 40, 540, 420), {"top": 150, "bot": 310, "mid": 230}), "R": ((1100, 40, 2520, 285), None)},
    "n12": {"L": ((40, 40, 470, 280), {"top": 115, "bot": 210, "mid": 160}), "R": ((960, 40, 2520, 280), None)},
    "n14": {"L": ((40, 40, 860, 370), {"top": 140, "bot": 280, "mid": 205}), "R": ((1240, 40, 2520, 370), None),
            "NT": (1320, 40, 2520, 370)},
}
PANEL_W = 875.0                                           # (2560 - 810) / 2: the V shots' fill panels
FREEZE = (253.50, 254.26)

_C = {}


def cl(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def F(t):
    return int(round(t * FPS))


def mix(a, b, k):
    k = cl(k)
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def shot_at(t):
    i = 0
    for j, (t0, _, _) in enumerate(SHOTS):
        if F(t) >= F(t0):
            i = j
    return SHOTS[i][1], SHOTS[i][2]


# ---------------------------------------------------------------- bar grid (song map, 136 bars)
def bars():
    if "bars" not in _C:
        b = json.load(open(os.path.join(T.W_, "metadata", "song_map", NUM + ".json"), encoding="utf-8"))["bars"]
        _C["bars"] = np.array(b, float)
    return _C["bars"]


def bar_len(t):
    b = bars()
    i = int(np.clip(np.searchsorted(b, t, side="right") - 1, 0, len(b) - 2))
    return float(b[i + 1] - b[i])


def downbeat_at_after(t):
    b = bars()
    j = int(np.searchsorted(b, t - 1.0 / FPS))           # within one frame counts as "at"
    return float(b[min(j, len(b) - 1)])


# ---------------------------------------------------------------- fonts and metrics
def font(name, size):
    k = ("f", name, int(round(size)))
    if k not in _C:
        _C[k] = ImageFont.truetype(os.path.join(FONTS, name), max(6, int(round(size))))
    return _C[k]


def fname(kind):
    return F_LEAD if kind == "lead" else F_HEAVY


def cap_h(kind, size):
    f = font(fname(kind), size)
    return float(-f.getbbox("H", anchor="ls")[1])


def text_w(s, kind, size, track=0.0):
    f = font(fname(kind), size)
    return f.getlength(s) + track * size * max(0, len(s) - 1)


def letter_cx(s, kind, size, track=0.0):
    """x of each letter's centre from the word's left edge (kerning kept by prefix lengths)."""
    f = font(fname(kind), size)
    return [f.getlength(s[:i]) + track * size * i + f.getlength(ch) / 2 for i, ch in enumerate(s)]


# ---------------------------------------------------------------- image helpers (numpy, premultiplied)
def dil(a, r):
    r = int(round(r))
    if r < 1:
        return a
    if cv2 is not None:
        return cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    return np.asarray(Image.fromarray(a).filter(ImageFilter.MaxFilter(2 * r + 1)))


def blur(a, r):
    """Gaussian blur of a float/uint8 map, sigma r (PIL's radius)."""
    if r < 0.5:
        return a.astype(np.float32)
    if cv2 is not None:
        return cv2.GaussianBlur(a.astype(np.float32), (0, 0), float(r))
    return np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)


def grad_rows(h, gy0, gy1, stops):
    y = np.arange(h, dtype=np.float32)
    u = np.clip((y - gy0) / max(1.0, gy1 - gy0), 0, 1)
    xs = [p for p, _ in stops]
    cols = [hx(c) for _, c in stops]
    return np.stack([np.interp(u, xs, [c[i] for c in cols]) for i in range(3)], -1).astype(np.float32)


class Lay:
    """Premultiplied RGBA accumulator: P (h, w, 3), A (h, w), 'over' compositing."""

    def __init__(self, h, w):
        self.P = np.zeros((h, w, 3), np.float32)
        self.A = np.zeros((h, w), np.float32)

    def over(self, col, a):
        a = np.clip(a, 0, 1).astype(np.float32)
        c = np.asarray(col, np.float32)
        if c.ndim == 1:
            c = c[None, None, :]
        elif c.ndim == 2:
            c = c[:, None, :]
        self.P = c * a[..., None] + self.P * (1 - a[..., None])
        self.A = a + self.A * (1 - a)

    def image(self):
        rgb = self.P / np.maximum(self.A[..., None], 1e-5)
        return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(self.A * 255, 0, 255)]).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- sprites: chrome / steel / hot / lead
def spur_poly(corner, s, length):
    """The sting spur on HURRICANE's E: tapered quadratic from the E's bottom-right corner, control (+0.18 s, +0.02 s),
    tip (+0.24 s, -0.20 s), width 0.07 s -> 0, drawn to `length` (in s) along the curve, pointed at its drawn end."""
    if length <= 0.005:
        return None
    x0, y0 = corner
    p0, p1, p2 = (x0, y0), (x0 + 0.18 * s, y0 + 0.02 * s), (x0 + 0.24 * s, y0 - 0.20 * s)
    pts = []
    for k in range(81):
        u = k / 80
        pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
                    (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]))
    arc = [0.0]
    for a, b in zip(pts, pts[1:]):
        arc.append(arc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    L = min(length * s, arc[-1])
    keep = [i for i in range(len(pts)) if arc[i] <= L + 1e-6]
    if len(keep) < 2:
        return None
    left, right = [], []
    for i in keep:
        j0, j1 = max(0, i - 1), min(len(pts) - 1, i + 1)
        dx, dy = pts[j1][0] - pts[j0][0], pts[j1][1] - pts[j0][1]
        nl = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / nl, dx / nl
        w = 0.07 * s * (1 - arc[i] / L) / 2
        left.append((pts[i][0] + nx * w, pts[i][1] + ny * w))
        right.append((pts[i][0] - nx * w, pts[i][1] - ny * w))
    return left + right[::-1]


def spur_len(h):
    return float(np.interp(h, [0.6, 0.85, 1.0], [0.0, 0.18, 0.30]))


def sprite(text, kind, size, h=0.0, track=0.0, spur=False):
    """dict(img RGBA, fill L (the letter faces), cx, cy (the caps' centre), base, x0 (left of the advance), w, cap)."""
    size = float(int(round(size)))
    hq = round(h, 2)
    key = ("spr", text, kind, size, hq, round(track, 3), spur)
    if key in _C:
        return _C[key]
    f = font(fname(kind), size)
    cap = cap_h(kind, size)
    tw = text_w(text, kind, size, track)
    if kind == "lead":
        pad = 14
    elif kind in ("hot", "ember"):
        pad = int(0.62 * size) + 8 if hq >= 0.85 else int(0.40 * size) + 8
    else:
        pad = int(0.30 * size) + 8
    extra = int(0.34 * size) if spur else 0
    W = int(tw + 2 * pad + extra) + 2
    H = int(cap + 0.30 * size + 2 * pad) + 2
    x0, base = pad, pad + cap
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    if abs(track) < 1e-6:
        d.text((x0, base), text, font=f, fill=255, anchor="ls")
    else:
        for i, ch in enumerate(text):
            d.text((x0 + f.getlength(text[:i]) + track * size * i, base), ch, font=f, fill=255, anchor="ls")
    if spur and text and text[-1] == "E":
        e = Image.new("L", (W, H), 0)                      # the E's bottom-right corner, measured on the glyph
        ImageDraw.Draw(e).text((x0 + f.getlength(text[:-1]), base), "E", font=f, fill=255, anchor="ls")
        ea = np.asarray(e)
        rows = ea[int(base) - max(2, int(0.06 * size)):int(base) + 1]
        cols = np.nonzero(rows.max(0) > 128)[0]
        if len(cols):
            poly = spur_poly((float(cols.max()) - 0.02 * size, base - 0.02 * size), size, spur_len(h))
            if poly:
                d.polygon(poly, fill=255)
    ma = np.asarray(m, np.float32) / 255.0
    mu = np.asarray(m)
    gy0, gy1 = base - cap, base
    L = Lay(H, W)
    s = size
    if kind == "lead":
        sh = blur(mu, 4) / 255.0 * 0.60
        sh = np.roll(np.roll(sh, 5, 0), 4, 1)
        L.over((0, 0, 0), sh)
        st = Image.new("L", (W, H), 0)
        ImageDraw.Draw(st).text((x0, base), text, font=f, fill=255, anchor="ls", stroke_width=3, stroke_fill=255)
        L.over(INK, np.asarray(st, np.float32) / 255.0)
        L.over(LEADFILL, ma)
        glow = None
    elif kind == "chrome":
        stroke = dil(mu, 0.021 * s)
        L.over((0, 0, 0), blur(stroke, 0.074 * s) / 255.0 * 0.80)
        L.over(INK, stroke.astype(np.float32) / 255.0)
        L.over(grad_rows(H, gy0, gy1, CHROME_STOPS), ma)
        glow = None
    elif kind in ("steel", "steel2"):
        g = Lay(H, W)
        ug = blur(mu, 0.15 * s) / 255.0 * 0.18
        ug = np.roll(ug, int(0.04 * s), 0)
        g.over(UNDERGLOW, ug)
        glow = g
        stroke = dil(mu, 0.018 * s)
        L.over((0, 0, 0), blur(stroke, 0.05 * s) / 255.0 * 0.70)
        L.over(INK, stroke.astype(np.float32) / 255.0)
        L.over(grad_rows(H, gy0, gy1, STEEL_STOPS), ma)
    else:                                                  # hot / ember: HOT(h)
        k = cl((hq - 0.6) / 0.4)
        g = Lay(H, W)
        g.over(RED, blur(dil(mu, 0.08 * s), 0.21 * s) / 255.0 * min(0.9, 0.75 * hq))
        if hq >= 0.85:
            g.over(EMBER, blur(mu, 0.42 * s) / 255.0 * 0.35 * k)
        glow = g
        stroke = dil(mu, 0.02 * s)
        L.over(HOT_STROKE, stroke.astype(np.float32) / 255.0)
        gr = grad_rows(H, gy0, gy1, HOT_G1) * (1 - k) + grad_rows(H, gy0, gy1, HOT_G3) * k
        L.over(gr, ma)
    out = {"body": L, "glow": glow, "fill": ma, "cx": x0 + tw / 2, "cy": base - cap / 2, "base": base, "x0": x0,
           "w": tw, "cap": cap, "W": W, "H": H, "size": size, "text": text, "kind": kind, "track": track}
    _C[key] = out
    return out


def compose(sp, dy_cols=None, sv_cols=None, glow_gain=None, alpha=1.0):
    """The sprite as (RGBA image, fill L image), with an optional per-column vertical warp (letters riding their
    band / the heat shimmer) and glow gain."""
    P = sp["body"].P
    A = sp["body"].A
    if sp["glow"] is not None:
        gP, gA = sp["glow"].P, sp["glow"].A
        if glow_gain is not None:
            gA2 = np.clip(gA * glow_gain[None, :], 0, 1)
            gP = gP * (gA2 / np.maximum(gA, 1e-5))[..., None]
            gA = gA2
        A2 = A + gA * (1 - A)                               # body over glow
        P = P + gP * (1 - A)[..., None]
        A = A2
    fill = sp["fill"]
    if dy_cols is not None or sv_cols is not None:
        H, W = A.shape
        dy = np.zeros(W, np.float32) if dy_cols is None else dy_cols
        sv = np.ones(W, np.float32) if sv_cols is None else sv_cols
        b = sp["base"]
        Y = np.arange(H, dtype=np.float32)[:, None]
        sy = b + (Y - b - dy[None, :]) / sv[None, :]
        y0 = np.clip(np.floor(sy).astype(np.int32), 0, H - 2)
        fr = np.clip(sy - y0, 0, 1)
        X = np.broadcast_to(np.arange(W)[None, :], (H, W))
        P = P[y0, X] * (1 - fr[..., None]) + P[y0 + 1, X] * fr[..., None]
        A = A[y0, X] * (1 - fr) + A[y0 + 1, X] * fr
        fill = fill[y0, X] * (1 - fr) + fill[y0 + 1, X] * fr
    if alpha < 0.999:
        P = P * alpha
        A = A * alpha
    rgb = P / np.maximum(A[..., None], 1e-5)
    img = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(A * 255, 0, 255)]).astype(np.uint8), "RGBA")
    return img, Image.fromarray(np.clip(fill * 255, 0, 255).astype(np.uint8), "L")


def xform(img, fill, cx, cy, sc=1.0, sh=0.0, rot=0.0):
    """Scale + shear (positive = tops right) about (cx, cy), then rotate (degrees, CCW). Returns (img, fill, cx, cy)."""
    if abs(sc - 1) < 1e-3 and abs(sh) < 1e-4 and abs(rot) < 0.05:
        return img, fill, cx, cy
    W, H = img.size
    W2 = int(W * sc + abs(sh) * H * sc) + 4
    H2 = int(H * sc) + 4
    cxo, cyo = W2 / 2 + (cx - W / 2) * sc, H2 / 2 + (cy - H / 2) * sc
    a, b = 1 / sc, sh / sc
    c = cx - a * cxo - b * cyo
    d, e = 0.0, 1 / sc
    f_ = cy - e * cyo
    img = img.transform((W2, H2), Image.AFFINE, (a, b, c, d, e, f_), Image.BICUBIC)
    fill = fill.transform((W2, H2), Image.AFFINE, (a, b, c, d, e, f_), Image.BILINEAR)
    if abs(rot) >= 0.05:
        W3, H3 = W2, H2
        img = img.rotate(rot, resample=Image.BICUBIC, expand=True, center=(cxo, cyo))
        fill = fill.rotate(rot, resample=Image.BILINEAR, expand=True, center=(cxo, cyo))
        # with expand the centre of rotation moves by the canvas growth
        cxo += (img.size[0] - W3) / 2
        cyo += (img.size[1] - H3) / 2
    return img, fill, cxo, cyo


def paste(dst, img, cx_img, cy_img, x, y, alpha=1.0):
    if alpha <= 0.004:
        return
    if alpha < 0.999:
        img = img.copy()
        img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    dst.alpha_composite(img, (int(round(x - cx_img)), int(round(y - cy_img))))


def flash_on(dst, fill, cx_img, cy_img, x, y, k):
    if k <= 0.004:
        return
    wh = Image.new("RGBA", fill.size, WHITE + (0,))
    wh.putalpha(fill.point(lambda v: int(v * k)))
    dst.alpha_composite(wh, (int(round(x - cx_img)), int(round(y - cy_img))))


# ---------------------------------------------------------------- entries
def slam_state(fr):
    """SLAM: scale 1.25 -> 0.94 -> 1.0, flash 60/40/20 %, lean-in kick -0.10 -> +0.03 -> 0 (frames 0-2)."""
    if fr <= 0:
        return 1.25, 0.6, -0.10
    if fr == 1:
        return 0.94, 0.4, 0.03
    if fr == 2:
        return 1.0, 0.2, 0.0
    return 1.0, 0.0, 0.0


def lead_state(fr):
    return (1.06 if fr <= 0 else (1.03 if fr == 1 else 1.0)), 0.0, 0.0


# ---------------------------------------------------------------- audio (shared 14 bands; zeros without lyric_eq)
def bands(t):
    return np.asarray(EQ.at(NUM, t)[0], np.float32)


def frozen(t):
    return FREEZE[0] <= t < FREEZE[1]


# ---------------------------------------------------------------- lines (from the annotation, via lyric_annot)
def norm(w):
    return T._n(w)


def disp(w):
    return w.strip("()").upper()


def all_lines():
    if "lines" in _C:
        return _C["lines"]
    import lyric_annot as LA
    evs = LA.holds(LA.events(NUM), 0.5)
    lines, hanger = [], None
    for e in evs:
        c = e.get("cfg") or {}
        if c.get("merged_into") or c.get("burned"):      # "burned": drawn into the footage on a stage plane
            continue                                      # (setup/burn_plane_12.py), not over the picture
        if c.get("moment") == "show_hanger":
            hanger = c
            continue
        rows = []
        at = c.get("at") or {}
        ew = [(norm(w), ts) for w, ts in e["words"]]
        for ri, r in enumerate(c.get("rows") or []):
            toks = []
            prev = -1e9
            for w in r["w"]:
                ts = at.get(w)
                if ts is None:                             # the aligned word (fallback; the builder writes every at)
                    m = [x for nw, x in ew if nw == norm(w) and x >= prev - 1e-6]
                    ts = m[0] if m else (prev + 0.3 if prev > -1e8 else e["start"])
                prev = ts
                toks.append({"w": w, "s": disp(w), "ts": float(ts)})
            rows.append({"k": r["k"], "px": r.get("px"), "side": r.get("side") or c.get("side") or "L",
                         "fx": r.get("fx"), "seed": r.get("seed"), "h": r.get("h"), "track": float(r.get("track", 0.0)),
                         "toks": toks, "i": ri})
        if not rows:
            continue
        sides = sorted({r["side"] for r in rows})
        if c.get("both"):
            sides = ["L", "R"]
        if c.get("z") == "NT":
            sides = ["NT"]
        ln = {"cfg": c, "rows": rows, "sides": sides, "row": c.get("row") or "mid", "moment": c.get("moment"),
              "exit": float(c["cut_at"]), "id": len(lines)}
        snap_to_cuts(ln)
        ln["first"] = min(tk["ts"] for r in rows for tk in r["toks"])
        lines.append(ln)
    lines.sort(key=lambda x: x["first"])
    cap_exits(lines)
    for ln in lines:
        cut_rules(ln)
        times_for(ln)
    _C["lines"], _C["hanger"] = lines, hanger
    return lines


def snap_to_cuts(ln):
    """A word landing <= 4 frames before a picture cut lands on the cut frame."""
    for r in ln["rows"]:
        for tk in r["toks"]:
            for c in TIER_CUTS:
                if 0 < F(c) - F(tk["ts"]) <= 4:
                    tk["ts"] = c


def cap_exits(lines):
    """cut_at, capped 1 frame before the next landing in the same zone and row."""
    for ln in lines:
        for o in lines:
            if o is ln or o["first"] <= ln["first"]:
                continue
            for r in o["rows"]:
                sides = o["sides"] if o["cfg"].get("both") or o["cfg"].get("z") else [r["side"]]
                mine = ln["sides"]
                if not set(sides) & set(mine):
                    continue
                if ln["row"] != "mid" and o["row"] != "mid" and ln["row"] != o["row"]:
                    continue
                fz = min(tk["ts"] for tk in r["toks"])
                if ln["first"] < fz < ln["exit"] + 1e-6:
                    ln["exit"] = min(ln["exit"], fz - 1.0 / FPS)


def cut_rules(ln):
    """At a picture cut inside the line: all shown words landed and < 1.0 s left -> it cuts with the picture; a cut
    into a shot with no zone (solo V, the split) also ends it; otherwise it is re-laid in the new shot."""
    last = max(tk["ts"] for r in ln["rows"] for tk in r["toks"])
    for c in TIER_CUTS:
        if ln["first"] < c < ln["exit"]:
            cls_, key = shot_at(c)
            if (last <= c + 1e-6 and ln["exit"] - c < 1.0) or (cls_ == "SPLIT"):
                ln["exit"] = c
                return


def times_for(ln):
    c = ln["cfg"]
    ln["glint"] = None
    if c.get("glint"):
        t_here = ln["first"]
        g = downbeat_at_after(t_here)
        if g > ln["exit"] - 0.3:
            g = t_here + 2.0 / FPS
        ln["glint"] = g
    ln["charge"] = None
    if c.get("moment") == "ready":
        row = next(r for r in ln["rows"] if any(norm(t["w"]) == "ready" for t in r["toks"]))
        t_r = next(t["ts"] for t in row["toks"] if norm(t["w"]) == "ready")
        t_b = next(t["ts"] for t in row["toks"] if norm(t["w"]) == "baby")
        step = bar_len(t_r) / (16 if c.get("charge") == "sixteenth" else 8)
        heats, j = {}, 0
        for tk in row["toks"]:
            for i, ch in enumerate(tk["s"]):
                if ch.isalpha():
                    heats[(tk["s"], i)] = max(t_r + j * step, tk["ts"])
                    j += 1
        for tk in row["toks"]:                             # the comma heats with its letter
            for i, ch in enumerate(tk["s"]):
                if ch == ",":
                    heats[(tk["s"], i)] = heats.get((tk["s"], i - 1), tk["ts"])
        q = min(t_r + j * step, ln["exit"] - 0.25)
        q = max(q, t_b + 2.0 / FPS)
        ln["charge"] = {"heats": heats, "q": q, "row": row["i"]}


# ---------------------------------------------------------------- layout (per line, shot and side)
def zone_for(key, side, side_px):
    """(box, row centres) for a side in a shot, or None."""
    if key is None:
        return None
    z = ZONES.get(key, {})
    if side == "NT":
        b = z.get("NT")
        return (b, None) if b else None
    return z.get(side)


def layout(ln, cls_, key, side, side_px):
    ck = ("lay", ln["id"], cls_, key, side, int(side_px))
    if ck in _C:
        return _C[ck]
    out = _layout(ln, cls_, key, side, side_px)
    _C[ck] = out
    return out


def _layout(ln, cls_, key, side, side_px):
    panel = cls_ == "V"
    if panel:
        Wp = side_px if side_px >= 160 else PANEL_W
        if side == "NT":
            return None
        x0 = 0 if side == "L" else OW - Wp
        box, rc = (x0, 0, x0 + Wp, OH), {"mid": 0.40 * OH}
        fit_w = 0.86 * Wp
    else:
        z = zone_for(key, side, side_px)
        if z is None:
            return None
        box, rc = z
        fit_w = box[2] - box[0] - 20
    rows_src = [r for r in ln["rows"] if side in ("NT",) or ln["cfg"].get("both") or r["side"] == side]
    if not rows_src:
        return None
    # sizes
    feats = [r for r in ln["rows"] if r["k"] not in ("lead", "steel2")]
    if panel:
        key_px = 0.30 * Wp
        lead_px = 0.085 * Wp
    else:
        key_px = max([r["px"] for r in feats if r.get("px")] or [110.0])
        lead_px = 52.0
    rows = []
    for r in rows_src:
        k = r["k"]
        if k == "lead":
            size = lead_px
        elif k == "steel2":
            size = 0.62 * key_px
        elif panel and k == "steel":
            size = key_px
        else:
            size = float(r.get("px") or (key_px if k == "steel" else 110.0))
        rows.append({"r": r, "k": k, "size": size, "toks": list(r["toks"])})

    def row_w(rw, k=1.0):
        s = rw["size"] * k
        sp = font(fname(rw["k"]), s).getlength(" ")
        return sum(text_w(t["s"], rw["k"], s, rw["r"]["track"]) for t in rw["toks"]) + sp * (len(rw["toks"]) - 1)
    fitted = []
    for rw in rows:
        k = min(1.0, fit_w / max(1.0, row_w(rw)))
        if k < 0.70 and rw["k"] != "lead" and len(rw["toks"]) >= 2:     # wrap at a word when that is bigger
            best = None
            for cut in range(1, len(rw["toks"])):
                a = dict(rw, toks=rw["toks"][:cut])
                b = dict(rw, toks=rw["toks"][cut:])
                k2 = min(1.0, fit_w / max(1.0, row_w(a)), fit_w / max(1.0, row_w(b)))
                if best is None or k2 > best[0]:
                    best = (k2, a, b)
            if best and best[0] > k * 1.15:
                fitted += [dict(best[1], size=best[1]["size"] * best[0]), dict(best[2], size=best[2]["size"] * best[0])]
                continue
        fitted.append(dict(rw, size=rw["size"] * k))

    def stack_h(rs):
        hs = [cap_h(r["k"], r["size"]) for r in rs]
        gaps = [0.24 * min(a["size"], b["size"]) + 8 for a, b in zip(rs, rs[1:])]
        return sum(hs) + sum(gaps), hs, gaps
    tot, hs, gaps = stack_h(fitted)
    zh = box[3] - box[1]
    if not panel and tot > zh:
        k = zh / tot
        fitted = [dict(r, size=r["size"] * k) for r in fitted]
        tot, hs, gaps = stack_h(fitted)
    if rc is None:
        yc = (box[1] + box[3]) / 2
    else:
        yc = rc.get(ln["row"], rc.get("mid", (box[1] + box[3]) / 2))
    y = yc - tot / 2
    if not panel:
        y = min(max(y, box[1]), box[3] - tot)
    toks = []
    cxz = (box[0] + box[2]) / 2
    for i, rw in enumerate(fitted):
        s = rw["size"]
        cy = y + hs[i] / 2
        wtot = row_w(rw)
        x = cxz - wtot / 2
        sp = font(fname(rw["k"]), s).getlength(" ")
        for j, tk in enumerate(rw["toks"]):
            w = text_w(tk["s"], rw["k"], s, rw["r"]["track"])
            toks.append({"s": tk["s"], "w_src": tk["w"], "ts": tk["ts"], "kind": rw["k"], "size": s, "cx": x + w / 2,
                         "cy": cy, "w": w, "row": rw["r"], "rowi": rw["r"]["i"]})
            x += w + sp
        y += hs[i] + (gaps[i] if i < len(gaps) else 0)
    return {"box": box, "toks": toks, "panel": panel}


# ---------------------------------------------------------------- heat
def heat_of(ln, tk, t):
    c = ln["cfg"]
    if tk["kind"] == "ember":
        return EMBER_H
    if tk["row"].get("h") is not None:
        return float(tk["row"]["h"])
    if c.get("h") is not None:
        return float(c["h"])
    h = HEAT.get(int(c.get("heat") or 1), 0.6)
    if c.get("heat_ramp"):
        t0, t1, h0, h1 = c["heat_ramp"]
        h = h0 + (h1 - h0) * cl((t - t0) / max(1e-3, t1 - t0))
        h = round(h * 50) / 50.0                           # 0.02 steps (cached sprites)
    return h


# ---------------------------------------------------------------- one token
def draw_token(lay, ox, oy, ln, tk, t, f, react):
    fr = f - F(tk["ts"])
    if fr < 0:
        return None
    kind = tk["kind"]
    c = ln["cfg"]
    lead = kind == "lead"
    still = bool(c.get("caged"))
    h = heat_of(ln, tk, t) if kind in ("hot", "ember") else 0.0
    if still or lead:
        sc, fl, sh = lead_state(fr)
        if still:
            fl = 0.0
    else:
        sc, fl, sh = slam_state(fr)
    s = tk["size"]
    sp = sprite(tk["s"], kind, s, h, tk["row"]["track"], spur=(kind == "hot" and norm(tk["w_src"]) == "hurricane"))
    # letters riding their band + the heat shimmer (a column warp; the letters keep their kerning)
    dy = sv = gg = None
    n_ = len(tk["s"])
    lx = [sp["x0"] + v for v in letter_cx(tk["s"], kind, sp["size"], tk["row"]["track"])]
    xs = np.arange(sp["W"], dtype=np.float32)
    if react is not None and not still and c.get("react", 1) != 0 and np.any(react > 0):
        b = np.array([react[min(13, int(i * 14 / max(1, n_)))] for i in range(n_)], np.float32)
        lift, grow = (0.03, 0.07) if lead else (0.06, 0.14)
        dy = np.interp(xs, lx, -lift * s * b).astype(np.float32)
        sv = np.interp(xs, lx, 1 + grow * b).astype(np.float32)
        gg = np.interp(xs, lx, 1 + 0.6 * b).astype(np.float32)
    if kind == "hot" and h >= 0.85 and not frozen(t):
        k = cl((h - 0.6) / 0.4)
        sh_i = [0.01 * s * k * math.sin(2 * math.pi * (5 * t + 0.37 * i)) for i in range(n_)]
        d2 = np.interp(xs, lx, sh_i).astype(np.float32)
        dy = d2 if dy is None else dy + d2
    alpha = 0.85 if still else 1.0
    fx = tk["row"].get("fx")
    if fx == "burst":
        return burst(lay, ox, oy, ln, tk, t, f, fr, h)
    if ln["charge"] is not None and tk["rowi"] == ln["charge"]["row"]:
        img, fill, ccx, ccy = charged_word(ln, tk, t, f)
    else:
        img, fill = compose(sp, dy, sv, gg, alpha)
        ccx, ccy = sp["cx"], sp["cy"]
    img, fill, ccx, ccy = xform(img, fill, ccx, ccy, sc, sh)
    x, y = tk["cx"] - ox, tk["cy"] - oy
    if fx == "shake" and 0 <= fr < 6:                      # BREAKS: a seeded 6-frame shake, +-6 px
        rnd = random.Random(1200 + fr)
        x += rnd.uniform(-6, 6)
        y += rnd.uniform(-6, 6)
    paste(lay, img, ccx, ccy, x, y)
    flash_on(lay, fill, ccx, ccy, x, y, fl)
    if kind == "chrome" and ln["glint"] is not None and not frozen(t):
        glint(lay, ln, tk, fill, ccx, ccy, x, y, f)
    return {"x": x, "y": y, "ccx": ccx, "ccy": ccy, "fill": fill, "sp": sp}


def glint(lay, ln, tk, fill, ccx, ccy, x, y, f):
    """A white band (0.22 em, leaning 25 deg, 75 %) masked to the letters, left -> right over 8 frames across the
    chrome row."""
    g = f - F(ln["glint"])
    if not 0 <= g < 8:
        return
    row = ln["_rowext"]
    em = tk["size"]
    u = g / 7.0
    X = row[0] - 0.22 * em + (row[1] - row[0] + 0.44 * em) * u
    W, H = fill.size
    lx0, ly0 = x - ccx, y - ccy
    xc, yc = X - lx0, y - ly0
    k = math.tan(math.radians(25))
    wb = 0.22 * em
    band = Image.new("L", (W, H), 0)
    ImageDraw.Draw(band).polygon([(xc - wb / 2 + k * yc, 0), (xc + wb / 2 + k * yc, 0),
                                  (xc + wb / 2 - k * (H - yc), H), (xc - wb / 2 - k * (H - yc), H)],
                                 fill=int(255 * 0.75))
    m = ImageChops.multiply(band, fill)
    wl = Image.new("RGBA", (W, H), WHITE + (0,))
    wl.putalpha(m)
    lay.alpha_composite(wl, (int(round(lx0)), int(round(ly0))))


def sparkle(lay, ln, last, f):
    """A 4-point star at the last letter's top-right (inset 0.05 s), rays 0.35 s, diagonals 0.12 s, white with a
    #CFE3FF glow, scale 0 -> 1 over 3 frames then 1 -> 0 over 5, rotating +20 deg."""
    if ln["glint"] is None or not ln["cfg"].get("sparkle") or last is None:
        return
    g = f - (F(ln["glint"]) + 8)
    if not 0 <= g < 8:
        return
    sc = (g + 1) / 3.0 if g < 3 else (1 - (g - 2) / 5.0)
    sc = cl(sc)
    if sc <= 0.01:
        return
    rot = math.radians(20.0 * g / 7.0)
    s = last["size"]
    fb = last["fill"].getbbox()
    if not fb:
        return
    px = last["x"] - last["ccx"] + fb[2] - 0.05 * s
    py = last["y"] - last["ccy"] + fb[1] + 0.05 * s
    R = int(0.42 * s) + 12
    star = Image.new("L", (2 * R, 2 * R), 0)
    d = ImageDraw.Draw(star)
    for k, (ln_, wd) in enumerate([(0.35, 0.045), (0.12, 0.025)]):
        for q in range(4):
            a = rot + q * math.pi / 2 + (math.pi / 4 if k else 0.0)
            L = ln_ * s * sc
            w = wd * s * sc
            ux, uy = math.cos(a), math.sin(a)
            d.polygon([(R + ux * L, R + uy * L), (R - uy * w, R + ux * w), (R, R), (R + uy * w, R - ux * w)], fill=255)
    d.ellipse([R - 0.04 * s * sc, R - 0.04 * s * sc, R + 0.04 * s * sc, R + 0.04 * s * sc], fill=255)
    gl = Image.new("RGBA", star.size, hx("#CFE3FF") + (0,))
    gl.putalpha(star.filter(ImageFilter.GaussianBlur(max(2, 0.05 * s))).point(lambda v: min(255, int(v * 1.6))))
    wh = Image.new("RGBA", star.size, WHITE + (0,))
    wh.putalpha(star)
    o = (int(round(px - R)), int(round(py - R)))
    lay.alpha_composite(gl, o)
    lay.alpha_composite(wh, o)


# ---------------------------------------------------------------- READY: the dare charges letter by letter
def charged_word(ln, tk, t, f):
    """READY, / BABY? as per-letter sprites: steel until the letter's heat time, then HOT 0.85 (2-frame crossfade);
    the ? slams last with a flash."""
    ch = ln["charge"]
    s = tk["size"]
    base = sprite(tk["s"], "steel", s)
    W, H = base["W"], base["H"]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fill = Image.new("L", (W, H), 0)
    lx = letter_cx(tk["s"], "steel", base["size"])
    for i, c_ in enumerate(tk["s"]):
        if c_ == " ":
            continue
        x = base["x0"] + lx[i]
        if c_ == "?":
            fr = f - F(ch["q"])
            if fr < 0:
                continue
            sc, fl, sh = slam_state(fr)
            sp = sprite("?", "hot", s, 0.85)
            img, fm = compose(sp)
            img, fm, cx_, cy_ = xform(img, fm, sp["cx"], sp["cy"], sc, sh)
            paste(lay, img, cx_, cy_, x, base["cy"])
            flash_on(lay, fm, cx_, cy_, x, base["cy"], fl)
            continue
        th = ch["heats"].get((tk["s"], i), 1e9)
        u = cl((f - F(th) + 1) / 2.0)
        for kind, a, h in (("steel", 1 - u, 0.0), ("hot", u, 0.85)):
            if a <= 0.004:
                continue
            sp = sprite(c_, kind, s, h)
            img, fm = compose(sp, alpha=a)
            paste(lay, img, sp["cx"], sp["cy"], x, base["cy"])
            if kind == "steel" or u >= 1:
                fill.paste(fm, (int(round(x - sp["cx"])), int(round(base["cy"] - sp["cy"]))), fm)
    return lay, fill, base["cx"], base["cy"]


# ---------------------------------------------------------------- LOOSE: the letters burst into their slots
_EOB = {}


def ease_out_back(x, over=0.08):
    if "c1" not in _EOB:                                   # c1 with a peak overshoot of `over`
        lo, hi = 0.1, 3.0
        for _ in range(60):
            c1 = (lo + hi) / 2
            us = np.linspace(0, 1, 400)
            v = 1 + (c1 + 1) * (us - 1) ** 3 + c1 * (us - 1) ** 2
            if v.max() - 1 > over:
                hi = c1
            else:
                lo = c1
        _EOB["c1"] = lo
    c1 = _EOB["c1"]
    x = cl(x)
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def burst(lay, ox, oy, ln, tk, t, f, fr, h):
    """Letters start stacked at the word centre at scale 0.5 and fly to their slots in 4 frames (ease-out-back,
    overshoot 8 %), seeded rotations (seed 12) settle from +-12 to a residual +-4 deg, ending +0.08 em looser."""
    s = tk["size"]
    seed = int(tk["row"].get("seed") or 12)
    rnd = random.Random(seed)
    n_ = len(tk["s"])
    tr = 0.08
    wfin = text_w(tk["s"], "hot", s, tr)
    lxf = letter_cx(tk["s"], "hot", s, tr)
    u = ease_out_back(fr / 4.0)
    us = cl(fr / 4.0)
    sc_, fl, _ = slam_state(fr)
    out = None
    for i, c_ in enumerate(tk["s"]):
        r0 = rnd.choice([-1, 1]) * rnd.uniform(8.0, 12.0)
        res = r0 / 3.0
        tx = tk["cx"] - wfin / 2 + lxf[i]
        x = tk["cx"] + (tx - tk["cx"]) * u - ox
        y = tk["cy"] - oy
        sc = 0.5 + 0.5 * us
        rot = r0 + (res - r0) * us
        sp = sprite(c_, "hot", s, h)
        img, fm = compose(sp)
        img, fm, cx_, cy_ = xform(img, fm, sp["cx"], sp["cy"], sc, 0.0, rot)
        paste(lay, img, cx_, cy_, x, y)
        flash_on(lay, fm, cx_, cy_, x, y, fl)
        out = {"x": x, "y": y, "ccx": cx_, "ccy": cy_, "fill": fm, "sp": sp}
    return out


# ---------------------------------------------------------------- STING: one stinger-shaped slash
def sting_slash(lay, ln, toks_drawn, f, xmax=None):
    """QA r1: a stinger-shaped slash (taper 0.16 s, a deeper curve, a dark edge), drawn BEHIND the letters and
    ending >= 60 px clear of the BAND sign (xmax = the zone's right edge + 30)."""
    c = ln["cfg"]
    if not c.get("slash"):
        return
    fr = f - F(c["slash"])
    if fr < 0:
        return
    st = next((d for d in toks_drawn if d and norm(d["tk"]["w_src"]) == "sting"), None)
    if st is None:
        return
    tk = st["tk"]
    s, w = tk["size"], tk["w"]
    left, right = st["x"] - w / 2, st["x"] + w / 2
    cy = st["y"]
    p0 = (left - 0.10 * w, cy + 0.72 * s)                # QA r1: a steep crescent sweep, not a strikethrough
    p2 = (right + 0.08 * w, cy - 0.80 * s)
    if xmax is not None:
        p2 = (min(p2[0], xmax - 0.12 * s), p2[1])
    p1 = ((p0[0] + p2[0]) / 2 + 0.20 * w, (p0[1] + p2[1]) / 2 + 0.45 * s)   # bowed down-right: the stinger's belly
    frac = 0.5 if fr == 0 else 1.0
    pts = []
    for k in range(int(60 * frac) + 1):
        u = k / 60
        pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
                    (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]))
    poly_l, poly_r = [], []
    for i, p in enumerate(pts):
        u = i / 60
        j0, j1 = max(0, i - 1), min(len(pts) - 1, i + 1)
        dx, dy = pts[j1][0] - pts[j0][0], pts[j1][1] - pts[j0][1]
        nl = math.hypot(dx, dy) or 1
        nx, ny = -dy / nl, dx / nl
        hw = 0.16 * s * (1 - u) ** 0.6 / 2 + 0.5
        poly_l.append((p[0] + nx * hw, p[1] + ny * hw))
        poly_r.append((p[0] - nx * hw, p[1] - ny * hw))
    shape = poly_l + poly_r[::-1]
    m = Image.new("L", lay.size, 0)
    d = ImageDraw.Draw(m)
    d.polygon(shape, fill=255)
    if fr >= 1:                                            # the 0.12 s hook back from the tip
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        nl = math.hypot(dx, dy) or 1
        ux, uy = -dx / nl, -dy / nl                        # pointing back along the shaft
        a = math.radians(-40)
        hx_, hy_ = ux * math.cos(a) - uy * math.sin(a), ux * math.sin(a) + uy * math.cos(a)
        tip = (p2[0] + hx_ * 0.18 * s, p2[1] + hy_ * 0.18 * s)
        nx, ny = -hy_, hx_
        bw = 0.035 * s
        d.polygon([(p2[0] + nx * bw, p2[1] + ny * bw), tip, (p2[0] - nx * bw, p2[1] - ny * bw)], fill=255)
    bb = m.getbbox()
    if not bb:
        return
    pad = int(0.2 * s)
    bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(lay.size[0], bb[2] + pad), min(lay.size[1], bb[3] + pad))
    mc = m.crop(bb)
    out = Image.new("RGBA", mc.size, (0, 0, 0, 0))
    if fr == 0:
        col = WHITE
    elif fr == 1:
        col = hx("#FFD2B0")
    else:
        col = RED
        g = Image.new("RGBA", mc.size, RED + (0,))
        g.putalpha(mc.filter(ImageFilter.GaussianBlur(max(1, 0.05 * s))).point(lambda v: int(v * 0.60)))
        out.alpha_composite(g)
    edge = Image.new("RGBA", mc.size, HOT_STROKE + (0,))   # a dark edge every frame: the letters stay readable
    edge.putalpha(mc.filter(ImageFilter.MaxFilter(5)))
    out.alpha_composite(edge)
    body = Image.new("RGBA", mc.size, col + (0,))
    body.putalpha(mc)
    out.alpha_composite(body)
    lay.alpha_composite(out, (bb[0], bb[1]))


def show_rule(lay, d):
    """RUNS THE SHOW ("fx": "rule"): the hanger's 3 px red rule draws under SHOW over 3 frames."""
    if d is None:
        return
    tk = d["tk"]
    fr = d["fr"]
    u = cl((fr + 1) / 3.0)
    s, w = tk["size"], tk["w"]
    x0 = d["x"] - w / 2
    y = d["y"] + cap_h("steel", s) / 2 + 0.16 * s
    dr = ImageDraw.Draw(lay)
    dr.line([(x0, y), (x0 + w * u, y)], fill=HOT_STROKE + (255,), width=5)
    dr.line([(x0, y), (x0 + w * u, y)], fill=RED + (255,), width=3)


# ---------------------------------------------------------------- the plate behind over-picture text (base PIC)
def plate(can, lay, ox, oy):
    a = lay.getchannel("A")
    bb = a.point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bb:
        return
    k = (a.getextrema()[1]) / 255.0
    m = 36 * 4
    x0, y0, x1, y1 = bb[0] - 36, bb[1] - 30, bb[2] + 36, bb[3] + 30
    pl = Image.new("L", (x1 - x0 + 2 * m, y1 - y0 + 2 * m), 0)
    ImageDraw.Draw(pl).rounded_rectangle([m, m, m + x1 - x0, m + y1 - y0], radius=40, fill=int(80 * k))
    pl = pl.filter(ImageFilter.GaussianBlur(36))
    img = Image.new("RGBA", pl.size, PLATE + (0,))
    img.putalpha(pl)
    _paste_clip(can, img, int(ox + x0 - m), int(oy + y0 - m))


def _paste_clip(can, img, x, y):
    """alpha_composite that tolerates a layer reaching past the frame edges."""
    cx0, cy0 = max(0, -x), max(0, -y)
    cx1, cy1 = min(img.size[0], can.size[0] - x), min(img.size[1], can.size[1] - y)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    can.alpha_composite(img.crop((cx0, cy0, cx1, cy1)), (max(0, x), max(0, y)))


# ---------------------------------------------------------------- one line on one side
def draw_line(can, ln, t, f, side, cls_, key, side_px, react):
    L = layout(ln, cls_, key, side, side_px)
    if L is None:
        return
    box = L["box"]
    M = 420
    ox, oy = max(0, int(box[0] - M)), max(0, int(box[1] - M))
    ex, ey = min(OW, int(box[2] + M)), min(OH, int(box[3] + M))
    lay = Image.new("RGBA", (ex - ox, ey - oy), (0, 0, 0, 0))
    chrome = [tk for tk in L["toks"] if tk["kind"] == "chrome"]
    if chrome:
        ln["_rowext"] = (min(tk["cx"] - tk["w"] / 2 for tk in chrome) - ox, max(tk["cx"] + tk["w"] / 2 for tk in chrome) - ox)
    drawn = []
    last_chrome = None
    for tk in L["toks"]:
        d = draw_token(lay, ox, oy, ln, tk, t, f, react)
        if d is not None:
            d["tk"] = tk
            d["fr"] = f - F(tk["ts"])
            drawn.append(d)
            if tk["kind"] == "chrome":
                last_chrome = dict(d, size=tk["size"])
    if ln["moment"] == "sting":                            # behind the letters
        under = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        sting_slash(under, ln, drawn, f, xmax=box[2] + 30 - ox)
        under.alpha_composite(lay)
        lay = under
    for d in drawn:
        if d["tk"]["row"].get("fx") == "rule" and norm(d["tk"]["w_src"]) == "show":
            show_rule(lay, d)
    if not frozen(t):
        sparkle(lay, ln, last_chrome, f)
    if not L["panel"]:
        plate(can, lay, ox, oy)
    can.alpha_composite(lay, (ox, oy))


# ---------------------------------------------------------------- the door hanger (verse 1 end, shot n3 only)
CARD_W, CARD_H = 330, 640
CARD_SC = 0.7                                             # QA r1: 0.8 covered the band leader's bass hand at 68.5-71.2


def card_face(side, t, f, hg):
    """The card at build size (330 x 640): front DO NOT DISTURB, back TIME / FOR A / SHOW / venue (approved mock 3)."""
    card = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    c = ImageDraw.Draw(card)
    W = CARD_W
    c.rounded_rectangle((0, 0, W - 1, CARD_H - 1), 34, fill=hx("#121014") + (255,), outline=RED + (255,), width=8)
    c.ellipse((W / 2 - 70, 52, W / 2 + 70, 192), fill=(0, 0, 0, 0))        # the knob hole and its slit
    c.rectangle((W / 2 - 14, 0, W / 2 + 14, 122), fill=(0, 0, 0, 0))
    c.ellipse((W / 2 - 70, 52, W / 2 + 70, 192), outline=RED + (255,), width=6)
    flash = 0.0
    if side == "front":
        cx_, cy_, r = W / 2, 262, 20                        # crescent, 40 px
        c.ellipse((cx_ - r, cy_ - r, cx_ + r, cy_ + r), fill=hx("#9AA4B4") + (255,))
        c.ellipse((cx_ - r + 11, cy_ - r - 5, cx_ + r + 11, cy_ + r - 5), fill=hx("#121014") + (255,))
        c.text((W / 2, 360), "DO NOT", font=font(F_HEAVY, 70), fill=LEADFILL + (255,), anchor="mm")
        c.text((W / 2, 440), "DISTURB", font=font(F_HEAVY, 62), fill=LEADFILL + (255,), anchor="mm")
        return card, flash
    if f >= F(hg["time"]):
        c.text((W / 2, 290), "TIME", font=font(F_HEAVY, 110), fill=CORE + (255,), anchor="mm")
    fa = f - F(hg["fora"])
    if fa >= 0:                                            # FOR A pops (2 frames)
        sc = {0: 1.25, 1: 1.10}.get(fa, 1.0)
        c.text((W / 2, 385), "FOR A", font=font(F_LABEL, 64 * sc), fill=EMBER + (255,), anchor="mm")
    fs = f - F(hg["show"])
    if fs >= 0:                                            # SHOW slams, the card flashes
        sc, flash, _ = slam_state(fs)
        c.text((W / 2, 480), "SHOW", font=font(F_HEAVY, 92 * sc), fill=CORE + (255,), anchor="mm")
    if f >= F(hg["venue"]):
        a = 255 if f - F(hg["venue"]) >= 1 else 150
        c.line((50, 530, W - 50, 530), fill=RED + (a,), width=3)
        c.text((W / 2, 565), "THE VENUE  ·  CITY", font=font(F_LABEL, 28), fill=(220, 220, 220, a), anchor="mm")
        c.text((W / 2, 600), "10 · 10 · 26   7 PM", font=font(F_LABEL, 28), fill=(220, 220, 220, a), anchor="mm")
    return card, flash


def hanger(can, t, f):
    hg_c = _C.get("hanger")
    if not hg_c:
        return
    hg = hg_c["hanger"]
    t_drop, exit_t = hg["drop"], hg_c["cut_at"]
    if f < F(t_drop) or f >= F(exit_t):
        return
    cls_, key = shot_at(t)
    box = (ZONES.get(key) or {}).get("HANG")
    if box is None:
        return
    fd = f - F(t_drop)
    if fd <= 5:                                            # drop from -560 px, ease-out, +10 px overshoot at frame 5
        u = fd / 5.0
        dy = -560 + 570 * (1 - (1 - u) ** 3)
    elif fd == 6:
        dy = 5.0
    else:
        dy = 0.0
    f0, f1 = F(hg["flip"][0]), F(hg["flip"][1])
    if f < f0:
        tau = max(0.0, t - (t_drop + 5.0 / FPS))
        swing = 4.0 * math.exp(-tau / 0.5) * math.sin(2 * math.pi * 1.6 * tau)
    elif f >= f1:
        tau = t - hg["flip"][1]
        swing = 5.0 * math.exp(-tau / 0.4) * math.sin(2 * math.pi * 1.8 * tau)
    else:
        swing = 0.0
    th = 0.0
    if f >= f0:
        u = cl((f - f0) / max(1, f1 - f0))
        u = u * u * (3 - 2 * u)
        th = math.pi * u
    side = "front" if th < math.pi / 2 else "back"
    face, flash = card_face(side, t, f, hg)
    face = face.resize((int(CARD_W * CARD_SC), int(CARD_H * CARD_SC)), Image.LANCZOS)
    if flash > 0:
        wh = Image.new("RGBA", face.size, WHITE + (0,))
        wh.putalpha(face.getchannel("A").point(lambda v: int(v * flash)))
        face.alpha_composite(wh)
    w, h = face.size
    xs = abs(math.cos(th))
    if xs < 0.02:
        return
    if xs < 0.999:                                         # the flip about the vertical axis
        nw = max(2, int(w * xs))
        sq = face.resize((nw, h), Image.BICUBIC)
        face = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        face.paste(sq, ((w - nw) // 2, 0))
    ang = -7.0 + swing
    rot = face.rotate(ang, resample=Image.BICUBIC, expand=True)
    # the pivot (slot top) in the rotated image, and its resting place on screen
    a = math.radians(ang)
    pdx, pdy = 0.0, -h / 2
    rx = pdx * math.cos(a) + pdy * math.sin(a)
    ry = -pdx * math.sin(a) + pdy * math.cos(a)
    piv = (rot.size[0] / 2 + rx, rot.size[1] / 2 + ry)
    a0 = math.radians(-7.0)
    W0 = w * math.cos(a0) + h * abs(math.sin(a0))
    H0 = w * abs(math.sin(a0)) + h * math.cos(a0)
    rest = (box[0] + W0 / 2 + pdx * math.cos(a0) + pdy * math.sin(a0),
            box[1] + H0 / 2 - pdx * math.sin(a0) + pdy * math.cos(a0))
    ox, oy = rest[0] - piv[0], rest[1] - piv[1] + dy
    GP = 90                                               # QA r1: pad so the glow is not clipped to the card box
    ga = Image.new("L", (rot.size[0] + 2 * GP, rot.size[1] + 2 * GP), 0)
    ga.paste(rot.getchannel("A"), (GP, GP))
    g = ga.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(30))
    gl = Image.new("RGBA", ga.size, RED + (0,))
    gl.putalpha(g.point(lambda v: int(v * 0.5)))
    _paste_clip(can, gl, int(round(ox)) - GP, int(round(oy)) - GP)
    _paste_clip(can, rot, int(round(ox)), int(round(oy)))
    fa = f - f0
    if 0 <= fa < 8:                                        # three motion arcs, fading from 30 % over 8 frames
        arcs = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
        d = ImageDraw.Draw(arcs)
        for k in range(3):
            al = int(255 * 0.30 * (1 - fa / 8.0) * (1 - 0.3 * k))
            d.arc((2100 - k * 22, 120 + dy, 2260 - k * 22, 600 + dy), 110, 160, fill=(255, 255, 255, al), width=4)
        can.alpha_composite(arcs)


# ---------------------------------------------------------------- the wolf's eyes (verse 2, once)
def eyes(can, t, f):
    ln = next((x for x in _C.get("lines", []) if x["cfg"].get("eyes")), None)
    if ln is None:
        return
    ey = ln["cfg"]["eyes"]
    fo, fb, fc = F(ey["open"]), F(ey["blink"]), F(ey["close"])
    if f < fo or f >= fc + 3:
        return
    o = 1.0
    if f - fo < 3:
        o = (f - fo + 1) / 3.0
    if 0 <= f - fb < 4:                                    # blink: 2 closed, 2 opening
        o = {0: 0.0, 1: 0.0, 2: 0.5, 3: 1.0}[f - fb]
    if f >= fc:
        o = 1 - (f - fc + 1) / 3.0
    if o <= 0.01 and not (0 <= f - fb < 2):
        return
    t_sl = (fb + 4) / FPS
    u = cl((t - t_sl) / 0.6)
    sl = -8.0 * (u * u * (3 - 2 * u))
    lay = Image.new("RGBA", (260, 120), (0, 0, 0, 0))
    gm = Image.new("L", lay.size, 0)
    em = Image.new("L", lay.size, 0)
    pm = Image.new("L", lay.size, 0)
    (x0c, y0c) = ey["c"][0]
    bx, by = x0c - 60, y0c - 60
    for cx, cy in ey["c"]:
        cx, cy = cx - bx + sl, cy - by
        hh = 6.0 * o
        if hh < 0.3:
            continue
        pts = []
        for k in range(25):                                # almond: two arcs
            a = math.pi * k / 24
            pts.append((cx - 15 * math.cos(a), cy - hh * math.sin(a)))
        for k in range(25):
            a = math.pi * k / 24
            pts.append((cx + 15 * math.cos(a), cy + hh * math.sin(a)))
        ImageDraw.Draw(em).polygon(pts, fill=255)
        ImageDraw.Draw(gm).ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=255)
        ImageDraw.Draw(pm).rectangle((cx - 2, cy - hh, cx + 2, cy + hh), fill=255)
    gl = Image.new("RGBA", lay.size, hx("#FF7A00") + (0,))
    gl.putalpha(gm.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.70 * min(1.0, o + 0.2))))
    lay.alpha_composite(gl)
    eye = Image.new("RGBA", lay.size, hx("#FFC23A") + (0,))
    eye.putalpha(em)
    lay.alpha_composite(eye)
    pu = Image.new("RGBA", lay.size, hx("#3A1400") + (0,))
    pu.putalpha(ImageChops.multiply(pm, em))
    lay.alpha_composite(pu)
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * 0.85)))
    can.alpha_composite(lay, (bx, by))


# ---------------------------------------------------------------- the frame

# ---------------------------------------------------------------- stage text: the last HERE I AM on the Nikon plane
# the band leader 2026-11-27 ("now hurricane with lyrics, use stage text"): the final HERE I AM lives on the stage plane of the
# calibrated Nikon (metadata/cameras/nikon.json), centred at full-frame (2440, 650), 1593 px wide (his here_i_am_final
# placement, above the heads), opaque. Each frame: H(f) = S(f) . Hs (stage_text.py), S(f) from the render sidecar's
# framing of the shot on screen. Words slam whole on Phone3's timing (as setup/burn_plane_12.py did on the source).
# The warp runs here in the CPU drawing pool (cv2, ~50 frames per render); the H track itself is microseconds.
import stage_text as STX
ST_LAND = {"HERE": 252.567, "I": 252.97, "AM": 253.11}
ST_END = 254.26
ST_SIZE, ST_PAD = 300, 160
ST_PLACE = (2440.0, 650.0, 1593.0)
_ST = {}


def _st_init():
    if _ST:
        return _ST
    cam = STX.load_camera(os.path.join(T.W_, "metadata", "cameras", "nikon.json"))
    fsp = sprite("HERE I AM", "chrome", ST_SIZE)
    FW, FH = compose(fsp)[0].size
    x, y, w = ST_PLACE
    Hq = STX.sprite_homography(STX.plane_quad(cam, x, y, w, FH / FW), FW, FH)
    _ST["Hs"] = Hq @ np.array([[1, 0, -ST_PAD], [0, 1, -ST_PAD], [0, 0, 1]], np.float64)
    _ST["can"] = (FW + 2 * ST_PAD, FH + 2 * ST_PAD)
    place, pre = {}, ""
    for wd in ST_LAND:
        sp = sprite(wd, "chrome", ST_SIZE)
        im = compose(sp)[0]
        tx = fsp["x0"] + text_w(pre, "chrome", ST_SIZE) + text_w(wd, "chrome", ST_SIZE) / 2
        place[wd] = (im, tx - sp["cx"], fsp["cy"] - sp["cy"], sp["cx"], sp["cy"])
        pre += wd + " "
    _ST["place"] = place
    _ST["shots"] = []
    for p in SIDECARS:                                     # the first sidecar that records the framing
        if os.path.exists(p):
            sh = [s for s in json.load(open(p, encoding="utf-8"))["shots"] if s.get("framing")]
            if sh:
                _ST["shots"] = sh
                break
    assert _ST["shots"], "stage text: no render sidecar with framing for song 12 (render the no-lyrics cut first)"
    return _ST


def _st_crop(t):
    for s in _ST["shots"]:
        if s["render_time_start"] <= t < s["render_time_end"]:
            fr = s["framing"]
            assert fr["src_wh"] == [3840, 2160], fr["src_wh"]
            keys, u = fr["keys"], t - s["render_time_start"]
            if u <= keys[0][0]:
                return keys[0][1]
            for (u0, f0), (u1, f1) in zip(keys, keys[1:]):
                if u < u1:
                    q = cl((u - u0) / max(1e-9, u1 - u0))
                    q = q * q * q * (q * (q * 6 - 15) + 10)
                    return (f0[0] + (f1[0] - f0[0]) * q, f0[1] + (f1[1] - f0[1]) * q,
                            math.exp(math.log(f0[2]) + (math.log(f1[2]) - math.log(f0[2])) * q))
            return keys[-1][1]
    return None


def stage_text(can, t):
    if not (ST_LAND["HERE"] - 0.01 <= t < ST_END):
        return
    st = _st_init()
    crop = _st_crop(t)
    if crop is None:                                       # not a framed landscape shot: nothing to draw on
        return
    CW, CH = st["can"]
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    for wd, tl in ST_LAND.items():
        if t < tl:
            continue
        f = int(round((t - tl) * FPS))
        im, dx, dy, cx, cy = st["place"][wd]
        if f < 3:                                          # slam about the word's centre: 1.25 -> 0.94 -> 1.0 + flash
            k = (1.25, 0.94, 1.0)[f]
            big = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
            from PIL import ImageEnhance
            big = ImageEnhance.Brightness(big).enhance(1 + (0.6, 0.4, 0.2)[f])
            lay.alpha_composite(big, (int(round(ST_PAD + dx + cx - cx * k)), int(round(ST_PAD + dy + cy - cy * k))))
        else:
            lay.alpha_composite(im, (int(round(ST_PAD + dx)), int(round(ST_PAD + dy))))
    Hf = STX.h_track(st["Hs"], [crop], OW)[0]
    a = np.array(lay)
    a[..., :3] = (a[..., :3].astype(np.float32) * a[..., 3:4] / 255).astype(np.uint8)          # premultiply
    w = cv2.warpPerspective(a, Hf, (OW, OH), flags=cv2.INTER_LINEAR)
    al = w[..., 3:4].astype(np.float32) / 255
    rgb = np.where(al > 0, w[..., :3].astype(np.float32) / np.maximum(al, 1e-6), 0).clip(0, 255)
    can.alpha_composite(Image.fromarray(np.dstack([rgb, w[..., 3:4]]).astype(np.uint8), "RGBA"))


def draw(t, evs, side_px, beat0=None, beat=None):
    can = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    stage_text(can, t)                                     # real time: the camera keeps moving through the freeze
    if frozen(t):                                          # every frame identical through the freeze
        t = FREEZE[0]
    f = F(t)
    lines = all_lines()
    cls_, key = shot_at(t)
    hanger(can, t, f)
    eyes(can, t, f)
    react = None if frozen(t) else bands(t)
    for ln in lines:
        if not (F(ln["first"]) <= f < F(ln["exit"])):
            continue
        for side in ln["sides"]:
            draw_line(can, ln, t, f, side, cls_, key, side_px, react)
    return can
