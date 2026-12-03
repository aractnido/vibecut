"""Sweet Caroline at the venue: "Game Night at the venue" (kinetic-typography spec metadata/specs/09.md, 2026-11-26),
on the shared base. A sports bar in City on a Saturday night: the band sings from the stage, the room answers.
Phrases are sports-page Franklin Gothic Condensed in chalk white with an evergreen glow (the Northwest, and the venue's
deep green), rising from blur and dissolving (soft song). Her name is a lime baseball-jersey script with a swash tail
and a stadium wave that rolls through its letters once per bar. The crowd's answers, which no lyrics file holds, light
up an amber LED scoreboard on the other side of the screen, one bulb-word per shout, bigger every chorus.
Signatures (every special word comes from the annotation cfg; no lyric is typed here; the crowd shouts are the
scoreboard's cells):
  JERSEY   the title (cfg "jersey"): Brush Script in lime, a swash tail draws under it, a stadium wave rolls through
           "Caroline" once per bar; escalates by cfg scale.
  BOARD    the crowd answers (cfg "crowd"): an amber 5x7 LED board, dim before the shout (your turn), each cell
           lights white-hot on its hit then amber; "SO GOOD!" re-flashes per shout and lights 3 count lamps (a
           ballpark count); the last board of the night flashes the whole matrix.
  CHEERS   the touch (cfg "cheers"): a beer pint and a red-wine glass in line light; the pint slides in on "me", the
           wine on the next line, they clink on "you" (spark + an amber and a wine-red splash), bubbles rise in the beer
           on the beat.
  LIFT     the held "Hands" / "Warm" (cfg "lift"): letters go up one after another, like hands in a crowd.
  REACH    "out" (cfg "reach"): the letters spread outward over half a beat.
  RUNOFF   "Hurtin'" (cfg "runoff"): from "runs" on, its letters run down one per eighth note like rain off a
           Northwest jacket, leaving the shoulders.
  CONFETTI the turn "could" (cfg "confetti"): lime, amber and white paper bursts from the word and flutters down;
           the final one on both sides and long.
  COUPLE   the "two" (cfg "couple"): the numeral 2 as the couple. One small figure of light stands alone on the
           alone-word; a lime jersey-script 2 draws itself around it, a second figure comes in, and on the number
           word the 2's base closes under both as they lean together, heads touching, in a soft amber warmth.
Both tiers for every line: a corner line (cfg pic) moves to its side panel when the shot has panels; a panel line
(cfg panel) falls back to its corner (cfg pic_alt) when it has none. Text dissolves over 0.5 s from its text_exit;
boards, glasses and confetti keep their own clocks inside the event (cfg text_exit < exit). Every frame is a pure
function of t."""
import contextlib
import json
import math
import os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import lyric_fx_base as B
import lyric_fx_triste as T
from lyric_fx_summer import letters, norm, OW, OH, FPS, hx, ss, hsh, font

NUM = "09"
LEAD9, FEAT9, SCRIPT9 = "FRAMDCN.TTF", "FRADMCN.TTF", "BRUSHSCI.TTF"
ST = B.style("#F4F6EE", "#1E6B4F", "#C9F24B", "#3E8E1E", ["sweet", "caroline"])
CHALK, PINE = hx("#F4F6EE"), hx("#1E6B4F")
VENUE, LIME_G, LIME_DK = hx("#C9F24B"), hx("#3E8E1E"), hx("#4F7A22")
AMBER, AMBER_G, AMBER_HOT, AMBER_OFF = hx("#FFB21E"), hx("#FF6A00"), hx("#FFF4D6"), hx("#4A3412")
RAIN, RAIN_G = hx("#C8DCEE"), hx("#2F5D86")
GLASS, BEER, BEER_W, FOAM = hx("#E9F8D2"), hx("#F2A93B"), hx("#E07A1F"), hx("#FFF8EA")
WINE, WINE_HI = hx("#8E1B2E"), hx("#D2566B")
BOARD_BG = (8, 10, 7)
PANEL_LAYOUT = 530.0          # a corner line moved onto a side panel is laid out at the narrowest panel (no re-wrap)
DISS = 0.5                    # soft exit: the text dissolves over this many seconds from its text_exit
# Corner boxes for this song, tuned after the cut (QA 2026-11-26, measured on the render's real frames):
# - GoPro1's picture at its smallest (blurred fill around it) is x 263-2297, y 148-1292: every box sits inside it.
# - The band's BAND wall sign and the singer under it wander over x ~1880-2320, y ~80-480 with the zoom: "TR" (crowd
#   board, right-side lines) and "TRg" (the glasses) stay left of x 1860 and clear of the heads below y ~430.
BOXES = {"TL": (275, 160, 945, 410), "TR": (975, 160, 1860, 342), "TRg": (1290, 190, 1740, 440),
         "BL": (275, 1030, 700, 1285), "BR": (1860, 1030, 2290, 1285)}
for _k, _b in BOXES.items():
    B.PIC_BOXES[NUM + _k] = _b

# Render cuts where the room changes (side panels appear or go: GoPro2 vertical / Phone1 zoom <-> GoPro1), from the
# render sidecar's shot list. Nothing is carried across one of these: an item lives inside the shot that holds its
# anchor (a line's sung middle, a board's middle shout, the glasses' clink) and ends (its fade done) by the next cut,
# or starts at the previous one. Re-tune if the cut changes.
TIER_CUTS = (18.9, 34.3, 67.3, 72.467, 78.8, 93.3, 129.2, 144.6, 201.433, 208.9)   # = the render sidecar's panel cuts (update when the cut changes)


def shot_span(anchor):
    """(previous room cut, next room cut) around an anchor time."""
    prev = max([c for c in TIER_CUTS if c <= anchor], default=-1e9)
    nxt = min([c for c in TIER_CUTS if c > anchor], default=1e9)
    return prev, nxt


@contextlib.contextmanager
def ours():
    """This song's faces for the shared layout (restored afterwards, so other songs' modules are untouched)."""
    old = B.LEAD_F, B.FEAT_F
    B.LEAD_F, B.FEAT_F = LEAD9, FEAT9
    try:
        yield
    finally:
        B.LEAD_F, B.FEAT_F = old


# ---------------------------------------------------------------- the quarter-note grid (song map bars / 4)
_Q = {}


def qgrid():
    if "q" not in _Q:
        bars = json.load(open(os.path.join(T.W_, "metadata", "song_map", NUM + ".json"), encoding="utf-8"))["bars"]
        q = []
        for a, b in zip(bars, bars[1:]):
            q += [a + (b - a) * k / 4 for k in range(4)]
        q.append(bars[-1])
        _Q["q"] = np.array(q)
        _Q["bars"] = np.array(bars)
    return _Q["q"]


def _pos(g, x):
    i = int(np.clip(np.searchsorted(g, x) - 1, 0, len(g) - 2))
    return i + (x - g[i]) / (g[i + 1] - g[i])


def quarters(t0, t):
    g = qgrid()
    return _pos(g, t) - _pos(g, t0)


def bars_since(t0, t):
    qgrid()
    return _pos(_Q["bars"], t) - _pos(_Q["bars"], t0)


def qlen(t):
    g = qgrid()
    i = int(np.clip(np.searchsorted(g, t) - 1, 0, len(g) - 2))
    return float(g[i + 1] - g[i])


# ---------------------------------------------------------------- small helpers
def cl(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def fade_alpha(img, k):
    if k >= 0.999:
        return img
    a = np.array(img)
    a[..., 3] = (a[..., 3].astype(np.float32) * max(0.0, k)).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def glow_paste(dst, lay, xy, r, k=1.0):
    """Composite a small layer with a blurred copy of itself under it (cheap: the blur runs on the small layer)."""
    g = lay.filter(ImageFilter.GaussianBlur(max(1, r)))
    if k != 1.0:
        g.putalpha(g.getchannel("A").point(lambda v: int(min(255, v * k))))
    dst.alpha_composite(g, (int(xy[0]), int(xy[1])))
    dst.alpha_composite(lay, (int(xy[0]), int(xy[1])))


def region(side, corner, side_px, tier):
    """(x0, y0, x1, y1) of a side panel or corner box, for the drawings that live beside the text."""
    if tier == "panel":
        if side == "L":
            return 0, int(0.03 * OH), side_px, int(0.97 * OH)
        return OW - side_px, int(0.03 * OH), OW, int(0.97 * OH)
    return BOXES[corner]


# ---------------------------------------------------------------- routing: both tiers for every line
def route(e, side_px):
    """Returns (event to draw, tier) for this frame's room, or (None, None)."""
    c = dict(e.get("cfg") or {})
    has_panel = side_px >= 160
    ev = dict(e)
    if c.get("retime"):                                   # word times the alignment got wrong (spec: retime)
        ws = [list(w) for w in ev["words"]]
        for i, tv in c["retime"]:
            if 0 <= i < len(ws):
                ws[i][1] = tv
        ev["words"] = ws
        ev["start"] = ev["t"] = ws[0][1]
    ev["words"] = [[w.lstrip(".…") or w, ts] for w, ts in ev["words"]]
    if c.get("pic"):                                      # corner-native
        if has_panel:
            c.pop("pic")
            c.pop("screen", None)
            c["panel"] = c.get("side", "L")
            ev.update(cfg=c, panel_w=min(PANEL_LAYOUT, side_px))
            return ev, "panel"
        corner = c["pic"]
    else:                                                 # panel-native
        if has_panel and e.get("panel_w", side_px) >= 160:
            c["panel"] = c.get("panel") or c.get("side", "L")
            ev.update(cfg=c)
            return ev, "panel"
        if not c.get("pic_alt"):
            return None, None
        corner = c["pic_alt"]
        c["screen"] = True
    c["pic"] = NUM + corner.replace(NUM, "")
    for k in ("lead_px", "feat_px"):
        if c.get("pic_" + k):
            c[k] = c["pic_" + k]
    if c.get("pic_idx") is not None:                      # over the picture, fewer words (lyricist corner keys)
        keep = set(c["pic_idx"])
        ev["words"] = [w for i, w in enumerate(ev["words"]) if i in keep] or ev["words"]
    ev.update(cfg=c)
    return ev, "pic"


def where(cfg, tier, key="side", ckey="corner"):
    """Side and corner of a drawing that lives beside the text (crowd board, glasses)."""
    return cfg.get(key, "R"), cfg.get(ckey, "TR")


# ---------------------------------------------------------------- JERSEY: the title in lime jersey script
def jersey(front, e, cfg, geo, cx, Wp, t, num):
    gs, gc = geo.get("sweet"), geo.get("caroline")
    g0 = gs or gc
    if not g0:
        return
    cy = g0[1]
    box = geo.get("_box")
    lim_w = (box[2] - box[0]) * 0.94 if box else 0.92 * Wp
    sz = g0[2] * 1.30 * cfg.get("jersey_scale", 1.0)
    f = font(SCRIPT9, sz)
    sz *= min(1.0, lim_w / max(1.0, f.getlength("Sweet Caroline")))
    if box:
        sz = min(sz, 0.62 * (box[3] - box[1]))
    f = font(SCRIPT9, sz)
    ws, wsp, wc = f.getlength("Sweet"), f.getlength("Sweet "), f.getlength("Caroline")
    x0 = cx - (wsp + wc) / 2
    sig = max(3, int(0.05 * sz))
    for word, gg, xc in (("Sweet", gs, x0 + ws / 2), ("Caroline", gc, x0 + wsp + wc / 2)):
        if not gg:
            continue
        ts = gg[4]
        u = ss((t - ts) * FPS / 9)                         # soft: rise from blur
        dy = 0.25 * sz * (1 - u)
        if word == "Sweet":
            letters(front, word, SCRIPT9, sz, VENUE, LIME_G, xc, cy + dy, num, t, alpha=u, glow=0.8, sig=sig,
                    lift=0.03, grow=0.06)
            continue
        # the stadium wave: a bump runs left to right through the letters once per bar, after the word lands
        amp = 0.16 * sz * ss((t - ts - 0.25) / 0.4)
        p = (bars_since(ts + 0.25, t) % 1.0) * (len(word) + 4) - 2 if t > ts + 0.25 else -9
        xs = x0 + wsp
        for i, ch in enumerate(word):
            w_ = f.getlength(ch)
            lift_i = amp * math.exp(-((i - p) / 1.0) ** 2)
            letters(front, ch, SCRIPT9, sz, VENUE, LIME_G, xs + w_ / 2, cy + dy - lift_i, num, t, alpha=u, glow=0.8,
                    sig=sig, lift=0.03, grow=0.06)
            xs += w_
        # the swash tail, drawn from the end of the name back under it
        v = ss((t - ts - 0.15) / 0.45)
        if v > 0.01:
            p0 = (x0 + wsp + wc - 0.05 * sz, cy + 0.30 * sz)
            p2 = (x0 + 0.10 * sz, cy + 0.50 * sz)
            p1 = ((p0[0] + p2[0]) / 2 + 0.1 * sz, cy + 0.78 * sz)
            pad = int(0.2 * sz)
            bx0, by0 = int(min(p0[0], p2[0]) - pad), int(cy + 0.1 * sz)
            lay = Image.new("RGBA", (int(abs(p0[0] - p2[0]) + 2 * pad), int(0.9 * sz)), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            n = 48
            m = max(2, int(n * v))
            pts = []
            for k in range(m + 1):
                s_ = k / n
                x = (1 - s_) ** 2 * p0[0] + 2 * (1 - s_) * s_ * p1[0] + s_ * s_ * p2[0] - bx0
                y = (1 - s_) ** 2 * p0[1] + 2 * (1 - s_) * s_ * p1[1] + s_ * s_ * p2[1] - by0
                pts.append((x, y, (0.075 - 0.062 * s_) * sz))
            for (xa, ya, wa), (xb, yb, wb) in zip(pts, pts[1:]):
                d.line([(xa, ya), (xb, yb)], fill=VENUE + (255,), width=max(2, int(wa)))
                r = wb / 2
                d.ellipse([xb - r, yb - r, xb + r, yb + r], fill=VENUE + (255,))
            gl = Image.new("RGBA", lay.size, (0, 0, 0, 0))
            gl.paste(LIME_G + (0,), (0, 0, lay.width, lay.height))
            gl.putalpha(lay.getchannel("A"))
            front.alpha_composite(gl.filter(ImageFilter.GaussianBlur(sig)), (bx0, by0))
            front.alpha_composite(lay, (bx0, by0))


# ---------------------------------------------------------------- LIFT: hands going up, one after another
def lift(front, e, cfg, geo, Wp, t, num):
    key = norm(cfg["lift"])
    g = geo.get(key)
    if not g:
        return
    wx, cy, sz, wd, ts = g
    word = next((B.disp(w) for w, _ in e["words"] if norm(w) == key), key)
    if cfg.get("cap"):                                    # the held word opens the phrase
        word = word[:1].upper() + word[1:]
    f = font(FEAT9, sz)
    xs = wx - f.getlength(word) / 2
    L = 0.22 * sz
    for i, ch in enumerate(word):
        w_ = f.getlength(ch)
        u = ss((t - ts) * FPS / 9)
        up = ss((t - ts - 0.15 - 0.14 * i) / 0.7)
        letters(front, ch, FEAT9, sz, CHALK, PINE, xs + w_ / 2, cy + 0.2 * sz * (1 - u) - L * up, num, t, alpha=u,
                glow=0.75, sig=max(3, int(0.04 * sz)))
        xs += w_


# ---------------------------------------------------------------- REACH: the letters spread outward
def reach(front, e, cfg, geo, Wp, t, num):
    key = norm(cfg["reach"])
    g = geo.get(key)
    if not g:
        return
    wx, cy, sz, wd, ts = g
    word = next((B.disp(w) for w, _ in e["words"] if norm(w) == key), key)
    u = ss((t - ts) * FPS / 9)
    tr = 0.30 * ss((t - ts) / (0.5 * qlen(ts) * 2))
    letters(front, word, FEAT9, sz, CHALK, PINE, wx, cy + 0.2 * sz * (1 - u), num, t, alpha=u, glow=0.75,
            sig=max(3, int(0.04 * sz)), track=tr)


# ---------------------------------------------------------------- RUNOFF: hurt runs off like rain
def runoff(front, e, cfg, geo, Wp, t, num):
    key = norm(cfg["runoff"]["word"])
    g = geo.get(key)
    if not g:
        return
    wx, cy, sz, wd, ts = g
    word = next((B.disp(w) for w, _ in e["words"] if norm(w) == key), key)
    t_run = cfg["runoff"]["at"]
    eighth = qlen(t_run) / 2
    f = font(FEAT9, sz)
    xs = wx - f.getlength(word) / 2
    u = ss((t - ts) * FPS / 9)
    box = geo.get("_box")
    drop = 0.55 * sz if box else 0.75 * sz
    for i, ch in enumerate(word):
        w_ = f.getlength(ch)
        v = cl((t - t_run - i * eighth) / 0.55)
        vv = v * v
        a = u * (1 - ss(v))
        y = cy + 0.2 * sz * (1 - u) + drop * vv
        if a > 0.01:
            letters(front, ch, FEAT9, sz, RAIN, RAIN_G, xs + w_ / 2, y, num, t, alpha=a, glow=0.7,
                    sig=max(3, int(0.04 * sz)), lift=0.02, grow=0.04)
        if 0 < v < 1:                                     # the wet streak it leaves on the glass
            d = ImageDraw.Draw(front)
            sa = int(150 * math.sin(math.pi * v))
            d.line([(xs + w_ / 2, cy + 0.15 * sz), (xs + w_ / 2, y - 0.25 * sz)], fill=RAIN + (sa,),
                   width=max(2, int(0.035 * sz)))
        xs += w_


# ---------------------------------------------------------------- HOLD: the held word grows a tail of u's
# the band leader 2026-11-27 (1:04): "touching you, `you` stays `uuu` for a while" -- one more "u" per quarter note while
# the singer holds it (spec: kinetic-typography agent, specs/09.md HOLD). Times all come from cfg["stretch"] (not "hold": the base uses that key for a time).
def hold(front, e, cfg, geo, Wp, t, num):
    h = cfg["stretch"]
    key = norm(h["word"])
    g = geo.get(key)
    if not g:
        return
    wx, cy, sz, wd, ts = g
    word = next((B.disp(w) for w, _ in e["words"] if norm(w) == key), key)
    qs, box = h["q"], geo.get("_box")
    lim = (box[2] - box[0]) * 0.94 if box else 0.92 * Wp
    sizes = [sz * (1 - 0.06 * (i + 1)) for i in range(len(qs))]
    full = font(FEAT9, sz).getlength(word) + sum(font(FEAT9, s).getlength("u") * 1.06 for s in sizes)
    sc = min(1.0, lim / full)
    sz0 = sz * sc
    sizes = [s * sc for s in sizes]
    tr = 0.06 * ss((t - qs[0]) / (h["until"] - qs[0]))
    u0 = ss((t - ts) * FPS / 9)
    ww = font(FEAT9, sz0).getlength(word)
    parts, W = [], ww
    for q, s in zip(qs, sizes):
        v, w_ = ss((t - q) / 0.20), font(FEAT9, s).getlength("u") * (1 + tr)
        parts.append((s, v, w_, ss((t - q) * FPS / 6)))
        W += v * w_
    x = wx - W / 2
    if box:
        m = 0.03 * (box[2] - box[0])
        x = max(box[0] + m, min(x, box[2] - m - W))
    sg = lambda s: max(3, int(0.04 * s))  # noqa: E731
    letters(front, word, FEAT9, sz0, CHALK, PINE, x + ww / 2, cy + 0.2 * sz0 * (1 - u0), num, t,
            alpha=u0, glow=0.75, sig=sg(sz0))
    x += ww
    for s, v, w_, a in parts:
        if a > 0.01:
            letters(front, "u", FEAT9, s, CHALK, PINE, x + w_ / 2 * (2 * v - 1),
                    cy + 0.26 * (sz0 - s) + 0.12 * s * (1 - a), num, t, alpha=a, glow=0.75, sig=sg(s))
        x += v * w_


def blocks(front, back, e, cfg, geo, pn, cx, Wp, t, num, ST_):
    if cfg.get("stretch"):
        hold(front, e, cfg, geo, Wp, t, num)
    if cfg.get("jersey"):
        jersey(front, e, cfg, geo, cx, Wp, t, num)
    if cfg.get("lift"):
        lift(front, e, cfg, geo, Wp, t, num)
    if cfg.get("reach"):
        reach(front, e, cfg, geo, Wp, t, num)
    if cfg.get("runoff"):
        runoff(front, e, cfg, geo, Wp, t, num)


# ---------------------------------------------------------------- BOARD: the crowd answers on an LED scoreboard
GLYPH = {
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "!": ["1", "1", "1", "1", "1", "0", "1"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}


def text_dots(s):
    """[(col, row)] lit cells and the width in columns of a string in the 5x7 board font."""
    cells, x = [], 0
    for k, ch in enumerate(s.upper()):
        gph = GLYPH.get(ch, GLYPH[" "])
        for r, row in enumerate(gph):
            for c, bit in enumerate(row):
                if bit == "1":
                    cells.append((x + c, r))
        x += len(gph[0]) + (1 if k < len(s) - 1 else 0)
    return cells, x


def led_color(age, hot=2 / FPS):
    if age < hot:
        return AMBER_HOT, 1.0
    b = 0.82 + 0.18 * math.exp(-(age - hot) / 0.25)
    return tuple(int(min(255, c * b + (255 - c) * 0.25 * math.exp(-(age - hot) / 0.12))) for c in AMBER), b


def board(can, cr, side_px, tier, t):
    hits = cr["hits"]
    t_on, t_off = cr["on"], cr["off"]
    c_prev, c_next = shot_span(hits[len(hits) // 2])     # never carried across a room cut
    t_off = min(t_off, c_next - 0.3)
    t_from = t_on - 0.01
    if t_on < c_prev:                                     # starts with its shot (already on at the cut)
        t_from, t_on = c_prev, c_prev - 0.2
    if t < t_from or t > t_off + 0.32 or t >= c_next:
        return
    a_all = ss((t - t_on) / 0.2) * (1 - ss((t - t_off) / 0.3))
    if a_all <= 0.01:
        return
    side, corner = cr.get("side", "R"), cr.get("corner", "TR")
    x0, y0, x1, y1 = region(side, corner, side_px, tier)
    grow = cr.get("scale", 1.0)
    word = cr["word"]
    lamps = word != "BAH"
    if word == "BAH":                                     # three shouts, three cells
        items = [("BAH", [h]) for h in hits]
    else:                                                 # one chant, re-flashed per shout, with count lamps
        items = [(word, list(hits))]
    dots = [text_dots(s) for s, _ in items]
    stack = tier == "panel" and len(items) > 1
    if stack:
        cols = max(w for _, w in dots)
        rows = 7 * len(items) + 3 * (len(items) - 1)
    else:
        cols = sum(w for _, w in dots) + 4 * (len(items) - 1)
        rows = 7
    lamps_right = lamps and tier != "panel"
    if lamps_right:
        cols += 2 + 4 * len(hits)
    elif lamps:
        rows += 6
    m = 2.5
    bw, bh = (x1 - x0) * (0.86 if tier == "panel" else 0.98), (y1 - y0) * (0.80 if tier == "panel" else 0.98)
    pitch = min(bw / (cols + 2 * m), bh / (rows + 2 * m))
    if tier == "panel":
        pitch = min(pitch, 0.075 * (x1 - x0)) * min(1.0, grow)
        pitch *= min(1.0, bw / ((cols + 2 * m) * pitch))
    else:
        pitch *= min(1.0, 0.86 + 0.14 * (grow - 1.0) / 0.3)
    W_, H_ = int((cols + 2 * m) * pitch), int((rows + 2 * m) * pitch)
    cx = (x0 + x1) / 2
    cy = (0.46 * OH) if tier == "panel" else (y0 + y1) / 2
    if tier != "panel" and corner.startswith("T"):
        cy = y0 + H_ / 2 + 2
    bx, by = int(cx - W_ / 2), int(cy - H_ / 2)
    pad = int(2 * pitch)
    lay = Image.new("RGBA", (W_ + 2 * pad, H_ + 2 * pad), (0, 0, 0, 0))
    lit = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    d, dl = ImageDraw.Draw(lay), ImageDraw.Draw(lit)
    fin = cr.get("finale") and t >= hits[-1]
    fin_k = math.exp(-(t - hits[-1]) / 0.5) if fin else 0.0
    edge = tuple(int(LIME_DK[i] + (VENUE[i] - LIME_DK[i]) * fin_k) for i in range(3))
    d.rounded_rectangle([pad, pad, pad + W_, pad + H_], radius=int(1.6 * pitch), fill=BOARD_BG + (int(205 * a_all),),
                        outline=edge + (int(230 * a_all),), width=max(2, int(0.22 * pitch)))
    r_dot = 0.36 * pitch

    def dot(px, py, col, alpha, glow):
        d.ellipse([px - r_dot, py - r_dot, px + r_dot, py + r_dot], fill=col + (int(255 * alpha),))
        if glow > 0:
            rg = r_dot * 1.5
            dl.ellipse([px - rg, py - rg, px + rg, py + rg], fill=AMBER_G + (int(255 * glow),))

    ox, oy = pad + m * pitch, pad + m * pitch
    for k, ((s, hs), (cells, wcols)) in enumerate(zip(items, dots)):
        if stack:
            gx, gy = ox + (cols - wcols) / 2 * pitch, oy + k * 10 * pitch
        else:
            gx, gy = ox + (sum(w for _, w in dots[:k]) + 4 * k) * pitch, oy
        on = [h for h in hs if t >= h]
        age = t - on[-1] if on else None
        all_cells = {(c, r) for c in range(wcols) for r in range(7)}
        litset = set(cells)
        for c, r in all_cells:
            px, py = gx + (c + 0.5) * pitch, gy + (r + 0.5) * pitch
            if age is not None and (c, r) in litset:
                col, b = led_color(age)
                if fin and t - hits[-1] < 3 / FPS:            # the last shout: the whole board goes white-hot
                    col, b = AMBER_HOT, 1.0
                dot(px, py, col, a_all, a_all * 0.8 * b)

            else:
                dot(px, py, AMBER_OFF, a_all * 0.55, 0)
    if lamps:                                             # a ballpark count: one lamp per shout
        n = len(hits)
        ly = oy + (rows - 3) * pitch if not lamps_right else oy + 3.5 * pitch
        span = (n - 1) * 4 * pitch
        for k, h in enumerate(hits):
            lx = pad + W_ / 2 - span / 2 + k * 4 * pitch if not lamps_right else ox + (cols - 4 * n + 2 + 4 * k) * pitch + 0.5 * pitch
            rr = 1.1 * pitch
            if t >= h:
                col, b = led_color(t - h)
                d.ellipse([lx - rr, ly - rr, lx + rr, ly + rr], fill=col + (int(255 * a_all),))
                rg = rr * 1.6
                dl.ellipse([lx - rg, ly - rg, lx + rg, ly + rg], fill=AMBER_G + (int(220 * a_all * b),))
            else:
                d.ellipse([lx - rr, ly - rr, lx + rr, ly + rr], outline=AMBER_OFF + (int(200 * a_all),),
                          width=max(2, int(0.25 * pitch)), fill=BOARD_BG + (int(120 * a_all),))
    can.alpha_composite(lit.filter(ImageFilter.GaussianBlur(max(2, 0.9 * pitch))), (bx - pad, by - pad))
    can.alpha_composite(lay, (bx - pad, by - pad))


# ---------------------------------------------------------------- CHEERS: a pint and a wine glass meet on "you"
# The liquids slosh (band leader's note 2026-11-26): each surface is a line through the glass axis at its fill height,
# level in the world at rest, tilted by phi = a damped oscillator (tau 0.35 s, 2.2 Hz) driven by the glass's own
# acceleration (so it tilts against the travel while it slides in) plus a sharper kick on the clink, with a small wave
# crest running across and two droplets. Everything is summed from the motion history: still a pure function of t.
SL_TAU, SL_W, SL_DT, SL_GAIN, SL_MAX = 0.35, 2 * math.pi * 2.2, 1 / 240, 25.0, 12.0
SL_ARRIVE = 9.0                                           # degrees, the slosh a glass carries in (it slides only a little)
SL_KICK = 7.0                                             # degrees, the clink's extra surge toward the other glass


def slosh(xf, t, H):
    """Surface angle (degrees, screen; + = left side high) of a glass whose base x is xf(s), from its last 1.5 s."""
    k1 = math.floor(t / SL_DT)
    s = (k1 - np.arange(int(1.5 / SL_DT))) * SL_DT
    X = np.array([xf(v) for v in np.concatenate(([s[0] + SL_DT], s, [s[-1] - SL_DT]))])
    a = (X[:-2] - 2 * X[1:-1] + X[2:]) / (SL_DT * SL_DT * H)      # acceleration in glass heights / s^2
    u = t - s
    h = np.exp(-u / SL_TAU) * np.sin(SL_W * u) / SL_W
    return SL_GAIN * float((a * h).sum()) * SL_DT


def surface(P, phi, L, crest=None, n=64):
    """A liquid surface through P at phi degrees, +-L px long, with an optional crest (s_c, amp, sigma) riding on it;
    returns (the surface points, the polygon of everything below it)."""
    ph = math.radians(phi)
    dx, dy, ux, uy = math.cos(ph), math.sin(ph), math.sin(ph), -math.cos(ph)
    pts = []
    for i in range(n + 1):
        sv = -L + 2 * L * i / n
        o = crest[1] * math.exp(-((sv - crest[0]) / crest[2]) ** 2) if crest else 0.0
        pts.append((P[0] + sv * dx + o * ux, P[1] + sv * dy + o * uy))
    below = pts + [(pts[-1][0] - 3 * L * ux, pts[-1][1] - 3 * L * uy), (pts[0][0] - 3 * L * ux, pts[0][1] - 3 * L * uy)]
    return pts, below


def on_surface(P, phi, sv, crest=None):
    ph = math.radians(phi)
    o = crest[1] * math.exp(-((sv - crest[0]) / crest[2]) ** 2) if crest else 0.0
    return P[0] + sv * math.cos(ph) + o * math.sin(ph), P[1] + sv * math.sin(ph) - o * math.cos(ph)


def clip_paint(lay, cav, col, below=None, line=None, width=1):
    """Paint col where the glass's inside (cav) meets the region below a surface, or a surface line: clipped to it."""
    xs, ys = [p[0] for p in cav], [p[1] for p in cav]
    bx0, by0 = max(0, int(min(xs)) - 2), max(0, int(min(ys)) - 2)
    bx1, by1 = min(lay.width, int(max(xs)) + 3), min(lay.height, int(max(ys)) + 3)
    if bx1 <= bx0 or by1 <= by0:
        return
    sh = lambda pts: [(x - bx0, y - by0) for x, y in pts]
    m1, m2 = Image.new("L", (bx1 - bx0, by1 - by0), 0), Image.new("L", (bx1 - bx0, by1 - by0), 0)
    ImageDraw.Draw(m1).polygon(sh(cav), fill=255)
    if below is not None:
        ImageDraw.Draw(m2).polygon(sh(below), fill=255)
    else:
        ImageDraw.Draw(m2).line(sh(line), fill=255, width=width, joint="curve")
    lay.paste(Image.new("RGBA", m1.size, col), (bx0, by0), ImageChops.multiply(m1, m2))


def crest_at(sl, w, H):
    """The clink's wave crest: starts at the clink-side wall, runs across the surface and dies out."""
    age = sl.get("age")
    if age is None or age > 0.8:
        return None
    return sl["side"] * (0.45 * w - w * age / 0.5), 0.05 * H * ss(age / 0.04) * math.exp(-age / 0.2), 0.07 * H


def droplets(d, P, phi, crest, w, H, sl, col, alpha):
    """Two droplets hop off the surface on the clink side and fall back in."""
    age = sl.get("age")
    if age is None or age > 0.5:
        return
    for vx, vy, r in ((0.25, 1.1, 0.020), (-0.10, 1.45, 0.015)):
        x0, y0 = on_surface(P, phi, sl["side"] * 0.30 * w, crest)
        x = x0 + sl["side"] * vx * H * age
        y = y0 - vy * H * age + 2.0 * H * age * age
        rr = r * H
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col + (int(235 * alpha * (1 - ss(age / 0.5))),))


def glass_poly(gx, gy, H, tilt, tw_k=0.60, bw_k=0.44):
    """Corners of a pint glass standing at (gx, gy) (base centre), height H, leaning by tilt degrees."""
    th = math.radians(tilt)
    co, si = math.cos(th), math.sin(th)

    def rot(x, y):                                       # y up is negative; positive tilt leans the top right
        return gx + x * co - y * si, gy + x * si + y * co

    tw, bw = tw_k * H, bw_k * H

    def width_at(fr):                                     # fr: 0 bottom .. 1 top
        return bw + (tw - bw) * fr

    return rot, width_at


def draw_glass(lay, gx, gy, H, tilt, alpha, t, t_bub, warm, fill_k=0.78, sl=None):
    rot, width_at = glass_poly(gx, gy, H, tilt)
    d = ImageDraw.Draw(lay)
    lw = max(2, int(0.035 * H))
    beer = BEER_W if warm else BEER
    sl = sl or {"phi": 0.0}

    def band(f0, f1):
        return [rot(-width_at(f0) / 2 + lw, -f0 * H), rot(width_at(f0) / 2 - lw, -f0 * H),
                rot(width_at(f1) / 2 - lw, -f1 * H), rot(-width_at(f1) / 2 + lw, -f1 * H)]

    phi, w95 = sl["phi"], width_at(0.95)                  # world angle: level at rest, plus the slosh
    crest = crest_at(sl, width_at(fill_k), H)
    P_b, P_f = rot(0, -fill_k * H), rot(0, -0.95 * H)
    cav = band(0.04, 0.985)                               # the glass's inside: beer and foam are clipped to it
    clip_paint(lay, cav, FOAM + (int(200 * alpha),), below=surface(P_f, phi, H, crest)[1])
    clip_paint(lay, cav, beer + (int(120 * alpha),), below=surface(P_b, phi, H, crest)[1])
    for k in range(4):                                    # the foam head's bumps ride the tilted surface
        cxp, cyp = on_surface(P_f, phi, -w95 / 2 + (k + 0.5) * w95 / 4, crest)
        r = 0.085 * H
        d.ellipse([cxp - r, cyp - r, cxp + r, cyp + r], fill=FOAM + (int(200 * alpha),))
    if t_bub is not None and t >= t_bub:                  # bubbles rise on the beat
        q = quarters(t_bub, t)
        for k in range(5):
            ph = (q * 0.5 + k / 5) % 1.0
            fx = (hsh(k, 7, int(gx) // 50) - 0.5) * 0.6 * width_at(0.3)
            bx, by = rot(fx + 0.04 * H * math.sin(6 * ph + k), -(0.08 + ph * (fill_k - 0.12)) * H)
            rb = 0.022 * H * (0.6 + 0.6 * ph)
            d.ellipse([bx - rb, by - rb, bx + rb, by + rb], outline=FOAM + (int(200 * alpha * (1 - ph)),), width=max(1, lw // 2))
    outline = [rot(-width_at(0) / 2, 0), rot(width_at(0) / 2, 0), rot(width_at(1) / 2, -H), rot(-width_at(1) / 2, -H)]
    d.line(outline + [outline[0]], fill=GLASS + (int(255 * alpha),), width=lw, joint="curve")
    hl = [rot(-width_at(0.15) / 2 + 2.2 * lw, -0.15 * H), rot(-width_at(0.85) / 2 + 2.2 * lw, -0.85 * H)]
    d.line(hl, fill=(255, 255, 255, int(150 * alpha)), width=max(1, lw // 2))
    droplets(d, P_b, phi, crest, width_at(fill_k), H, sl, beer, alpha)
    return rot(width_at(1) / 2, -H) if tilt >= 0 else rot(-width_at(1) / 2, -H)


def draw_wine(lay, gx, gy, H, tilt, alpha, fill_u=0.52, sl=None):
    """A stemmed red-wine glass in the pint's style and size: same height H, same rim width (so the clink geometry is
    the pint's), foot + stem to 0.40 H, then a round bowl; deep red wine with a lighter rim on its surface."""
    rot, _ = glass_poly(gx, gy, H, tilt)
    d = ImageDraw.Draw(lay)
    lw = max(2, int(0.035 * H))
    f_b = 0.40                                            # the bowl starts here (fraction of H)

    def bw(u):                                            # bowl width, u: 0 bowl bottom .. 1 rim
        if u <= 0.55:
            return H * (0.10 + 0.62 * math.sin(math.pi / 2 * u / 0.55) ** 0.6)
        return H * (0.72 - 0.12 * ((u - 0.55) / 0.45) ** 1.5)

    def side(u0, u1, sgn, inset=0.0, n=14):
        return [rot(sgn * (bw(u) / 2 - inset), -(f_b + u * (1 - f_b)) * H)
                for u in (u0 + (u1 - u0) * i / n for i in range(n + 1))]

    sl = sl or {"phi": 0.0}
    phi, w_s = sl["phi"], bw(fill_u)                      # world angle: level at rest, plus the slosh
    crest = crest_at(sl, w_s, H)
    P = rot(0, -(f_b + fill_u * (1 - f_b)) * H)
    cav = side(0.02, 0.99, -1, lw) + side(0.02, 0.99, 1, lw)[::-1]   # the bowl's inside: the wine is clipped to it
    pts, below = surface(P, phi, H, crest)
    clip_paint(lay, cav, WINE + (int(185 * alpha),), below=below)
    clip_paint(lay, cav, WINE_HI + (int(230 * alpha),), line=pts, width=max(2, int(0.75 * lw)))
    bowl = side(0, 1, -1)[::-1] + side(0, 1, 1)
    d.line(bowl, fill=GLASS + (int(255 * alpha),), width=lw, joint="curve")
    d.line([rot(-0.30 * H, -H), rot(0.30 * H, -H)], fill=GLASS + (int(200 * alpha),), width=max(1, lw // 2))
    d.line([rot(0, 0), rot(0, -f_b * H)], fill=GLASS + (int(255 * alpha),), width=lw)
    d.line([rot(-0.22 * H, 0), rot(0.22 * H, 0)], fill=GLASS + (int(255 * alpha),), width=lw)
    d.line([rot(-0.12 * H, -0.035 * H), rot(0.12 * H, -0.035 * H)], fill=GLASS + (int(150 * alpha),), width=max(1, lw // 2))
    d.line(side(0.25, 0.85, -1, 2.2 * lw, 8), fill=(255, 255, 255, int(150 * alpha)), width=max(1, lw // 2))
    droplets(d, P, phi, crest, w_s, H, sl, WINE_HI, alpha)
    return rot(0.30 * H, -H) if tilt >= 0 else rot(-0.30 * H, -H)


def cheers(can, ch, side_px, tier, t):
    t_me, t_go, t_you, t_off = ch["me"], ch["go"], ch["you"], ch["off"]
    c_prev, c_next = shot_span(t_you)                     # the toast lives in the clink's shot
    t_off = min(t_off, c_next - 0.5)
    if t < max(t_me - 0.02, c_prev) or t > t_off + 0.55 or t >= c_next:
        return
    side, corner = ch.get("side", "R"), ch.get("corner", "TR")
    x0, y0, x1, y1 = region(side, corner, side_px, tier)
    warm = bool(ch.get("warm"))
    if tier == "panel":
        Wr = min(x1 - x0, 875)
        H = 0.40 * min(Wr, 600)
        gy = 0.46 * OH + 0.5 * H
    else:
        H = 0.80 * (y1 - y0)
        Wr = min(x1 - x0, 2.6 * H + 0.4 * (x1 - x0))
        gy = y1 - 0.08 * (y1 - y0)
    cx = (x0 + x1) / 2
    a_out = 1 - ss((t - t_off) / 0.5)
    lay_w, lay_h = int(Wr + 2 * H), int(2.4 * H)
    lx0, ly0 = int(cx - lay_w / 2), int(gy - 1.9 * H)
    lay = Image.new("RGBA", (lay_w, lay_h), (0, 0, 0, 0))
    tilt_meet = 14.0
    rot, width_at = glass_poly(0, 0, H, tilt_meet)
    reach_x = width_at(1) / 2 * math.cos(math.radians(tilt_meet)) + H * math.sin(math.radians(tilt_meet))
    meet = cx - reach_x                                   # base x of the left glass when the rims touch at cx
    wait = cx - 0.30 * Wr
    start = x0 - 0.3 * H if tier == "panel" else cx - 0.5 * Wr + 0.35 * H
    swing = 0.22                                          # the toast: from waiting to the clink, in seconds
    clink = t_you

    def pos(t_in, sgn, t=t):
        u_in = ss((t - t_in) / 0.45)
        x = start + (wait - start) * u_in
        tl = 0.0
        a = ss((t - t_in) / 0.2)
        if t >= clink - swing:
            v = ss((t - (clink - swing)) / swing)
            x = wait + (meet - wait) * v
            tl = tilt_meet * v
        if t >= clink:
            r = ss((t - clink) / 0.25)
            x = meet - 0.03 * Wr * r
            tl = tilt_meet - 8 * r
        if sgn > 0:
            x = 2 * cx - x
            tl = -tl
        return x, tl, a

    tb = clink if t >= clink else None
    for t_in, sgn in ((t_me, -1), (t_go, 1)):
        if t < t_in - 0.02:
            continue
        x, tl, a = pos(t_in, sgn)
        age = t - clink if t >= clink else None           # the slosh: driven by this glass's motion, kicked on the clink
        kick = 0.0 if age is None else sgn * SL_KICK * (1 - math.exp(-age / 0.025)) * math.exp(-age / SL_TAU) * math.cos(SL_W * age)
        u = t - t_in                                      # it arrives tilted against its travel, then settles
        kick += -sgn * SL_ARRIVE * math.exp(-u / SL_TAU) * math.cos(SL_W * u) if u >= 0 else 0.0
        phi = slosh(lambda s_, ti=t_in, sg=sgn: pos(ti, sg, s_)[0], t, H) + kick
        sl = {"phi": max(-SL_MAX, min(SL_MAX, phi)), "age": age, "side": -sgn}
        if sgn < 0:                                       # the pint on "me", the wine glass on the next line
            draw_glass(lay, x - lx0, gy - ly0, H, tl, a * a_out, t, tb, warm, sl=sl)
        else:
            draw_wine(lay, x - lx0, gy - ly0, H, tl, a * a_out, sl=sl)
    if t >= clink:                                        # the clink: a spark, beer splashes left, wine right
        age = t - clink
        px, py = cx - lx0, gy - ly0 - H * math.cos(math.radians(tilt_meet)) - 0.02 * H
        d = ImageDraw.Draw(lay)
        if age < 0.3:
            k = 1 - age / 0.3
            for i in range(6):
                an = -math.pi / 2 + (i - 2.5) * 0.42
                r0, r1 = 0.08 * H, (0.20 + 0.25 * (1 - k)) * H
                d.line([(px + r0 * math.cos(an), py + r0 * math.sin(an)), (px + r1 * math.cos(an), py + r1 * math.sin(an))],
                       fill=(255, 255, 255, int(255 * k * a_out)), width=max(2, int(0.03 * H)))
        n = 16 if warm else 11
        for i in range(n):
            life = 0.55 + 0.25 * hsh(i, 3)
            if age > life:
                continue
            is_wine = i % 2 == 1
            an = -math.pi / 2 + (hsh(i, 1) * 0.5 + (0.05 if is_wine else -0.55)) * 2.2
            sp = (1.0 + 0.9 * hsh(i, 2)) * H
            x = px + math.cos(an) * sp * age
            y = py + math.sin(an) * sp * age + 2.6 * H * age * age
            rr = (0.025 + 0.025 * hsh(i, 4)) * H
            col = WINE_HI if is_wine else ((BEER_W if warm else BEER) if i % 4 == 0 else FOAM)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col + (int(240 * (1 - age / life) * a_out),))
    glow_paste(can, lay, (lx0, ly0), max(2, int(0.05 * H)), k=0.7)


# ---------------------------------------------------------------- CONFETTI: the turn
CONF_COLS = [VENUE, AMBER, (255, 255, 255), hx("#9BE36A"), hx("#FFD36B")]


def confetti(can, cf, side_px, tier, t):
    """A stadium confetti drop: paper falls from the top across the whole panel / corner, fluttering and flipping,
    a little burst from the word first. Pure function of t (every piece is hashed from its index)."""
    t0, dur = cf["t"], cf.get("dur", 3.2)
    if t < t0 or t > t0 + dur + 0.1 or t >= shot_span(t0)[1]:
        return
    age = t - t0
    sides = ["L", "R"] if cf.get("both") else [cf.get("side", "L")]
    corners = cf.get("corners") or (["TL", "TR"] if cf.get("both") else [cf.get("corner", "TL")])
    n = int(cf.get("n", 60))
    d = ImageDraw.Draw(can)
    for idx, (sd, cn) in enumerate(zip(sides, corners)):
        x0, y0, x1, y1 = region(sd, cn, side_px, tier)
        W_, H_ = x1 - x0, y1 - y0
        if tier == "panel":
            ytop, ybot, fall, sz, amp = -0.04 * OH, 0.99 * OH, 2.6, 0.05 * min(W_, 700), 0.06 * W_
        else:
            ytop, ybot, fall, sz, amp = 4.0, y1 + 0.9 * H_, 2.2, 0.13 * H_, 0.05 * W_
        span = ybot - ytop
        for i in range(n):
            delay = (0.85 if tier == "panel" else 0.7) * hsh(i, 11, idx)
            a_ = age - delay
            if a_ <= 0:
                continue
            v = span / (fall * (0.75 + 0.5 * hsh(i, 13, idx)))
            x = x0 + 0.04 * W_ + 0.92 * W_ * hsh(i, 12, idx)
            x += amp * math.sin(3.2 * a_ * (0.7 + 0.6 * hsh(i, 14, idx)) + 6.28 * hsh(i, 21, idx))
            y = ytop + v * a_
            if y > ybot:
                continue
            fade = ss(a_ / 0.12) * (1 - ss((a_ - (dur - delay - 0.6)) / 0.6))
            if tier != "panel":
                fade *= 1 - ss((y - y1) / (0.9 * H_))
            if fade <= 0.02:
                continue
            col = CONF_COLS[int(hsh(i, 15, idx) * len(CONF_COLS)) % len(CONF_COLS)]
            th = 4.0 * a_ * (0.5 + hsh(i, 16, idx)) + 6.28 * hsh(i, 17, idx)
            flip = abs(math.cos(6.0 * a_ * (0.6 + hsh(i, 18, idx)) + hsh(i, 19, idx) * 6.28))
            w, h = sz * (0.55 + 0.5 * hsh(i, 20, idx)), sz * 0.42 * (0.2 + 0.8 * flip)
            c, s_ = math.cos(th), math.sin(th)
            pts = [(x + px * c - py * s_, y + px * s_ + py * c) for px, py in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
            d.polygon(pts, fill=col + (int(235 * fade),))


# ---------------------------------------------------------------- COUPLE: the 2 is the two of them
def _two_path():
    """The numeral 2 as one hand-drawn stroke in a unit box (height 1, y down): ball terminal, the hook over the top,
    the downstroke, the base. Returns [(x, y, width)] and the arc-length fraction at each point."""
    pts = []
    for k in range(46):                                   # the hook: from the ball, up over the top, round to the right
        a = math.radians(155 + 240 * k / 45)
        pts.append((0.40 + 0.28 * math.cos(a), 0.30 + 0.28 * math.sin(a), 0.050 + 0.008 * k / 45))
    a_end = math.radians(395)                             # a swan-neck downstroke, bowed left: room under the hook
    p0, p1, p2 = (0.40 + 0.28 * math.cos(a_end), 0.30 + 0.28 * math.sin(a_end)), (0.36, 0.62), (0.06, 0.97)
    for k in range(1, 50):                                # the downstroke, thickening like a brush pressed down
        u = k / 49
        pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
                    (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1],
                    0.058 + 0.030 * math.sin(math.pi * u * 0.8)))
    q0, q1, q2 = p2, (0.42, 0.89), (0.92, 0.94)
    for k in range(1, 45):                                # the base: the floor they stand on, tapering out
        u = k / 44
        pts.append(((1 - u) ** 2 * q0[0] + 2 * (1 - u) * u * q1[0] + u * u * q2[0],
                    (1 - u) ** 2 * q0[1] + 2 * (1 - u) * u * q1[1] + u * u * q2[1], 0.062 - 0.040 * u))
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return pts, [v / L[-1] for v in L]


TWO_PATH = _two_path()
TWO_BASE0 = 46 + 49                                       # index where the base starts


def _figure(d, fx, fy, S, lean, col, alpha, scale=1.0):
    """A small standing figure of light (head and a soft A-line body), feet at (fx, fy), leaning by lean degrees."""
    if alpha <= 0.01:
        return
    th = math.radians(lean)
    co, si = math.cos(th), math.sin(th)
    h, k = 0.27 * S * scale, S * scale

    def rot(x, y):                                        # y up is negative; positive lean tips the head right
        return fx + x * co - y * si, fy + x * si + y * co

    body = []
    for i in range(13):                                   # rounded shoulders down to a wider hem
        a = math.pi + math.pi * i / 12
        body.append(rot(0.036 * k * math.cos(a), -0.70 * h + 0.030 * k * math.sin(a)))
    body += [rot(0.056 * k, -0.02 * h), rot(-0.056 * k, -0.02 * h)]
    d.polygon(body, fill=col + (int(240 * alpha),))
    hx_, hy_ = rot(0, -0.70 * h - 0.090 * k)
    r = 0.046 * k
    d.ellipse([hx_ - r, hy_ - r, hx_ + r, hy_ + r], fill=col + (int(240 * alpha),))


def couple(can, e, side_px, tier, t):
    """The 2 is the couple: a lime script numeral drawn as one line around two small figures of light, the base
    closing under both on the number word while they lean together into an amber warmth. Pure function of t."""
    cp = e["cfg"]["couple"]
    wt = {norm(w): ts for w, ts in e["words"]}
    t_one = wt.get(norm(cp["alone"]), e["start"])
    t_two = wt.get(norm(cp["word"]), t_one + 0.8)
    c_prev, c_next = shot_span(t_two)                     # lives in the shot of the number word
    t_off = min(cp.get("off", t_two + 3.5), c_next - 0.7)
    if t < max(t_one - 0.05, c_prev) or t > t_off + 0.62 or t >= c_next:
        return
    if tier == "panel":                                   # the lower half of the line's side panel
        x0, y0, x1, y1 = region(cp.get("side", "L"), "TL", side_px, tier)
        S = min(0.62 * (x1 - x0), 0.30 * OH)
        ox, oy = (x0 + x1) / 2 - 0.46 * S, 0.50 * OH
    else:                                                 # under the line, on the dark wall, clear of every face
        ox, oy, S = cp["at"]
    a_out = 1 - ss((t - t_off) / 0.6)
    pad = int(0.25 * S)
    W_, H_ = int(1.15 * S) + 2 * pad, int(1.05 * S) + 2 * pad
    lx0, ly0 = int(ox) - pad, int(oy) - pad
    lime = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    figs = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))

    def P(x, y):                                          # the 2 is drawn 1.2x wide: room under its hook for two
        return pad + 1.2 * x * S, pad + y * S

    pts, fr = TWO_PATH
    # the line draws from just after the alone-word and closes its base exactly on the number word
    t_draw0 = t_one + 0.15
    v = ss(cl((t - t_draw0) / max(0.2, t_two - t_draw0)))
    if v > 0.005:
        d = ImageDraw.Draw(lime)
        bx, by = P(pts[0][0], pts[0][1])                   # the ball terminal, as in the jersey script
        rb = 0.062 * S * ss(v / 0.08)
        d.ellipse([bx - rb, by - rb, bx + rb, by + rb], fill=VENUE + (255,))
        for (xa, ya, _), (xb, yb, wb), fb in zip(pts, pts[1:], fr[1:]):
            if fb > v:
                break
            (ax, ay), (bx2, by2) = P(xa, ya), P(xb, yb)
            d.line([(ax, ay), (bx2, by2)], fill=VENUE + (255,), width=max(2, int(wb * S)))
            r = wb * S / 2
            d.ellipse([bx2 - r, by2 - r, bx2 + r, by2 + r], fill=VENUE + (255,))

    def floor(x):                                         # the top of the base under x: they stand on the 2
        p = min(pts[TWO_BASE0:], key=lambda q: abs(q[0] - x))
        return p[1] - p[2] / 2

    dg = ImageDraw.Draw(figs)
    lean_k = ss((t - (t_two - 0.22)) / 0.30)              # they lean together, landing on the number word
    f1x = 0.64                                            # one: alone on the alone-word, in the 2's shelter
    _figure(dg, *P(f1x, floor(f1x)), S, 2.0 + 7.0 * lean_k, FOAM, ss((t - t_one) * FPS / 9), 1.12)
    t2_in = t_one + 0.35                                  # two: walks in from the right while the line draws
    if t >= t2_in:
        u2 = ss((t - t2_in) / max(0.2, t_two - 0.1 - t2_in))
        f2x = 0.805 + 0.10 * (1 - u2)
        _figure(dg, *P(f2x, floor(min(f2x, 0.90))), S, -2.0 - 7.0 * lean_k, FOAM, ss((t - t2_in) / 0.25), 1.05)
    if t >= t_two - 0.15:                                 # the amber warmth blooms where they touch, breathing per bar
        bloom = ss((t - (t_two - 0.15)) / 0.6)
        breathe = 0.88 + 0.12 * math.cos(2 * math.pi * bars_since(t_two, t))
        warm = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
        cxw, cyw = P(0.72, 0.68)
        rw = 0.34 * S
        ImageDraw.Draw(warm).ellipse([cxw - rw, cyw - rw, cxw + rw, cyw + rw],
                                     fill=AMBER + (int(230 * bloom * breathe * a_out),))
        can.alpha_composite(warm.filter(ImageFilter.GaussianBlur(0.12 * S)), (lx0, ly0))
    if lime.getbbox():
        glow_paste(can, fade_alpha(lime, a_out), (lx0, ly0), max(3, int(0.05 * S)), k=0.8)
    fg = Image.new("RGBA", figs.size, AMBER + (0,))
    fg.putalpha(figs.getchannel("A"))
    can.alpha_composite(fade_alpha(fg.filter(ImageFilter.GaussianBlur(max(3, int(0.04 * S)))), a_out), (lx0, ly0))
    can.alpha_composite(fade_alpha(figs, a_out), (lx0, ly0))


# ---------------------------------------------------------------- the frame
def draw(t, evs, side_px, beat0, beat):
    can = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    routed = []
    for e in evs:
        r, tier = route(e, side_px)
        if r is not None:
            routed.append((r, tier))
    conf = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    for r, tier in routed:                                # confetti behind the words
        if r["cfg"].get("confetti"):
            confetti(conf, r["cfg"]["confetti"], side_px, tier, t)
    has_conf = conf.getbbox() is not None
    txt = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    occ = np.zeros((OH, OW), np.float32) if has_conf else None
    for r, tier in routed:
        c = r["cfg"]
        tx = c.get("text_exit") or r.get("exit") or r["end"]
        ws = r["words"]
        c_prev, c_next = shot_span((ws[0][1] + ws[-1][1]) / 2)   # the line lives in the shot it is sung in
        tx = min(tx, c_next - DISS)                       # dissolved by the next room cut, never carried over it
        if max(r["start"] - 0.1, c_prev) <= t <= tx + DISS and t < c_next:
            k = 1.0 - ss((t - (tx - 0.1)) / (DISS + 0.1))
            r2 = dict(r, exit=tx + DISS + 0.2)
            r2["cfg"] = dict(c, soft=True)
            with ours():
                img = B.draw(t, [r2], side_px, ST, blocks=blocks)
            if has_conf:                                  # the words hide the paper behind them, also while they dissolve
                occ = np.maximum(occ, np.asarray(img.getchannel("A"), np.float32) / 255.0 * min(1.0, 2.0 * k))
            txt.alpha_composite(fade_alpha(img, k))
    if has_conf:
        a = np.array(conf)
        a[..., 3] = (a[..., 3].astype(np.float32) * (1.0 - occ)).astype(np.uint8)
        can.alpha_composite(Image.fromarray(a, "RGBA"))
    can.alpha_composite(txt)
    for r, tier in routed:                                # the room's answers, and the glasses
        c = r["cfg"]
        if c.get("cheers"):
            cheers(can, c["cheers"], side_px, tier, t)
        if c.get("couple"):
            couple(can, r, side_px, tier, t)
        for cr in (c.get("crowd") or []):
            board(can, cr, side_px, tier, t)
    return can
