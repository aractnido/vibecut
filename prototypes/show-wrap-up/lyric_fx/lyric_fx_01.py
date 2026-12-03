"""Summer Of '69 at the venue: "Chalkboard at the venue" (kinetic-typography spec metadata/specs/01.md, 2026-11-26).
The bar's specials board, taken over by the band: one fixed chalkboard in the empty upper-left wall of every shot,
from the first downbeat (6.34) to the end (213.74). It changes every section (the header rewrites itself, doodles
appear and get wiped, leftover chalk builds up), the four FOREVERs collect in a fading ledger, a wet sponge cleans it
at last call, the last verse is faded chalk (an old string snaps), and the outro turns it into a crowd count that fills
with tally marks and ends with a lime circle round the title.

ENDING (the band leader 2026-11-26): the video ends at 213.74 (bar line); after it Phone3 talks, so nothing is sung. The last
tally stroke is the diagonal at 211.99 (closes group 7, 35 strokes, no half group). On it the big lime slash cuts the
tallies and the final title writes in fast ('69 slams on the next quarter), the circle draws and the board edge flashes
lime, all inside the last bar 211.99-213.74, then holds. The chants that sat after 213 (CHANT3/CHANT4) are
show:none in the annotation and the hush window is gone.

Board geometry (implementation note, measured on the real frames of the no-lyrics cut, 2026-11-26): the spec's board
(x 112-872, y 56-700) covered the guitarist head in nearly every GoPro1 shot (head at x ~720-1000, y ~330-600, not at
x 1260) and stood on the blurred border (the GoPro1 picture's left/top edge reaches x 262 / y 142). The largest
rectangle clear of every head and inside the picture all song is x ~262-770, y ~144-430, a landscape board. The
design is kept (zones, sizes as a fraction of the spec, every moment and its timing), re-laid out side by side:
  Zone A (lyrics) x 0.02-0.57 of the slate; Zone D (doodles) x 0.59-0.79; Zone L (ledger, pinned note) x 0.80-0.98;
  the tallies and the six strings use D+L (x 0.60-0.97); the header strip stays on top.
Every frame is a pure function of t: the board's memory (smudges, ledger, tallies, pinned note, strings) is computed
from the annotation's events and the times below, never carried between frames. No venue logo."""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageChops, ImageFilter, ImageFont
import lyric_fx_base as B
import lyric_fx_triste as T
import lyric_eq as EQ
from lyric_fx_summer import norm, OW, OH, FPS, hx, ss, hsh

NUM = "01"
# ---------------------------------------------------------------- geometry (see the docstring)
FX0, FY0, FX1, FY1 = 264, 146, 762, 426          # wood frame on screen
INSET = 12                                        # wood width
M = 48                                            # layer margin (shadow, shake, overshoot)
LW, LH = FX1 - FX0 + 2 * M, FY1 - FY0 + 2 * M
SLX, SLY = M + INSET, M + INSET                   # slate origin inside the layer
Wb, Hb = FX1 - FX0 - 2 * INSET, FY1 - FY0 - 2 * INSET   # 474 x 256
HB0 = Hb
# Dance-floor reveal (cut change 2026-11-26): from 172.31 to 186.09 one GoPro1 shot opens on two dancers at the
# bottom-left (heads ~x 100-560, y 400-600) and glides up onto the band. The board keeps its place and compacts upward
# into a shorter CROWD COUNT strip (frame bottom 426 -> 368) with 0.5 s eases, done before the shot and undone after
# it; the header, rule, tallies and chant rows re-lay inside it (tally strokes keep their full height). It stays
# compact through the next shot (186.10-211.53, the band wide): there the guitarist head rises to y ~400-430 under the
# board's full bottom (measured on the re-rendered cut), so the strip returns to full height at the 211.53 cut.
COMPACT = (172.31, 211.53, 0.5, 368)


def compact_k(t):
    a, b, e, _ = COMPACT
    return ss((t - (a - e)) / e) * (1 - ss((t - b) / e))


def set_geom(t):
    """Slate height for this frame (a pure function of t)."""
    global Hb
    Hb = int(round(HB0 - (FY1 - COMPACT[3]) * compact_k(t)))


def fy1():
    return FY0 + Hb + 2 * INSET
K = 0.70                                          # size factor: spec sizes (x 724) -> this board
ZA = (0.02, 0.57)                                 # zone A x range (slate fraction)
ZA_C = (ZA[0] + ZA[1]) / 2
ZA_W = (ZA[1] - ZA[0]) * Wb
ZD_C = 0.69                                       # doodle column centre
ZL_X = 0.81                                       # ledger column left
ROWS_Y = {1: [0.57], 2: [0.40, 0.72], 3: [0.31, 0.56, 0.82]}
TILT = [-1.5, 1.0, -0.5]

# ---------------------------------------------------------------- palette and type
SLATE, WET = hx("#1E2421"), hx("#141917")
WOOD, WOOD_HI, WOOD_LO = hx("#5C3E26"), hx("#7A5636"), hx("#3A2616")
CHALK, GHOST, VENUE, AMBER, SMUDGE = hx("#EDEDE4"), hx("#9A9C94"), hx("#A7CB44"), hx("#D39230"), hx("#5A605C")
WHITE = (255, 255, 255)
INK = "Inkfree.ttf"
LEAD = 0.075 * 724 * K * 0.92                    # 35 px
FEAT = 0.13 * 724 * K * 0.86                     # 57 px
FEAT3 = 0.11 * 724 * K * 0.86                    # 48 px
HERO = 0.17 * 724 * K * 0.82                     # 71 px
TAG = 0.21 * 724 * K * 0.80                      # 85 px
LEDG = 0.07 * 724 * K * 0.70                     # 25 px
HEAD = 0.046 * 724 * K * 1.20                    # 28 px (21 px read too small on the real frames)
STROKE = max(3, int(round(0.0055 * 724 * K)))     # doodle stroke width

# ---------------------------------------------------------------- time
BOARD_ON, BOARD_OFF = 6.34, 219.0                 # the finished board holds while the last chord rings out (to 219.0, fading)
FADED = (134.33, 160.25)                          # THEN / NOW: the last verse in faded chalk
HEADERS = [(6.34, "TONIGHT AT THE VENUE"), (9.90, "NOW PLAYING"), (22.22, "LINEUP"), (36.01, "LOOKING BACK"),
           (49.84, "SPECIAL OF THE DAY"), (60.16, "WEEKNIGHTS"), (77.43, "PROMISES"),
           (87.79, "SPECIAL OF THE DAY ×2"), (105.01, "AFTER SCHOOL"), (118.83, "LAST CALL"),
           (134.33, "THEN / NOW"), (160.25, "ALL-TIME SPECIAL"), (168.87, "CROWD COUNT")]
WIPE1 = (9.27, 9.27 + 6 / FPS)                   # palm wipe of the old prices
SPONGE = (120.57, 122.31, 124.04)                 # B(66,0) -> B(67,0), dry by B(68,0)
WIPE2 = (168.87, 168.87 + 6 / FPS)                # palm wipe: everything but the pinned note
SLASH = 211.99                                    # the last tally diagonal = the big lime slash = the finale
FIN_T = (211.99, 212.21, 212.43)                  # Summer / of / '69 (slam): B(119,0), an eighth, B(119,1)
FIN_CIRCLE = (212.865, 213.30)                    # B(119,2) -> B(119,3); the edge flashes when it closes
LAST_STROKE = 211.99
FOREVER_T = [41.53, 79.49, 114.68, 155.51]
# FOREVER 4 (QA 2026-11-26: it read for only ~0.4 s): written at 78 % with medium grain, and the swipe moved half a
# beat later, B(86,2) 155.93 -> B(86,3) 156.15, so the word registers before it fades (to 12 % by 156.35).
F4_A, F4_SWIPE, F4_SWIPE_D = 0.78, 156.15, 0.2
GHOST_A, GHOST_T = 0.10, 0.7                     # exit ghost: 10 %, blur 2, fades over 0.7 s (spec)
CHANT_RES_A = 0.07                               # chant residue between chants (QA: 22 % read as a second line)
CHANTS = [(169.67, 171.50), (183.65, 187.30)]
STRINGS_SOLO1 = (53.28, 58.44)
STRINGS_LAST = (124.04, 133.21)
STRINGS_SOLO3 = (205.04, 213.74)
_GB = T._GB

# ---------------------------------------------------------------- bar grid  B(i, q)
_Q = {}


def _grid():
    if "q" not in _Q:
        bars = json.load(open(os.path.join(T.W_, "metadata", "song_map", NUM + ".json"), encoding="utf-8"))["bars"]
        q = []
        for a, b in zip(bars, bars[1:]):
            q += [a + (b - a) * k / 4 for k in range(4)]
        q.append(bars[-1])
        _Q["q"], _Q["bars"] = np.array(q), np.array(bars)
    return _Q["q"]


def Bq(i, q=0):
    _grid()
    bars = _Q["bars"]
    if i >= len(bars) - 1:                                # past the last bar: continue at the last bar length
        d = float(bars[-1] - bars[-2])
        return float(bars[-1] + (i - len(bars) + 1) * d + q * d / 4)
    return float(bars[i] + q * (bars[i + 1] - bars[i]) / 4)


def qpos(t):
    g = _grid()
    i = int(np.clip(np.searchsorted(g, t) - 1, 0, len(g) - 2))
    return i + (t - g[i]) / (g[i + 1] - g[i])


def qlen(t):
    g = _grid()
    i = int(np.clip(np.searchsorted(g, t) - 1, 0, len(g) - 2))
    return float(g[i + 1] - g[i])


def cl(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def eo(x):
    x = cl(x)
    return 1 - (1 - x) ** 3


def mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def X(fx):
    return SLX + fx * Wb


def Y(fy):
    return SLY + fy * Hb


# ---------------------------------------------------------------- audio (shared 14-band reactivity)
def band(t, i):
    return float(EQ.at(NUM, t)[0][min(13, i)])


def guitar(t):
    """Guitar-band level for the strings (0..1). The show has no metadata/lyric_eq yet: a steady 0.7 then."""
    bs = EQ.at(NUM, t)[0]
    if not np.any(bs):
        return 0.7
    return float(np.mean(bs[6:10]))


def glow_k(t):
    return 1.0 + 0.25 * float(EQ.at(NUM, t)[1])


# ---------------------------------------------------------------- static pieces (cached; never change with t)
_C = {}


def font(name, size):
    return T.font(name, size)


def head_font(size):
    k = ("head", int(size))
    if k not in _C:
        f = ImageFont.truetype(os.path.join(T.FONTS, "bahnschrift.ttf"), int(size))
        f.set_variation_by_name("SemiBold Condensed")
        _C[k] = f
    return _C[k]


def grain():
    """A fixed speck mask over the layer: 30 % of 2-px specks erased (static, so the chalk never boils)."""
    if "grain" not in _C:
        rng = np.random.default_rng(6901)
        g = (rng.random((LH // 2 + 1, LW // 2 + 1)) > 0.30).astype(np.float32)
        g = np.kron(g, np.ones((2, 2), np.float32))[:LH, :LW]
        _C["grain"] = Image.fromarray((70 + 185 * g).astype(np.uint8), "L")
        rng2 = np.random.default_rng(6904)
        h = (rng2.random((LH // 2 + 1, LW // 2 + 1)) > 0.45).astype(np.float32)
        _C["grain_heavy"] = Image.fromarray((255 * np.kron(h, np.ones((2, 2), np.float32))[:LH, :LW]).astype(np.uint8), "L")
        h2 = (np.random.default_rng(6905).random((LH // 2 + 1, LW // 2 + 1)) > 0.20).astype(np.float32)
        _C["grain_mid"] = Image.fromarray((90 + 165 * np.kron(h2, np.ones((2, 2), np.float32))[:LH, :LW]).astype(np.uint8), "L")
    return _C["grain"]


def slate_mask():
    k = ("slate", Hb)
    if k not in _C:
        m = Image.new("L", (LW, LH), 0)
        ImageDraw.Draw(m).rectangle([SLX, SLY, SLX + Wb - 1, SLY + Hb - 1], fill=255)
        _C[k] = m
    return _C[k]


def base():
    """Wood frame, bevel, outer line and the slate at 94 %."""
    kb = ("base", Hb)
    if kb not in _C:
        im = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        fr = [M, M, M + FX1 - FX0 - 1, M + fy1() - FY0 - 1]
        d.rounded_rectangle(fr, radius=12, fill=WOOD + (255,), outline=WOOD_LO + (255,), width=2)
        d.rounded_rectangle([fr[0] + 3, fr[1] + 3, fr[2] - 3, fr[3] - 3], radius=10, outline=WOOD_HI + (255,), width=3)
        rng = np.random.default_rng(11)
        for k in range(40):                               # wood grain along the frame
            y = M + 2 + rng.random() * (fy1() - FY0 - 4)
            d.line([(M + 4, y), (M + INSET - 3, y + rng.random() * 3)], fill=WOOD_LO + (90,), width=1)
            d.line([(M + FX1 - FX0 - INSET + 3, y), (M + FX1 - FX0 - 4, y + rng.random() * 3)], fill=WOOD_LO + (90,), width=1)
        d.rectangle([SLX - 2, SLY - 2, SLX + Wb + 1, SLY + Hb + 1], fill=WOOD_LO + (255,))
        d.rectangle([SLX, SLY, SLX + Wb - 1, SLY + Hb - 1], fill=SLATE + (240,))
        sl = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))   # faint old-chalk cloud baked into the slate
        sd = ImageDraw.Draw(sl)
        for k in range(10):
            cx, cy = X(rng.random()), Y(rng.random())
            r = 30 + 60 * rng.random()
            sd.ellipse([cx - r, cy - 0.4 * r, cx + r, cy + 0.4 * r], fill=SMUDGE + (16,))
        sl = sl.filter(_GB(14))
        sl.putalpha(ImageChops.multiply(sl.getchannel("A"), slate_mask()))
        im.alpha_composite(sl)
        _C[kb] = im
        a = im.getchannel("A").filter(_GB(14)).point(lambda v: v // 2)
        sh = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        sh.putalpha(a)
        _C[("shadow", Hb)] = sh
    return _C[kb]


# ---------------------------------------------------------------- the per-frame canvas
class Ctx:
    def __init__(self, t):
        self.t = t
        self.chalk = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        self.glow = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        self.under = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))   # smudges and wet slate (no grain, no glow)
        self.gk = glow_k(t)
        self.faded = FADED[0] <= t < FADED[1]


def new_mask():
    return Image.new("L", (LW, LH), 0)


def jitter4(m, seed):
    out = m
    for k in range(4):
        dx = int(round((hsh(seed, k, 1) - 0.5) * 4))
        dy = int(round((hsh(seed, k, 2) - 0.5) * 4))
        out = ImageChops.lighter(out, ImageChops.offset(m, dx, dy).point(lambda v: int(v * 0.45)))
    return out


def ink(C, m, col, a=1.0, seed=0, blur=0.0, glow=True, jitter=True, heavy=False):
    """Composite a chalk mask in a colour: four jittered copies at 45 % under the main pass, the static grain, and the
    palette's glow (chalk r 5 at 20 %, lime r 8 at 35 %, amber r 6 at 28 %)."""
    if a <= 0.004:
        return
    if jitter:
        m = jitter4(m, seed)
    if heavy:
        m = ImageChops.multiply(m, _C["grain_mid" if heavy == "mid" else "grain_heavy"])
    if blur > 0.3:
        m = m.filter(_GB(blur))
    if C.faded and col == CHALK:
        col, a = mix(CHALK, GHOST, 0.55), a * 0.85
    am = m.point(lambda v, a=a: int(v * min(1.0, a)))
    solid = Image.new("RGBA", (LW, LH), col + (0,))
    solid.putalpha(am)
    C.chalk.alpha_composite(solid)
    if glow and C.gk > 0:
        r, ga = (8, 0.35) if col == VENUE else ((6, 0.28) if col == AMBER else (5, 0.20))
        ga *= C.gk
        g = am.filter(_GB(r)).point(lambda v, ga=ga: int(min(255, v * ga * 1.6)))
        gs = Image.new("RGBA", (LW, LH), col + (0,))
        gs.putalpha(g)
        C.glow.alpha_composite(gs)


# ---------------------------------------------------------------- chalk text
def text_img(text, size, fname=INK, track=0.0, letter=None, hfont=None):
    """L image of a word, letter by letter. letter(i, n) -> dict(dx, dy, rot, sx, sc, a) or None."""
    f = hfont or font(fname, size)
    adv = [f.getlength(c) for c in text]
    n = len(text)
    gap = track * size
    W = sum(adv) + gap * max(0, n - 1)
    pad = int(size * 0.7) + 4
    im = Image.new("L", (int(W) + 2 * pad, int(size * 1.5) + 2 * pad), 0)
    d = ImageDraw.Draw(im)
    x = pad
    cy = pad + size * 0.75
    centers = []
    for i, c in enumerate(text):
        st = letter(i, n) if letter else None
        cx = x + adv[i] / 2
        centers.append(cx)
        if c != " ":
            if not st:
                d.text((cx, cy), c, font=f, anchor="mm", fill=255)
            else:
                a = st.get("a", 1.0)
                if a > 0.01:
                    sc = st.get("sc", 1.0)
                    ff = f if (hfont or abs(sc - 1) < 0.01) else font(fname, size * sc)
                    s = int(size * sc * 1.6) + 8
                    li = Image.new("L", (s, s), 0)
                    ImageDraw.Draw(li).text((s / 2, s / 2), c, font=ff, anchor="mm", fill=int(255 * min(1, a)))
                    sx = st.get("sx", 1.0)
                    if abs(sx - 1) > 0.01:
                        w2 = max(1, int(s * abs(sx)))
                        li2 = Image.new("L", (s, s), 0)
                        li2.paste(li.resize((w2, s), Image.BICUBIC), ((s - w2) // 2, 0))
                        li = li2
                    if abs(st.get("rot", 0)) > 0.2:
                        li = li.rotate(st["rot"], resample=Image.BICUBIC)
                    px, py = int(cx + st.get("dx", 0) - s / 2), int(cy + st.get("dy", 0) - s / 2)
                    if 0 <= px and 0 <= py and px + s <= im.width and py + s <= im.height:
                        reg = im.crop((px, py, px + s, py + s))
                        im.paste(ImageChops.lighter(reg, li), (px, py))
                    else:
                        big = Image.new("L", im.size, 0)
                        big.paste(li, (px, py))
                        im = ImageChops.lighter(im, big)
                        d = ImageDraw.Draw(im)
        x += adv[i] + gap
    return im, pad, W, centers, cy


def put_text(m, text, size, cx, cy, tilt=0.0, scale=1.0, write=1.0, track=0.0, letter=None, hfont=None,
             left=False, vwrite=False):
    """Draw a word into the layer mask m centred at (cx, cy) (or starting at cx when left). Returns geometry:
    dict(x0, x1, cy, w, h, lx=[letter centres])."""
    im, pad, W, centers, ly = text_img(text, size, track=track, letter=letter, hfont=hfont)
    if write < 0.999:
        a = np.asarray(im, np.float32)
        if vwrite:
            cut = int(pad + write * size * 1.4)
            a[cut:, :] = 0
        else:
            cut = int(pad + write * W)
            a[:, cut:] = 0
        im = Image.fromarray(a.astype(np.uint8), "L")
    if abs(scale - 1) > 0.01:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    rot_im = im.rotate(tilt, resample=Image.BICUBIC, expand=True) if abs(tilt) > 0.1 else im
    w_s = W * scale
    ox = cx - (w_s / 2 if not left else 0)
    px = int(ox - pad * scale - (rot_im.width - im.width) / 2)
    py = int(cy - ly * scale - (rot_im.height - im.height) / 2)
    big = Image.new("L", m.size, 0)
    big.paste(rot_im, (px, py))
    m.paste(ImageChops.lighter(m, big))
    return {"x0": ox, "x1": ox + w_s, "cy": cy, "w": w_s, "h": size * scale,
            "lx": [ox + (c - pad) * scale for c in centers], "write_x": ox + write * w_s}


def poly(m, pts, p=1.0, width=STROKE, a=1.0):
    """A doodle stroke: a polyline whose drawn length is the progress p."""
    if p <= 0 or len(pts) < 2:
        return None
    seg = [math.dist(a_, b_) for a_, b_ in zip(pts, pts[1:])]
    L = sum(seg) * cl(p)
    out, acc = [pts[0]], 0.0
    for (a_, b_), s in zip(zip(pts, pts[1:]), seg):
        if acc + s >= L:
            k = (L - acc) / max(1e-6, s)
            out.append((a_[0] + (b_[0] - a_[0]) * k, a_[1] + (b_[1] - a_[1]) * k))
            break
        out.append(b_)
        acc += s
    d = ImageDraw.Draw(m)
    if len(out) >= 2:
        d.line(out, fill=int(255 * a), width=int(width), joint="curve")
        r = width / 2
        for q in (out[0], out[-1]):
            d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=int(255 * a))
    return out[-1]


def ellipse_pts(cx, cy, rx, ry, a0=-90, a1=270, n=64):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def specks(m, x, y, t, t0, n=8, dur=0.4, dist=40, seed=0, size=3):
    """Dust specks spraying outward from (x, y) over dur seconds."""
    u = (t - t0) / dur
    if not 0 <= u < 1:
        return
    d = ImageDraw.Draw(m)
    for i in range(n):
        an = 2 * math.pi * (i + hsh(seed, i)) / n
        r = dist * eo(u) * (0.6 + 0.6 * hsh(seed, i, 3))
        px, py = x + r * math.cos(an), y + r * math.sin(an) + 10 * u * u
        s = size * (1 - 0.5 * u)
        d.ellipse([px - s, py - s, px + s, py + s], fill=int(255 * (1 - u)))


# ---------------------------------------------------------------- the annotation's events (all of them, for the memory)
_E = {}


def all_events():
    if "ev" not in _E:
        import lyric_annot as LA
        ev = LA.holds(LA.events(NUM), 0.5)
        _E["ev"] = [e for e in ev if not (e.get("cfg") or {}).get("board")]
        _E["by"] = {e["cfg"]["id"]: e for e in _E["ev"] if (e.get("cfg") or {}).get("id")}
        _E["lay"] = {}
    return _E["ev"]


def by_id(i):
    all_events()
    return _E["by"].get(i)


def ev_exit(e):
    return e.get("exit") or e["end"]


# ---------------------------------------------------------------- retime (redo 2026-12-02b)
# Band leader 12-02: "around 2:28 it says [the porch line] but the animation comes later". The design's line times were
# MMS-FA guesses from 11-26 (up to ~4 s late in the last verse). metadata/timing/01.board-retime.json (built by
# setup/board_01_retime.py from metadata/timing/01.json) maps each line onto its sung time: pairs [design time, sung
# time] per shown word. A line is drawn in its own design time tl(e, t) (piecewise linear through the pairs, slope 1
# outside), so its words, doodles and effects keep their design choreography but land on the sung words. Scheduling
# (on screen, exit, ghost, ledger, smudges) is in sung time: ns(e) / nx(e). Without the file nothing changes.
def _rt(e):
    all_events()
    if "rt" not in _E:
        p = os.path.join(T.W_, "metadata", "timing", "01.board-retime.json")
        _E["rt"] = json.load(open(p, encoding="utf-8"))["lines"] if os.path.exists(p) else {}
    return _E["rt"].get((e.get("cfg") or {}).get("id"))


def tl(e, t):
    """Sung song time -> the line's design time."""
    r = _rt(e)
    if not r:
        return t
    P = r["pairs"]
    if t <= P[0][1]:
        return t + P[0][0] - P[0][1]
    if t >= P[-1][1]:
        return t + P[-1][0] - P[-1][1]
    return float(np.interp(t, [p[1] for p in P], [p[0] for p in P]))


def tn(e, to):
    """Design time of the line -> sung song time."""
    r = _rt(e)
    if not r:
        return to
    P = r["pairs"]
    if to <= P[0][0]:
        return to + P[0][1] - P[0][0]
    if to >= P[-1][0]:
        return to + P[-1][1] - P[-1][0]
    return float(np.interp(to, [p[0] for p in P], [p[1] for p in P]))


def ns(e):
    return tn(e, e["start"])


def nx(e):
    r = _rt(e)
    return r["exit"] if r and r.get("exit") is not None else tn(e, ev_exit(e))


def n_on(e):
    return tn(e, min((e["cfg"] or {}).get("on", e["start"]), e["start"]))


def shown(w):
    """Display form: a leading apostrophe stays only before a digit ('69); "'sixty" read as a stray mark (QA)."""
    w = B.disp(w)
    return w.lstrip("'’") if w[:1] in "'’" and not w[1:2].isdigit() else w


def words_of(e):
    return [[shown(w), ts] for w, ts in e["words"]]


def layout(e):
    """Rows for a line (cached per event): runs of lead / feature words, the feature always on its own row.
    -> list of rows: dict(kind, size, y, tilt, words=[(text, ts, x_centre)], cx)."""
    key = (id(e), Hb)
    all_events()
    if key in _E["lay"]:
        return _E["lay"][key]
    c = e["cfg"]
    ws = [x for x in words_of(e) if norm(x[0]) not in {norm(k) for k in c.get("skip", [])}]
    feat = {norm(w) for w in c.get("feat", [])}
    runs = []
    for w, ts in ws:
        k = "feat" if norm(w) in feat else "lead"
        if runs and runs[-1][0] == k and not c.get("split_rows"):
            runs[-1][1].append((w, ts))
        else:
            runs.append([k, [(w, ts)]])
    if c.get("one_row"):
        runs = [["feat", [(w, ts) for w, ts in ws]]]
    n = len(runs)
    ys = c.get("rows_y") or ROWS_Y.get(n, ROWS_Y[3])
    jit = (hsh("x", e["start"]) - 0.5) * 0.04 * Wb
    rows = []
    for ri, (kind, items) in enumerate(runs):
        if kind == "feat":
            size = (FEAT3 if n >= 3 else FEAT) * c.get("feat_scale", 1.0)
            if c.get("hero"):
                size = HERO if c["hero"] == "hero" else TAG
        else:
            size = LEAD * c.get("lead_scale", 1.0)
        if c.get("one_row"):
            size = c.get("row_px", FEAT)
        f = font(INK, size)
        sp = f.getlength(" ")
        wds = [f.getlength(w) for w, _ in items]
        tw = sum(wds) + sp * (len(items) - 1)
        lim = ZA_W * (c.get("fit", 0.96))
        if tw > lim:
            size *= lim / tw
            f = font(INK, size)
            sp = f.getlength(" ")
            wds = [f.getlength(w) for w, _ in items]
            tw = sum(wds) + sp * (len(items) - 1)
        cx = X(ZA_C) + jit
        x = cx - tw / 2
        out = []
        for (w, ts), wd in zip(items, wds):
            out.append((w, ts, x + wd / 2))
            x += wd + sp
        rows.append({"kind": kind, "size": size, "y": Y(ys[min(ri, len(ys) - 1)]), "tilt": TILT[ri % 3],
                     "words": out, "cx": cx, "w": tw})
    _E["lay"][key] = rows
    return rows


def sag(x, row):
    u = (x - row["cx"]) / max(1.0, row["w"] / 2 + 1)
    return 0.01 * Wb * (1 - min(1.0, u * u))


def tilt_dy(x, row):
    return -math.tan(math.radians(row["tilt"])) * (x - row["cx"])


def word_color(e, w):
    c = e["cfg"]
    wc = (c.get("colors") or {}).get(norm(w))
    if wc:
        return {"lime": VENUE, "amber": AMBER, "chalk": CHALK, "ghost": GHOST}[wc]
    if norm(w) == "69":
        return VENUE
    return CHALK


# ---------------------------------------------------------------- one line on the board
def slam_state(age):
    fr = int(math.floor(age * FPS + 1e-6))
    sc = 1.22 if fr <= 0 else (0.94 if fr == 1 else 1.0)
    fl = 0.6 * max(0.0, 1 - fr / 3) if fr < 3 else 0.0
    return sc, fl


def draw_line(C, e, t, final_state=False, alpha=1.0, blur=0.0, glow=True):
    """Draws the line's words (and its per-word looks). final_state: the line as it stands at its exit (for the
    exit ghost and the chant ghosts). Returns {norm word: geometry}."""
    c = e["cfg"]
    fx = c.get("fx", "")
    geo = {}
    tt = ev_exit(e) - 1e-3 if final_state else t
    for ri, row in enumerate(layout(e)):
        for wi, (w, ts, wx) in enumerate(row["words"]):
            ts = c.get("word_at", {}).get(norm(w), ts)
            if tt < ts - 1e-6:
                continue
            nw = norm(w)
            col = word_color(e, w)
            cy = row["y"] + sag(wx, row) + tilt_dy(wx, row)
            size = row["size"]
            m = new_mask()
            kw = {}
            sc, fl = 1.0, 0.0
            write = 1.0
            a = alpha
            bl = blur
            heavy = False
            if row["kind"] == "feat" and not final_state:
                sc, fl = slam_state(tt - ts)
            elif row["kind"] == "lead" and not final_state:
                write = cl((tt - ts) * FPS / 4)
            # ---- per-word looks from the spec's table
            if fx == "FOREVER1" and nw == "forever":
                kw["track"] = 0.25 * cl((tt - ts) / (42.67 - ts))
            if fx == "BEST3" and nw == "days":
                kw["track"] = 0.30 * cl((tt - ts) / (166.39 - ts))
            if fx == "SHRUG" and nw == "complainin":
                p = cl((tt - ts) / 0.9)
                kw["letter"] = lambda i, n, p=p, s=size: {"dy": 0.15 * s * p * (i / max(1, n - 1)) ** 2}
            if fx == "RESTLESS" and nw == "restless":
                q2 = int(math.floor(2 * qpos(tt)))
                kw["letter"] = lambda i, n, q2=q2: {"rot": (hsh(q2 * 31 + i, "r") - 0.5) * 14,
                                                     "sc": 1 + (hsh(q2 * 31 + i, "s") - 0.5) * 0.06}
            if fx == "UNWIND" and nw == "unwind":
                p = eo((tt - ts) / (111.54 - ts))
                if p < 1:
                    def unw(i, n, p=p, s=size):
                        th = math.radians(300 * (i / max(1, n - 1)) - 150)
                        r = 0.55 * s * (1.0 - 0.6 * i / max(1, n - 1))
                        mid = (i - (n - 1) / 2) * 0.55 * s
                        sx_, sy_ = r * math.cos(th) - mid, r * math.sin(th)
                        return {"dx": sx_ * (1 - p), "dy": sy_ * (1 - p), "rot": -300 * (i / max(1, n - 1)) * (1 - p) * 0.3}
                    kw["letter"] = unw
            if fx == "CHANGIN" and nw == "changin":
                six = qlen(ts) / 4
                def flip(i, n, ts=ts, six=six, tt=tt):
                    p = cl((tt - ts - i * six) / six)
                    return {"sx": max(0.04, abs(math.cos(math.pi * p))), "a": 1.0, "_show": p >= 0.5}
                # two passes: chalk letters, then the flipped lime ones
                for want, colr in ((False, CHALK), (True, VENUE)):
                    mm = new_mask()
                    g = put_text(mm, w, size, wx, cy, row["tilt"], letter=lambda i, n, want=want: (
                        dict(flip(i, n), a=1.0 if flip(i, n)["_show"] == want else 0.0)))
                    ink(C, mm, colr, a, seed=hash(w) % 997, blur=bl, glow=glow)
                geo[nw] = g
                continue
            if fx == "GONE" and nw == "gone" and tt >= c["erode"]:
                n_ = len(w)
                def ero(i, n, tt=tt):
                    u = cl((tt - c["erode"] - 0.5 * i / max(1, n)) / 0.25)
                    return {"a": 1 - u, "dy": 6 * u}
                kw["letter"] = ero
            if fx == "FOREVER4" and nw == "forever":
                a *= F4_A + (0.12 - F4_A) * cl((tt - F4_SWIPE) / F4_SWIPE_D)
                heavy = "mid"
            if fx == "FOREVER3" and nw == "forever" and tt >= 115.37:
                u = ss((tt - 115.37) / 0.4)
                a *= 1 - 0.55 * u
                bl += 3 * u
                wx += 0.10 * Wb * u
            if fx == "NOW2" and nw == "now":
                col = AMBER
            if kw.get("track"):
                wx += 0.5 * kw["track"] * size * (len(w) - 1)
            g = put_text(m, w, size, wx, cy, row["tilt"], scale=sc, write=write, **kw)
            if fx == "FOREVER2" and nw == "forever" and tt >= 80.03:
                # the thumb swipes the last three letters
                u = cl((tt - 80.03) / 0.25)
                lx = g["lx"]
                x_from = lx[-3] - 0.35 * size
                x_now = x_from + (g["x1"] + 0.2 * size - x_from) * u
                arr = np.asarray(m, np.float32)
                xs = np.arange(LW)
                k_ = np.where((xs >= x_from) & (xs <= x_now), 0.25, 1.0)
                m = Image.fromarray((arr * k_[None, :]).astype(np.uint8), "L")
                sm = new_mask()
                ImageDraw.Draw(sm).ellipse([x_from, cy - 0.03 * 724 * K, x_now, cy + 0.03 * 724 * K], fill=90)
                ink(C, sm.filter(_GB(4)), CHALK, 0.35 * a, glow=False, jitter=False)
            if fx == "NO" and nw == "forever" and tt >= 117.94:
                u = cl((tt - 117.94) * FPS / 4)
                arr = np.asarray(m, np.float32)
                xs = np.arange(LW)
                k_ = np.where(xs < g["x0"] - 12 + (g["w"] + 24) * u, 0.0, 1.0)   # QA: the whole word (a "ver" tail read "no?ver")
                m = Image.fromarray((arr * k_[None, :]).astype(np.uint8), "L")
            ink(C, m, col, a, seed=int(ts * 100) % 9973, blur=bl, glow=glow, heavy=heavy)
            if fl > 0 and not final_state:
                ink(C, m, WHITE, fl * a, glow=False, jitter=False)
            if not final_state and row["kind"] == "feat":
                sp = new_mask()
                specks(sp, wx, cy, tt, ts, n=8, dur=0.4, dist=0.9 * size, seed=nw)
                ink(C, sp, CHALK, 0.8 * a, glow=False, jitter=False)
            if not final_state and row["kind"] == "lead" and 0 < write < 1:
                sp = new_mask()
                xx = g["write_x"]
                ImageDraw.Draw(sp).ellipse([xx - 3, cy - 3, xx + 3, cy + 3], fill=255)
                ink(C, sp, WHITE, 0.9 * a, glow=True, jitter=False)
            geo[nw] = g
    return geo


# ---------------------------------------------------------------- per-line doodles
def stick(m, x, y, h, p=1.0, a=1.0, seed=0):
    r = 0.13 * h
    d = ImageDraw.Draw(m)
    if p > 0:
        d.ellipse([x - r, y - h + 0, x + r, y - h + 2 * r], outline=int(255 * a), width=STROKE - 1)
    poly(m, [(x, y - h + 2 * r), (x, y - 0.38 * h)], p * 2, STROKE - 1, a)
    poly(m, [(x - 0.28 * h, y - 0.75 * h + 6 * hsh(seed)), (x, y - 0.66 * h), (x + 0.28 * h, y - 0.78 * h)], p * 2 - 0.5, STROKE - 1, a)
    poly(m, [(x - 0.2 * h, y), (x, y - 0.38 * h), (x + 0.2 * h, y)], p * 2 - 1, STROKE - 1, a)


def doodles(C, e, geo, t):
    c = e["cfg"]
    fx = c.get("fx", "")
    m = new_mask()
    amb = new_mask()
    lime = new_mask()
    b = qlen(t)
    if fx == "DIME" and "dime" in geo and t >= 14.39:
        g = geo["dime"]
        poly(amb, ellipse_pts((g["x0"] + g["x1"]) / 2, g["cy"] + 2, g["w"] / 2 + 12, g["h"] * 0.55, -160, 215),
             cl((t - 14.39) / qlen(14.39)))
    if fx == "BLED" and "bled" in geo and t >= 17.85:
        g = geo["bled"]
        u = (t - 17.85) / 0.6
        if u < 1:
            d = ImageDraw.Draw(m)
            for i in range(9):
                x = g["x0"] + g["w"] * (0.1 + 0.8 * hsh("bl", i))
                y = g["cy"] + 0.3 * g["h"] + (0.15 * Hb + 0.25 * Hb * hsh("bv", i)) * u * u
                s = 2 + 2 * hsh("bs", i)
                d.ellipse([x - s, y - s, x + s, y + s], fill=int(255 * (1 - u * 0.6)))
    if fx == "TITLE1" and "69" in geo and t >= 20.50:
        g = geo["69"]
        p = cl((t - 20.50) / (2 * qlen(20.50)))
        for k in range(2):
            y = g["cy"] + 0.48 * g["h"] + k * 9
            poly(lime, [(g["x0"] - 6 + j * (g["w"] + 12) / 10, y + 2 * math.sin(j * 1.7 + k)) for j in range(11)], p * 2 - k)
    if fx == "STICK":
        for i in range(4):
            t0 = Bq(10, 2) + i * qlen(24.8) / 2
            if t >= t0:
                stick(m, X(0.62 + 0.095 * i), Y(0.86), 0.42 * Hb, cl((t - t0) * FPS / 4), seed=i)
    if fx == "GARAGE":
        t0 = 26.44
        p = cl((t - t0) / qlen(t0))
        x0, x1, y0, y1 = X(0.60), X(0.97), Y(0.36), Y(0.92)
        poly(m, [(x0, y1), (x0, y0), ((x0 + x1) / 2, y0 - 0.13 * Hb), (x1, y0), (x1, y1)], p)
        for i in range(4):                                 # the friends, back under the door
            stick(m, x0 + (i + 0.6) * (x1 - x0) / 4.4, y1 - 2, 0.30 * Hb, 1.0 if t >= t0 else 0, seed=i + 7)
        for q in range(4):
            tq = Bq(12, q)
            if t >= tq:
                yy = y0 + 8 + q * 0.085 * Hb
                poly(m, [(x0 + 6, yy), (x1 - 6, yy)], cl((t - tq) * FPS / 3))
    if fx == "REWIND" and "back" in geo and t >= 37.89:
        g = geo["back"]
        p = cl((t - 37.89) / qlen(37.89))
        cx, cy = (g["x0"] + g["x1"]) / 2, g["cy"] - 0.62 * g["h"]
        pts = ellipse_pts(cx, cy, g["w"] / 2 + 6, 0.25 * g["h"], -20, -200, 40)
        end = poly(m, pts, p)
        if p >= 1:
            ex, ey = pts[-1]
            poly(m, [(ex + 10, ey - 8), (ex, ey), (ex + 12, ey + 5)], 1)
    if fx == "CHOICE":
        g = geo.get("choice")
        wx = X(ZA_C) - 0.5 * font(INK, FEAT).getlength("choice") - 0.09 * Wb
        cy = Y(ROWS_Y[1][0])
        s = 0.07 * Wb
        if t >= 44.66:
            poly(m, [(wx - s / 2, cy - s / 2), (wx + s / 2, cy - s / 2), (wx + s / 2, cy + s / 2), (wx - s / 2, cy + s / 2),
                     (wx - s / 2, cy - s / 2)], cl((t - 44.66) * FPS / 4))
        if t >= 45.25:
            poly(lime, [(wx - 0.3 * s, cy), (wx - 0.05 * s, cy + 0.3 * s), (wx + 0.55 * s, cy - 0.6 * s)], cl((t - 45.25) * FPS / 3))
    if fx == "AMBERX" and "there" in geo and t >= 49.13:
        g = geo["there"]
        x, y, s = g["x1"] + 0.05 * Wb, g["cy"], 0.045 * Wb
        poly(amb, [(x - s, y - s), (x + s, y + s)], cl((t - 49.13) * FPS / 3))
        poly(amb, [(x + s, y - s), (x - s, y + s)], cl((t - 49.13 - 3 / FPS) * FPS / 3))
    if fx == "BEST1" and "days" in geo and t >= 51.56:
        g0, g1 = geo.get("best", geo["days"]), geo["days"]
        p = cl((t - 51.56) / (2 * qlen(51.56)))
        for k in range(2):
            y = g1["cy"] + 0.50 * g1["h"] + k * 8
            poly(lime, [(g0["x0"] + j * (g1["x1"] - g0["x0"]) / 10, y + 2 * math.sin(j * 1.3 + k)) for j in range(11)], p * 2 - k)
    if fx == "JOB" and "job" in geo:
        g = geo["job"]
        sc, fl = slam_state(t - c.get("slam_at", 65.27))
        pw, ph = (g["w"] / 2 + 12) * sc, 0.62 * g["h"] * sc
        cx = (g["x0"] + g["x1"]) / 2
        ImageDraw.Draw(m).rectangle([cx - pw, g["cy"] - ph, cx + pw, g["cy"] + ph * 0.9], outline=255, width=STROKE)
    if fx == "MARQUEE" and "drivein" in geo and t >= 69.57:
        g = geo["drivein"]
        sc, fl = slam_state(t - 69.57)
        cx, cy = (g["x0"] + g["x1"]) / 2, g["cy"]
        hw, hh = 0.5 * max(g["w"] + 30, 0.42 * Wb) * sc, 0.5 * 0.34 * Hb * sc
        ImageDraw.Draw(m).rounded_rectangle([cx - hw, cy - hh, cx + hw, cy + hh], radius=8, outline=255, width=STROKE)
        per = 4 * hw + 4 * hh
        beat = int(math.floor(2 * qpos(t)))
        for i in range(18):
            s = per * i / 18
            if s < 2 * hw:
                p = (cx - hw + s, cy - hh)
            elif s < 2 * hw + 2 * hh:
                p = (cx + hw, cy - hh + s - 2 * hw)
            elif s < 4 * hw + 2 * hh:
                p = (cx + hw - (s - 2 * hw - 2 * hh), cy + hh)
            else:
                p = (cx - hw, cy + hh - (s - 4 * hw - 2 * hh))
            lit = (beat + i) % 3 == 0
            r = 5
            tgt = amb if lit else m
            ImageDraw.Draw(tgt).ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255 if lit else 0,
                                        outline=255, width=2)
        if fl:
            ink(C, m, WHITE, fl, glow=False, jitter=False)
    if fx == "HEART" and t >= 72.86:
        p = cl((t - 72.86) / qlen(72.86))
        cx, cy, s = X(ZD_C), Y(0.58), 0.085 * Wb
        pts = []
        for k in range(61):                                # one stroke, from the bottom point round both lobes
            th = math.pi * 2 * k / 60
            hx_ = 16 * math.sin(th) ** 3
            hy_ = -(13 * math.cos(th) - 5 * math.cos(2 * th) - 2 * math.cos(3 * th) - math.cos(4 * th))
            pts.append((cx + hx_ * s / 16, cy + hy_ * s / 16))
        pts = pts[30:] + pts[:31]
        poly(lime, pts, p)
    if fx in ("PORCH", "PORCH2"):
        t0 = 75.65 if fx == "PORCH" else 153.91
        if t >= t0:
            p = cl((t - t0) * FPS / 6)
            cx, cy = X(ZD_C), Y(0.50)
            poly(m, [(cx + 0.07 * Wb, Y(0.24)), (cx + 0.07 * Wb, cy - 0.10 * Hb), (cx, cy - 0.10 * Hb)], p)
            poly(m, [(cx - 0.03 * Wb, cy - 0.06 * Hb), (cx + 0.03 * Wb, cy - 0.06 * Hb), (cx + 0.04 * Wb, cy + 0.08 * Hb),
                     (cx - 0.04 * Wb, cy + 0.08 * Hb), (cx - 0.03 * Wb, cy - 0.06 * Hb)], p)
            lit = 0.0
            if fx == "PORCH":
                lit = 0.35 + 0.65 * ss((t - 76.29) * FPS / 3) if t >= 76.29 else 0.35
            elif 154.10 <= t < 154.10 + 2 / FPS:
                lit = 0.40
            if lit > 0:
                gl = new_mask()
                r = 0.09 * 724 * K
                ImageDraw.Draw(gl).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
                ink(C, gl.filter(_GB(r * 0.45)), AMBER, 0.55 * lit, glow=False, jitter=False)
                core = new_mask()
                ImageDraw.Draw(core).ellipse([cx - 9, cy - 6, cx + 9, cy + 12], fill=255)
                ink(C, core, AMBER, lit, glow=True, jitter=False)
    if fx == "NOW" and "now" in geo:
        g = geo["now"]
        specks(m, (g["x0"] + g["x1"]) / 2, g["cy"], t, 86.30, n=14, dur=0.5, dist=1.4 * g["h"], seed="now", size=4)
    if fx == "BEST2" and "days" in geo and t >= 89.94:
        g0, g1 = geo.get("best", geo["days"]), geo["days"]
        cx, cy = (g0["x0"] + g1["x1"]) / 2, g1["cy"]
        p = cl((t - 89.94) / qlen(89.94))
        for i in range(10):
            an = 2 * math.pi * i / 10 + 0.3
            rx, ry = 0.5 * (g1["x1"] - g0["x0"]) + 8, 0.62 * g1["h"]
            r0 = (rx * math.cos(an), ry * math.sin(an))
            L = (0.06 + 0.04 * (i % 2)) * Wb
            poly(amb, [(cx + r0[0], cy + r0[1]), (cx + r0[0] + L * math.cos(an), cy + r0[1] + L * math.sin(an))], p * 1.4 - 0.04 * i)
    if fx == "TITLE2" and "69" in geo and t >= 98.13:
        g = geo["69"]
        p = cl((t - 98.13) / (2 * qlen(98.13)))
        poly(lime, ellipse_pts((g["x0"] + g["x1"]) / 2, g["cy"] + 0.12 * g["h"], g["w"] / 2 + 18, 0.80 * g["h"], 180, 360, 40), p)
    if fx == "CLOCK" and t >= 106.65:
        p = cl((t - 106.65) * FPS / 6)
        cx, cy, r = X(ZD_C), Y(0.58), 0.07 * 724 * K * 1.1
        poly(m, ellipse_pts(cx, cy, r, r), p)
        if p >= 1:
            qp = qpos(t) - qpos(106.65)
            for frac, L in ((qp % 1.0, 0.85), ((qp / 4) % 1.0, 0.55)):
                an = 2 * math.pi * frac - math.pi / 2
                poly(m, [(cx, cy), (cx + L * r * math.cos(an), cy + L * r * math.sin(an))], 1)
    if fx == "GONE" and "gone" in geo and t >= c["erode"]:
        g = geo["gone"]
        d = ImageDraw.Draw(m)
        for i in range(24):
            li = i % max(1, len(g["lx"]))
            u = (t - c["erode"] - 0.5 * li / max(1, len(g["lx"]))) / 0.6
            if 0 < u < 1:
                x = g["lx"][li] + (hsh("g", i) - 0.5) * 0.4 * g["h"]
                y = g["cy"] + (hsh("gy", i) - 0.5) * 0.5 * g["h"] + 0.25 * Hb * u * u
                d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=int(255 * (1 - u)))
    if fx == "WRONG" and "wrong" in geo and t >= 146.10:          # was 150.67 before the line was re-aligned to 143.35 (the band leader 2026-11-26)
        g = geo["wrong"]
        qm = new_mask()
        put_text(qm, "?", FEAT * 0.9, g["x1"] + 0.06 * Wb, g["cy"], -6, write=cl((t - 146.10) / 0.3), vwrite=True)
        ink(C, qm, AMBER, 1.0, seed=7)
    if fx == "NO" and t >= 117.94 and "forever" in geo:
        g = geo["forever"]
        u = cl((t - 117.94) * FPS / 4)
        if u < 1:                                         # the palm, 0.25 Hb tall, sweeping the whole word
            pm = new_mask()
            x = g["x0"] - 10 + (g["w"] + 20) * u
            ImageDraw.Draw(pm).ellipse([x - 0.05 * Wb, g["cy"] - 0.125 * Hb, x + 0.05 * Wb, g["cy"] + 0.125 * Hb], fill=255)
            C.under.alpha_composite(colorize(pm.filter(_GB(6)), WET, 0.8))
        sc, fl = slam_state(t - 117.94)
        nm = new_mask()
        put_text(nm, "no", 0.16 * 724 * K * 0.85, g["x0"] + 0.30 * g["w"], g["cy"] + 2, 3, scale=sc)
        ink(C, nm, AMBER, 1.0, seed=3)
        if fl:
            ink(C, nm, WHITE, fl, glow=False, jitter=False)
        sp = new_mask()
        specks(sp, g["x0"] + 0.3 * g["w"], g["cy"], t, 117.94, seed="no")
        ink(C, sp, CHALK, 0.8, glow=False, jitter=False)
    if fx == "BEST3" and "days" in geo and t >= 166.39:
        g = geo["days"]
        sc, fl = slam_state(t - 166.39)
        nm = new_mask()
        put_text(nm, "!", FEAT3 * 1.3, g["x1"] + 0.03 * Wb, g["cy"], 4, scale=sc)
        ink(C, nm, AMBER, 1.0, seed=5)
        if fl:
            ink(C, nm, WHITE, fl, glow=False, jitter=False)
    if fx == "FOREVER3" and "forever" in geo and 115.37 <= t:
        g = geo["forever"]
        u = ss((t - 115.37) / 0.4)
        sm = new_mask()
        ImageDraw.Draw(sm).rectangle([g["x0"] - 0.10 * Wb * u, g["cy"] - 0.15 * g["h"], g["x0"] + 0.3 * g["w"], g["cy"] + 0.2 * g["h"]], fill=110)
        ink(C, sm.filter(_GB(6)), CHALK, 0.35 * u, glow=False, jitter=False)
    if fx == "FOREVER4" and "forever" in geo and F4_SWIPE <= t < F4_SWIPE + 0.3:
        g = geo["forever"]
        u = cl((t - F4_SWIPE) / F4_SWIPE_D)
        sm = new_mask()
        x = g["x0"] + g["w"] * u
        ImageDraw.Draw(sm).ellipse([x - 0.09 * 724 * K, g["cy"] - 0.03 * 724 * K, x + 0.09 * 724 * K, g["cy"] + 0.03 * 724 * K], fill=120)
        C.under.alpha_composite(colorize(sm.filter(_GB(5)), WET, 0.7))
    ink(C, m, CHALK, 1.0, seed=hash(fx) % 101)
    ink(C, amb, AMBER, 1.0, seed=hash(fx) % 103)
    ink(C, lime, VENUE, 1.0, seed=hash(fx) % 107)


def colorize(m, col, a=1.0):
    im = Image.new("RGBA", (LW, LH), col + (0,))
    im.putalpha(m.point(lambda v: int(v * a)))
    return im


# ---------------------------------------------------------------- roll call (custom layout)
ROLL_Y = (0.36, 0.62)
ROLL_TX = 0.635                                   # QA 2026-11-26: "married" ran into the tallies at 0.62


def roll_call(C, e, t):
    ws = words_of(e)
    names = [(ws[0], [ws[1]]), (ws[2], [ws[3], ws[4]])]
    geo = {}
    m, amb = new_mask(), new_mask()
    for k, (nm, verb) in enumerate(names):
        y = Y(ROLL_Y[k])
        w, ts = nm
        if t < ts:
            continue
        sc, fl = slam_state(t - ts)
        g = put_text(m, w, FEAT3, X(0.04), y, TILT[k], scale=sc, left=True)
        geo[norm(w)] = g
        if fl:
            fm = new_mask()
            put_text(fm, w, FEAT3, X(0.04), y, TILT[k], scale=sc, left=True)
            ink(C, fm, WHITE, fl, glow=False, jitter=False)
        x = g["x1"] + 0.025 * Wb
        for vw, vts in verb:
            if t >= vts:
                gg = put_text(m, vw, LEAD * 0.85, x, y + 0.05 * Hb, TILT[k], write=cl((t - vts) * FPS / 4), left=True)
                x = gg["x1"] + 0.025 * Wb
    # Jimmy: four strokes on eighths from B(13,1), a strike-through on "quit", stuck at 4
    e8 = qlen(29.53) / 2
    tx0 = X(ROLL_TX)
    for k, (t0s, n_max) in enumerate(((29.53, 4), (30.82, 5))):
        y = Y(ROLL_Y[k])
        hgt = 0.17 * Hb
        for j in range(n_max):
            tj = t0s + j * e8 if not (k == 1 and j == 4) else 31.62
            if t < tj:
                continue
            p = cl((t - tj) * FPS / 3)
            if j < 4:
                x = tx0 + j * 0.022 * Wb
                poly(m, [(x, y - hgt / 2), (x + 2, y + hgt / 2)], p)
            else:
                poly(m, [(tx0 - 0.012 * Wb, y + hgt * 0.35), (tx0 + 0.078 * Wb, y - hgt * 0.35)], p)
    if "jimmy" in geo and t >= 29.88:
        g = geo["jimmy"]
        p = cl((t - 29.88) * FPS / 4)
        poly(m, [(g["x0"] - 6, g["cy"] + 4), (g["x0"] - 6 + (g["w"] + 12), g["cy"] - 6)], p)
    if t >= 32.12:
        sc, fl = slam_state(t - 32.12)
        put_text(amb, "+1", LEAD * 1.45, tx0 + 0.13 * Wb, Y(ROLL_Y[1]), -3, scale=sc)
    ink(C, m, CHALK, 1.0, seed=29)
    ink(C, amb, AMBER, 1.0, seed=31)


def punchline(C, e, t):
    """'never get' under the roll call; 'far' far away to the right; at B(16,2) an arrow draws for 2 beats, stops
    0.08 Wb short of it, droops for its last 20 % and ends in a dot."""
    ws = words_of(e)
    m = new_mask()
    y = Y(0.86)
    x = X(0.05)
    gget = None
    for w, ts in ws[:-1]:
        if t >= ts:
            gget = put_text(m, w, LEAD, x, y, -0.5, write=cl((t - ts) * FPS / 4), left=True)
            x = gget["x1"] + 0.025 * Wb
    wf, tf = ws[-1]
    far_x = X(0.90)
    if t >= tf:
        sc, fl = slam_state(t - tf)
        put_text(m, wf, LEAD * 1.15, far_x, y, 1.0, scale=sc)
    t0 = Bq(16, 2)
    if t >= t0 and gget:
        p = cl((t - t0) / (2 * qlen(t0)))
        xa = gget["x1"] + 0.03 * Wb
        xb = far_x - font(INK, LEAD).getlength(wf) / 2 - 0.08 * 724 * K
        pts = []
        for k in range(31):
            u = k / 30
            droop = 0.0 if u < 0.8 else (u - 0.8) / 0.2
            pts.append((xa + (xb - xa) * u, y + 4 + 0.10 * Hb * droop * droop))
        end = poly(m, pts, p)
        if p >= 1:
            ImageDraw.Draw(m).ellipse([end[0] - 4, end[1] - 4, end[0] + 4, end[1] + 4], fill=255)
    ink(C, m, CHALK, 1.0, seed=34)


# ---------------------------------------------------------------- the final title (one row, '69 slams)
def title3(C, e, t):
    ws = words_of(e)
    size = 0.15 * 724 * K
    f = font(INK, size)
    sp = f.getlength(" ")
    tw = sum(f.getlength(w) for w, _ in ws) + sp * (len(ws) - 1)
    size *= min(1.0, 0.82 * ZA_W / tw)                   # QA 2026-11-26: 0.95 let '69 and the circle touch the tallies
    f = font(INK, size)
    sp = f.getlength(" ")
    wds = [f.getlength(w) for w, _ in ws]
    tw = sum(wds) + sp * (len(ws) - 1)
    cx, cy = X(ZA_C - 0.015), Y(0.58)
    x = cx - tw / 2
    m, lime = new_mask(), new_mask()
    for k, ((w, _), wd) in enumerate(zip(ws, wds)):
        ts = FIN_T[min(k, len(FIN_T) - 1)]               # the ending: written fast on the last diagonal
        if t >= ts:
            if norm(w) == "69":
                sc, fl = slam_state(t - ts)
                put_text(lime, w, size * 1.18, x + wd / 2, cy - 3, -1.0, scale=sc)
                if fl:
                    fm = new_mask()
                    put_text(fm, w, size * 1.18, x + wd / 2, cy - 3, -1.0, scale=sc)
                    ink(C, fm, WHITE, fl, glow=False, jitter=False)
                sp_ = new_mask()
                specks(sp_, x + wd / 2, cy, t, ts, seed="t3")
                ink(C, sp_, CHALK, 0.8, glow=False, jitter=False)
            else:
                put_text(m, w, size, x + wd / 2, cy, -1.0, write=cl((t - ts) * FPS / 3))
        x += wd + sp
    t0, t1 = FIN_CIRCLE
    if t >= t0:
        p = cl((t - t0) / (t1 - t0))
        poly(lime, ellipse_pts(cx, cy + 2, tw / 2 + 0.03 * Wb, 0.37 * Hb, -200, 160, 72), p, width=6)
    ink(C, m, CHALK, 1.0, seed=225)
    ink(C, lime, VENUE, 1.0, seed=226)


# ---------------------------------------------------------------- board memory: residue, ledger, tallies, strings
def smudges(t):
    """Leftover chalk: each line and doodle leaves a smudge (#5A605C, 18 %, blur 12) once its ghost is gone, until a
    wipe takes it. Returns [(id, rect, x_centre_fraction)] alive at t (the sponge's pass is applied per frame)."""
    out = []
    if t >= WIPE1[1]:                                     # the palm-wiped prices
        out.append(("prices", (X(0.06), Y(0.25), X(0.55), Y(0.85)), 0.3, WIPE1[1]))
    for e in all_events():
        c = e["cfg"]
        tx = nx(e) + 0.7                                  # sung time (retime 12-02b)
        if t < tx:
            continue
        rows = layout(e) if c.get("fx") not in ("ROLL", "PUNCH", "TITLE3") else []
        if rows:
            x0 = min(r["cx"] - r["w"] / 2 for r in rows)
            x1 = max(r["cx"] + r["w"] / 2 for r in rows)
            y0 = min(r["y"] - 0.4 * r["size"] for r in rows)
            y1 = max(r["y"] + 0.4 * r["size"] for r in rows)
            out.append((c["id"], (x0, y0, x1, y1), ((x0 + x1) / 2 - SLX) / Wb, tx))
        if c.get("fx") in ("STICK", "GARAGE", "HEART", "PORCH", "CLOCK", "PORCH2"):
            out.append((c["id"] + "d", (X(0.60), Y(0.30), X(0.78 if c["fx"] not in ("STICK", "GARAGE") else 0.96), Y(0.92)), 0.7, tx))
        if c.get("fx") == "ROLL":
            out.append((c["id"], (X(0.04), Y(0.25), X(0.72), Y(0.72)), 0.35, tx))
        if c.get("fx") == "PUNCH":
            out.append((c["id"], (X(0.04), Y(0.78), X(0.95), Y(0.95)), 0.5, tx))
    for s in (STRINGS_SOLO1, STRINGS_LAST):
        if t >= s[1] + 0.3:
            out.append(("str%.0f" % s[0], (X(0.60), Y(0.30), X(0.97), Y(0.85)), 0.78, s[1] + 0.3))
    keep = []
    for sid, rect, xc, ton in out:
        if ton < SPONGE[0] and t >= SPONGE[1]:            # the sponge took everything (except the ledger)
            continue
        if ton < WIPE2[0] and t >= WIPE2[1]:
            continue
        keep.append((sid, rect, xc, ton))
    if t >= WIPE2[1]:                                     # the palm's own smear after the last wipe
        keep.append(("wipe2", (X(0.02), Y(0.40), X(0.98), Y(0.62)), 0.5, WIPE2[1]))
    return keep


def smudge_layer(items):
    key = ("sm", Hb) + tuple(s[0] for s in items)
    if key not in _C:
        m = new_mask()
        d = ImageDraw.Draw(m)
        for sid, (x0, y0, x1, y1), xc, ton in items:
            k = 0.18 if sid != "wipe2" else 0.14
            d.ellipse([x0 - 10, y0 - 4, x1 + 10, y1 + 4], fill=int(255 * k * 1.6))
        m = ImageChops.multiply(m.filter(_GB(12)), slate_mask())
        if len(_C) > 400:
            for kk in [k_ for k_ in _C if isinstance(k_, tuple) and k_[0] == "sm"]:
                del _C[kk]
        _C[key] = colorize(m, SMUDGE, 0.75)
    return _C[key]


def sponge_edge(t):
    u = ss((t - SPONGE[0]) / (SPONGE[1] - SPONGE[0]))
    return -0.25 + 1.5 * u                               # slate fraction


def wet_alpha(t):
    if t < SPONGE[0] or t >= SPONGE[2]:
        return 0.0
    if t < SPONGE[1]:
        return 0.85
    return 0.85 * (1 - ss((t - SPONGE[1]) / (SPONGE[2] - SPONGE[1])))


def edge_mask(xf, curve=0.10):
    """L mask of the slate left of an arc-shaped edge at slate fraction xf."""
    m = new_mask()
    pts = [(SLX, SLY)]
    for k in range(21):
        yy = k / 20
        pts.append((X(xf + curve * math.sin(math.pi * yy)), Y(yy)))
    pts.append((SLX, SLY + Hb))
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return ImageChops.multiply(m, slate_mask())


def ledger(C, t):
    """The FOREVER ledger (36.01 -> wiped at 168.87): a chalk column rule, then a copy of each FOREVER filed at its
    line's exit, fainter each time."""
    LED0 = 37.25                                          # QA 2026-11-26: the rule drew through Jody's "+1" while the
    if t < LED0 or t >= WIPE2[0] + 6 / FPS:               # roll call still held (36.1-37.2): it now opens after the
        return                                            # roll call clears (the header still changes at 36.01)
    wipe = wipe_cut(t)
    m = new_mask()
    p = cl((t - LED0) / qlen(36.01))
    y_end = 0.96
    eb = by_id("BEST3")                                   # QA 2026-11-26: once "best days!" is pinned the rule
    if eb and t >= nx(eb):                                # stops above it (it crossed the note until the wipe)
        y_end = 0.96 - 0.20 * ss((t - nx(eb)) / 0.15)
    poly(m, [(X(ZL_X - 0.02), Y(0.22)), (X(ZL_X - 0.02), Y(y_end))], p, width=2)
    ink(C, cut_left(m, wipe), CHALK, 0.55, seed=36, glow=False)
    styles = [(GHOST, 0.30, 0.0), (CHALK, 0.24, 1.5), (CHALK, 0.18, 3.0), (VENUE, 0.14, 0.0)]
    for k, fid in enumerate(("FOREVER1", "FOREVER2", "FOREVER3", "FOREVER4")):
        e = by_id(fid)
        if not e or t < nx(e):
            continue
        w = next((B.disp(w) for w, _ in e["words"] if norm(w) == "forever"), "forever")
        col, a, bl = styles[k]
        lm = new_mask()
        put_text(lm, w.lower(), LEDG, X(ZL_X), Y(0.32 + 0.165 * k), (-1.5, 1.0, -0.5, 1.5)[k], left=True)
        if C.faded and col == CHALK:
            col = mix(CHALK, GHOST, 0.3)
        ink(C, cut_left(lm, wipe), col, a, seed=40 + k, blur=bl, glow=False)


def wipe_cut(t):
    if WIPE2[0] <= t < WIPE2[1] + 1e-6:
        return -0.1 + 1.25 * cl((t - WIPE2[0]) / (WIPE2[1] - WIPE2[0]))
    return None


def cut_left(m, xf):
    if xf is None:
        return m
    return ImageChops.subtract(m, edge_mask(xf, 0.0))


def forever_t():
    """The four FOREVERs in sung time (retime 12-02b)."""
    return [tn(by_id(f), x) if by_id(f) else x for f, x in zip(("FOREVER1", "FOREVER2", "FOREVER3", "FOREVER4"), FOREVER_T)]


def forever_count(t):
    n = sum(1 for x in forever_t() if t >= x)
    return max(1, n)


def header(C, t):
    cur = [h for h in HEADERS if t >= h[0]]
    if not cur:
        return
    t0, txt = cur[-1]
    p = cl((t - t0) / qlen(t0))
    m = new_mask()
    hf = head_font(HEAD)
    put_text(m, txt, HEAD, X(0.03), SLY + 0.08 * HB0, 0, write=p, hfont=hf, left=True)
    ink(C, m, AMBER, 1.0, seed=int(t0))
    if 36.01 <= t < WIPE2[0]:
        cm = new_mask()
        ctxt = "FOREVER %d/4" % forever_count(t)
        put_text(cm, ctxt, HEAD * 0.9, X(0.97) - head_font(HEAD * 0.9).getlength(ctxt), SLY + 0.08 * HB0, 0,
                 write=cl((t - 36.01) / qlen(36.01)), hfont=head_font(HEAD * 0.9), left=True)
        last = max([x for x in forever_t() if t >= x], default=None)
        ink(C, cm, AMBER, 0.85, seed=77)
        if last is not None and (t - last) * FPS < 3:
            ink(C, cm, WHITE, 0.6 * (1 - (t - last) * FPS / 3), glow=False, jitter=False)
    rm = new_mask()
    poly(rm, [(X(0.04), SLY + 0.165 * HB0), (X(0.96), SLY + 0.162 * HB0)], 1.0, width=2)
    ink(C, rm, CHALK, 0.55, seed=135, glow=False)


def prices(C, t):
    if t >= WIPE1[1]:
        return
    m = new_mask()
    for k, (a, b) in enumerate((("WINGS", "6"), ("PINTS", "5"), ("NACHOS", "7"))):
        y = Y(ROWS_Y[3][k])
        put_text(m, a, LEAD, X(0.08), y, TILT[k], left=True)
        put_text(m, b, LEAD, X(0.48), y, TILT[k])
        poly(m, [(X(0.30), y + 6), (X(0.43), y + 6)], 1.0, width=2)
    if t >= WIPE1[0]:
        u = cl((t - WIPE1[0]) / (WIPE1[1] - WIPE1[0]))
        m = ImageChops.subtract(m, edge_mask(-0.1 + 1.25 * u, 0.0))
        pm = new_mask()
        x = X(-0.1 + 1.25 * u)
        ImageDraw.Draw(pm).ellipse([x - 0.08 * Wb, Y(0.25), x + 0.02 * Wb, Y(0.90)], fill=255)
        C.under.alpha_composite(colorize(ImageChops.multiply(pm.filter(_GB(8)), slate_mask()), WET, 0.7))
    ink(C, m, CHALK, 0.30, seed=6, glow=False)


def strings(C, t, t0, t1, col, a, zone, draw_t=None, per=None, snap=None):
    """Six strings, widths 2/2/3/3/4/4 px. String k draws in from draw_t[k] over per seconds; vibration
    sin(pi x) * sin(2 pi (5 + k) t), amplitude 0.012 Hb (spec) x the guitar band. snap=(t, x): the top string breaks
    there and both halves curl over 6 frames."""
    if not (t0 <= t < t1):
        return
    x0, x1, y0, dy = zone
    m = new_mask()
    lev = guitar(t)
    amp = 0.012 * 608 * K * 0.9 * lev
    for k in range(6):
        ts = draw_t[k] if draw_t else t0
        dur = per if per else qlen(t0)
        p = cl((t - ts) / dur)
        if p <= 0:
            continue
        y = Y(y0 + k * dy)
        n = 48
        pts = []
        for j in range(n + 1):
            u = j / n
            v = amp * math.sin(math.pi * u) * math.sin(2 * math.pi * (5 + k) * t) if p >= 1 else 0
            pts.append((X(x0 + (x1 - x0) * u), y + v))
        wdt = (2, 2, 3, 3, 4, 4)[k] + 1                    # +1: the static grain breaks 2-px lines
        if snap and k == 0 and t >= snap[0]:
            cu = cl((t - snap[0]) * FPS / 6)
            xb = snap[1]
            jb = int(n * (xb - x0) / (x1 - x0))
            left = pts[:jb + 1]
            right = pts[jb:]
            def curl(seg, rev):
                seg = seg[::-1] if rev else seg
                out = []
                L = len(seg)
                for i, (px, py) in enumerate(seg):
                    s = i / max(1, L - 1)
                    k_ = cu * max(0.0, (s - 0.45) / 0.55)
                    out.append((px, py + 0.10 * Hb * k_ * k_))
                if cu > 0.3:                              # the end rolls into a small loop
                    ex, ey = out[-1]
                    r = 6 * cu
                    out += [(ex + r * math.sin(a_) * (1 if not rev else -1), ey - r + r * math.cos(a_)) for a_ in np.linspace(0, 4.5 * cu, 10)]
                return out
            ImageDraw.Draw(m).line(curl(left, False), fill=255, width=wdt)
            ImageDraw.Draw(m).line(curl(right, True), fill=255, width=wdt)
            continue
        poly(m, pts, p, width=wdt)
    ink(C, m, col, a, seed=int(t0), glow=col == VENUE)


def tallies_n(t):
    """Number of tally strokes at t (pure): one per quarter in each chant window, one per bar downbeat between."""
    g = _grid()
    strokes = []
    for a, b in CHANTS:
        strokes += [float(q) for q in g if a - 0.02 <= q < b]
    bars = _Q["bars"]
    for bt in bars:
        if 171.50 <= bt <= LAST_STROKE + 0.01 and not any(a - 0.02 <= bt < b for a, b in CHANTS):
            strokes.append(float(bt))
    strokes = sorted(set(round(s, 3) for s in strokes))
    return strokes


def tallies(C, t):
    if t < WIPE2[1]:
        return
    st = tallies_n(t)
    m, lime = new_mask(), new_mask()
    hgt = 0.15 * HB0
    for i, ts in enumerate(st):
        if t < ts:
            break
        grp, j = divmod(i, 5)
        row, gi = divmod(grp, 4)
        if row > 2:
            break
        x = X(0.615 + gi * 0.093)
        top = 0.19 * HB0                                   # rows between the header rule and the bottom
        y = SLY + top + (Hb - top) * (0.18, 0.49, 0.80)[row]
        tgt = lime if row % 2 == 0 else m
        p = cl((t - ts) * FPS / 3)
        if j < 4:
            xx = x + j * 0.017 * Wb
            poly(tgt, [(xx, y - hgt / 2), (xx + 1.5, y + hgt / 2)], p, width=5)
        else:
            poly(tgt, [(x - 0.012 * Wb, y + hgt * 0.38), (x + 0.064 * Wb, y - hgt * 0.38)], p, width=5)
    if t >= SLASH:                                        # one big lime slash across the tallies
        p = cl((t - SLASH) * FPS / 3)
        poly(lime, [(X(0.60), Y(0.86)), (X(0.97), Y(0.24))], p, width=8)
    ink(C, m, CHALK, 1.0, seed=169)
    ink(C, lime, VENUE, 1.0, seed=170)


def pinned(C, t):
    e = by_id("BEST3")
    if not e or t < nx(e):
        return
    # QA 2026-11-26: at 25 px / 55 % it was unreadable. Now lead-lyric size (fitted to the free strip right of the
    # third tally row's only group, which ends at x 0.68, and below the second row), 92 %, with the amber glow.
    m = new_mask()
    txt = "best days!"
    size = min(LEAD, 0.26 * Wb / font(INK, 100).getlength(txt) * 100)
    put_text(m, txt, size, X(0.975) - font(INK, size).getlength(txt), Y(0.90), -2.0, left=True)
    ink(C, m, AMBER, 0.92, seed=167)


def motes(C, t):
    m = new_mask()
    d = ImageDraw.Draw(m)
    for i in range(14):
        x = X(hsh("mx", i))
        y = SLY + (hsh("my", i) * Hb + 0.02 * Hb * (t - BOARD_ON) * 4) % Hb
        s = 1.2 + hsh("ms", i)
        d.ellipse([x - s, y - s, x + s, y + s], fill=255)
    ink(C, m, CHALK, 0.35, glow=False, jitter=False)


def sponge(C, t):
    if not (SPONGE[0] <= t < SPONGE[2]):
        return
    if t < SPONGE[1] + 2 / FPS:
        xe = sponge_edge(t)
        wm = edge_mask(xe)
    else:
        wm = slate_mask()
    wa = wet_alpha(t)
    if wa > 0:
        C.under.alpha_composite(colorize(wm, WET, wa))
        st = new_mask()                                   # wet streaks, arcs left by the sponge
        d = ImageDraw.Draw(st)
        for k in range(7):
            yy = 0.22 + 0.1 * k
            d.line([(X(fx_), Y(yy + 0.04 * math.sin(math.pi * fx_))) for fx_ in np.linspace(0, 1, 24)], fill=255, width=2)
        C.under.alpha_composite(colorize(ImageChops.multiply(st.filter(_GB(2)), wm), SLATE, 0.35 * wa / 0.85))
    if t < SPONGE[1]:
        u = (t - SPONGE[0]) / (SPONGE[1] - SPONGE[0])
        xe = sponge_edge(t)
        cx, cy = X(xe + 0.10 * math.sin(math.pi * 0.55)), Y(0.58 - 0.18 * math.sin(math.pi * u))
        w, h = 0.15 * Wb, 0.22 * Hb
        sp = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        d = ImageDraw.Draw(sp)
        d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=8, fill=AMBER + (235,),
                            outline=mix(AMBER, (0, 0, 0), 0.4) + (255,), width=2)
        for k in range(14):
            px, py = cx + (hsh("sp", k) - 0.5) * 0.8 * w, cy + (hsh("sq", k) - 0.5) * 0.7 * h
            d.ellipse([px - 2.5, py - 2, px + 2.5, py + 2], fill=mix(AMBER, (0, 0, 0), 0.45) + (220,))
        C.top = sp


# ---------------------------------------------------------------- the frame
def taken(e, t):
    """True once a later line has started writing on the board: its rows take Zone A, so e's ghost goes at once
    (QA 2026-11-26: the 'summer' ghost under the final title read as a doubled word)."""
    return any(o is not e and ns(e) < ns(o) <= t + 1e-6 and t < nx(o) for o in all_events())


def active_lines(t):
    """In sung time (retime 12-02b)."""
    out = []
    for e in all_events():
        on = n_on(e)
        if on - 1e-6 <= t < nx(e):
            out.append(("live", e))
        elif nx(e) <= t < nx(e) + GHOST_T and not taken(e, t):
            out.append(("ghost", e))
    return out


def chant_ghost(C, t):
    """Between the chants a ghost of the last chant row stays in Zone A as residue: the spec's exit ghost (10 %,
    blur 2) settles to 7 % (QA 2026-11-26: the spec's 22 % stayed legible as a second line). It goes the moment any
    later line starts writing, and never outlives the next chant or the final title."""
    ch = [by_id(i) for i in ("CHANT1", "CHANT2", "CHANT3", "CHANT4")]
    ch = [e for e in ch if e]
    for k, e in enumerate(ch):
        nxt = ns(ch[k + 1]) if k + 1 < len(ch) else SLASH
        if nx(e) <= t < nxt and not taken(e, t):
            u = cl((t - nx(e)) / GHOST_T)
            draw_line(C, e, t, final_state=True, alpha=GHOST_A + (CHANT_RES_A - GHOST_A) * u, blur=2.0, glow=False)
            return


def board_frame(t):
    C = Ctx(t)
    C.top = None
    grain()
    # leftover chalk, minus what the sponge has passed
    items = smudges(t)
    if items:
        sl = smudge_layer(items)
        if SPONGE[0] <= t < SPONGE[1] + 2 / FPS:
            keep = ImageChops.subtract(slate_mask(), edge_mask(sponge_edge(t)))
            sl = sl.copy()
            sl.putalpha(ImageChops.multiply(sl.getchannel("A"), keep))
        C.under.alpha_composite(sl)
    wipe = wipe_cut(t)
    sponge(C, t)
    prices(C, t)
    ledger(C, t)
    # strings: the first six-string, solo 1, after last call, the callback (grey, snaps), solo 3 (lime, intact)
    zone_dl = (0.60, 0.97, 0.36, 0.085)
    t6 = tn(by_id("SIX"), 10.91)                          # retime 12-02b: on the sung "six-string"
    strings(C, t, t6, Bq(4, 0), CHALK, 0.9, zone_dl, draw_t=[t6 + k * 0.112 for k in range(6)], per=0.224)
    strings(C, t, STRINGS_SOLO1[0], STRINGS_SOLO1[1], CHALK, 0.85, zone_dl)
    strings(C, t, STRINGS_LAST[0], STRINGS_LAST[1], CHALK, 0.85, zone_dl)
    # the callback (QA 2026-11-26): kept left of the ledger divider (x 0.79) so it never crosses the filed FOREVERs,
    # and faded out with its line (exit 142.61 -> gone by 142.90) instead of lingering to B(80,0)
    zone_cb = (0.59, 0.77, 0.36, 0.085)
    e6 = by_id("SIX2")                                    # retime 12-02b: the callback follows its line's sung time
    a_cb = 0.60 * (1 - ss((t - nx(e6)) / 0.29))
    strings(C, t, tn(e6, 141.28), tn(e6, 141.28) + 1.62, GHOST, a_cb, zone_cb, snap=(tn(e6, 142.34), 0.59 + 0.62 * (0.77 - 0.59)))
    # solo 3's lime strings share Zone A with the final title: they go in 3 frames as the slash lands (211.99)
    a3 = 0.9 * (1 - cl((t - (SLASH - 3 / FPS)) * FPS / 3))  # gone exactly as the slash lands (QA: the title's "S"
    strings(C, t, STRINGS_SOLO3[0], min(STRINGS_SOLO3[1], SLASH), VENUE, a3, (0.05, 0.54, 0.30, 0.095))   # wrote over them)
    for kind, e in active_lines(t):
        fx = e["cfg"].get("fx", "")
        if kind == "ghost":
            if fx in ("CHANT1", "CHANT2", "CHANT3", "CHANT4"):
                continue
            if fx == "ROLL":
                continue
            if fx == "PUNCH":
                continue
            u = (t - nx(e)) / GHOST_T
            draw_line(C, e, t, final_state=True, alpha=GHOST_A * (1 - u), blur=2.0, glow=False)
            continue
        te = min(tl(e, t), ev_exit(e) - 1e-3)             # the line's own design time (retime 12-02b), held at its design end
        if fx == "ROLL":
            roll_call(C, e, te)
            continue
        if fx == "PUNCH":
            punchline(C, e, te)
            continue
        if fx == "TITLE3":
            title3(C, e, te)
            continue
        geo = draw_line(C, e, te)
        doodles(C, e, geo, te)
    chant_ghost(C, t)
    tallies(C, t)
    motes(C, t)
    # assemble: base, smudges/wet, glow, chalk (grained, clipped to the slate)
    lay = base().copy()
    if wipe is not None:                                  # the palm wipe at the crowd count: everything left of it goes
        cut = edge_mask(wipe, 0.0)
        for L in (C.chalk, C.glow):
            L.putalpha(ImageChops.subtract(L.getchannel("A"), cut))
        pm = new_mask()
        x = X(wipe)
        ImageDraw.Draw(pm).ellipse([x - 0.10 * Wb, Y(0.18), x + 0.03 * Wb, Y(0.98)], fill=255)
        C.under.alpha_composite(colorize(ImageChops.multiply(pm.filter(_GB(8)), slate_mask()), WET, 0.75))
    header(C, t)                                          # the new header and the pinned note survive the wipe
    pinned(C, t)
    lay.alpha_composite(C.under)
    sm = slate_mask()
    C.glow.putalpha(ImageChops.multiply(C.glow.getchannel("A"), sm))
    lay.alpha_composite(C.glow)
    C.chalk.putalpha(ImageChops.multiply(ImageChops.multiply(C.chalk.getchannel("A"), grain()), sm))
    lay.alpha_composite(C.chalk)
    if C.top is not None:
        top = C.top
        top.putalpha(ImageChops.multiply(top.getchannel("A"), sm))
        lay.alpha_composite(top)
    t_fl = FIN_CIRCLE[1]                                  # the circle closes: the board edge flashes lime
    if t >= t_fl:
        k = math.exp(-(t - t_fl) / 0.5) if t - t_fl < 2.5 else 0.0
        if k > 0.02:
            fl = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
            fr = [M, M, M + FX1 - FX0 - 1, M + fy1() - FY0 - 1]
            ImageDraw.Draw(fl).rounded_rectangle(fr, radius=12, outline=VENUE + (255,), width=6)
            g = fl.filter(_GB(8))
            lay.alpha_composite(fade(g, k))
            lay.alpha_composite(fade(fl, k))
    return lay


def fade(im, k):
    a = im.getchannel("A").point(lambda v: int(v * min(1.0, k)))
    im = im.copy()
    im.putalpha(a)
    return im


SHAKES = [(86.30, (6, -4, 2)), (159.60, (8, -6, 3))]


def draw(t, evs, side_px, beat0, beat):
    can = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    if not (BOARD_ON <= t < BOARD_OFF):
        return can
    all_events()
    for i, (ts, amps) in enumerate(SHAKES):              # the "now" shake times follow the current alignment
        e = by_id("NOW" if i == 0 else "NOW2")
        if e:
            g = next((s for w, s in e["words"] if norm(w) == "now"), ts)
            SHAKES[i] = (tn(e, g), amps)                  # sung time (retime 12-02b)
    set_geom(t)
    lay = board_frame(t)
    dx = dy = 0
    for ts, amps in SHAKES:
        fr = int(math.floor((t - ts) * FPS + 1e-6))
        if 0 <= fr < 3:
            dx = int(amps[fr])
            dy = int(round(-0.5 * amps[fr]))
    sc = 1.04 if (t - BOARD_ON) * FPS < 2 else 1.0
    sh = _C[("shadow", Hb)]
    ox, oy = FX0 - M, FY0 - M
    if sc != 1.0:
        lay = lay.resize((int(LW * sc), int(LH * sc)), Image.BICUBIC)
        sh = sh.resize(lay.size, Image.BICUBIC)
        ox -= (lay.width - LW) // 2
        oy -= (lay.height - LH) // 2
    can.alpha_composite(sh, (ox + 6 + dx, oy + 8 + dy))
    can.alpha_composite(lay, (ox + dx, oy + dy))
    return can
