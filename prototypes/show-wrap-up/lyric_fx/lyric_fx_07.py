"""Talk Dirty To Me: "Drive-In After Curfew" (kinetic-typography spec metadata/specs/07.md, 2026-11-26), on the shared base.
Poison's 1987 party song (glam hot pink on black) crossed with the 50s drive-in it sings about: the phrases are an 80s
geometric italic (Century Gothic Bold Italic) in warm white with a turquoise neon glow; the hiding places are lit up
as 50s show-card signage (Showcard Gothic) in neon tubes; the hook word is a hot-pink neon script (Magneto Bold, a
50s chrome-car script) that flickers on like a tube being switched on and hums on every quarter note. Harsh song:
features slam in (2-frame overshoot + flash) and every line cuts out 0.27 s after its last word.
Signatures (every special word comes from the annotation cfg; no lyric is typed here):
  NEON    the hook word (cfg "neon"): flicker-on (on / off / on / dim / on over 5 frames, white flash on frame 0),
          then a hum on every quarter note (+7 %, +12 % on the bar line, growing with the chorus count n); a turquoise
          neon swash draws on under it over one beat.
  ARROW   the drive-in (cfg "arrow"): a 50s drive-in arrow in neon tubes points at the sign; its 4 + n chevron
          segments light one per quarter note (the chase), and re-flash when the word is sung again.
  CHROME  the old man's car (cfg "chrome"): the sign in chrome with a glint that sweeps across it once per bar.
  RUSTLE  the bushes (cfg "rustle"): lime-green sign letters (the venue's colour) that rustle on every quarter note.
  MORE    (cfg "more"): hot pink, grows a little on every quarter note while it is up ("more and more"); a repeat
          inside the line comes in bigger.
  STAIRS  the basement (cfg "stairs"): the letters step down one by one, like going down the stairs, over one beat.
  LOCK    the cellar door (cfg "lock" = the word that locks it): a neon padlock stands open beside the sign and its
          shackle snaps shut on that word, on the beat, with a flash.
  PHONE   the telephone (cfg "phone"): a neon handset that rings (tilts and throws ring marks) on every quarter note,
          a nod to the official video's phone-call opener.
  BUBBLE  the spoken guitar cue (cfg "bubble"): the words in a hot-pink speech bubble that points to the side the
          guitarist stands on.
  CHANT   the closing hook the room sings (cfg "chant"): the neon hook on both panels / a corner, bigger each repeat.
Both tiers for every line: a corner line (cfg pic) moves to the side panel when the shot has panels, and a panel
line falls back to its corner (cfg pic_alt) when it has none. Every frame is a pure function of t."""
import contextlib
import json
import math
import os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import lyric_fx_base as B
import lyric_fx_triste as T
from lyric_fx_summer import letters, slam, flash_word, norm, OW, OH, FPS, hx, ss, hsh, font

LEAD7, SIGN7, SCRIPT7 = "GOTHICBI.TTF", "SHOWG.TTF", "MAGNETOB.TTF"
ST = B.style("#FFF6EA", "#86BC4D", "#FF4FAE", "#C2006B", ["talk", "dirty"])   # glow: the venue's own lime (venue site accent)
PINK, PINK_G, PINK_CORE = hx("#FF3FA4"), hx("#E0007A"), hx("#FFE3F2")
TEAL, TEAL_G = hx("#7DF6FF"), hx("#00A8CC")
VENUE, LIME_G = hx("#D8F59A"), hx("#62A042")         # the venue's logo gradient (#A7CB44 -> #62A042)
CHROME, CHROME_G = hx("#FFE2B0"), hx("#D39230")     # the venue's secondary amber: an old car's chrome under bar light
WHITE = (255, 255, 255)
PANEL_LAYOUT = 530.0             # a corner line moved onto a side panel is laid out at the narrowest panel (no re-wrap)
# The corrected GoPro1 picture can sit inside a blurred border (up to ~4.5 % per side): corner text keeps inside it
# (the same inner boxes QA validated for this show on Summer Of '69). Registered under this song's keys only.
INNER = {"TL": (130, 60, 860, 325), "TR": (1700, 60, 2430, 325), "BL": (130, 1030, 590, 1350), "BR": (2000, 1030, 2440, 1350)}
for _k, _b in INNER.items():
    B.PIC_BOXES.setdefault("07" + _k, _b)


@contextlib.contextmanager
def ours():
    """This song's faces for the shared layout (restored afterwards, so other songs' modules are untouched)."""
    old = B.LEAD_F, B.FEAT_F
    B.LEAD_F, B.FEAT_F = LEAD7, SIGN7
    try:
        yield
    finally:
        B.LEAD_F, B.FEAT_F = old


# ---------------------------------------------------------------- the quarter-note grid (song map bars / 4)
_Q = {}


def grid(num):
    if num not in _Q:
        bars = json.load(open(os.path.join(T.W_, "metadata", "song_map", num + ".json"), encoding="utf-8"))["bars"]
        qt, qd = [], []
        for a, b in zip(bars, bars[1:]):
            for k in range(4):
                qt.append(a + (b - a) * k / 4)
                qd.append(k == 0)
        qt.append(bars[-1]); qd.append(True)
        _Q[num] = (np.array(qt), np.array(qd))
    return _Q[num]


def kick(num, ts, t, tau=0.16):
    """Kick from the latest quarter note in (ts + 0.12, t]: (value 1 -> 0, on the bar line?, count, age)."""
    qt, qd = grid(num)
    i = int(np.searchsorted(qt, t, "right")) - 1
    if i < 0 or qt[i] <= ts + 0.12:
        return 0.0, False, 0, 9.0
    k = i - int(np.searchsorted(qt, ts + 0.12, "right")) + 1
    return math.exp(-(t - qt[i]) / tau), bool(qd[i]), k, t - qt[i]


def quarters(num, ts, t):
    """Continuous quarter-note count from ts to t."""
    qt, _ = grid(num)
    def pos(x):
        i = int(np.clip(np.searchsorted(qt, x) - 1, 0, len(qt) - 2))
        return i + (x - qt[i]) / (qt[i + 1] - qt[i])
    return pos(t) - pos(ts)


def qlen(num, t):
    qt, _ = grid(num)
    i = int(np.clip(np.searchsorted(qt, t) - 1, 0, len(qt) - 2))
    return float(qt[i + 1] - qt[i])


def next_q(num, t, within=0.30):
    """The first quarter note at or after t (within `within` s), else t: effects land on the beat."""
    qt, _ = grid(num)
    j = int(np.searchsorted(qt, t - 0.02))
    return float(qt[j]) if j < len(qt) and qt[j] <= t + within else t


# ---------------------------------------------------------------- helpers
def word_text(e, key, nth=0):
    hits = [w for w, _ in e["words"] if norm(w) == key]
    return B.disp(hits[min(nth, len(hits) - 1)]) if hits else key


def fit(fname, size, txt, lim):
    return size * min(1.0, lim / max(1.0, font(fname, size).getlength(txt)))


def limits(geo, cx, Wp):
    """Horizontal room (x0, x1) and vertical room (y0, y1) of the line: its corner box, or its panel."""
    if "_box" in geo:
        return geo["_box"]
    return cx - 0.5 * Wp, 0.03 * OH, cx + 0.5 * Wp, 0.97 * OH


def xa_of(cfg, t):
    return 0.5 if t >= cfg["exit"] else 1.0


def tube(front, pts, width, col, gcol, alpha, closed=False, glow=1.0):
    """A neon tube along pts: a blurred coloured halo, the tube, and a hot white core."""
    if alpha <= 0.01 or len(pts) < 2:
        return
    if closed:
        pts = list(pts) + [pts[0]]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    pad = int(3 * width + 12)
    x0, y0 = int(min(xs)) - pad, int(min(ys)) - pad
    w, h = int(max(xs)) - x0 + pad, int(max(ys)) - y0 + pad
    loc = [(x - x0, y - y0) for x, y in pts]
    g = Image.new("RGBA", (max(2, w), max(2, h)), (0, 0, 0, 0))
    ImageDraw.Draw(g).line(loc, fill=gcol + (int(230 * min(1.0, glow) * alpha),), width=int(width * 2.6), joint="curve")
    g = g.filter(ImageFilter.GaussianBlur(max(2.0, 1.4 * width)))
    d = ImageDraw.Draw(g)
    d.line(loc, fill=col + (int(255 * alpha),), width=max(2, int(width)), joint="curve")
    d.line(loc, fill=WHITE + (int(200 * alpha),), width=max(1, int(width * 0.35)), joint="curve")
    front.alpha_composite(g, (x0, y0))


def neon_text(front, txt, fname, size, col, gcol, cx, cy, num, t, alpha, glow=1.0, rot=0.0, track=0.02):
    """Neon letters: a white-hot core in the tube colour with a wide halo, letters riding the audio."""
    letters(front, txt, fname, size, col, gcol, cx, cy, num, t, alpha=alpha, glow=glow, sig=max(10, 0.10 * size),
            rot_word=rot, lift=0.03, grow=0.06, track=track)


FLICK = [1.0, 0.12, 1.0, 0.35, 1.0]          # a tube switching on: on / off / on / dim / on


def flicker(age):
    fr = int(age * FPS)
    return FLICK[fr] if 0 <= fr < len(FLICK) else 1.0


# ---------------------------------------------------------------- NEON: the hook word, a hot-pink neon script
def neon(front, e, cfg, geo, Wb, t, num, lim):
    key = cfg.get("neon")
    if not key or key not in geo:
        return
    wx, cy, sz, wd, ts = geo[key]
    if t < ts - 0.02:
        return
    n = min(cfg.get("n", 1), 6)
    xa = xa_of(cfg, t)
    txt = word_text(e, key).lower()
    S = fit(SCRIPT7, sz * (1.30 + 0.06 * (n - 1)), txt, min(0.88 * Wb, lim[2] - lim[0] - 16))
    age = t - ts
    sc, fl, gm = slam(age)
    kv, down, k, _ = kick(num, ts, t)
    sc *= 1 + (0.12 if down else 0.07) * kv * (1 + 0.15 * (n - 1))
    a = flicker(age) * xa
    neon_text(front, txt, SCRIPT7, S * sc, PINK_CORE, PINK_G, wx, cy, num, t, a, glow=min(1.8, 0.9 * gm + 0.8 * kv),
              rot=-4)
    if fl:
        flash_word(front, txt, SCRIPT7, S * sc, wx, cy, fl * xa)
    # the swash: a turquoise tube drawn on under the word over one quarter... one beat (two quarters), from the beat
    t0 = next_q(num, ts + 0.05)
    p = ss((t - t0) / (2 * qlen(num, t0))) if t >= t0 else 0.0
    if p > 0:
        half = 0.5 * font(SCRIPT7, S).getlength(txt) * 1.05
        y = cy + 0.50 * S
        N = 40
        pts = []
        for i in range(int(N * p) + 1):
            u = i / N
            x = wx - half + 2 * half * u
            pts.append((x, y + 0.10 * S * math.sin(math.pi * (2.2 * u - 0.1)) - 0.18 * S * u * u))
        tube(front, pts, max(4, 0.05 * S), TEAL, TEAL_G, xa * (0.9 + 0.1 * kv), glow=0.8 + 0.5 * kv)


# ---------------------------------------------------------------- ARROW: the drive-in sign's chasing arrow
def arrow(front, e, cfg, geo, Wb, t, num, lim, pn):
    key = cfg.get("arrow")
    ks = [g for g in geo.get("_keys", []) if g[0] is not None]
    hit = [g for g in ks if abs(g[4] - next((ts for w, ts in e["words"] if norm(w) == key), -99)) < 0.05]
    if not key or not hit:
        return
    wx, cy, sz, wd, ts = hit[0]
    if t < ts - 0.02:
        return
    n = min(cfg.get("n", 1), 4)
    xa = xa_of(cfg, t)
    x0, y0, x1, y1 = lim
    # the arrow points at the sign from the free side (the outer side of a panel; the roomier side of a corner)
    left_room, right_room = (wx - wd / 2) - x0, x1 - (wx + wd / 2)
    s = 1 if left_room >= right_room else -1           # +1: arrow sits on the left, pointing right
    room = max(left_room, right_room)
    L = min(0.95 * sz * (1 + 0.1 * n), room - 24)
    vertical = L < 0.55 * sz
    segs = 4 + n
    # repeats of the word inside the line re-fire the chase
    reps = [ts2 for w, ts2 in e["words"] if norm(w) == key and ts2 <= t + 0.02]
    t_last = max(reps) if reps else ts
    lit = quarters(num, t_last, t)
    # the drive-in screen: a rounded screen frame powers on around the sign (the room's own projector screens / TVs)
    fx0, fx1 = max(x0 + 4, wx - wd / 2 - 0.14 * sz), min(x1 - 4, wx + wd / 2 + 0.14 * sz)
    fy0, fy1 = cy - 0.66 * sz, cy + 0.62 * sz
    rr = 0.12 * sz
    frame = []
    for (qx, qy, a0) in ((fx1 - rr, fy0 + rr, -90), (fx1 - rr, fy1 - rr, 0), (fx0 + rr, fy1 - rr, 90), (fx0 + rr, fy0 + rr, 180)):
        frame += [(qx + rr * math.cos(math.radians(a0 + 90 * i / 6)), qy + rr * math.sin(math.radians(a0 + 90 * i / 6))) for i in range(7)]
    tube(front, frame, max(3, 0.03 * sz), TEAL, TEAL_G, 0.85 * flicker(t - ts) * xa, closed=True, glow=0.7)
    if vertical:                                       # no side room: the arrow drops onto the sign from above
        ax, ay = wx, cy - 0.85 * sz
        tip = (ax, ay + 0.20 * sz)
        for j in range(segs):
            a_ = (0.35 + 0.65 * (1.0 if j <= lit else 0.0)) * xa
            yy = ay - (segs - j) * 0.16 * sz
            w_ = 0.16 * sz
            tube(front, [(ax - w_, yy - 0.08 * sz), (ax, yy), (ax + w_, yy - 0.08 * sz)], max(3, 0.035 * sz), TEAL, TEAL_G, a_)
        return
    tip_x = wx - s * (wd / 2 + 0.10 * sz)
    base_x = tip_x - s * L
    step = (tip_x - base_x) / segs
    h = 0.30 * sz
    for j in range(segs):                              # chevrons from the tail to the tip, one per quarter
        on = j <= lit
        a_ = (0.30 + 0.70 * (1.0 if on else 0.0)) * xa
        xx = base_x + step * (j + 0.6)
        tube(front, [(xx - s * 0.12 * sz, cy - h), (xx, cy), (xx - s * 0.12 * sz, cy + h)], max(3, 0.045 * sz),
             PINK_CORE if on and j == int(lit) % segs else TEAL, TEAL_G, a_, glow=1.2 if on else 0.6)
    if (t - t_last) * FPS < 2:                         # the re-fire flash
        tube(front, [(base_x, cy), (tip_x, cy)], max(3, 0.03 * sz), WHITE, TEAL_G, 0.8 * xa)


# ---------------------------------------------------------------- custom sign words (CHROME, RUSTLE, MORE, STAIRS)
def sign_word(front, e, cfg, geo, key, Wb, t, num, lim, mode, nth=0):
    hits = [g for g in geo.get("_keys", []) if norm(word_text(e, key, nth)) == key]
    times = [ts for w, ts in e["words"] if norm(w) == key]
    if key not in geo or not times:
        return
    for i, ts_w in enumerate(times):
        g = next((g for g in geo.get("_keys", []) if abs(g[4] - ts_w) < 0.03), None)
        if g is None:
            continue
        wx, cy, sz, wd, ts = g
        if t < ts - 0.02:
            continue
        xa = xa_of(cfg, t)
        n = min(cfg.get("n", 1), 4)
        txt = B.disp(word_text(e, key, i)).upper()
        S0 = fit(SIGN7, sz, txt, min(0.86 * Wb, lim[2] - lim[0] - 16))
        age = t - ts
        sc, fl, gm = slam(age)
        kv, down, k, _ = kick(num, ts, t)
        f = font(SIGN7, S0)
        ws = [f.getlength(c) for c in txt]
        total = sum(ws)
        if mode == "more":                             # grows on every quarter note while it is up; a repeat is bigger
            grow = min(0.30, 0.045 * max(0.0, quarters(num, ts, t)))
            S = fit(SIGN7, S0 * (1 + 0.12 * i) * (1 + grow), txt, min(0.88 * Wb, lim[2] - lim[0] - 16))
            S *= sc * (1 + 0.06 * kv)
            neon_text(front, txt, SIGN7, S, PINK_CORE, PINK_G, wx, cy, num, t, xa, glow=0.9 * gm + 0.5 * kv, rot=-3)
            if fl:
                flash_word(front, txt, SIGN7, S, wx, cy, fl * xa)
            continue
        if mode == "chrome":                           # chrome sign + a glint sweeping across once per bar
            lay = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
            neon_text(lay, txt, SIGN7, S0 * sc, CHROME, CHROME_G, wx, cy, num, t, xa, glow=0.7 * gm)
            ph = (quarters(num, ts, t) / 4.0) % 1.0
            gx = wx - 0.7 * total + 1.4 * total * ss(ph / 0.6)
            if ph < 0.6:
                band = Image.new("L", (OW, OH), 0)
                bw = 0.18 * S0
                ImageDraw.Draw(band).polygon([(gx - bw, cy + 0.8 * S0), (gx + 0.2 * S0 - bw, cy - 0.8 * S0),
                                              (gx + 0.2 * S0 + bw, cy - 0.8 * S0), (gx + bw, cy + 0.8 * S0)], fill=235)
                m = ImageChops.multiply(band, lay.getchannel("A"))
                shine = Image.new("RGBA", (OW, OH), WHITE + (0,))
                shine.putalpha(m)
                lay.alpha_composite(shine)
            front.alpha_composite(lay)
            if fl:
                flash_word(front, txt, SIGN7, S0 * sc, wx, cy, fl * xa)
            continue
        x = wx - total * sc / 2
        N = max(1, len(txt) - 1)
        for j, ch in enumerate(txt):
            dy, rot = 0.0, 0.0
            if mode == "rustle":                       # each quarter note shakes the leaves (letters) a little
                dec = math.exp(-(t - (t - 0 if k == 0 else t)) / 0.2) * kv
                rot = (hsh(k, j, 7) - 0.5) * 16 * kv
                dy = (hsh(k, j, 9) - 0.5) * 0.10 * S0 * kv
            elif mode == "stairs":                     # letters step down one by one over one beat (two quarters)
                u = ss(quarters(num, ts, t) / 2 - 0.6 * j / N)
                dy = 0.075 * S0 * j * u
            col, gcol = (VENUE, LIME_G) if mode == "rustle" else (TEAL, TEAL_G)
            if ch != " ":
                spr = T._letter(SIGN7, ch, S0 * sc, col, gcol, min(1.0, 0.75 * gm), max(10, 0.10 * S0))
                spr = T._fade(spr, xa, 0, rot)
                front.alpha_composite(spr, (int(x + ws[j] * sc / 2 - spr.width / 2), int(cy + dy - spr.height / 2)))
            x += ws[j] * sc
        if fl:
            flash_word(front, txt, SIGN7, S0 * sc, wx, cy, fl * xa)


# ---------------------------------------------------------------- LOCK: a neon padlock snaps shut on the beat
def padlock(front, e, cfg, geo, Wb, t, num, lim):
    key = cfg.get("lock")
    ks = geo.get("_keys", [])
    if not key or not ks:
        return
    t_lock = next((ts for w, ts in e["words"] if norm(w) == key), None)
    if t_lock is None:
        return
    t_lock = next_q(num, t_lock, 0.25)
    t0 = min(g[4] for g in ks)
    if t < t0 - 0.02:
        return
    xa = xa_of(cfg, t)
    # beside the widest sign row, on its roomier side; below the stack when there is no side room
    wx, cy, sz, wd, _ = max(ks, key=lambda g: g[3])
    x0, y0, x1, y1 = lim
    S = 0.95 * sz
    side_room = max((wx - wd / 2) - x0, x1 - (wx + wd / 2))
    if side_room >= 0.85 * S + 24:
        s = -1 if (wx - wd / 2) - x0 >= x1 - (wx + wd / 2) else 1
        px = wx + s * (wd / 2 + 0.12 * sz + 0.36 * S)
        py = cy + 0.05 * S
    else:
        bottom = max(g[1] + 0.6 * g[2] for g in ks)
        px, py = wx, min(bottom + 0.75 * S, y1 - 0.4 * S)
    bw, bh = 0.62 * S, 0.50 * S
    fr = (t - t_lock) * FPS
    shut = ss(fr / 2) if fr >= 0 else 0.0
    lift = 0.20 * S * (1 - shut)
    body = [(px - bw / 2, py - bh / 2), (px + bw / 2, py - bh / 2), (px + bw / 2, py + bh / 2), (px - bw / 2, py + bh / 2)]
    col = PINK_CORE if fr >= 0 else TEAL
    gcol = PINK_G if fr >= 0 else TEAL_G
    w_ = max(4, 0.06 * S)
    tube(front, body, w_, col, gcol, xa, closed=True, glow=1.4 if 0 <= fr < 4 else 0.9)
    r = 0.22 * S
    sh = [(px - r + 2 * r * (1 - math.cos(math.pi * i / 16)) / 2, py - bh / 2 - lift - r * math.sin(math.pi * i / 16) - 0.10 * S)
          for i in range(17)]
    sh = [(px - r, py - bh / 2 - lift + 0.02 * S)] + sh + [(px + r, py - bh / 2 - lift - 0.02 * S if shut < 1 else py - bh / 2)]
    tube(front, sh, w_, col, gcol, xa)
    tube(front, [(px, py - 0.03 * S), (px, py + 0.12 * S)], w_, col, gcol, xa)       # keyhole
    if 0 <= fr < 3:                                    # the snap: a flash and four sparks
        d = ImageDraw.Draw(front)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            r0, r1 = 0.55 * S, (0.75 + 0.15 * fr) * S
            d.line([(px + r0 * math.cos(a), py + r0 * math.sin(a)), (px + r1 * math.cos(a), py + r1 * math.sin(a))],
                   fill=WHITE + (int(230 * (1 - fr / 3) * xa),), width=max(3, int(0.04 * S)))


# ---------------------------------------------------------------- PHONE: a ringing neon handset
def phone(front, e, cfg, geo, Wb, t, num, lim):
    key = cfg.get("phone")
    if not key or key not in geo:
        return
    wx, cy, sz, wd, ts = geo[key]
    if t < ts - 0.02:
        return
    xa = xa_of(cfg, t)
    x0, y0, x1, y1 = lim
    S = 0.95 * sz
    side_room = max((wx - wd / 2) - x0, x1 - (wx + wd / 2))
    if side_room >= 1.0 * S + 24:
        s = -1 if (wx - wd / 2) - x0 >= x1 - (wx + wd / 2) else 1
        px, py = wx + s * (wd / 2 + 0.15 * sz + 0.45 * S), cy
    else:
        px, py = wx, min(cy + 0.65 * sz + 0.55 * S, y1 - 0.45 * S)
    kv, down, k, _ = kick(num, ts, t)
    ang = math.radians((8 if k % 2 else -8) * kv)      # it rings: a tilt that alternates on every quarter note
    pts = []
    for i in range(21):                                # the handle: a shallow arc
        a = math.pi * (0.15 + 0.7 * i / 20)
        pts.append((-0.42 * S * math.cos(a), -0.20 * S * math.sin(a) + 0.08 * S))
    ear = [(-0.42 * S * math.cos(math.pi * 0.15), 0.0), (-0.42 * S * math.cos(math.pi * 0.85), 0.0)]
    def rot(p):
        return (px + p[0] * math.cos(ang) - p[1] * math.sin(ang), py + p[0] * math.sin(ang) + p[1] * math.cos(ang))
    tube(front, [rot(p) for p in pts], max(5, 0.10 * S), TEAL, TEAL_G, xa)
    for ex, ey in ear:                                 # ear and mouth pieces
        cups = [rot((ex + 0.13 * S * math.cos(2 * math.pi * j / 14), ey + 0.07 * S + 0.07 * S * math.sin(2 * math.pi * j / 14)))
                for j in range(14)]
        tube(front, cups, max(4, 0.06 * S), TEAL, TEAL_G, xa, closed=True)
    if kv > 0.15:                                      # ring marks
        for s2 in (-1, 1):
            for j in range(2):
                r = (0.62 + 0.14 * j) * S
                arc = [(px + s2 * r * math.cos(a), py - 0.05 * S + r * math.sin(a)) for a in np.linspace(-0.45, 0.45, 8)]
                tube(front, arc, max(3, 0.035 * S), PINK_CORE, PINK_G, xa * kv)


# ---------------------------------------------------------------- BUBBLE: the spoken cue to the guitarist
def bubble(front, e, cfg, geo, Wb, t, num, lim):
    ks = geo.get("_keys", [])
    if not cfg.get("bubble") or not ks:
        return
    t0 = min(g[4] for g in ks)
    if t < t0 - 0.02:
        return
    xa = xa_of(cfg, t)
    xs = [g[0] - g[3] / 2 for g in ks] + [g[0] + g[3] / 2 for g in ks]
    ys = [g[1] - 0.6 * g[2] for g in ks] + [g[1] + 0.6 * g[2] for g in ks]
    x0, y0, x1, y1 = min(xs) - 40, min(ys) - 30, max(xs) + 40, max(ys) + 30
    L = lim
    x0, x1 = max(x0, L[0] + 4), min(x1, L[2] - 4)
    fr = (t - t0) * FPS
    sc = [0.6, 1.08, 1.0][int(fr)] if fr < 3 else 1.0
    cxb, cyb = (x0 + x1) / 2, (y0 + y1) / 2
    hw, hh = (x1 - x0) / 2 * sc, (y1 - y0) / 2 * sc
    pts = [(cxb + hw * math.cos(a) * (1 + 0.04 * math.cos(3 * a)), cyb + hh * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 48)]
    side = cfg.get("bubble_to", "R")
    s = 1 if side == "R" else -1
    tail = [(cxb + s * 0.45 * hw, cyb + 0.85 * hh), (cxb + s * 0.95 * hw, cyb + 1.45 * hh), (cxb + s * 0.20 * hw, cyb + 0.98 * hh)]
    bg = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    ImageDraw.Draw(bg).polygon(pts, fill=(20, 4, 16, int(150 * xa)))
    ImageDraw.Draw(bg).polygon(tail, fill=(20, 4, 16, int(150 * xa)))
    under = bg
    under.alpha_composite(front)
    front.paste(under, (0, 0))
    tube(front, pts, 5, PINK_CORE, PINK_G, xa, closed=True)
    tube(front, tail, 5, PINK_CORE, PINK_G, xa)


# ---------------------------------------------------------------- dispatch
def blocks(front, back, e, cfg, geo, pn, cx, Wp, t, num, ST_):
    if cfg.get("not_before") and t < cfg["not_before"]:
        return
    lim = limits(geo, cx, Wp)
    Wb = lim[2] - lim[0] if "_box" in geo else Wp
    if cfg.get("bubble"):
        bubble(front, e, cfg, geo, Wb, t, num, lim)
    neon(front, e, cfg, geo, Wb, t, num, lim)
    arrow(front, e, cfg, geo, Wb, t, num, lim, pn)
    for mode in ("chrome", "rustle", "more", "stairs"):
        if cfg.get(mode):
            sign_word(front, e, cfg, geo, cfg[mode], Wb, t, num, lim, mode)
    padlock(front, e, cfg, geo, Wb, t, num, lim)
    phone(front, e, cfg, geo, Wb, t, num, lim)


def route(e, side_px):
    """Both tiers for every line: the room of THIS frame decides (a corner line moves to the side panel on a vertical
    shot; a panel line with no panel falls back to its corner). Returns the event to draw, or None."""
    c = dict(e.get("cfg") or {})
    has_panel = side_px >= 160
    if c.get("pic"):
        if has_panel:
            box = c.pop("pic")
            c.pop("screen", None)
            c.pop("lead_px", None)
            c.pop("feat_px", None)
            c["panel"] = c.get("panel_alt") or e.get("side") or "L"
            c["pic_was"] = box
            return dict(e, cfg=c, panel_w=min(PANEL_LAYOUT, side_px))
        c["pic"] = "07" + c.get("box", c["pic"])
        return dict(e, cfg=c)
    if has_panel and e.get("panel_w", side_px) >= 160:
        return e
    if c.get("pic_alt"):
        c["pic"] = "07" + c["pic_alt"]
        c["screen"] = True
        return dict(e, cfg=c)
    return None


def draw(t, evs, side_px, beat0, beat):
    out = [x for x in (route(e, side_px) for e in evs) if x is not None]
    if not out:
        return Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    with ours():
        return B.draw(t, out, side_px, ST, blocks=blocks)
