"""Hit Me With Your Best Shot at the venue: "The Oche" (kinetic-typography spec metadata/specs/02.md, 2026-11-26).
The dartboard (a beating LED heart where the bull should be) appears only on the last chorus (TITLE8, 149.83-163.84,
just right of and below SHOT; the band leader 2026-11-27). Title words THUD in and BLOOM, every "fire away" RESTRIKEs its AWAY on the downbeat,
the third one cracks the heart (constant crack at B(70,0)), every chorus dare leaves a lipstick kiss (K1-K4, the
bridge's notch re-presses them), verse 2 knocks the letters down and slams BACK ON MY FEET up, and on the last "Fire"
the one dart of the song (DART-X, drawn with care) hits dead centre: the heart explodes into red and lime shards.
Phone3 (the only consenting performer) has one moment: the spotlight on the held "away" (2:17).

Revision 2026-11-27 (metadata/specs/02-revision-1127.md): darts D1-D4, board hit reactions, the title-word quiver and
Phone3's 2:33 rim + sparks removed; DART-X, BLOOM, RESTRIKE and the "Smoked colour" board look added.

Every frame is a pure function of t, of the static JSON (annotation, lyrics via lyric_annot, song-map bars, Phone3's
pose) and of fixed seeds. The board's memory (kisses, crack, DART-X) is computed from the times, never carried between
frames. No venue logo, no Benatar wordmark, no gun imagery.

Implementation notes (2026-11-26):
- Re-layout (coordinator, 2026-11-26, after the real-frame QA): the spec's zone R and kiss row (x 1745-2115, y ~400-465)
  sat on the drummer's and the band leader's heads and on the BAND sign in many shots. Now every line is in zone L (left of the
  board) and the four kisses are pressed onto the board's lower rim (they shake with it). One constant offset
  (DX, DY) for the whole song is kept as a parameter (set_layout); every frame is checked against the people boxes
  (people_out/02-Phone3.json "occluders", head = top 22 %) by _derived/check/design02/qa/collide.py.
- Phone3's spotlight is kept off every occluder box (the boxes are never drawn).
- Wind-up freeze starts at 174.0 (coordinator's audio measurement: drums play until ~174.0), not B(88,0) 170.94;
  170.94-174.0 keeps the drum-build behaviour.
- The show has no metadata/lyric_eq: the 14-band reactivity reads zeros (letters steady, guitar level 0.7)."""
import json
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import lyric_fx_triste as T
import lyric_eq as EQ

NUM = "02"
OW, OH, FPS = T.OW, T.OH, T.FPS
DX, DY = 0, 0                                             # the one constant layout shift (see the docstring)


def hx(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------- palette
BACKING = hx("#0E0E0E")
BED_A, BED_B = hx("#202020"), hx("#141414")             # "Smoked colour" (colorist 2026-11-27): odd / even beds
NUMC = hx("#F7F7F2")
NUM_A = 0.45                                              # board numbers (was 0.85)
RED, VENUE, LIMEHOT, LED = hx("#E8202E"), hx("#86BC4D"), hx("#C9F24B"), hx("#FF5A5A")
# the board's rings keep their hues, muted and dark (the heart, the dart and the text keep RED / VENUE / LIMEHOT / LED)
RING_RED, RING_RED_HOT = hx("#5E262B"), hx("#9C3A40")
RING_SHOW, RING_LIME_HOT = hx("#46552F"), hx("#7C9440")
BOARD_FLASH_K = 0.5                                       # slam-in, "Hey!" and final-hit board flashes x 0.5
LIP, CREASE = hx("#D61228"), hx("#6E0012")
WHITE, INK, FLASH, HOLE = hx("#F7F7F2"), hx("#0A0A0A"), (255, 255, 255), hx("#080808")
BED_LIT = (70, 70, 60)

# ---------------------------------------------------------------- geometry (spec, + the layout shift)
R = 158.0
ROWS = {"L": {1: [240], 2: [165, 315], 3: [110, 215, 330]}, "R": {1: [230], 2: [150, 290]}}
# the kisses, pressed onto the board's lower rim: (angle deg, radius / R, rotation), K1..K4 left to right
KISS_RIM = [(135.0, 0.93, -8), (105.0, 0.95, 11), (75.0, 0.95, -15), (45.0, 0.93, 6)]


# Two placements, both fixed in screen space for their shots:
# - "main" (every GoPro1 shot): from the people boxes of every GoPro1 frame (union of head regions, top 22 % of each
#   box): above y ~370 the band's heads leave x 600-1120 free, Phone3's column x 1140-1300 is free down to her head
#   (>= ~440), and right of x 1320 the free band rises to y ~220-260. The board (disc 1.12R = 177) sits over Phone3's
#   column; its top cap reaches into the soft border above the GoPro1 inset (y 86-147), the words stay in the picture.
# - "aleja" (Phone2's vertical phone shot, 28.40-43.50, picture x 873-1683, no boxes; checked by eye): QA found the
#   board on the BAND sign and words straddling the inset edge. Board and words sit inside the picture's top, above the
#   truss sign (BAND wanders x ~920-1400, y ~300-470) and the faces (y >= ~480).
#   QA r2 (2026-11-26): at 28.4-30.0 the sign sits at x ~1240-1683, y >= ~270, so the board at (1500, 186) touched it.
#   Board and words swap sides for this shot: the board top-left (above the guitarist head, left of the sign), the words
#   top-right (above the sign). The board eases from / back to the main placement over ALEJA_EASE at both cuts.
GEOMS = {"main": {"b": (1185, 222), "z": (600, 150, 985, 362), "launch": (610, 352), "floor": 364, "shard": 320},
         "aleja": {"b": (1115, 178), "z": (1305, 30, 1665, 240), "launch": (1660, 240), "floor": 246, "shard": 330}}
ALEJA = (28.40, 43.50)
ALEJA_EASE = 0.25
BOFF = (0.0, 0.0)                                         # the board's ease offset at the Phone2 cuts (drawing only)
GEOM_KEY = "main"


def set_geom(key):
    global GEOM_KEY, BCX, BCY, ZONES, LAUNCH, FLOOR_Y, SHARD_Y0
    g = GEOMS[key]
    GEOM_KEY = key
    BCX, BCY = g["b"][0] + DX, g["b"][1] + DY
    x0, y0, x1, y1 = g["z"]
    ZONES = {"L": (x0 + DX, y0 + DY, x1 + DX, y1 + DY), "R": (x0 + DX, y0 + DY, x1 + DX, y1 + DY)}
    LAUNCH = (g["launch"][0] + DX, g["launch"][1] + DY)  # unused since the 2026-11-27 revision (DART-X flies its own path)
    FLOOR_Y = g["floor"] + DY                             # the knocked-down letters lie here
    SHARD_Y0 = g["shard"] + DY                            # shards fade out below this (nothing reaches the heads)


def geom_for(t):
    return "aleja" if ALEJA[0] <= t < ALEJA[1] else "main"


def board_ease(t):
    """(dx, dy) added to the board's drawn position: it glides between the two placements at the Phone2 cuts."""
    (mx, my), (ax, ay) = GEOMS["main"]["b"], GEOMS["aleja"]["b"]
    for c, (fx, fy), (tx, ty) in ((ALEJA[0], (mx, my), (ax, ay)), (ALEJA[1], (ax, ay), (mx, my))):
        if c <= t < c + ALEJA_EASE:
            u = cl((t - c) / ALEJA_EASE)
            u = u * u * (3 - 2 * u)
            return (fx - tx) * (1 - u), (fy - ty) * (1 - u)
    return 0.0, 0.0


def set_layout(dx, dy):
    """The one constant offset of the whole layout (QA tool)."""
    global DX, DY
    DX, DY = dx, dy
    for k in list(_C):
        if k in ("ev", "by", "pulses") or (isinstance(k, tuple) and k[0] in ("lines", "thuds")):
            _C.pop(k, None)
    set_geom(GEOM_KEY)


_C = {}
set_layout(DX, DY)
NUMS = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]
M = 70                                                    # board layer margin (shake, slam-in, dart tails)
LS = int(2 * 1.12 * R + 2 * M)                            # board layer size
LC = LS / 2.0                                             # board centre inside its layer

# ---------------------------------------------------------------- section times
BOARD_ON, END = 5.39, 180.0
CHASE1 = (5.39, 19.57)                                    # one segment per beat
SOLO = (80.62, 108.88)                                    # per eighth, guitar-reactive
BREAKDOWN = (125.85, 133.33)                              # heavy thuds
BREAK = (157.85, 163.51)                                  # per eighth
BUILD = (163.51, 174.0)                                   # heart every beat, crack brightens, chase per sixteenth
FREEZE = (174.0, 177.25)                                  # QA 3 measured: drums out at ~174.0 (spec said 170.94)
# Re-time 2026-11-26 (corrected lyrics): the last sung "fire away" is 151.24; nothing is sung after it. D4 on that
# "Fire" explodes the heart; 152-177 is aftermath only (shards settle, the board smoulders, the "Hey!" shout is one small
# board flash, the drum build lights segments, the band's final hit gets one board-wide flash before the fade-out).
EXPLODE = 151.24
STROBE_END = 151.24 + 1.88                                # the segments strobe for one bar after the explosion
HEY = 154.86
FINAL_HIT = 177.25
SHOT_CUTS = (28.40, 43.50, 73.633, 96.167, 126.30, 148.967)
# Phone3 has one moment (revision 2026-11-27: the 2:33 rim + sparks are gone): a soft SPOTLIGHT on the held "away"
# (136.63-138.67: a warm white/lime shaft from above to an ellipse at her feet, a halo behind her head, drifting dust;
# no rim, no sparks). Nothing else on her.
SPOT = (136.63, 138.67)
WARM = (255, 246, 222)

# Board only on TITLE8 (the band leader 2026-11-27: "draw the dart board and kisses ... just to the right below of the word SHOT.
# Get rid of the constant dartboard"; kinetic-typography spec in metadata/specs/02-revision-1127.md section 6). The
# all-song board and the burned GoPro1 copy are gone; the board is drawn flat, on every camera, at 0.60 scale just
# right of and below SHOT (TITLE8, lands 149.76): in 2 frames after SHOT, the kisses press in on the next eighths,
# DART-X + explosion as before (scaled), it leaves over 10 frames at the drum build (163.51), before Phone3 walks left.
BS = 0.60                                                 # board scale: R 95, disc 1.12R = 106 px
LATE_C = (1095.0, 430.0)                                  # board centre (disc x 989-1201, y 324-536)
LATE_FROM = (1065.0, 410.0)                               # entrance: slides out of SHOT to LATE_C (ease-out)
LATE_ON_T = 149.76                                        # TITLE8 SHOT lands; the board starts 2 frames later
LATE_IN = {0: (0.55, 0.35, 4.0), 1: (0.85, 0.70, 3.0), 2: (1.08, 1.0, 2.0), 3: (1.02, 1.0, 1.0)}  # scale, alpha, blur
LATE_OFF_T = 163.51                                       # exit: the drum build
LATE_OFF_N = 10                                           # alpha 1 -> 0, scale 1 -> 0.85, blur 0 -> 6 over 10 frames
LATE_SHARD_Y0 = 520                                       # shards / the falling dart fade below this
PHONE3_ZONE = (1150, 480)                                  # no shard right of x 1150 below y 480 (Phone3's head)

# Burned board: removed 2026-11-27 (show.json "burned" no longer lists 02; the burned file is kept, unused). The shot
# list below is no longer used by draw(). Shots (render time = song time) are read at
# import from the with-lyrics render sidecar, falling back to the no-lyrics one (as lyric_fx_12 does); without a
# sidecar every shot keeps the flat board.
SIDECARS = [os.path.join(T.W_, "_derived", "ReviewCine", "02-Hit Me With Your Best Shot.mp4.json"),
            os.path.join(T.W_, "_derived", "ReviewCine-nolyrics", "02-Hit Me With Your Best Shot.mp4.json")]


def _load_shots():
    """[(render start, source)] in order."""
    for p in SIDECARS:
        if os.path.exists(p):
            sh = json.load(open(p, encoding="utf-8"))["shots"]
            return [(float(s["render_time_start"]), s.get("source", "")) for s in sh]
    return []


SHOTS = _load_shots()



def cl(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def mix(a, b, k):
    k = cl(k)
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def F(t):
    return int(round(t * FPS))


def frames_since(t, ts):
    return F(t) - F(ts)


def shot_source(t):
    """The source camera of the shot on screen at t ('' without shot data)."""
    src = ""
    for t0, s in SHOTS:
        if F(t) >= F(t0):
            src = s
    return src


# ---------------------------------------------------------------- bar grid  B(i, q)
def _grid():
    if "q" not in _C:
        bars = json.load(open(os.path.join(T.W_, "metadata", "song_map", NUM + ".json"), encoding="utf-8"))["bars"]
        q = []
        for a, b in zip(bars, bars[1:]):
            q += [a + (b - a) * k / 4 for k in range(4)]
        q.append(bars[-1])
        d = bars[-1] - bars[-2]
        q += [bars[-1] + d * k / 4 for k in range(1, 9)]  # past the last bar: continue at its length
        _C["q"], _C["bars"] = np.array(q), np.array(list(bars) + [bars[-1] + d, bars[-1] + 2 * d])
    return _C["q"]


def Bq(i, q=0):
    _grid()
    b = _C["bars"]
    return float(b[i] + q * (b[i + 1] - b[i]) / 4)


def qpos(t):
    g = _grid()
    i = int(np.clip(np.searchsorted(g, t, side="right") - 1, 0, len(g) - 2))
    return i + (t - g[i]) / (g[i + 1] - g[i])


def qlen(t):
    g = _grid()
    i = int(np.clip(np.searchsorted(g, t, side="right") - 1, 0, len(g) - 2))
    return float(g[i + 1] - g[i])


def last_q(t):
    g = _grid()
    i = int(np.clip(np.searchsorted(g, t, side="right") - 1, 0, len(g) - 2))
    return float(g[i])


def last_bar(t):
    _grid()
    b = _C["bars"]
    i = int(np.clip(np.searchsorted(b, t, side="right") - 1, 0, len(b) - 2))
    return float(b[i]), float(b[i + 1] - b[i])


def eighths_after(t0, n):
    """The first n eighth-note grid times strictly after t0."""
    g = _grid()
    out = []
    for a, b in zip(g, g[1:]):
        for v in (a, (a + b) / 2):
            if v > t0 + 1e-3:
                out.append(float(v))
                if len(out) == n:
                    return out
    return out


# ---------------------------------------------------------------- audio (shared 14 bands; zeros without lyric_eq)
def frozen(t):
    return FREEZE[0] <= t < FREEZE[1]


def bands(t):
    return EQ.at(NUM, t)[0]


def react(t):
    """Letter reactivity (0..1); 0 in the wind-up freeze."""
    if frozen(t):
        return 0.0
    return float(np.mean(bands(t)))


def kick(t):
    return 0.0 if frozen(t) else float(bands(t)[0])


def guitar(t):
    b = bands(t)
    return 0.7 if not np.any(b) else float(np.mean(b[6:10]))


def vocal(t):
    return float(EQ.at(NUM, t)[1])


# ---------------------------------------------------------------- events (the annotation, via lyric_annot)
def norm(w):
    return T._n(w)


def all_events():
    if "ev" not in _C:
        import lyric_annot as LA
        ev = LA.holds(LA.events(NUM), 0.5)
        _C["ev"] = [e for e in ev if not (e.get("cfg") or {}).get("board")]
        _C["by"] = {e["cfg"]["id"]: e for e in _C["ev"] if (e.get("cfg") or {}).get("id")}
    key = ("lines", GEOM_KEY)                             # laid out per placement
    if key not in _C:
        lines = [x for x in (build_line(e) for e in _C["ev"]) if x]
        cap_exits(lines)
        _C[key] = lines
    return _C[key]


def word_time(e, w, after=-1e9):
    nw = norm(w)
    for ww, ts in e["words"]:
        if norm(ww) == nw and ts >= after - 1e-6:
            return float(ts)
    return None


def font_for(kind, size):
    k = ("font", kind, int(round(size)))
    if k not in _C:
        if kind in ("lead", "leadlime"):
            f = ImageFont.truetype(os.path.join(T.FONTS, "bahnschrift.ttf"), int(round(size)))
            try:
                f.set_variation_by_name("SemiBold Condensed")
            except Exception:
                pass
        else:
            f = ImageFont.truetype(os.path.join(T.FONTS, "impact.ttf"), int(round(size)))
        _C[k] = f
    return _C[k]


SIZES = {"lead": 58, "leadlime": 58, "feat": 120, "title": 150, "fin": 172, "lip": 120, "lime": 150}


def build_line(e):
    """Resolve the cfg rows to positioned tokens with their landing times (matched by text in the event's words)."""
    c = e.get("cfg") or {}
    rows = c.get("rows") or []
    if not rows:
        return None
    toks = []
    built = []
    for r in rows:
        z = r["z"]
        x0, y0, x1, y1 = ZONES[z]
        items = []
        prev = -1e9
        for tk in r["t"]:
            if isinstance(tk, str):
                tk = {"s": tk}
            src = _C["by"].get(tk["ev"]) if tk.get("ev") else e
            w0 = tk.get("w") or tk["s"].split()[0]
            ts = word_time(src, w0, prev if src is e else -1e9) if src else None
            if ts is None:
                ts = word_time(src, w0) if src else None
            if ts is None:
                continue
            prev = ts
            kind = tk.get("k", r.get("k", "feat"))
            size = tk.get("px", r.get("px", SIZES.get(kind, 120)))
            items.append({"s": tk["s"], "ts": ts, "kind": kind, "size": float(size), "fx": tk.get("fx"),
                          "track": float(tk.get("track", 0.0)), "row_z": z})
        if items:
            built.append((z, items))

    def width(items, k):
        tot = 0.0
        for j, it in enumerate(items):
            f = font_for(it["kind"], it["size"] * k)
            tot += f.getlength(it["s"]) + it["track"] * it["size"] * k * max(0, len(it["s"]) - 1)
            if j:
                tot += f.getlength(" ")
        return tot

    def fit_w(items, wmax):                               # every word fitted to its zone width - 20
        k = min(1.0, wmax / max(1.0, width(items, 1.0)))
        for _ in range(3):
            if width(items, k) > wmax:
                k *= wmax / width(items, k)
        for it in items:
            it["size"] *= k

    def row_h(items):                                     # cap height + a small gap
        return max((0.62 if it["kind"] in ("lead", "leadlime") else 0.80) * it["size"] for it in items) +             0.16 * max(it["size"] for it in items)
    for z in sorted({z for z, _ in built}):
        x0, y0, x1, y1 = ZONES[z]
        zr = [items for zz, items in built if zz == z]
        for items in zr:
            fit_w(items, x1 - x0 - 20)
        tot = sum(row_h(items) for items in zr)
        if tot > (y1 - y0):                               # and the stack fitted to the zone height
            k = (y1 - y0) / tot
            for items in zr:
                for it in items:
                    it["size"] *= k
            tot = sum(row_h(items) for items in zr)
        y = y0 if c.get("valign") == "top" else (y0 + y1) / 2 - tot / 2
        for items in zr:
            h = row_h(items)
            cy = y + h / 2
            y += h
            x = (x0 + x1) / 2 - width(items, 1.0) / 2
            for j, it in enumerate(items):
                f = font_for(it["kind"], it["size"])
                if j:
                    x += f.getlength(" ")
                wd = f.getlength(it["s"]) + it["track"] * it["size"] * max(0, len(it["s"]) - 1)
                it["cx"], it["cy"], it["w"] = x + wd / 2, float(cy), wd
                x += wd
                toks.append(it)
    if not toks:
        return None
    n = 0
    for tk in toks:                                       # the knocked-down letters fall in reading order
        if tk.get("fx") == "fall":
            tk["fall_order"] = n
            n += len(tk["s"])
    return {"e": e, "cfg": c, "id": c.get("id"), "block": c.get("block", "SLAM"), "toks": toks,
            "zones": sorted({t_["row_z"] for t_ in toks}), "first": min(t_["ts"] for t_ in toks),
            "exit": float(e.get("exit") or e["end"])}


def cap_exits(lines):
    """Exit: the table's hard cut, capped 1 frame before the next event in the same zone."""
    for ln in lines:
        if ln["cfg"].get("nocap"):
            continue
        for o in lines:
            if o is ln or o["first"] <= ln["first"] or o["cfg"].get("nocap_follow"):
                continue
            for z in set(o["zones"]) & set(ln["zones"]):
                fz = min(tk["ts"] for tk in o["toks"] if tk["row_z"] == z)
                if ln["first"] < fz < ln["exit"]:
                    ln["exit"] = min(ln["exit"], fz - 1.0 / FPS)


# ---------------------------------------------------------------- word sprites: Impact skewed, stroke, glow, shadow
SKEW = -0.12


def style_of(kind):
    """(font kind, fill, stroke, stroke width, glow colour)."""
    if kind in ("lead",):
        return WHITE, INK, 3
    if kind == "leadlime":
        return VENUE, INK, 3
    if kind == "lime":
        return VENUE, INK, 5
    if kind == "lip":
        return LIP, WHITE, 4
    return WHITE, RED, 6


def word_sprite(text, kind, size):
    """(sprite with shadow + glow + text, white silhouette, the sprite's text alpha). Centred on the text centre."""
    key = ("spr", text, kind, int(round(size * 4)))
    if key in _C:
        return _C[key]
    f = font_for(kind, size)
    fill, stroke, sw = style_of(kind)
    pad = int(0.45 * size) + 34
    w = int(f.getlength(text)) + 2 * pad
    h = int(1.3 * size) + 2 * pad
    txt = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(txt).text((w / 2, h / 2), text, font=f, fill=fill + (255,), stroke_width=sw,
                             stroke_fill=stroke + (255,), anchor="mm")
    txt = txt.transform(txt.size, Image.AFFINE, (1, SKEW, -SKEW * h / 2, 0, 1, 0), Image.BICUBIC)
    a = txt.getchannel("A")
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.70)))
    out.alpha_composite(sh, (8, 8))
    gl = Image.new("RGBA", (w, h), stroke + (0,))
    gl.putalpha(a.filter(ImageFilter.GaussianBlur(20)).point(lambda v: int(min(255, v * 0.45 * 1.8))))
    out.alpha_composite(gl)
    out.alpha_composite(txt)
    wh = Image.new("RGBA", (w, h), FLASH + (0,))
    wh.putalpha(a)
    _C[key] = (out, wh, a)
    _C[("glow",) + key[1:]] = gl                          # its own glow layer (stroke colour, blur 20): BLOOM
    return _C[key]


def word_glow(text, kind, size):
    word_sprite(text, kind, size)
    return _C[("glow", text, kind, int(round(size * 4)))]


def xform(spr, scale=1.0, rot=0.0, alpha=1.0):
    if abs(scale - 1.0) > 1e-3:
        spr = spr.resize((max(1, int(spr.width * scale)), max(1, int(spr.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.05:
        spr = spr.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        spr = spr.copy()
        spr.putalpha(spr.getchannel("A").point(lambda v: int(v * max(0.0, alpha))))
    return spr


def put(can, spr, cx, cy):
    can.alpha_composite(spr, (int(round(cx - spr.width / 2)), int(round(cy - spr.height / 2))))


def draw_word(can, text, kind, size, cx, cy, scale=1.0, rot=0.0, alpha=1.0, flash=0.0):
    if alpha <= 0.01:
        return
    spr, wh, _ = word_sprite(text, kind, size)
    put(can, xform(spr, scale, rot, alpha), cx, cy)
    if flash > 0.01:
        put(can, xform(wh, scale, rot, flash * alpha), cx, cy)


def letter_xs(text, kind, size, cx, track=0.0, extra=None):
    """Centre x of each letter (Impact kerning kept by prefix lengths), the word centred on cx."""
    f = font_for(kind, size)
    gap = track * size
    tot = f.getlength(text) + gap * (len(text) - 1)
    x0 = cx - tot / 2
    out = []
    for i, ch in enumerate(text):
        a = f.getlength(text[:i]) + gap * i
        out.append(x0 + a + f.getlength(ch) / 2)
    return out


# ---------------------------------------------------------------- entries
def slam_state(fr):
    """SLAM: scale 1.25 -> 0.94 -> 1.0 over frames 0-2, a 60% white flash decaying over 3 frames."""
    sc = 1.25 if fr <= 0 else (0.94 if fr == 1 else 1.0)
    fl = {0: 0.6, 1: 0.4, 2: 0.2}.get(fr, 0.0)
    return sc, fl


def lead_state(fr):
    return (1.06 if fr <= 0 else (1.03 if fr == 1 else 1.0)), 0.0


def thud_state(t, ts):
    """THUD: (visible, scale, alpha, dy, flash) -- a 3-frame flight before the word, landing on its start frame."""
    fr = frames_since(t, ts)
    if fr < -3:
        return False, 1, 0, 0, 0
    if fr < 0:
        u = (fr + 3) / 3.0
        return True, 1.9 + (1.0 - 1.9) * u, 0.5 + 0.5 * u, 40 * (1 - u), 0.0
    sc = 1.06 if fr == 0 else (0.98 if fr == 1 else 1.0)
    return True, sc, 1.0, 0.0, {0: 0.6, 1: 0.4, 2: 0.2}.get(fr, 0.0)


def in_breakdown(ts):
    return BREAKDOWN[0] <= ts < BREAKDOWN[1]


BLOOM_K = (0.9, 0.7, 0.5, 0.35, 0.2, 0.1)                # frames 0-5 after a feature word lands
BLOOM_BREAK_N = 9                                         # breakdown words: 9 frames, 0.9 -> 0 linear


def bloom_k(fr, breakdown=False):
    """BLOOM: opacity of the extra copy of the word's own glow layer, fr frames after it landed (0 = none)."""
    if fr < 0:
        return 0.0
    if breakdown:
        return 0.9 * (1 - fr / float(BLOOM_BREAK_N)) if fr < BLOOM_BREAK_N else 0.0
    return BLOOM_K[fr] if fr < len(BLOOM_K) else 0.0


def draw_bloom(can, text, kind, size, cx, cy, scale, k):
    if k <= 0.01:
        return
    put(can, xform(word_glow(text, kind, size), scale, 0, k), cx, cy)


RESTRIKE_SC = {0: 1.06, 1: 0.98, 2: 1.0}
RESTRIKE_FL = {0: 0.6, 1: 0.4, 2: 0.2}


# ---------------------------------------------------------------- the text of every line
def draw_line(can, ln, t):
    if t >= ln["exit"] or t < ln["first"] - 4 / FPS:
        return
    c = ln["cfg"]
    blk = ln["block"]
    fx = c.get("fx")
    for tk in ln["toks"]:
        ts, kind, size, cx, cy, s = tk["ts"], tk["kind"], tk["size"], tk["cx"], tk["cy"], tk["s"]
        tfx = tk.get("fx")
        fr = frames_since(t, ts)
        aud = 1.0 + 0.05 * react(t)
        lead = kind in ("lead", "leadlime")
        if blk == "THUD" and not lead:
            vis, sc, al, dy, fl = thud_state(t, ts)
            if not vis:
                continue
            bk = bloom_k(fr, in_breakdown(ts))            # BLOOM on the landing (replaces the quiver and the shake)
            rs = c.get("restrike")
            if rs is not None and norm(s) == "away" and frames_since(rs, ts) >= 3:
                frr = frames_since(t, rs)                 # RESTRIKE: AWAY re-hits on the downbeat (the old dart time)
                if 0 <= frr <= 2:
                    sc *= RESTRIKE_SC[frr]
                    fl = max(fl, RESTRIKE_FL[frr])
                bk = max(bk, bloom_k(frr))
            draw_bloom(can, s, kind, size, cx, cy + dy, sc * aud, bk * al)
            draw_word(can, s, kind, size, cx, cy + dy, sc * aud, 0.0, al, fl)
            continue
        if fr < 0:
            continue
        sc, fl = lead_state(fr) if lead else slam_state(fr)
        if tfx == "slamup" or tfx == "slamup_show":     # BACK / FEET slam UP from 0.5 size below, overshoot -0.08
            dy = {0: 0.5, 1: -0.08}.get(fr, 0.0) * size
            draw_word(can, s, kind, size, cx, cy + dy, sc * aud, 0, 1, fl)
            continue
        if tfx == "noover":                              # VAIN: no overshoot, drops to 35% after 2 frames
            draw_word(can, s, kind, size, cx, cy, aud, 0, 1.0 if fr < 2 else 0.35, fl)
            continue
        if tfx == "shrug":
            t0, deg = c["shrug"]
            u = cl((t - t0) / 0.4)
            draw_word(can, s, kind, size, cx, cy, sc * aud, deg * math.sin(math.pi * u), 1, fl)
            continue
        if tfx == "dip":                                 # DOWN dips 0.15 size
            u = cl((t - ts - 2 / FPS) / 0.25)
            draw_word(can, s, kind, size, cx, cy + 0.15 * size * (1 - (1 - u) ** 3), sc * aud, 0, 1, fl)
            continue
        if tfx == "shrink":                              # CARE shrinks 0.15 through its time
            u = cl((t - ts) / max(0.05, c["shrink_to"] - ts))
            draw_word(can, s, kind, size, cx, cy, sc * aud * (1 - 0.15 * u), 0, 1, fl)
            continue
        if tfx == "track":                               # HISTORY: tracking grows through its time
            u = cl((t - ts) / max(0.05, c["track_to"] - ts))
            tr = c["track_max"] * u
            for ch, x in zip(s, letter_xs(s, kind, size, cx, tr)):
                draw_word(can, ch, kind, size, x, cy, sc * aud, 0, 1, fl)
            continue
        if tfx == "jab":
            jab(can, s, kind, size, cx, cy, t, ts, sc * aud, fl)
            continue
        if tfx == "fall":
            fall(can, s, kind, size, cx, cy, t, c["fall"], sc * aud, fl, tk)
            continue
        if tfx == "lipstick":
            lipstick(can, s, kind, size, cx, cy, t, ts, sc * aud, fl, c)
            continue
        draw_word(can, s, kind, size, cx, cy, sc * aud, 0, 1, fl)
        if tfx == "quotes":
            quotes(can, tk, t, c["quotes"])
        if tfx == "slash":
            slash(can, tk, t, c["slash"])


def jab(can, s, kind, size, cx, cy, t, ts, sc, fl):
    """DUKES: from its landing, letters alternate +-0.08 em sideways on the next 3 eighths (2 frames out, 3 back)."""
    off = 0.0
    for e8 in eighths_after(ts, 3):
        fr = frames_since(t, e8)
        if 0 <= fr < 2:
            off = (fr + 1) / 2.0
        elif 2 <= fr < 5:
            off = 1 - (fr - 1) / 3.0
    for i, (ch, x) in enumerate(zip(s, letter_xs(s, kind, size, cx))):
        dx = (1 if i % 2 == 0 else -1) * 0.08 * size * off
        draw_word(can, ch, kind, size, x + dx, cy, sc, 0, 1, fl)


def fall(can, s, kind, size, cx, cy, t, t_fall, sc, fl, tk):
    """KNOCK ME / DOWN: from t_fall each letter falls in turn (1 frame apart): dy = 0.55 size (tau/0.35)^2, a seeded
    rotation of 12-35 degrees; they land on FLOOR_Y, bounce once (-0.06 size) and lie crooked."""
    order = tk["fall_order"]
    for i, (ch, x) in enumerate(zip(s, letter_xs(s, kind, size, cx))):
        k = order + i
        rnd = random.Random(1000 + k)
        rot_f = rnd.choice([-1, 1]) * rnd.uniform(12, 35)
        t0 = t_fall + k / FPS
        tau = t - t0
        if tau <= 0:
            draw_word(can, ch, kind, size, x, cy, sc if t < t_fall else 1.0, 0, 1, fl if t < t_fall else 0)
            continue
        y_land = FLOOR_Y - 0.42 * size
        d_land = max(0.0, y_land - cy)
        tau_land = 0.35 * math.sqrt(d_land / (0.55 * size)) if d_land > 0 else 0.0
        if tau < tau_land:
            y = cy + 0.55 * size * (tau / 0.35) ** 2
        else:
            b = tau - tau_land                            # one bounce: up 0.06 size and back over 0.16 s
            y = y_land - 0.06 * size * math.sin(math.pi * cl(b / 0.16))
        rot = rot_f * cl(tau / max(0.35, tau_land))
        draw_word(can, ch, kind, size, x, y, 1.0, rot, 1, 0)


def lipstick(can, s, kind, size, cx, cy, t, ts, sc, fl, c):
    """LIPSTICK in lipstick red with a white stroke; a white specular band (0.25 em, 20 degrees, 70%) masked to the
    letters sweeps left to right from its time over 0.4 s."""
    spr, wh, a = word_sprite(s, kind, size)
    t0 = c.get("sweep", ts)
    u = (t - t0) / 0.4
    if 0 <= u <= 1:
        spr = spr.copy()
        band = Image.new("L", spr.size, 0)
        d = ImageDraw.Draw(band)
        wpx = 0.25 * size
        f = font_for(kind, size)
        tw = f.getlength(s)
        xc = spr.width / 2 - tw / 2 - wpx + (tw + 2 * wpx) * u
        k = math.tan(math.radians(20))
        hgt = spr.height
        d.polygon([(xc - wpx / 2 + k * hgt / 2, 0), (xc + wpx / 2 + k * hgt / 2, 0),
                   (xc + wpx / 2 - k * hgt / 2, hgt), (xc - wpx / 2 - k * hgt / 2, hgt)], fill=int(255 * 0.7))
        from PIL import ImageChops
        m = ImageChops.multiply(band, a)
        wl = Image.new("RGBA", spr.size, FLASH + (0,))
        wl.putalpha(m)
        spr.alpha_composite(wl)
    put(can, xform(spr, sc), cx, cy)
    if fl > 0.01:
        put(can, xform(wh, sc, 0, fl), cx, cy)


def quotes(can, tk, t, t_q):
    """Venue quote marks slam around the word at t_q."""
    fr = frames_since(t, t_q)
    if fr < 0:
        return
    sc, fl = slam_state(fr)
    size = tk["size"]
    for ch, x in (("“", tk["cx"] - tk["w"] / 2 - 0.22 * size), ("”", tk["cx"] + tk["w"] / 2 + 0.22 * size)):
        draw_word(can, ch, "lime", size, x, tk["cy"] - 0.12 * size, sc, 0, 1, fl)


def slash(can, tk, t, t_s):
    """A red slash strikes the word for 3 frames."""
    fr = frames_since(t, t_s)
    if not 0 <= fr < 3:
        return
    d = ImageDraw.Draw(can)
    w, s = tk["w"], tk["size"]
    a = int(255 * (1.0 - 0.25 * fr))
    p0 = (tk["cx"] - 0.62 * w, tk["cy"] + 0.30 * s)
    p1 = (tk["cx"] + 0.62 * w, tk["cy"] - 0.30 * s)
    d.line([p0, p1], fill=FLASH + (a,), width=16)
    d.line([p0, p1], fill=RED + (a,), width=11)


# ---------------------------------------------------------------- the board
def heart_pts(cx, cy, r, n=90):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((cx + x * r / 16, cy - y * r / 16 - r * .1))
    return pts


RINGS = [(1.0, "c"), (0.93, "s"), (0.62, "c"), (0.56, "s")]


def seg_cols(i, lit=0.0, white=0.0, beds=False):
    """Colours of segment i's rings (double, outer bed, treble, inner bed)."""
    col = RING_SHOW if i % 2 else RING_RED
    hot = RING_LIME_HOT if i % 2 else RING_RED_HOT
    bed = BED_A if i % 2 else BED_B
    out = []
    for ro, kind in RINGS:
        if kind == "c":
            c_ = mix(col, hot, lit)
        else:
            c_ = mix(bed, BED_LIT, lit if beds else 0.0)
        out.append(mix(c_, FLASH, white))
    return out


def board_static():
    if "board" in _C:
        return _C["board"]
    L = Image.new("RGBA", (LS, LS), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    rb = 1.12 * R
    d.ellipse([LC - rb, LC - rb, LC + rb, LC + rb], fill=BACKING + (224,))
    for i in range(20):
        a0, a1 = -99 + i * 18, -81 + i * 18
        for (ro, _), c_ in zip(RINGS, seg_cols(i)):
            d.pieslice([LC - R * ro, LC - R * ro, LC + R * ro, LC + R * ro], a0, a1, fill=c_ + (255,))
    W_ = Image.new("RGBA", (LS, LS), (0, 0, 0, 0))     # wires drawn again over lit segments
    dw = ImageDraw.Draw(W_)
    for ro in (0.93, 0.62, 0.56):
        dw.ellipse([LC - R * ro, LC - R * ro, LC + R * ro, LC + R * ro], outline=(0, 0, 0, 255), width=3)
    L.alpha_composite(W_)
    N = Image.new("RGBA", (LS, LS), (0, 0, 0, 0))
    dn = ImageDraw.Draw(N)
    nf = ImageFont.truetype(os.path.join(T.FONTS, "bahnschrift.ttf"), 19)
    for i, n in enumerate(NUMS):
        a = math.radians(-90 + i * 18)
        dn.text((LC + math.cos(a) * R * 1.06, LC + math.sin(a) * R * 1.06), str(n), font=nf,
                fill=NUMC + (int(255 * NUM_A),), anchor="mm")
    _C["board"], _C["wires"], _C["nums"], _C["nfont"] = L, W_, N, nf
    return L


def seg_of_angle(deg):
    return int(((deg + 99) % 360) // 18)


def by_id(i):
    for ln in all_events():
        if ln["id"] == i:
            return ln
    return None


def streak(d, a, b, col, w, alpha=1.0):
    for k in range(12):
        u = k / 12
        x = a[0] + (b[0] - a[0]) * u
        y = a[1] + (b[1] - a[1]) * u
        d.line([(x, y), (x + (b[0] - a[0]) / 12, y + (b[1] - a[1]) / 12)], fill=col + (int(255 * u * alpha),), width=w)


# ---------------------------------------------------------------- what is lit on the board at t
def lit_state(t):
    """{seg: (lit 0..1, white 0..1, beds)}. The board no longer reacts to words or darts (revision 2026-11-27): only
    the chases, the explosion strobe and the final hit light it."""
    lit = {}

    def on(i, v, w=0.0, beds=False):
        a = lit.get(i, (0.0, 0.0, False))
        lit[i] = (max(a[0], v), max(a[1], w), a[2] or beds)
    if EXPLODE <= t < STROBE_END:                         # one bar of strobe on eighths: red rings, then lime rings
        n = int((t - EXPLODE) / (qlen(t) / 2))
        for i in range(20):
            if i % 2 == n % 2:
                on(i, 1.0)
        return lit
    if t >= FINAL_HIT:                                     # the band's final hit: one board-wide flash
        fr = frames_since(t, FINAL_HIT)
        k = math.exp(-(t - FINAL_HIT) / 0.35)
        for i in range(20):
            on(i, k, 1.0 if fr < 2 else 0.0, True)
        return lit
    chase = None
    if CHASE1[0] <= t < CHASE1[1]:
        chase = (CHASE1[0], 1, 1.0)
    elif SOLO[0] <= t < SOLO[1]:
        chase = (SOLO[0], 2, max(0.4, guitar(t)))
    elif BREAK[0] <= t < BREAK[1]:
        chase = (BREAK[0], 2, max(0.4, guitar(t)))
    elif BUILD[0] <= t < BUILD[1]:
        chase = (BUILD[0], 4, max(0.4, guitar(t)))
    if chase:
        step = int(math.floor((qpos(t) - qpos(chase[0])) * chase[1] + 1e-6))
        on(step % 20, chase[2])
    return lit


def heart_scale(t):
    if frozen(t):
        return 1.0
    if BUILD[0] <= t < BUILD[1]:                           # the drum build: the heart beats every beat
        t0 = last_q(t)
        e = qlen(t) / 2
    else:
        t0, bl = last_bar(t)
        e = bl / 8
    x = t - t0
    s = 1 + 0.10 * math.exp(-x / 0.12) + (0.05 * math.exp(-(x - e) / 0.12) if x >= e else 0.0)
    for tp in extra_pulses():                              # HEARTS: a double beat, then a triple beat
        if 0 <= t - tp < 0.6:
            s += 0.10 * math.exp(-(t - tp) / 0.12)
    return s + 0.04 * kick(t)


def extra_pulses():
    if "pulses" not in _C:
        out = []
        for ln in all_events():
            n = ln["cfg"].get("heart_beats")
            if not n:
                continue
            ts = next((tk["ts"] for tk in ln["toks"] if norm(tk["s"]) == "hearts"), None)
            if ts is None:
                continue
            e8 = qlen(ts) / 2
            out += [ts + j * e8 for j in range(n)]
        _C["pulses"] = out
    return _C["pulses"]


def heart_outline_on(t):
    for ln in all_events():
        if ln["cfg"].get("heart_beats") == 2:
            ts = next((tk["ts"] for tk in ln["toks"] if norm(tk["s"]) == "hearts"), None)
            if ts is not None and 0 <= frames_since(t, ts) < 3:
                return True
    return False


CRACK_PTS = None


def crack_pts():
    """A 5-vertex zigzag across the heart from a constant point on its rim (board-local, unscaled heart)."""
    global CRACK_PTS
    if CRACK_PTS is None:
        p0 = (LC + 0.27 * R * math.cos(math.radians(-50.0)), LC + 0.27 * R * math.sin(math.radians(-50.0)))
        a = math.radians(-50 + 180 + 12)
        p4 = (LC + 0.24 * R * math.cos(a), LC + 0.24 * R * math.sin(a))
        dx_, dy_ = p4[0] - p0[0], p4[1] - p0[1]
        ln = math.hypot(dx_, dy_)
        nx, ny = -dy_ / ln, dx_ / ln
        pts = [p0]
        for u, o in ((0.25, 0.06), (0.5, -0.07), (0.75, 0.05)):
            pts.append((p0[0] + dx_ * u + nx * o * R, p0[1] + dy_ * u + ny * o * R))
        pts.append(p4)
        CRACK_PTS = pts
    return CRACK_PTS


def board_layer(t):
    L = board_static().copy()
    d = ImageDraw.Draw(L)
    lit = lit_state(t)
    for i, (lv, wv, beds) in lit.items():
        if lv <= 0.01 and wv <= 0.01:
            continue
        a0, a1 = -99 + i * 18, -81 + i * 18
        for (ro, kind), c_ in zip(RINGS, seg_cols(i, lv, wv, beds)):
            d.pieslice([LC - R * ro, LC - R * ro, LC + R * ro, LC + R * ro], a0, a1, fill=c_ + (255,))
    if lit:
        L.alpha_composite(_C["wires"])
    L.alpha_composite(_C["nums"])
    # the heart (the bull)
    if t < EXPLODE:
        s = heart_scale(t)
        fill = mix(RED, LED, (s - 1.0) / 0.15)
        fr4 = frames_since(t, crack_t())                  # the heart cracks on FIRE3's downbeat (no dart, no shake)
        fa = 1.0
        if fr4 == 1:
            fa = 0.70                                     # the fill flickers 100 -> 70 -> 100 % on the crack
        d.polygon(heart_pts(LC, LC, R * .28 * s), fill=VENUE + (255,))
        if fa < 1:
            d.polygon(heart_pts(LC, LC, R * .22 * s), fill=mix(BACKING, fill, fa) + (255,))
        else:
            d.polygon(heart_pts(LC, LC, R * .22 * s), fill=fill + (255,))
        if heart_outline_on(t):
            d.line(heart_pts(LC, LC, R * .30 * s) + [heart_pts(LC, LC, R * .30 * s)[0]], fill=FLASH + (255,), width=3)
        if fr4 >= 0:
            crack(L, t, fr4, s)
    else:
        tau = t - EXPLODE
        hp = heart_pts(LC, LC, R * .28)
        d.polygon(hp, fill=HOLE + (255,))
        if tau < 0.6:
            rim = mix(LED, CREASE, tau / 0.6)
            ember = 0.0
        else:                                              # it smoulders: the rim breathes with each bar
            t0, bl = last_bar(t)
            ember = 0.30 + 0.35 * math.exp(-(t - t0) / 0.5)
            if t >= FINAL_HIT:
                ember = max(ember, math.exp(-(t - FINAL_HIT) / 0.4))
            rim = mix(CREASE, LED, ember)
        if ember > 0:
            em = Image.new("RGBA", L.size, LED + (0,))
            m = Image.new("L", L.size, 0)
            ImageDraw.Draw(m).line(hp + [hp[0]], fill=int(255 * ember), width=10)
            em.putalpha(m.filter(ImageFilter.GaussianBlur(6)))
            L.alpha_composite(em)
        d.line(hp + [hp[0]], fill=rim + (255,), width=4)
    kisses(L, t)                                          # lipstick on the board's lower rim
    return L


def crack_t():
    """CRACK_T = Bq(70, 0) (137.11, FIRE3's downbeat): constant, no dart."""
    if "crack_t" not in _C:
        _C["crack_t"] = Bq(70, 0)
    return _C["crack_t"]


def crack(L, t, fr, s):
    """Drawn over 3 frames from its rim point; afterwards it glows with each heartbeat (brighter per beat in the build)."""
    pts = crack_pts()
    n = len(pts) - 1
    m = n if fr >= 2 else (1 if fr == 0 else 3)
    seg = pts[:m + 1]
    lay = Image.new("RGBA", L.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    g = cl((s - 1.0) / 0.15)
    if BUILD[0] <= t < BUILD[1]:
        g = cl(0.4 + g)
    d.line(seg, fill=LIMEHOT + (255,), width=3, joint="curve")
    d.line(seg, fill=FLASH + (255,), width=1)
    gl = Image.new("RGBA", L.size, LIMEHOT + (0,))
    gl.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(min(255, v * (0.6 + 1.6 * g)))))
    L.alpha_composite(gl)
    L.alpha_composite(lay)


def board_offset(t):
    """(dx, dy, scale, flash) of the board for its slam-in, the flashes and the explosion shake (the only shake)."""
    fr0 = frames_since(t, BOARD_ON)
    sc = 1.04 if 0 <= fr0 < 2 else 1.0
    fl = {0: 0.6, 1: 0.4, 2: 0.2}.get(fr0, 0.0)
    dx = dy = 0
    fh = frames_since(t, HEY)                              # the "Hey!" shout: one small board flash
    if 0 <= fh < 3:
        fl = max(fl, (0.30, 0.18, 0.08)[fh])
    ff = frames_since(t, FINAL_HIT)                        # the band's final hit: one board-wide flash
    if 0 <= ff < 4:
        fl = max(fl, (0.70, 0.45, 0.25, 0.10)[ff])
    if t >= EXPLODE:
        fr = frames_since(t, EXPLODE)
        if fr < 3:
            dx, dy = [(6, -4), (-4, 2), (2, -1)][fr]     # x BS (0.60)
    return dx, dy, sc, fl


def late_on_f():
    return F(LATE_ON_T) + 2


def late_state(t):
    """(centre x, centre y, scale, alpha, blur) of the board at t, or None when it is not on screen."""
    fr = F(t) - late_on_f()
    fo = F(t) - F(LATE_OFF_T)
    if fr < 0 or fo >= LATE_OFF_N:
        return None
    if fr in LATE_IN:
        u = 1 - (1 - fr / 4.0) ** 2
        sc, al, bl = LATE_IN[fr]
        return (LATE_FROM[0] + (LATE_C[0] - LATE_FROM[0]) * u, LATE_FROM[1] + (LATE_C[1] - LATE_FROM[1]) * u,
                sc, al, bl)
    if fo >= 0:
        u = fo / float(LATE_OFF_N)
        return LATE_C[0], LATE_C[1], 1.0 - 0.15 * u, 1.0 - u, 6.0 * u
    return LATE_C[0], LATE_C[1], 1.0, 1.0, 0.0


def draw_board(can, t, st):
    L = board_layer(t)
    dx, dy, sc, fl = board_offset(t)
    _, _, k_in, al_in, bl_in = st
    sc *= k_in * BS
    fl *= BOARD_FLASH_K                                    # "Smoked colour": the board's flashes at half strength
    if fl > 0:
        wh = Image.new("RGBA", L.size, FLASH + (0,))
        wh.putalpha(L.getchannel("A").point(lambda v: int(v * fl)))
        L.alpha_composite(wh)
    if sc != 1.0:
        L = L.resize((int(LS * sc), int(LS * sc)), Image.LANCZOS)
    if bl_in > 0.05:
        L = L.convert("RGBa").filter(ImageFilter.GaussianBlur(bl_in)).convert("RGBA")
    if al_in < 0.999:
        L.putalpha(L.getchannel("A").point(lambda v: int(v * al_in)))
    sh = Image.new("RGBA", L.size, (0, 0, 0, 0))
    sh.putalpha(L.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.5)))
    ox, oy = int(BCX + BOFF[0] - L.width / 2 + dx), int(BCY + BOFF[1] - L.height / 2 + dy)
    can.alpha_composite(sh, (ox + 4, oy + 5))
    can.alpha_composite(L, (ox, oy))


# ---------------------------------------------------------------- the explosion
def explosion(can, t):
    out = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    _explosion(out, t)
    bb = out.getbbox()
    if not bb:
        return
    crop = out.crop(bb)
    a = np.asarray(crop.getchannel("A"), np.float32) * head_keep(t, bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1])
    a = a * pic_keep(t, bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1])   # QA r2: shards and glow stay in the picture
    crop.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    can.alpha_composite(crop, (bb[0], bb[1]))


def _explosion(can, t):
    tau = t - EXPLODE
    if tau < 0:
        return
    R = BS * globals()["R"]                               # the board's scale: every radius x BS
    E = int(2.6 * R) + 60                                # the explosion's own layer around the board
    ex0, ey0 = int(BCX - E), int(BCY - E)
    lay = Image.new("RGBA", (2 * E, 2 * E), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx_, cy_ = BCX - ex0, BCY - ey0
    fr = frames_since(t, EXPLODE)
    if fr < 2:                                            # a white heart (0.45R) at 90%
        d.polygon(heart_pts(cx_, cy_, R * .45), fill=FLASH + (230,))
    halo = math.exp(-tau / 0.15)
    if halo > 0.02:
        hl = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        r_ = 1.6 * R
        ImageDraw.Draw(hl).ellipse([cx_ - r_, cy_ - r_, cx_ + r_, cy_ + r_], fill=FLASH + (int(200 * halo),))
        can.alpha_composite(hl.filter(ImageFilter.GaussianBlur(0.35 * R)), (ex0, ey0))
    fade = 1.0 if tau <= 0.6 else 1 - cl((tau - 0.6) / 1.8)   # the shards settle and fade by 2.4 s
    if fade <= 0:
        can.alpha_composite(lay, (ex0, ey0))
        return
    rnd = random.Random(210)
    for k in range(54):
        a = rnd.uniform(0, 2 * math.pi)
        ux, uy = math.cos(a), math.sin(a)
        if uy > 0:
            uy *= 0.35                                     # downward directions scaled by 0.35
        r0, r1 = R * rnd.uniform(.3, .5), R * min(1.6, rnd.uniform(1.0, 2.1))   # reach capped at 1.6R
        if uy < 0:                                         # QA: never cut by the top edge of the frame
            r1 = min(r1, max(r0 + 10, (BCY - 30) / max(1e-3, -uy)))
        col = rnd.choice([RED, RED, LIP, LIMEHOT, WHITE])
        spin = rnd.choice([-1, 1]) * rnd.uniform(0.5, 1.5)
        szk = rnd.uniform(.07, .17)
        rr = r0 + (r1 - r0) * (1 - math.exp(-tau / 0.16))
        x, y = cx_ + ux * rr, cy_ + uy * rr + (25 * (tau - 0.6) ** 2 if tau > 0.6 else 0.0)
        al = fade * cl(1 - (y + ey0 - SHARD_Y0) / 40)
        if x + ex0 > PHONE3_ZONE[0]:                        # Phone3's head: no shard right of x 1150 below y 480
            al *= cl(1 - (y + ey0 - PHONE3_ZONE[1]) / 20)
        if al <= 0.01:
            continue
        A = int(255 * al)
        if k % 3 == 0:
            tail = max(r0, rr - 0.6 * R * math.exp(-tau / 0.3) - 0.15 * R)
            streak(d, (cx_ + ux * tail, cy_ + uy * tail), (x, y), col, 3, al)
        else:
            th = a + 2 * math.pi * spin * tau
            vx, vy = math.cos(th), math.sin(th)
            px, py = -vy, vx
            sz = R * szk
            d.polygon([(x + vx * sz * 1.7, y + vy * sz * 1.7), (x + px * sz * .6, y + py * sz * .6),
                       (x - px * sz * .4 - vx * sz * .5, y - py * sz * .4 - vy * sz * .5)], fill=col + (A,))
    g = lay.filter(ImageFilter.GaussianBlur(16))
    can.alpha_composite(g, (ex0, ey0))
    can.alpha_composite(g, (ex0, ey0))
    can.alpha_composite(lay, (ex0, ey0))


# ---------------------------------------------------------------- DART-X: the one dart (revision 2026-11-27)
# Launch 5 frames before the sung "Fire" (frame 4532, 151.07), hit on EXPLODE (frame 4537), stuck dead centre in the
# heart's hole, dropped at 153.16 (frame 4595) as the strobe ends, gone by 153.66. Drawn in its own pass after explosion()
# and before the text, riding the explosion shake.
DX_LEN = 0.85 * R                                         # 134 px
DX_SS = 4                                                 # supersampling
DX_F = 0.62                                               # stuck foreshortening (83 px on screen)
DX_TAIL = 200.0                                           # stuck tail direction (screen degrees, y down): left, a bit up
DX_HIT_F = {0: 0.56, 1: 0.64}
DX_STEEL0, DX_STEEL1, DX_HI = hx("#C8C8C8"), hx("#7A7A7A"), hx("#F7F7F2")
DX_BAR = [(0.0, hx("#2A2C30")), (0.12, hx("#8C9098")), (0.25, hx("#E6E9EE")), (0.42, hx("#8C9098")),
          (0.80, hx("#3C3C3C")), (1.0, hx("#2A2C30"))]     # across the barrel: upper edge -> lower edge
DX_KNURL, DX_SHAFT, DX_SHAFT_HI = hx("#1A1A1A"), hx("#1E1E1E"), hx("#5A5A5A")
DX_FL_LEAD, DX_FL_TRAIL, DX_FL_EDGE = hx("#E8202E"), hx("#9C1220"), hx("#6E0012")


def dx_times():
    """(launch frame, hit frame, drop time)."""
    if "dx_t" not in _C:
        f_hit = F(EXPLODE)
        # the drop: the spec's "B(84,2) 153.16 (frame 4595)"; in this song map's 0-based bar index that time is
        # Bq(78, 2) (Bq(84, 2) is 164.44), so the spec's time is kept
        _C["dx_t"] = (f_hit - 5, f_hit, Bq(78, 2))
    return _C["dx_t"]


def _dx_ramp(stops, v):
    """Colour ramp over v (array, 0..1) -> (..., 3) float."""
    xs = np.array([a for a, _ in stops], np.float32)
    out = np.zeros(v.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(v, xs, np.array([col[c] for _, col in stops], np.float32))
    return out


def dart_sprite():
    """(RGBA sprite, tip (x, y) in the sprite). Axis horizontal, tip at the left -> tail at the right, the barrel's
    specular on the sprite's upper side. Drawn 4x supersampled (premultiplied), LANCZOS down."""
    if "dx_spr" in _C:
        return _C["dx_spr"]
    S = DX_SS
    Lp = DX_LEN * S
    pad = 4 * S
    hh = int(0.14 * Lp) + pad                             # half height (the flights reach 0.135 L)
    W, H = int(Lp) + 2 * pad, 2 * hh
    ox, oy = pad, hh                                      # the tip, on the axis
    img = np.zeros((H, W, 4), np.float32)                 # premultiplied rgb, alpha
    X = (np.arange(W, dtype=np.float32) - ox + 0.5) / Lp  # along the axis, units of L
    Y = (np.arange(H, dtype=np.float32) - oy + 0.5) / Lp  # across, units of L (down positive)
    XX = np.broadcast_to(X[None, :], (H, W))

    def over(mask, rgb, a=1.0):
        m = (np.asarray(mask, np.float32) * a)[..., None]
        img[..., :3] = img[..., :3] * (1 - m) + np.asarray(rgb, np.float32) * m
        img[..., 3:] = img[..., 3:] * (1 - m) + m

    def poly(pts):
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(ox + x * Lp, oy + y * Lp) for x, y in pts], fill=255)
        return np.asarray(m, np.float32) / 255.0

    def body(x0, x1, half):
        """Coverage of a body of revolution x0..x1 with half-width half(x) (L units) and v across it (0 top .. 1)."""
        hw = half(np.clip(X, x0, x1))[None, :]
        inx = ((X >= x0) & (X < x1))[None, :]
        d = (np.abs(Y)[:, None] - hw) * Lp
        cov = np.clip(0.5 - d, 0, 1) * inx                # anti-aliased edge
        v = np.clip((Y[:, None] + hw) / np.maximum(2 * hw, 1e-6), 0, 1)
        return cov, v, hw * Lp

    # flights pair A (in plane): gradient leading -> trailing, a 1 px leading edge at 35 %
    fl_up = [(0.74, -0.011), (0.80, -0.13), (0.98, -0.135), (1.0, -0.011)]
    fl_dn = [(x, -y) for x, y in fl_up]
    mA = np.clip(poly(fl_up) + poly(fl_dn), 0, 1)
    over(mA, _dx_ramp([(0.74, DX_FL_LEAD), (1.0, DX_FL_TRAIL)], XX))
    edge = Image.new("L", (W, H), 0)
    de = ImageDraw.Draw(edge)
    for pts in (fl_up, fl_dn):
        de.line([(ox + pts[0][0] * Lp, oy + pts[0][1] * Lp), (ox + pts[1][0] * Lp, oy + pts[1][1] * Lp)], fill=255,
                width=S)
    over(np.asarray(edge, np.float32) / 255.0 * mA, DX_HI, 0.35)
    # flights pair B (edge-on): the same polygon, y x 0.25, dark crimson -- reads as a 3-D cross
    mB = np.clip(poly([(x, 0.25 * y) for x, y in fl_up]) + poly([(x, 0.25 * y) for x, y in fl_dn]), 0, 1)
    over(mB, DX_FL_EDGE)
    # shaft 0.54-0.76: 0.028 L, a 1 px highlight on the upper side, a 2 px hot-lime ring at 0.755
    cov, v, hw = body(0.54, 0.76, lambda x: np.full_like(x, 0.014))
    over(cov, DX_SHAFT)
    over(cov * (np.abs(v - 0.25) * 2 * hw < 0.5 * S), DX_SHAFT_HI)
    over(cov * (np.abs(XX - 0.755) * Lp < 1.0 * S), LIMEHOT)
    # barrel 0.21-0.54: torpedo 0.045 L front, 0.060 L at 40 %, 0.048 L rear; cylinder shading; five knurl rings
    xb0, xb1 = 0.21, 0.54
    xm = xb0 + 0.4 * (xb1 - xb0)

    def bar_half(x):
        u1 = np.clip((x - xb0) / (xm - xb0), 0, 1)
        u2 = np.clip((x - xm) / (xb1 - xm), 0, 1)
        front = 0.045 + (0.060 - 0.045) * np.sin(u1 * np.pi / 2)
        rear = 0.060 + (0.048 - 0.060) * (1 - np.cos(u2 * np.pi / 2))
        return 0.5 * np.where(x <= xm, front, rear)
    cov, v, hw = body(xb0, xb1, bar_half)
    over(cov, _dx_ramp(DX_BAR, v))
    for k in range(5):
        over(cov * (np.abs(XX - (0.30 + 0.05 * k)) * Lp < 0.5 * S), DX_KNURL, 0.70)
    # point 0-0.21: needle 0 -> 0.020 L, steel #C8C8C8 (tip) -> #7A7A7A, a 1 px highlight at 60 %
    cov, v, hw = body(0.0, 0.21, lambda x: 0.5 * 0.020 * np.clip(x / 0.21, 0, 1))
    over(cov, _dx_ramp([(0.0, DX_STEEL0), (0.21, DX_STEEL1)], XX))
    over(cov * (np.abs(v - 0.25) * 2 * hw < 0.5 * S), DX_HI, 0.60)
    big = Image.fromarray(np.clip(np.dstack([img[..., :3], img[..., 3:] * 255]), 0, 255).astype(np.uint8), "RGBa")
    spr = big.resize((W // S, H // S), Image.LANCZOS).convert("RGBA")
    _C["dx_spr"] = (spr, (ox / S, oy / S))
    return _C["dx_spr"]


def dart_pose_sprite(f, deg, scale=1.0, alpha=1.0, blur=0.0, shadow=False):
    """The dart foreshortened to f along its axis, scaled, rotated (BICUBIC, expand) so the tail points to `deg`
    (screen degrees, y down), the barrel's specular kept on the screen-upper side. -> (sprite, tip in the sprite)."""
    spr, (tx, ty) = dart_sprite()
    w = max(2, int(round(spr.width * f * scale)))
    h = max(2, int(round(spr.height * scale)))
    im = spr.convert("RGBa").resize((w, h), Image.LANCZOS)
    tx, ty = tx * w / spr.width, ty * h / spr.height
    a = math.radians(deg)
    if math.cos(a) < 0:                                   # tail to the left: mirror so the specular stays on top
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
        ty = h - ty
    if shadow:
        im = Image.merge("RGBa", (*[Image.new("L", im.size, 0)] * 3, im.getchannel("a")))
    vx, vy = tx - w / 2.0, ty - h / 2.0
    rot = im.rotate(-deg, resample=Image.BICUBIC, expand=True).convert("RGBA")
    ca, sa = math.cos(a), math.sin(a)                     # PIL rotates about the centre: +x -> (cos a, sin a)
    tip = (rot.width / 2.0 + vx * ca - vy * sa, rot.height / 2.0 + vx * sa + vy * ca)
    if blur > 0.05:
        pad = int(3 * blur) + 2
        big = Image.new("RGBA", (rot.width + 2 * pad, rot.height + 2 * pad), (0, 0, 0, 0))
        big.paste(rot, (pad, pad))
        rot = big.convert("RGBa").filter(ImageFilter.GaussianBlur(blur)).convert("RGBA")
        tip = (tip[0] + pad, tip[1] + pad)
    if alpha < 0.999:
        rot.putalpha(rot.getchannel("A").point(lambda v: int(v * max(0.0, alpha))))
    return rot, tip


def put_tip(can, spr, tip, at):
    can.alpha_composite(spr, (int(round(at[0] - tip[0])), int(round(at[1] - tip[1]))))


def dx_flight(u):
    """(tip offset from the board centre, scale) at flight parameter u (0 launch .. 1 hit): depth z = 0.4 + 0.6u,
    offset (1-u)(0.4/z)(-1.5R, 0) + (0.4/z) sin(pi u)(0, -0.174R), scale 1/z (2.5 -> 1.0)."""
    z = 0.4 + 0.6 * u
    k = 0.4 / z
    return ((1 - u) * k * (-1.5 * R * BS), k * math.sin(math.pi * u) * (-0.174 * R * BS)), BS / z


def dx_flight_pose(c0, u):
    """(tip, scale, foreshortening, tail deg) in flight; the tail follows the path, f eases 1.0 -> DX_F."""
    (ox, oy), sc = dx_flight(u)
    (ax, ay), _ = dx_flight(u - 0.02)
    deg = math.degrees(math.atan2(ay - oy, ax - ox))
    return (c0[0] + ox, c0[1] + oy), sc, 1.0 + (DX_F - 1.0) * cl(u), deg


def dx_tail_end(at, sc, f, deg):
    a = math.radians(deg)
    ln = DX_LEN * f * sc
    return at[0] + math.cos(a) * ln, at[1] + math.sin(a) * ln


def dart_x(can, t):
    f_launch, f_hit, t_drop = dx_times()
    fr = F(t)
    if fr < f_launch or t >= t_drop + 0.5:
        return
    dx, dy, _, _ = board_offset(t)                         # the explosion shake
    c0 = (BCX + BOFF[0] + dx, BCY + BOFF[1] + dy)
    if fr < f_hit:                                         # the flight
        u = (fr - f_launch) / 5.0
        blur = {0: 2.5, 1: 1.5}.get(fr - f_launch, 0.0)   # defocus: frame 0 2.5 px, frame 1 1.5 px, then sharp
        at, sc, f, deg = dx_flight_pose(c0, u)
        pt = dx_tail_end(*dx_flight_pose(c0, u - 0.2))     # tapered air trail: previous tail -> current tail
        ct = dx_tail_end(at, sc, f, deg)
        trail = Image.new("RGBA", can.size, (0, 0, 0, 0))
        dtr = ImageDraw.Draw(trail)
        n = 14
        for i in range(n):
            a0, a1 = i / n, (i + 1) / n
            p0 = (pt[0] + (ct[0] - pt[0]) * a0, pt[1] + (ct[1] - pt[1]) * a0)
            p1 = (pt[0] + (ct[0] - pt[0]) * a1, pt[1] + (ct[1] - pt[1]) * a1)
            dtr.line([p0, p1], fill=DX_HI + (int(255 * 0.35 * a1),), width=max(1, int(round(1 + 4 * a1))))
        bb = trail.getbbox()
        if bb:
            bb = (max(0, bb[0] - 12), max(0, bb[1] - 12), min(OW, bb[2] + 12), min(OH, bb[3] + 12))
            can.alpha_composite(trail.crop(bb).filter(ImageFilter.GaussianBlur(4)), (bb[0], bb[1]))
        for du, al in ((0.10, 0.25), (0.05, 0.45)):         # motion blur: the sprite at u-0.10 / u-0.05
            a2, sc2, f2, d2 = dx_flight_pose(c0, u - du)
            spr, tip = dart_pose_sprite(f2, d2, sc2, al, blur)
            put_tip(can, spr, tip, a2)
        spr, tip = dart_pose_sprite(f, deg, sc, 1.0, blur)
        put_tip(can, spr, tip, at)
        return
    deg, f, alpha, at = DX_TAIL, DX_HIT_F.get(fr - f_hit, DX_F), 1.0, c0
    tau = t - EXPLODE
    if 0 <= tau < 0.5:                                     # the tail wobbles after the hit
        deg += 3.0 * math.exp(-tau / 0.15) * math.sin(2 * math.pi * 12 * tau)
    shadow_k = 1.0
    if t >= t_drop:                                        # the drop: falls, turns, fades
        te = t - t_drop
        at = (c0[0], c0[1] + 700 * BS * te * te)
        deg += 60.0 * cl(te / 0.5)
        alpha = (1 - cl((te - 0.3) / 0.2)) * cl(1 - (at[1] - SHARD_Y0) / 40.0)
        shadow_k = 1 - cl(te / 0.1)                       # it leaves the board: the contact shadow goes in 3 frames
        if alpha <= 0.01:
            return
    if shadow_k > 0.01:                                    # contact shadow: anchored at the tip, +12 deg, x1.15, 45 %
        sh, stip = dart_pose_sprite(f, deg + 12.0, 1.15 * BS, 0.45 * shadow_k * alpha, 2.5 * BS, shadow=True)
        put_tip(can, sh, stip, at)
    spr, tip = dart_pose_sprite(f, deg, BS, alpha)
    put_tip(can, spr, tip, at)
    fg = fr - f_hit - 2                                    # one 4-point glint on the barrel from hit frame 2
    if 0 <= fg < 6 and t < t_drop:
        ga = 0.8 * (1 - fg / 6.0)
        a = math.radians(deg)
        bx = at[0] + (math.cos(a) * DX_LEN * f * 0.36 + math.sin(a) * 0.012 * DX_LEN) * BS
        by = at[1] + (math.sin(a) * DX_LEN * f * 0.36 - abs(math.cos(a)) * 0.012 * DX_LEN) * BS
        gl = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
        r_, w_ = 10, 1.6
        ImageDraw.Draw(gl).polygon([(20, 20 - r_), (20 + w_, 20 - w_), (20 + r_, 20), (20 + w_, 20 + w_),
                                    (20, 20 + r_), (20 - w_, 20 + w_), (20 - r_, 20), (20 - w_, 20 - w_)],
                                   fill=(255, 255, 255, int(255 * ga)))
        can.alpha_composite(gl.filter(ImageFilter.GaussianBlur(1.5)), (int(bx) - 20, int(by) - 20))
        can.alpha_composite(gl, (int(bx) - 20, int(by) - 20))


# ---------------------------------------------------------------- the kisses
def kiss_sprite(rot, outline=False):
    key = ("kiss", rot, outline)
    if key in _C:
        return _C[key]
    s = 0.525
    w, h = int(160 * s), int(110 * s)
    L = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    ox, oy = w // 2, h // 2
    up = [(ox + w * x, oy + h * y) for x, y in [(0, .5), (.12, .26), (.3, .14), (.45, .26), (.5, .3), (.55, .26),
                                                (.7, .14), (.88, .26), (1, .5), (.5, .47)]]
    lo = [(ox + w * x, oy + h * y) for x, y in [(0, .5), (.5, .55), (1, .5), (.86, .74), (.66, .9), (.5, .92),
                                                (.34, .9), (.14, .74)]]
    if outline:                                           # the ghost lips of the slots still to fill
        d.line(up + [up[0]], fill=FLASH + (255,), width=2)
        d.line(lo + [lo[0]], fill=FLASH + (255,), width=2)
        L = L.rotate(rot, resample=Image.BICUBIC)
        _C[key] = L
        return L
    d.polygon(up, fill=LIP + (250,))
    d.polygon(lo, fill=LIP + (250,))
    lw = max(2, int(3 * s))
    for k in range(9):
        x = ox + w * (.18 + k * .08)
        d.line([(x, oy + h * .27), (x + 3, oy + h * .44)], fill=CREASE + (210,), width=lw)
        d.line([(x, oy + h * .6), (x - 3, oy + h * .84)], fill=CREASE + (210,), width=lw)
    d.line([(ox + w * .04, oy + h * .5), (ox + w * .96, oy + h * .5)], fill=(80, 0, 12, 255), width=max(3, int(5 * s)))
    L = L.filter(ImageFilter.GaussianBlur(1.1)).rotate(rot, resample=Image.BICUBIC)
    _C[key] = L
    return L


def kiss_times():
    """K1-K4 press in on eighths after the board lands (frames on+5, +12, +19, +26: f4500/4507/4514/4521)."""
    f0 = late_on_f()
    return [(f0 + 5 + 7 * k) / float(FPS) for k in range(4)]


NOTCH = (118.97, 119.21)                                  # K1, K2 re-press (word-timed in the annotation)


def kisses(can, t):
    """The kisses on the board layer (board-local coordinates): they ride its shakes."""
    kt = kiss_times()
    notch = None                                          # the bridge notch (118.97) is long before the board
    for k, (ang, rr, rot) in enumerate(KISS_RIM):
        x = LC + rr * R * math.cos(math.radians(ang))
        y = LC + rr * R * math.sin(math.radians(ang))
        tk = kt[k]
        spr = kiss_sprite(rot)
        if t < tk:
            if notch and t >= notch[0] and k >= 2:       # ghost outlines wait in slots 3 and 4
                put(can, xform(kiss_sprite(rot, True), 1.0, 0, 0.15), x, y)
            continue
        fr = frames_since(t, tk)
        sc, al = (1.35, 0.5) if fr == 0 else ((1.1, 1.0) if fr == 1 else (1.0, 1.0))
        g_age = t - tk
        if notch and k < 2:                                # the notch re-presses K1 and K2
            tn = notch[k]
            frn = frames_since(t, tn)
            if 0 <= frn < 2:
                sc = 1.30 if frn == 0 else 0.96
            if t >= tn:
                g_age = t - tn
        k4 = frames_since(t, kt[3]) - 3                    # on K4 the row ripples: each kiss pulses 1.1, one per frame
        if k4 == k:
            sc = max(sc, 1.1)
        if fr >= 1:                                        # the smudge copy stays (25%, blur 2, offset 4)
            sm = _C.get(("smudge", rot))
            if sm is None:
                sm = spr.filter(ImageFilter.GaussianBlur(2))
                _C[("smudge", rot)] = sm
            put(can, xform(sm, 1.0, 0, 0.25), x + 4, y + 4)
        if g_age < 0.4:                                    # a lipstick glow (r 14) decays over 0.4 s
            gl = _C.get(("kglow", rot))
            if gl is None:
                gl = Image.new("RGBA", spr.size, LIP + (0,))
                gl.putalpha(spr.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda v: min(255, v * 2)))
                _C[("kglow", rot)] = gl
            put(can, xform(gl, sc, 0, 1 - g_age / 0.4), x, y)
        put(can, xform(spr, sc, 0, al), x, y)


def notch_times():
    ln = by_id("NOTCH")
    if not ln:
        return None
    return tuple(ln["cfg"].get("notch", NOTCH))


# ---------------------------------------------------------------- Phone3 (consent: only her, GoPro1 only): pose, boxes
def pose_db():
    if "pose" in _C:
        return _C["pose"]
    d = json.load(open(os.path.join(T.W_, "_derived", "people_out", "02-Phone3.json"), encoding="utf-8"))
    n = F(END) + 2
    kp = np.full((n, 17, 3), np.nan, np.float32)
    for k, v in d["frames"].items():
        f = int(k)
        if 0 <= f < n and v:
            kp[f] = np.array(v, np.float32)[:17, :3]
    shot = np.zeros(n, np.int32)                           # which shot each frame belongs to (no window crosses a cut)
    for c in SHOT_CUTS:
        shot[F(c):] += 1
    present = ~np.isnan(kp[:, 0, 0])
    filled = kp.copy()
    idx = np.where(present)[0]
    for a, b in zip(idx, idx[1:]):                        # gaps up to 10 frames, inside one shot: linear
        g = b - a - 1
        if 0 < g <= 10 and shot[a] == shot[b]:
            for j in range(1, g + 1):
                u = j / (g + 1)
                filled[a + j] = kp[a] * (1 - u) + kp[b] * u
    have = ~np.isnan(filled[:, 0, 0])
    _C["pose"] = (filled, have, shot)
    return _C["pose"]


def pose_at(t):
    """(17x3 smoothed keypoints, presence alpha) or (None, 0)."""
    filled, have, shot = pose_db()
    f = F(t)
    if f < 0 or f >= len(have):
        return None, 0.0
    alpha = 1.0
    if not have[f]:                                        # a long gap / the data end: hold, fading over 9 frames
        j = f
        while j >= 0 and not have[j] and shot[j] == shot[f]:
            j -= 1
        if j < 0 or not have[j] or shot[j] != shot[f] or f - j > 9:
            return None, 0.0
        alpha = 1 - (f - j) / 9.0
        f = j
    else:                                                  # data reappearing fades in over 6 frames
        j = f
        while j - 1 >= 0 and have[j - 1] and shot[j - 1] == shot[f] and f - j < 6:
            j -= 1
        if f - j < 6 and (j == 0 or not have[j - 1] or shot[j - 1] != shot[f]):
            alpha = (f - j + 1) / 6.0
    acc = np.zeros((17, 3))
    wsum = np.zeros(17)
    for o in range(-3, 4):
        g = f + o
        if g < 0 or g >= len(have) or not have[g] or shot[g] != shot[f]:
            continue
        w = math.exp(-0.5 * (o / 1.5) ** 2) * filled[g, :, 2]
        acc[:, :2] += filled[g, :, :2] * w[:, None]
        acc[:, 2] += filled[g, :, 2] * math.exp(-0.5 * (o / 1.5) ** 2)
        wsum += w
    gw = sum(math.exp(-0.5 * (o / 1.5) ** 2) for o in range(-3, 4)
             if 0 <= f + o < len(have) and have[f + o] and shot[f + o] == shot[f])
    out = np.zeros((17, 3))
    out[:, :2] = acc[:, :2] / np.maximum(wsum, 1e-6)[:, None]
    out[:, 2] = acc[:, 2] / max(gw, 1e-6)
    return out, alpha


def occ_db():
    if "occ" not in _C:
        d = json.load(open(os.path.join(T.W_, "_derived", "people_out", "02-Phone3.json"), encoding="utf-8"))
        _C["occ"] = {int(k): v for k, v in (d.get("occluders") or {}).items() if v}
    return _C["occ"]


def occ_boxes(t):
    """Everyone else's boxes (output px) at t: only for keeping clear, never drawn."""
    db = occ_db()
    f = F(t)
    for o in range(0, 11):                                # gaps (interpolated pose frames): the nearest boxes
        for g in (f - o, f + o):
            if g in db:
                return db[g]
    return []


def pic_db():
    if "pic" not in _C:
        d = json.load(open(os.path.join(T.W_, "_derived", "people_out", "02-Phone3.json"), encoding="utf-8"))
        _C["pic"] = {int(k): v for k, v in (d.get("picture") or {}).items() if v}
    return _C["pic"]


def pic_rect(t):
    """The visible GoPro1 picture [x0, y0, x1, y1] (output px) at t, or None (no data: the shot fills the frame)."""
    db = pic_db()
    f = F(t)
    for o in range(0, 4):
        for g in (f - o, f + o):
            if g in db:
                return db[g]
    return None


def pic_keep(t, x0, y0, w, h, inset=6):
    """1 inside the picture rectangle (inset by `inset` px), 0 outside, on a crop; all 1 without picture data."""
    r = pic_rect(t)
    if r is None:
        return 1.0
    xs = np.arange(w, dtype=np.float32) + x0
    ys = np.arange(h, dtype=np.float32) + y0
    kx = np.clip(np.minimum(xs - (r[0] + inset), (r[2] - inset) - xs) + 1.0, 0, 1)
    ky = np.clip(np.minimum(ys - (r[1] + inset), (r[3] - inset) - ys) + 1.0, 0, 1)
    return ky[:, None] * kx[None, :]


def box_keep(t, x0, y0, w, h, feather=6):
    """1 outside every occluder box, 0 inside (feathered a little outward), on a crop."""
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for bx0, by0, bx1, by1 in occ_boxes(t):
        d.rectangle([bx0 - x0 - feather, by0 - y0 - feather, bx1 - x0 + feather, by1 - y0 + feather], fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(feather / 2)), np.float32) / 255.0
    a = np.maximum(a, np.asarray(m, np.float32) / 255.0)
    return 1.0 - a


def head_keep(t, x0, y0, w, h, feather=8):
    """1 outside every other person's head region (top 22 % of their box), on a crop: the shards never reach a head."""
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for bx0, by0, bx1, by1 in occ_boxes(t):
        hy = by0 + 0.22 * (by1 - by0)
        d.rectangle([bx0 - x0 - feather, by0 - y0 - feather, bx1 - x0 + feather, hy - y0 + feather], fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(feather / 2)), np.float32) / 255.0
    return 1.0 - np.maximum(a, np.asarray(m, np.float32) / 255.0)


def body_mask(kp, S, ox, oy, w, h):
    ok = lambda i: kp[i, 2] >= 0.3
    P = lambda i: (float(kp[i, 0]) - ox, float(kp[i, 1]) - oy)
    Mi = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(Mi)
    if all(ok(i) for i in (5, 6, 12, 11)):
        d.polygon([P(5), P(6), P(12), P(11)], fill=255)
    for a, b, k in [(5, 7, .15), (6, 8, .15), (7, 9, .13), (8, 10, .13), (11, 13, .21), (12, 14, .21),
                    (13, 15, .17), (14, 16, .17), (5, 6, .20), (11, 12, .23)]:
        if not (ok(a) and ok(b)):
            continue                                       # limbs with a smoothed conf below 0.3 are dropped
        wd = k * S
        d.line([P(a), P(b)], fill=255, width=max(1, int(wd)))
        for q in (P(a), P(b)):
            d.ellipse([q[0] - wd / 2, q[1] - wd / 2, q[0] + wd / 2, q[1] + wd / 2], fill=255)
    head = None
    if ok(0):
        xs = [P(i)[0] for i in (2, 3) if ok(i)] or [P(i)[0] for i in (1, 2) if ok(i)] or [P(0)[0]]
        hxx = sum(xs) / len(xs) if len(xs) == 2 else P(0)[0]
        hyy = P(0)[1] - 0.06 * S
        hw, hh = 0.37 * S / 2, 0.41 * S / 2
        d.ellipse([hxx - hw, hyy - hh, hxx + hw, hyy + hh], fill=255)
        if ok(5) and ok(6):                                # the hair, as in the mock
            d.polygon([(hxx - hw, hyy), (hxx + hw, hyy), (P(5)[0] + 0.05 * S, P(5)[1] + 0.20 * S),
                       (P(6)[0] - 0.08 * S, P(6)[1] + 0.26 * S)], fill=255)
        head = (hxx, hyy, hw, hh)
    Mi = Mi.filter(ImageFilter.GaussianBlur(max(1, 0.02 * S))).point(lambda v: 255 if v > 90 else 0)
    return np.asarray(Mi, np.uint8), head


def torso_S(kp):
    if all(kp[i, 2] >= 0.3 for i in (5, 6, 11, 12)):
        ms = (kp[5, :2] + kp[6, :2]) / 2
        mh = (kp[11, :2] + kp[12, :2]) / 2
        return float(np.hypot(*(ms - mh)))
    return None


def spotlight(can, t):
    """The held "away": a clearly visible warm white beam with a lime tint, from off the top of the frame down to a pool
    at Phone3's feet, a halo ring behind her head and slow dust in the beam. Placed from her pose only; light may fall on
    her (she consented); it is kept off every other person's box. Fades in and out over 0.3 s."""
    if not (SPOT[0] <= t < SPOT[1] + 0.3):
        return
    kp, pres = pose_at(t)
    if kp is None or pres <= 0.01:
        return
    S = torso_S(kp)
    if not S:
        return
    k = cl((t - SPOT[0]) / 0.3) * (1 - cl((t - SPOT[1]) / 0.3)) * pres
    if k <= 0.01:
        return
    ok = lambda i: kp[i, 2] >= 0.3
    xs = [kp[i, 0] for i in range(17) if ok(i)]
    cx = float(kp[0, 0]) if ok(0) else float(np.mean(xs))
    feet = [kp[i, 1] for i in (15, 16) if ok(i)] or [kp[i, 1] for i in (13, 14) if ok(i)]
    fy = float(max(feet)) if feet else float(max(kp[i, 1] for i in range(17) if ok(i))) + 0.5 * S
    fx = float(np.mean([kp[i, 0] for i in (15, 16) if ok(i)])) if any(ok(i) for i in (15, 16)) else cx
    fy = min(fy, OH - 150.0)                               # her feet sit below the GoPro1 inset: the pool stays on the picture
    ew, eh = 0.62 * S, 0.12 * S                            # the pool of light at her feet
    top_w = 0.20 * S
    x0, x1 = int(min(cx, fx) - ew - 0.4 * S), int(max(cx, fx) + ew + 0.4 * S)
    x0, x1 = max(0, x0), min(OW, x1)
    y1 = min(OH, int(fy + eh + 0.2 * S))
    w, h = x1 - x0, y1
    if w < 8 or h < 8:
        return

    def cone(tw, bw, blur):
        m = Image.new("L", (w, h), 0)
        dc = ImageDraw.Draw(m)
        dc.polygon([(cx - x0 - tw, 0), (cx - x0 + tw, 0), (fx - x0 + bw, fy), (fx - x0 - bw, fy)], fill=255)
        dc.ellipse([fx - x0 - bw, fy - eh * bw / ew, fx - x0 + bw, fy + eh * bw / ew], fill=255)
        return np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255.0
    grad = np.linspace(0.30, 1.0, h, dtype=np.float32)[:, None] ** 1.4   # brightest on her body and the floor
    breath = 0.92 + 0.08 * math.cos(2 * math.pi * qpos(t) / 4)  # it breathes once per bar
    outer = cone(top_w, ew, 0.10 * S) * grad * 0.42 * k * breath  # warm white
    core = cone(0.45 * top_w, 0.45 * ew, 0.08 * S) * grad * 0.30 * k * breath   # lime-tinted core
    pm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(pm).ellipse([fx - x0 - ew, fy - eh, fx - x0 + ew, fy + eh], fill=255)
    pool = np.asarray(pm.filter(ImageFilter.GaussianBlur(0.05 * S)), np.float32) / 255.0 * 0.50 * k
    halo = np.zeros((h, w), np.float32)
    _, head = body_mask(kp, S, x0, 0, w, h)
    if head is not None:                                   # a halo ring behind her head (her face stays clear)
        hxx, hyy, hw, hh = head
        hm = Image.new("L", (w, h), 0)
        r_o, r_i = 1.75 * max(hw, hh), 1.12 * max(hw, hh)
        dh = ImageDraw.Draw(hm)
        dh.ellipse([hxx - r_o, hyy - r_o, hxx + r_o, hyy + r_o], fill=255)
        dh.ellipse([hxx - r_i, hyy - r_i, hxx + r_i, hyy + r_i], fill=0)
        halo = np.asarray(hm.filter(ImageFilter.GaussianBlur(0.06 * S)), np.float32) / 255.0 * 0.55 * k
    keep = box_keep(t, x0, 0, w, h) * pic_keep(t, x0, 0, w, h)   # never on anyone else, never in the border
    # QA 2026-11-26 (blocker): no haze over her face or hair (it read as a white beard). The beam and the halo are
    # suppressed over her head ellipse (x 1.35) and hair; the brightest light falls on her body and the floor.
    fm = Image.new("L", (w, h), 0)
    if head is not None:
        hxx, hyy, hw, hh = head
        df = ImageDraw.Draw(fm)
        df.ellipse([hxx - 1.35 * hw, hyy - 1.30 * hh, hxx + 1.35 * hw, hyy + 1.45 * hh], fill=255)
        if ok(5) and ok(6):
            P5, P6 = (kp[5, 0] - x0, kp[5, 1]), (kp[6, 0] - x0, kp[6, 1])
            df.polygon([(hxx - 1.2 * hw, hyy), (hxx + 1.2 * hw, hyy), (P5[0] + 0.10 * S, P5[1] + 0.28 * S),
                        (P6[0] - 0.13 * S, P6[1] + 0.34 * S)], fill=255)
    face = 1.0 - np.asarray(fm.filter(ImageFilter.GaussianBlur(0.05 * S)), np.float32) / 255.0
    rgb = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)
    for lay_a, col, fk in ((outer, WARM, True), (core, mix(WARM, LIMEHOT, 0.65), True),
                           (pool, mix(WARM, LIMEHOT, 0.5), False), (halo, WARM, True)):
        la = lay_a * keep * (face if fk else 1.0)
        rgb = rgb * (1 - la[..., None]) + np.array(col, np.float32) * la[..., None]
        a = a + la * (1 - a)
    rgb = rgb / np.maximum(a[..., None], 1e-4)
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(a * 255, 0, 255)]).astype(np.uint8)
    lay = Image.fromarray(out, "RGBA")
    motes = Image.new("RGBA", (w, h), (0, 0, 0, 0))        # light dust on its own layer (QA: no dark specks)
    d = ImageDraw.Draw(motes)
    rnd = random.Random(137)                               # slow dust motes drifting in the beam
    for i in range(60):
        v = rnd.uniform(0.05, 0.95)
        y = (v * fy + (t - SPOT[0]) * rnd.uniform(-0.05, 0.06) * S) % max(1.0, fy)
        u = y / max(1.0, fy)
        half = top_w + (ew - top_w) * u
        xc = cx + (fx - cx) * u
        x = xc + rnd.uniform(-0.85, 0.85) * half + 0.04 * S * math.sin(1.3 * (t - SPOT[0]) + rnd.uniform(0, 6.28))
        r = rnd.uniform(0.007, 0.015) * S
        tw = 0.55 + 0.45 * math.sin(2.1 * (t - SPOT[0]) + i)
        xi, yi = int(x - x0), int(y)
        if not (0 <= xi < w and 0 <= yi < h) or keep[yi, xi] < 0.5 or face[yi, xi] < 0.5:
            continue
        d.ellipse([x - x0 - r, y - r, x - x0 + r, y + r], fill=(255, 252, 236, int(230 * k * tw)))
    lay.alpha_composite(motes.filter(ImageFilter.GaussianBlur(1.2)))
    lay.alpha_composite(motes)
    can.alpha_composite(lay, (x0, 0))


# ---------------------------------------------------------------- the frame
def draw(t, evs, side_px, beat0, beat):
    can = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    if not (BOARD_ON <= t < END + 0.5):
        return can
    global BOFF
    set_geom(geom_for(t))                                  # the placement of this shot
    BOFF = board_ease(t)
    lines = all_events()
    spotlight(can, t)                                      # behind the board and the words
    st = late_state(t)                                     # the board: only from TITLE8's SHOT to the drum build
    if st is not None:
        global BCX, BCY, SHARD_Y0
        BCX, BCY = st[0], st[1]
        SHARD_Y0 = LATE_SHARD_Y0
        draw_board(can, t, st)
        if t >= EXPLODE:
            explosion(can, t)                              # shards behind the text
        dart_x(can, t)                                     # the one dart: after the explosion, before the text
    for ln in lines:
        draw_line(can, ln, t)
    keep_heads(can, t)                                     # safety net: transient frames (a flying word at 1.9x, a
    return can                                             # shake, the falling dart) never reach anyone's head


def keep_heads(can, t):
    """Clear the overlay from every other person's head region (top 22 % of their box, feathered 8 px). The layout
    already avoids them; this only touches transient frames. The boxes themselves are never drawn."""
    boxes = occ_boxes(t)
    bb = can.getbbox()
    if not boxes or not bb:
        return
    hit = False
    for bx0, by0, bx1, by1 in boxes:
        hy = by0 + 0.22 * (by1 - by0)
        if bx0 - 8 < bb[2] and bx1 + 8 > bb[0] and by0 - 8 < bb[3] and hy + 8 > bb[1]:
            hit = True
    if not hit:
        return
    crop = can.crop(bb)
    a = np.asarray(crop.getchannel("A"), np.float32) * head_keep(t, bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1])
    crop.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    can.paste(crop, (bb[0], bb[1]))
