"""07 Talk Dirty to Me: "the call" (own layer, 2026-11-30).
The song is one call on an 80s home phone (band leader: "an 80's home phone", never a payphone) and the plan made on it.
Everything is DRAWN here as flat almond-plastic stickers with one ink outline: the phone that rings on the intro riff and
is hung up on the last note, its handset on a coiled cord (the hook hangs from it, it is handed to the guitarist at the
spoken cue, it dangles off the hook while singer and guitarist dance), the keypad (pressed on the "touch" row, played like
a drum pad in the drum feature), a kitchen clock for the first "wait" row and a calendar with its days crossed off for the second, and the four hiding places of the chorus as
objects that act the row out: a drive-in marquee with chasing bulbs, the two-tone 50s car that pulls in and brakes, a
bush the word hides behind, basement stairs the word walks down, a cellar door whose bolt slams (the picture jolts).
Words: only rows of metadata/timing/07.json (all confirmed taps), read from the file by row and word index, each word
popping in on its own time; row 38 is never shown (the singer skips it). Text and objects sit in the blurred side bands of
the 9:16 shots, the black bars of the 4:3 shots, or the stage floor / ceiling of the wides (checked on frames).
API: L = Layer("07"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, os, re
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"
R = "$VIBECUT_SHOW_ROOT"; HERE = os.path.dirname(os.path.abspath(__file__))
FONT = r"C:\Windows\Fonts\ERASBD.TTF"                      # ITC Eras Bold (metadata/specs/07-fx.json)
W, H, SS, M = 2560, 1440, 2, 34                            # SS = supersampling of every drawing, M = sprite margin (design px)
LCX, RCX = 437, 2122                                       # centres of the blurred side bands of a 9:16 shot (portrait = x 875..1685)
OUT = (38, 26, 20)                                         # the one ink colour
ALM, ALM_HI, ALM_D, ALM_DD = (244, 232, 204), (255, 249, 234), (214, 194, 156), (168, 146, 110)
AMB, RED, RED_D, GRN, GRN_D, GRN_HI = (255, 184, 60), (226, 30, 56), (160, 18, 44), (134, 188, 77), (66, 128, 56), (232, 255, 190)
IRON, IRON_HI, WOOD, WOOD_D = (112, 116, 128), (206, 210, 218), (170, 114, 66), (146, 94, 54)
TXT = {"alm": ((255, 248, 230), (236, 214, 170), AMB), "red": ((255, 104, 110), (214, 22, 52), (255, 220, 190)),
       "grn": ((238, 255, 196), (150, 214, 64), (120, 255, 70)), "ink": (OUT, OUT, None),
       "ford": ((36, 104, 200), (0, 52, 120), (225, 236, 255))}   # the band leader, 2026-12-01: the car maker's blue (#003478, the colour only) for that word and the car
FORD_BLUE = (0, 52, 120)
JOLT = [1, -0.62, 0.38, -0.20, 0.09, -0.03, 0]


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def chaikin(p, n=2):
    for _ in range(n):
        q = []
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            q += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        p = q
    return p


def finish(im, k, ol=5.0, shadow=True, glow=None, glow_r=18, glow_a=0.45):
    """The sticker look shared by every drawing and every word: one ink contour around the whole shape, a soft seat."""
    a = im.getchannel("A"); r = ol * k * SS
    dil = a.filter(ImageFilter.GaussianBlur(r / 1.19)).point(lambda v: 255 if v > 30 else 0).filter(ImageFilter.GaussianBlur(0.6 * SS))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    if glow:
        g = Image.new("RGBA", im.size, glow + (0,)); g.putalpha(dil.filter(ImageFilter.GaussianBlur(glow_r * k * SS)).point(lambda v: int(min(255, v * 1.5) * glow_a))); out.alpha_composite(g)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(dil.filter(ImageFilter.GaussianBlur(5 * k * SS)).point(lambda v: int(v * 0.5)))
        out.alpha_composite(sh, (int(3 * k * SS), int(5 * k * SS)))
    ink = Image.new("RGBA", im.size, OUT + (0,)); ink.putalpha(dil); out.alpha_composite(ink); out.alpha_composite(im)
    return out.resize((im.size[0] // SS, im.size[1] // SS), Image.LANCZOS)


class Pen:
    """Draws in design pixels on a w x h box (plus margin M); the sprite's centre is the box centre."""
    def __init__(s, w, h, k=1.0):
        s.k = k; s.q = k * SS; s.im = Image.new("RGBA", (int((w + 2 * M) * s.q), int((h + 2 * M) * s.q)), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)

    def P(s, pts):
        return [((x + M) * s.q, (y + M) * s.q) for x, y in pts]

    def poly(s, pts, fill, ink=0):
        p = s.P(pts); s.d.polygon(p, fill=fill)
        if ink:
            s.d.line(p + p[:2], fill=OUT, width=max(1, int(ink * s.q)), joint="curve")

    def line(s, pts, fill=OUT, w=4):
        p = s.P(pts); wd = max(1, int(w * s.q)); s.d.line(p, fill=fill, width=wd, joint="curve")
        for x, y in (p[0], p[-1]):
            s.d.ellipse([x - wd / 2, y - wd / 2, x + wd / 2, y + wd / 2], fill=fill)

    def ell(s, cx, cy, rx, ry, fill, ink=0):
        (x0, y0), (x1, y1) = s.P([(cx - rx, cy - ry), (cx + rx, cy + ry)])
        s.d.ellipse([x0, y0, x1, y1], fill=fill, outline=OUT if ink else None, width=max(1, int(ink * s.q)) if ink else 0)

    def rrect(s, x0, y0, x1, y1, r, fill, ink=0):
        (a, b), (c, e) = s.P([(x0, y0), (x1, y1)])
        s.d.rounded_rectangle([a, b, c, e], r * s.q, fill=fill, outline=OUT if ink else None, width=max(1, int(ink * s.q)) if ink else 0)

    def arc(s, cx, cy, r, a0, a1, fill=OUT, w=4):
        s.line([(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 24)], fill, w)

    def text(s, x, y, txt, size, fill=OUT):
        s.d.text(((x + M) * s.q, (y + M) * s.q), txt, font=ImageFont.truetype(FONT, int(size * s.q)), fill=fill, anchor="mm")

    def done(s, ol=5.0, **kw):
        return finish(s.im, s.k, ol, **kw)


# ----------------------------------------------------------------------------------------------- the drawings
def art_handset(k):
    """Handset lying flat, cups down. Box 560 x 200, bar centred on (280, 70)."""
    p = Pen(560, 200, k)
    for sx in (-1, 1):
        x0, x1 = sorted((280 + sx * 262, 280 + sx * 140))
        p.rrect(x0, 40, x1, 182, 28, ALM); p.rrect(x0 + 6, 150, x1 - 6, 182, 16, ALM_D)
    yc = lambda x: 70 + 24 * ((x - 280) / 250) ** 2 - 24
    xs = np.linspace(30, 530, 40)
    p.poly([(x, yc(x) - 30) for x in xs] + [(x, yc(x) + 30) for x in xs[::-1]], ALM)
    xs2 = np.linspace(150, 410, 24)
    p.poly([(x, yc(x) + 12) for x in xs2] + [(x, yc(x) + 30) for x in xs2[::-1]], ALM_D)
    p.line([(x, yc(x) - 15) for x in np.linspace(70, 490, 30)], ALM_HI, 7)
    for sx in (-1, 1):
        p.line([(280 + sx * 142, 96), (280 + sx * 142, 140)], OUT, 3.5)
    return p.done()


def art_phone(k):
    """The phone's body, front view. Box 560 x 330; the handset rests on the two horns."""
    p = Pen(560, 330, k)
    for x in (112, 392):
        p.rrect(x, 6, x + 56, 70, 14, ALM_D, 4)
    p.poly(chaikin([(96, 40), (464, 40), (504, 120), (534, 304), (26, 304), (56, 120)], 2), ALM)
    p.rrect(42, 270, 518, 300, 13, ALM_D)
    p.line([(120, 58), (440, 58)], ALM_HI, 7)
    p.rrect(168, 84, 392, 268, 16, ALM_DD, 4)
    for j in range(4):
        for i in range(3):
            p.rrect(182 + i * 68, 97 + j * 42, 182 + i * 68 + 58, 97 + j * 42 + 32, 8, ALM_HI, 3)
    return p.done()


PHONE_KEY = lambda i, j: (182 + i * 68 + 29 - 280, 97 + j * 42 + 16 - 165)


def art_phone_key(k):
    p = Pen(58, 32, k); p.rrect(0, 0, 58, 32, 8, GRN_HI); p.rrect(5, 5, 53, 27, 6, (176, 236, 90)); return p.done(3, shadow=False, glow=(120, 255, 70), glow_r=8, glow_a=0.8)


def art_arcs(k, col=AMB):
    """Three arcs ')))' : the ring, and the sound in the earpiece."""
    p = Pen(150, 240, k)
    for i, r in enumerate((44, 82, 120)):
        p.arc(0, 120, r, -38 + i * 4, 38 - i * 4, col, 13)
    return p.done(4)


KEYS = "123456789*0#"
PAD_KEY = lambda n: (35 + (n % 3) * 130 + 55 - 220, 40 + (n // 3) * 125 + 50 - 280)


def art_keypad(k):
    p = Pen(440, 560, k)
    p.rrect(4, 4, 436, 556, 40, ALM); p.rrect(18, 22, 422, 540, 28, ALM_D, 4)
    for n, ch in enumerate(KEYS):
        x, y = 35 + (n % 3) * 130, 40 + (n // 3) * 125
        p.rrect(x, y + 8, x + 110, y + 104, 18, ALM_DD, 4); p.rrect(x, y, x + 110, y + 96, 18, ALM_HI, 4)
        p.text(x + 55, y + (58 if ch == "*" else 46), ch, 74 if ch == "*" else 58, OUT)
    return p.done(6)


def art_pad_key(n, k):
    p = Pen(110, 96, k); p.rrect(0, 0, 110, 96, 18, (190, 240, 110)); p.rrect(8, 6, 102, 84, 13, GRN_HI)
    ch = KEYS[n]; p.text(55, 58 if ch == "*" else 46, ch, 74 if ch == "*" else 58, (30, 70, 20))
    return p.done(4, shadow=False, glow=(120, 255, 70), glow_r=16, glow_a=0.9)


def art_clock(k):
    p = Pen(380, 380, k)
    p.ell(190, 190, 178, 178, ALM); p.ell(190, 190, 150, 150, (255, 252, 244), 5)
    p.arc(190, 190, 164, 200, 290, ALM_HI, 9); p.arc(190, 190, 164, 20, 110, ALM_D, 9)
    for i in range(12):
        a = math.radians(i * 30); r0, wd = (112, 11) if i % 3 == 0 else (124, 6)
        p.line([(190 + r0 * math.sin(a), 190 - r0 * math.cos(a)), (190 + 138 * math.sin(a), 190 - 138 * math.cos(a))], OUT, wd)
    return p.done(6)


CAL_CELL = lambda n: (58 + (n % 5) * 81 - 220, 178 + (n // 5) * 74 - 240)


def art_calendar(k):
    """A wall calendar page: red header with ring binding, twenty numbered days. Box 440 x 480."""
    p = Pen(440, 480, k)
    p.rrect(4, 20, 436, 476, 16, (255, 252, 244), 5); p.rrect(4, 20, 436, 116, 16, RED); p.rrect(4, 84, 436, 120, 0, RED); p.line([(6, 120), (434, 120)], OUT, 4)
    for i in range(6):
        p.rrect(48 + i * 66, 0, 62 + i * 66, 46, 7, IRON_HI, 3.5)
    for i in range(5):
        p.rrect(40 + i * 81, 62, 76 + i * 81, 98, 6, (255, 150, 150))
    for n in range(20):
        cx, cy = 58 + (n % 5) * 81, 178 + (n // 5) * 74
        p.rrect(cx - 34, cy - 31, cx + 34, cy + 31, 8, ALM if n < 19 else (255, 236, 170), 3); p.text(cx, cy - 2, str(n + 1), 34, (120, 100, 80) if n < 19 else OUT)
    return p.done(6)


def art_cross(k):
    p = Pen(70, 64, k); p.line([(8, 8), (62, 56)], RED, 9); p.line([(62, 8), (8, 56)], RED, 9); return p.done(0.01, shadow=False)


def art_circle(k):
    p = Pen(110, 100, k); p.arc(55, 50, 44, -200, 170, RED, 9); return p.done(3, shadow=False)


def art_hand(kind, k):
    """A clock hand pointing up, pivot = sprite centre."""
    p = Pen(300, 300, k)
    if kind == "h":
        p.line([(150, 162), (150, 78)], OUT, 16)
    elif kind == "m":
        p.line([(150, 166), (150, 36)], OUT, 11)
    else:
        p.line([(150, 186), (150, 30)], RED, 6); p.ell(150, 150, 15, 15, RED); p.ell(150, 150, 6, 6, ALM_HI)
    return p.done(0.01, shadow=False)


ARROW_BULBS = [(-234 + i * 58, -196 + i * 0) for i in range(8)]
def _board_bulbs():
    pts = []
    for i in range(12):
        pts += [(-312 + i * 56.7, -61), (-312 + i * 56.7, 201)]
    for j in range(1, 4):
        pts += [(-327, -61 + j * 65.5), (327, -61 + j * 65.5)]
    return pts
BOARD_BULBS = _board_bulbs()


def art_marquee(k):
    """Roadside sign: a bulb arrow over a red board. Box 760 x 560, centre (380, 280). The lettering is added live."""
    p = Pen(760, 560, k)
    p.rrect(350, 440, 410, 560, 6, IRON, 5)
    p.rrect(24, 190, 736, 510, 34, ALM, 5); p.rrect(62, 228, 698, 472, 16, RED, 5)
    p.rrect(62, 228, 698, 262, 16, (240, 66, 80)); p.rrect(62, 244, 698, 472, 0, RED); p.rrect(62, 228, 698, 472, 16, None, 5)
    p.poly([(96, 44), (560, 44), (560, 6), (716, 84), (560, 162), (560, 124), (96, 124)], AMB, 5)
    p.poly([(104, 104), (552, 104), (552, 118), (104, 118)], (232, 150, 40))
    for bx, by in ARROW_BULBS + BOARD_BULBS:
        p.ell(380 + bx, 280 + by, 10, 10, (150, 104, 60), 3)
    return p.done(6)


def art_pole(k):
    p = Pen(60, 1120, k); p.rrect(0, 0, 60, 1120, 6, IRON, 5); p.line([(14, 10), (14, 1110)], IRON_HI, 6); return p.done(5)


def art_bulb(k):
    p = Pen(40, 40, k); p.ell(20, 20, 10.5, 10.5, (255, 250, 214)); return p.done(0.01, shadow=False, glow=(255, 214, 110), glow_r=7, glow_a=1.0)


def art_car(k):
    """A two-tone 50s sedan, side view, nose to the right. Box 600 x 230; wheels are separate (they turn)."""
    p = Pen(600, 230, k)
    body = [(10, 142), (6, 100), (2, 50), (2, 50), (2, 50), (34, 62), (76, 78), (150, 84), (188, 82), (188, 82), (228, 20), (342, 18), (398, 84), (398, 84), (470, 88),
            (548, 96), (586, 110), (592, 144), (568, 170), (26, 170)]
    p.poly(chaikin(body, 2), FORD_BLUE)
    p.poly(chaikin([(22, 108), (150, 100), (330, 108), (562, 116), (588, 130), (568, 168), (330, 138), (150, 130), (24, 160)], 2), ALM)
    p.poly(chaikin([(200, 80), (200, 80), (236, 32), (334, 30), (382, 80), (382, 80)], 2), (176, 222, 238)); p.line([(238, 38), (218, 72)], (236, 250, 255), 6)
    p.line([(286, 30), (286, 82)], OUT, 6); p.line([(196, 84), (392, 84)], OUT, 4)
    p.line([(290, 86), (294, 160)], OUT, 3); p.line([(304, 100), (326, 100)], IRON_HI, 5)
    p.line([(30, 102), (566, 113)], IRON_HI, 5); p.line([(8, 64), (70, 84)], (255, 120, 120), 4)
    for cx in (130, 450):
        p.ell(cx, 168, 54, 54, OUT)
    p.rrect(568, 134, 600, 156, 9, IRON_HI, 4); p.rrect(0, 132, 30, 154, 9, IRON_HI, 4)
    p.ell(578, 114, 11, 13, (255, 236, 170), 4); p.ell(8, 70, 7, 13, (255, 150, 60), 3)
    return p.done(6)


def art_wheel(k):
    p = Pen(110, 110, k)
    p.ell(55, 55, 46, 46, (30, 28, 30)); p.ell(55, 55, 35, 35, ALM_HI); p.ell(55, 55, 27, 27, (30, 28, 30)); p.ell(55, 55, 22, 22, IRON_HI)
    for a in range(0, 360, 72):
        p.line([(55, 55), (55 + 19 * math.cos(math.radians(a)), 55 + 19 * math.sin(math.radians(a)))], IRON, 4)
    p.ell(55, 55, 7, 7, RED)
    return p.done(4, shadow=False)


HEDGE = [(118, 318, 118, 84), (300, 278, 150, 122), (470, 300, 120, 100), (566, 336, 66, 62)]   # shrubs side by side: cx, cy, rx, ry


def art_bush(k):
    """A hedge: a row of shrubs of different heights, wider than tall, built leaf by leaf over dark gaps, with stems and a few
    small flowers (band leader 2026-12-01: it must read at once as a hedge, never as one rounded stacked mound)."""
    p = Pen(640, 420, k); rng = np.random.RandomState(11)
    for x0, x1 in ((96, 120), (270, 300), (318, 300), (462, 478), (560, 566)):                 # stems
        p.line([(x0, 410), ((x0 + x1) / 2 + 6, 372), (x1, 330)], (104, 70, 44), 9)
    for cx, cy, rx, ry in HEDGE:                                                               # the dark inside of each shrub
        p.poly(chaikin([(cx + rx * 0.86 * math.cos(a) * (1 + 0.12 * math.sin(3 * a + cx)), cy + ry * 0.86 * math.sin(a) * (1 + 0.10 * math.cos(5 * a))) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], 2), (24, 62, 38))
    leaves = []
    for cx, cy, rx, ry in HEDGE:
        for _ in range(int(rx * ry / 105)):
            a = rng.uniform(0, 2 * math.pi); r = math.sqrt(rng.uniform(0.0, 1.0))
            lx, ly = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
            if ly > cy + ry * 0.72:
                continue
            leaves.append((r + rng.uniform(-0.25, 0.25), lx, ly, a + rng.uniform(-0.9, 0.9), rng.uniform(30, 46), (ly - (cy - ry)) / (2 * ry), rng.uniform(0, 1)))
    leaves.sort(key=lambda q: -q[0])                                                           # outer leaves first, inner ones on top
    for _, lx, ly, a, ln, hgt, u in leaves:
        if u < 0.13:
            continue                                                                           # gaps: the dark shows through
        shade = hgt + 0.25 * u - 0.2
        col = (190, 226, 110) if shade < 0.18 else (134, 188, 77) if shade < 0.5 else (88, 150, 62) if shade < 0.78 else (56, 112, 52)
        c, s_ = math.cos(a), math.sin(a); wd = ln * 0.30
        pts = [(lx - c * ln / 2, ly - s_ * ln / 2), (lx - s_ * wd, ly + c * wd), (lx + c * ln / 2, ly + s_ * ln / 2), (lx + s_ * wd, ly - c * wd)]
        p.poly(chaikin(pts, 2), col, 2.2); p.line([(lx - c * ln * 0.32, ly - s_ * ln * 0.32), (lx + c * ln * 0.32, ly + s_ * ln * 0.32)], (44, 96, 46), 1.8)
    for fx_, fy_ in ((92, 268), (252, 200), (352, 236), (470, 248), (560, 316), (188, 330)):   # a few small flowers
        for q in range(5):
            p.ell(fx_ + 9 * math.cos(q * 1.257), fy_ + 9 * math.sin(q * 1.257), 7.5, 7.5, (255, 250, 240), 1.6)
        p.ell(fx_, fy_, 5.5, 5.5, AMB, 1.6)
    return p.done(5)


def art_leaf(k):
    p = Pen(60, 34, k); p.poly(chaikin([(2, 17), (30, 2), (58, 17), (30, 32)], 2), GRN); p.line([(8, 17), (52, 17)], GRN_D, 3); return p.done(3.5, shadow=False)


def art_stairs(n, k, sw=80, sh=62):
    """Basement stairs going down to the right: n treads. Box (n*sw + 40) x (n*sh + 70); first tread starts at (20, 30)."""
    w, h = n * sw + 40, n * sh + 70; p = Pen(w, h, k)
    pts = []
    for i in range(n):
        pts += [(20 + i * sw, 30 + i * sh), (20 + (i + 1) * sw, 30 + i * sh)]
    pts += [(20 + n * sw, 30 + n * sh + 30), (20, 30 + n * sh + 30)]
    p.poly(pts, (70, 54, 50))
    for i in range(n):
        x, y = 20 + i * sw, 30 + i * sh
        p.poly([(x, y + 14), (x + sw, y + 14), (x + sw, y + sh), (x, y + sh)], (96, 76, 66))
        p.line([(x + sw, y + 4), (x + sw, y + sh)], OUT, 4)
        p.rrect(x - 6, y - 8, x + sw + 4, y + 14, 6, ALM, 4); p.line([(x + 4, y - 2), (x + sw - 8, y - 2)], ALM_HI, 4)
    return p.done(6), (w, h)


def art_door(k):
    """A plank cellar door in its frame, with the bolt's brackets; the bolt itself is separate (it slides)."""
    p = Pen(460, 640, k)
    p.rrect(4, 4, 456, 636, 14, (84, 76, 84)); p.rrect(18, 18, 442, 636, 8, (60, 54, 62), 4)
    for i in range(5):
        p.poly([(44 + i * 74, 44), (44 + (i + 1) * 74, 44), (44 + (i + 1) * 74, 636), (44 + i * 74, 636)], WOOD if i % 2 == 0 else WOOD_D)
        p.line([(44 + i * 74, 44), (44 + i * 74, 636)], OUT, 3.5)
        p.line([(60 + i * 74, 90 + 37 * i % 200), (60 + i * 74, 170 + 37 * i % 200)], (190, 136, 84), 3)
    p.line([(414, 44), (414, 636)], OUT, 3.5); p.line([(44, 44), (414, 44)], OUT, 4)
    for y in (120, 520):
        p.rrect(40, y, 418, y + 44, 6, IRON, 4)
        for x in (70, 150, 230, 310, 390):
            p.ell(x, y + 22, 7, 7, IRON_HI, 2.5)
    p.ell(110, 330, 30, 30, None); p.arc(110, 330, 28, 0, 360, IRON_HI, 8); p.arc(110, 330, 28, 0, 360, OUT, 0.01)
    p.ell(110, 300, 9, 9, IRON, 3)
    p.rrect(236, 296, 276, 352, 6, IRON, 4); p.rrect(336, 296, 376, 352, 6, IRON, 4); p.rrect(420, 298, 452, 350, 6, IRON, 4)
    return p.done(6)


def art_bolt(k):
    p = Pen(190, 60, k); p.rrect(0, 20, 190, 42, 10, IRON_HI, 4); p.line([(10, 26), (180, 26)], (240, 242, 248), 4)
    p.rrect(64, 0, 86, 34, 8, IRON_HI, 4)
    return p.done(3, shadow=False)


def art_glint(k):
    p = Pen(160, 160, k)
    p.poly([(80, 4), (90, 70), (156, 80), (90, 90), (80, 156), (70, 90), (4, 80), (70, 70)], (255, 255, 255))
    return p.done(3.5, shadow=False, glow=(255, 236, 170), glow_r=10, glow_a=0.9)


def art_bar(wd, k, col=RED):
    p = Pen(wd, 30, k); p.rrect(0, 4, wd, 26, 11, col); return p.done(4, shadow=False)


def art_word(txt, size, col="alm"):
    top, bot, glow = TXT[col]; f = ImageFont.truetype(FONT, int(size * SS)); bb = f.getbbox(txt, anchor="ls")
    pad = int((size * 0.32 + 14) * SS); w = int(f.getlength(txt)) + 2 * pad; asc = int(size * 0.80 * SS); h = int(size * 1.08 * SS) + 2 * pad
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text((pad, pad + asc), txt, font=f, fill=255, anchor="ls")
    col_ = np.linspace(0, 1, h)[:, None, None]; lo, hi = pad, pad + asc
    g = np.clip((np.arange(h) - lo) / max(hi - lo, 1), 0, 1)[:, None, None]
    rgb = (1 - g) * np.array(top) + g * np.array(bot)
    arr = np.concatenate([np.repeat(rgb, w, 1), np.asarray(m, np.float32)[..., None]], 2).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    if col == "ink":
        return im.resize((w // SS, h // SS), Image.LANCZOS)
    return finish(im, 1.0, max(3.5, size * 0.05), glow=glow, glow_r=size * 0.12, glow_a=0.22)


def to_t(img):
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3].contiguous(), a[3:4].contiguous()


def clean(w):
    return re.sub(r"[^A-Za-z'\-]", "", w).strip("'").upper()


# ----------------------------------------------------------------------------------------------- the layer
class Layer:
    def __init__(self, song="07"):
        self.rows = {r["row"]: r for r in json.load(open(f"{R}/metadata/timing/{song}.json", encoding="utf-8"))["lines"] if r["status"] == "confirmed"}
        self.beats = json.load(open(f"{R}/metadata/dynamics/{song}.json", encoding="utf-8"))["beats"]
        hp = os.path.join(HERE, "assets_07", "drum_hits.json")
        self.hits = json.load(open(hp))["hits"] if os.path.exists(hp) else []
        self.cache = {}; self.jolts = []; self.scenes = []; self.blocks = {}
        self.build()

    # ---------------------------------------------------------------- plumbing
    def spr(self, key, fn):
        if key not in self.cache:
            img = fn(); self.cache[key] = to_t(img[0] if isinstance(img, tuple) else img)
        return self.cache[key]

    def paste(self, x, sp, cx, cy, alpha=1.0, scale=1.0, rot=0.0, sx=1.0, blur=0):
        """Composite a sprite centred on (cx, cy); rot in degrees, clockwise on screen."""
        if alpha <= 0.004:
            return x
        rgb, a = sp
        if scale != 1.0 or rot != 0.0 or sx != 1.0 or blur:
            src = torch.cat([rgb, a], 0)[None]; _, _, h, w = src.shape
            if blur:
                kk = int(blur) * 2 + 1
                for _ in range(2):
                    src = F.avg_pool2d(F.pad(src, [kk // 2] * 4, mode="replicate"), kk, 1)
            if scale != 1.0 or rot != 0.0 or sx != 1.0:
                if rot:
                    dg = int(math.hypot(w * scale * sx, h * scale)) + 4; nw = nh = max(dg, w, h)
                else:
                    nw, nh = max(w, int(w * scale * sx) + 2), max(h, int(h * scale) + 2)
                pw, ph = (nw - w) // 2, (nh - h) // 2
                src = F.pad(src, [pw, nw - w - pw, ph, nh - h - ph]); _, _, h2, w2 = src.shape
                c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
                th = torch.tensor([[c / (scale * sx), s * h2 / w2 / (scale * sx), 0.0], [-s * w2 / h2 / scale, c / scale, 0.0]], device=dev)
                src = F.grid_sample(src, F.affine_grid(th[None], src.shape, align_corners=False), mode="bilinear", padding_mode="zeros", align_corners=False)
            rgb, a = src[0, :3], src[0, 3:4]
        _, h, w = a.shape
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        sa = (a[:, ys - y0:ye - y0, xs - x0:xe - x0] * alpha).clamp(0, 1)
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + rgb[:, ys - y0:ye - y0, xs - x0:xe - x0] * sa
        return x

    def paste_part(self, x, sp, cx, cy, frac, alpha=1.0):
        """Left part of a sprite only (a line being drawn from left to right)."""
        rgb, a = sp; w = a.shape[2]; n = max(1, int(w * frac))
        return self.paste(x, (rgb[:, :, :n], a[:, :, :n]), cx - w / 2 + n / 2, cy, alpha)

    def word(self, txt, size, col="alm"):
        size = int(round(size)); return self.spr(("w", txt, size, col), lambda: art_word(txt, size, col))

    def wt(self, row, i):
        return self.rows[row]["words"][i]["start"]

    def beat_phase(self, t):
        b = self.beats; i = int(np.searchsorted(b, t)) - 1
        if i < 0 or i >= len(b) - 1:
            return 0.0, 0
        return (t - b[i]) / (b[i + 1] - b[i]), i

    def cord(self, x, A, B, sag=(0, 120), n=14, r=15, t=0.0, wave=0.0, alpha=1.0, wd=1.0, wspeed=1.6, wlen=0.55):
        """The coiled cord from A to B, drawn every frame (it moves): a sagging line wound into flat loops."""
        if alpha <= 0.004:
            return x
        N = n * 12 + 1; s = np.linspace(0, 1, N)
        Cx, Cy = (A[0] + B[0]) / 2 + sag[0], (A[1] + B[1]) / 2 + sag[1]
        px = (1 - s) ** 2 * A[0] + 2 * s * (1 - s) * Cx + s ** 2 * B[0]; py = (1 - s) ** 2 * A[1] + 2 * s * (1 - s) * Cy + s ** 2 * B[1]
        tx = np.gradient(px); ty = np.gradient(py); ln = np.hypot(tx, ty) + 1e-6; tx, ty = tx / ln, ty / ln
        env = np.clip(np.minimum(s, 1 - s) / 0.05, 0, 1); ph = 2 * math.pi * n * s
        off = r * np.sin(ph) * env + wave * np.sin(2 * math.pi * (s / wlen - wspeed * t)) * np.sin(math.pi * s)
        alg = r * 0.62 * np.cos(ph) * env
        qx = px - ty * off + tx * alg; qy = py + tx * off + ty * alg
        x0, y0 = int(qx.min()) - 12, int(qy.min()) - 12; cw, ch = int(qx.max()) + 12 - x0, int(qy.max()) + 12 - y0
        if cw > 2700 or ch > 1600:
            return x
        im = Image.new("RGBA", (cw * SS, ch * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        pts = [((a - x0) * SS, (b - y0) * SS) for a, b in zip(qx, qy)]
        d.line(pts, fill=OUT + (255,), width=int(13 * wd * SS), joint="curve"); d.line(pts, fill=ALM + (255,), width=int(6 * wd * SS), joint="curve")
        return self.paste(x, to_t(im.resize((cw, ch), Image.BILINEAR)), x0 + cw / 2, y0 + ch / 2, alpha)

    def warp(self, x, t):
        dx = dy = 0.0
        for t0, amp in self.jolts:
            if t0 <= t < t0 + 0.24:
                f = min(6, int(round((t - t0) * 30))); dx += amp * JOLT[f]; dy += -0.45 * amp * JOLT[f]
        if dx == 0 and dy == 0:
            return x
        z = 1 + 2 * max(abs(dx) / W, abs(dy) / H) + 0.002
        th = torch.tensor([[1 / z, 0, -2 * dx / W], [0, 1 / z, -2 * dy / H]], device=dev)[None]
        return F.grid_sample(x[None], F.affine_grid(th, (1, 3, H, W), align_corners=False), mode="bilinear", padding_mode="border", align_corners=False)[0]

    def apply(self, x, t):
        x = self.warp(x, t)
        for t0, t1, fn in self.scenes:
            if t0 <= t < t1:
                x = fn(x, t)
        return x

    def add(self, t0, t1, fn):
        self.scenes.append((t0, t1, fn))

    # ---------------------------------------------------------------- words
    def block(self, name, row, groups, cx, y0, size, off, t_min=0.0, fx=None, km=None, col=None, maxw=770, lh=1.0, only=None):
        """Lay out some words of a timing row in display rows centred on cx, top at y0. Each word shows from its own time."""
        fx, km, col = fx or {}, km or {}, col or {}; ws = self.rows[row]["words"]; items = []; y = y0
        for g in groups:
            sz = [size * km.get(i, 1.0) for i in g]; f = [ImageFont.truetype(FONT, int(s_)) for s_ in sz]
            wl = [f[j].getlength(clean(ws[i]["w"])) for j, i in enumerate(g)]; gap = size * 0.26
            tot = sum(wl) + gap * (len(g) - 1); q = min(1.0, maxw / tot); rowh = max(sz) * q
            xx = cx - tot * q / 2
            for j, i in enumerate(g):
                items.append(dict(i=i, txt=clean(ws[i]["w"]), size=sz[j] * q, cx=xx + wl[j] * q / 2, cy=y + rowh * 0.52 + (rowh - sz[j] * q) * 0.30,
                                  t=max(ws[i]["start"], t_min), t1=ws[i]["end"], fx=fx.get(i), col=col.get(i, "alm"), w=wl[j] * q))
                xx += (wl[j] + gap) * q
            y += rowh * lh + size * 0.10
        self.blocks[name] = dict(items=items, off=off, y1=y)
        return self.blocks[name]

    def draw_block(self, x, t, name, a=1.0, dy=0.0, dx=0.0):
        b = self.blocks[name]; a *= 1 - ss(b["off"] - 0.14, b["off"], t)
        for it in b["items"]:
            d = t - it["t"]
            if d < 0 or a <= 0.004:
                continue
            x = self.draw_word(x, t, it, d, a, dx, dy)
        return x

    def draw_word(self, x, t, it, d, a, dx=0.0, dy=0.0):
        cx, cy = it["cx"] + dx, it["cy"] + dy; sp = self.word(it["txt"], it["size"], it["col"]); fx = it["fx"]
        sc = 1 + 0.22 * (1 - ss(0, 0.15, d)); rot = 0.0; blur = 0; al = a * ss(-0.01, 0.04, d)
        if fx == "throb":                                    # waiting: the word taps its foot on every beat
            ph, _ = self.beat_phase(t); sc *= 1 + 0.10 * (1 - ss(0, 0.5, ph))
        elif fx == "grow":                                   # a held word grows while it is held
            sc *= 1 + 0.30 * ss(0, max(0.5, it["t1"] - it["t"]), d)
        elif fx == "blurin":                                 # "see": comes into focus
            blur = int(9 * (1 - ss(0, 0.45, d)))
        elif fx == "strike":                                 # the rule gets crossed out
            rot = -5 * ss(0.22, 0.4, d)
        elif fx == "press":                                  # pressed like a key
            sc = 1 - 0.10 * (1 - ss(0.05, 0.3, d)) + 0.25 * (1 - ss(0, 0.08, d))
        elif fx == "wob":                                    # the hook word: a wink, it wiggles
            rot = 5 * math.sin(2 * math.pi * 2.2 * d) * math.exp(-1.6 * d); sc *= 1 + 0.12 * (1 - ss(0, 0.3, d))
        if fx == "double":                                   # "too": a second one steps out beside it
            o = ss(0.10, 0.34, d)
            x = self.paste(x, sp, cx + it["w"] * 0.5 * o + it["size"] * 0.16 * o, cy + it["size"] * 0.82 * o, al * (0.35 + 0.65 * o), sc)
            cx -= it["w"] * 0.5 * o * 0.0
        x = self.paste(x, sp, cx, cy, al, sc, rot, 1.0, blur)
        if fx == "strike" and d > 0.2:
            bar = self.spr(("bar", int(it["w"] * 1.04)), lambda: art_bar(int(it["w"] * 1.04), 1.0))
            x = self.paste_part(x, bar, cx, cy + it["size"] * 0.02, ss(0.2, 0.36, d), a)
        if fx == "glint" and 0.04 <= d < 0.7:               # looks so good: a sparkle crosses the word
            u = (d - 0.04) / 0.66; g = self.spr(("glint", 1.0), lambda: art_glint(1.0))
            x = self.paste(x, g, cx - it["w"] / 2 + it["w"] * u, cy - it["size"] * 0.30, a * math.sin(math.pi * u), 0.6 + 0.9 * math.sin(math.pi * u), 90 * u)
        return x

    # ---------------------------------------------------------------- objects
    def phone(self, x, t, cx, cy, k, a=1.0, ring=False, lift=0.0, keys=()):
        """The phone: body, handset (lift 0 = on the hook, 1 = picked up), cord, lit keys, ring arcs."""
        rot = dx = hr = 0.0
        if ring:
            rot = 2.6 * math.sin(2 * math.pi * 17 * t); dx = 4 * k * math.sin(2 * math.pi * 23 * t); hr = 5 * math.sin(2 * math.pi * 29 * t + 1)
        c, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        ro = lambda ox, oy: (cx + dx + (ox * c - oy * s_) * k, cy + (ox * s_ + oy * c) * k)
        hx, hy = ro(-40 * lift, -193 - 150 * lift - (7 if ring else 0)); hrot = rot + hr - 24 * lift
        c2, s2 = math.cos(math.radians(hrot)), math.sin(math.radians(hrot))
        A = (hx + (-205 * c2 - 78 * s2) * k, hy + (-205 * s2 + 78 * c2) * k); B = ro(-236, 96)
        body = self.spr(("phone", k), lambda: art_phone(k)); hs = self.spr(("handset", k), lambda: art_handset(k))
        x = self.cord(x, A, B, sag=(-170 * k, (110 + 60 * lift) * k), n=10, r=13 * k, t=t, alpha=a, wd=max(0.7, k))
        x = self.paste(x, body, *ro(0, 0), a, 1.0, rot)
        for (i, j, ka) in keys:
            x = self.paste(x, self.spr(("pkey", k), lambda: art_phone_key(k)), *ro(*PHONE_KEY(i, j)), a * ka)
        x = self.paste(x, hs, hx, hy, a, 1.0, hrot)
        if ring:
            arcs = self.spr(("arcs", k), lambda: art_arcs(k)); pu = 0.5 + 0.5 * math.sin(2 * math.pi * 9 * t)
            x = self.paste(x, arcs, cx + 345 * k, cy - 215 * k, a * (0.8 + 0.2 * pu), 0.9 + 0.25 * pu, -24)
            x = self.paste(x, arcs, cx - 345 * k, cy - 215 * k, a * (0.8 + 0.2 * pu), 0.9 + 0.25 * pu, 204)
        return x

    def marquee(self, x, t, row, cx, cy, k, off, speed=6.0, pole=True, t_min=0.0):
        a = 1 - ss(off - 0.14, off, t); ws = self.rows[row]["words"]
        base = self.spr(("marq", k, pole), lambda: art_marquee(k) if pole else art_marquee(k).crop((0, 0, int((760 + 2 * M) * k), int((512 + M) * k))))
        yo = 0 if pole else -(560 + 2 * M) * k / 2 + (512 + M) * k / 2
        if pole:
            x = self.paste(x, self.spr(("pole", k), lambda: art_pole(k)), cx, cy + (230 + 560) * k, a)
        x = self.paste(x, base, cx, cy + yo, a)
        bulb = self.spr(("bulb", k), lambda: art_bulb(k)); st = int(t * speed)
        for i, (bx, by) in enumerate(ARROW_BULBS):
            if (i - st) % 3 == 0:
                x = self.paste(x, bulb, cx + bx * k, cy + by * k, a)
        for i, (bx, by) in enumerate(BOARD_BULBS):
            if (i + st // 2) % 2 == 0:
                x = self.paste(x, bulb, cx + bx * k, cy + by * k, a)
        for i, px_ in ((0, -150), (1, 40)):                 # the two small words ride on the arrow, dark on amber
            d = t - max(ws[i]["start"], t_min)
            if d >= 0:
                x = self.paste(x, self.word(clean(ws[i]["w"]), 66 * k, "ink"), cx + px_ * k, cy - 204 * k, a, 1 + 0.25 * (1 - ss(0, 0.14, d)))
        d = t - max(ws[2]["start"], t_min)
        if d >= 0:                                          # the place lights up on the board when it is sung
            txt = clean(ws[2]["w"]); f = ImageFont.truetype(FONT, 100); size = min(150, 580 / f.getlength(txt) * 100) * k
            x = self.paste(x, self.word(txt, size, "alm"), cx, cy + 70 * k, a, 1 + 0.22 * (1 - ss(0, 0.16, d)))
        return x

    def car(self, x, t, cx, cy, k, a=1.0, travel=0.0, pitch=0.0, lights=0.0):
        body = self.spr(("car", k), lambda: art_car(k)); wh = self.spr(("wheel", k), lambda: art_wheel(k))
        c, s_ = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        if lights > 0:
            beam = self.spr(("beam", k), lambda: self.art_beam(k)); x = self.paste(x, beam, cx + (274 + 190) * k, cy - 6 * k, a * lights)
        x = self.paste(x, body, cx, cy, a, 1.0, pitch)
        ang = math.degrees(travel / (46 * k))
        for ox in (-170, 150):
            x = self.paste(x, wh, cx + (ox * c - 53 * s_) * k, cy + (ox * s_ + 53 * c) * k, a, 1.0, ang)
        return x

    @staticmethod
    def art_beam(k):
        w, h = int(380 * k), int(200 * k); im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.polygon([(0, h * SS * 0.44), (w * SS, 0), (w * SS, h * SS), (0, h * SS * 0.56)], fill=(255, 236, 170, 120))
        im = im.filter(ImageFilter.GaussianBlur(8 * SS)); arr = np.asarray(im, np.float32).copy(); arr[..., 3] *= np.linspace(1, 0, w * SS)[None, :] ** 0.8
        return Image.fromarray(arr.astype(np.uint8), "RGBA").resize((w, h), Image.LANCZOS)

    # ---------------------------------------------------------------- the song
    def build(self):
        A = self.add; wt = self.wt

        # 1. Intro: the phone rings twice with the riff (bars at 5.54 and 6.99) and is picked up as the band comes in (8.45).
        def intro(x, t):
            ring = (5.62 <= t < 6.62) or (7.07 <= t < 8.07); lift = ss(8.22, 8.38, t)
            k = 1.0 * (1 + 0.25 * (1 - ss(5.54, 5.70, t)))
            return self.phone(x, t, RCX, 760, 1.0, ss(5.50, 5.60, t), ring, lift) if k else x
        A(5.54, 8.45, intro)

        # 2-4. Verse 1 in the side bands: three rows, each with the one act its key word asks for.
        self.block("r1", 1, [[1], [2], [3], [4], [5], [6]], 160, 330, 108, 24.95, 22.08, fx={6: "glint"}, km={6: 1.7}, maxw=276)   # 4:3 phone shot (pans): the left black bar
        A(22.5, 24.95, lambda x, t: self.draw_block(x, t, "r1"))
        self.block("r2", 2, [[0, 1, 2], [3, 4, 5], [6]], RCX, 420, 120, 27.98, 25.08, fx={6: "strike"}, km={6: 1.5})
        A(25.08, 27.98, lambda x, t: self.draw_block(x, t, "r2"))
        self.block("r4", 4, [[1, 2, 3], [4, 5, 6]], 850, 50, 90, 37.0, 34.25, fx={6: "double"}, km={6: 1.35})   # starts on the cut to the wide (34.2): ceiling, above every head
        A(34.2, 37.0, lambda x, t: self.draw_block(x, t, "r4"))

        # 5-7. The first "wait" row gets the kitchen clock (once only, band leader 2026-12-01); the second one a calendar.
        self.block("r8", 8, [[4, 5], [6]], LCX, 800, 124, 52.95, 50.97, fx={6: "throb"}, km={6: 1.8})
        A(50.97, 52.95, lambda x, t: self.draw_block(self.clock(x, t, LCX, 480, 1.25, 52.95, mode="tick"), t, "r8"))
        self.block("r9", 9, [[0, 1], [2, 3]], RCX, 520, 130, 55.38, 50.97, fx={2: "blurin"}, km={2: 1.5, 3: 1.5})
        A(53.3, 55.38, lambda x, t: self.draw_block(x, t, "r9"))
        self.block("r10", 10, [[3], [4], [5]], LCX, 780, 124, 60.0, 57.05, fx={5: "throb"}, km={5: 1.8})
        tw10 = wt(10, 5)
        def days(x, t):                                      # cannot wait: the days get crossed off faster and faster, the date is circled on the word
            a = 1 - ss(59.86, 60.0, t); k = 1.2; cx, cy = LCX, 440
            x = self.paste(x, self.spr(("cal", k), lambda: art_calendar(k)), cx, cy, a)
            cr = self.spr(("cross", k), lambda: art_cross(k)); f = 19 * ss(57.05, tw10 - 0.1, t) ** 1.7
            for n in range(19):
                d = f - n
                if d > 0:
                    ox, oy = CAL_CELL(n); x = self.paste(x, cr, cx + ox * k, cy + oy * k, a, 1 + 0.5 * (1 - min(1.0, d)))
            d = t - tw10
            if d >= 0:
                ph, _ = self.beat_phase(t); ox, oy = CAL_CELL(19)
                x = self.paste_part(x, self.spr(("circ", k), lambda: art_circle(k)), cx + ox * k, cy + oy * k, ss(0, 0.18, d), a) if d < 0.18 else self.paste(x, self.spr(("circ", k), lambda: art_circle(k)), cx + ox * k, cy + oy * k, a, 1 + 0.12 * (1 - ss(0, 0.5, ph)))
            return self.draw_block(x, t, "r10")
        A(57.05, 60.0, days)

        # 8. "touch": a key of the keypad is pressed on the word and lights.
        self.block("r12", 12, [[0, 1], [2], [3]], LCX, 880, 120, 67.60, 65.94, fx={2: "press"}, km={2: 1.6}, col={2: "grn"})
        def touch(x, t):
            a = 1 - ss(67.46, 67.60, t); d = t - wt(12, 2)
            x = self.paste(x, self.spr(("pad", 1.0), lambda: art_keypad(1.0)), LCX, 480, a)
            if d >= 0:
                kx, ky = PAD_KEY(4); x = self.paste(x, self.spr(("padkey", 4, 1.0), lambda: art_pad_key(4, 1.0)), LCX + kx, 480 + ky + 6, a, 1 + 0.12 * (1 - ss(0, 0.2, d)))
            return self.draw_block(x, t, "r12")
        A(65.94, 67.60, touch)

        # 9-13. Chorus 1: the hiding places, one object per cut.
        A(70.70, 73.90, lambda x, t: self.marquee(x, t, 14, 400, 290, 0.8, 73.90, 6.0, pole=False, t_min=70.70))
        self.ford_band("c1", 15, LCX, 74.02, 76.40)
        self.bushes("c1", 16, RCX, 76.52, 78.40, leaves=7)
        self.stairs("c1", 18, RCX, 82.61, 85.25)
        self.door("c1", 19, LCX, 85.37, 87.80, amp=12)
        # 14. The hook on the three panels: the handset lies on the stage floor, the words ride its cord.
        self.hook_strip("h1", 21, 89.91, 92.95, wave=16)

        # 15. Verse 2 is the call: the keys light as it is dialled, it rings on the "telephone" row and again, unanswered.
        self.block("r23", 23, [[1, 2], [3, 4], [5]], RCX, 840, 120, 97.90, 93.44, km={5: 1.25})
        self.block("r24", 24, [[2], [4], [5]], RCX, 840, 124, 102.12, 98.02, fx={5: "grow"}, km={5: 1.5})
        td = wt(23, 1); dial = [(1, 1), (0, 2), (2, 0), (1, 3), (0, 0), (2, 2), (1, 0)]
        def call(x, t):
            ring = (wt(23, 5) <= t < wt(23, 5) + 1.0) or (wt(24, 5) <= t < wt(24, 5) + 1.1)
            keys = [(i, j, 1 - ss(0.10, 0.20, t - (td + q * 0.19))) for q, (i, j) in enumerate(dial) if 0 <= t - (td + q * 0.19) < 0.2]
            x = self.phone(x, t, RCX, 520, 1.0, ss(93.44, 93.5, t) * (1 - ss(102.12, 102.26, t)), ring, 0.0, keys)
            return self.draw_block(self.draw_block(x, t, "r23"), t, "r24")
        A(93.44, 102.26, call)

        # 16. "say those words": the handset, off the hook, with the sound coming out of the earpiece.
        self.block("r26", 26, [[0, 1, 2], [3], [4]], LCX, 760, 116, 108.55, 105.63, km={3: 1.4, 4: 1.5}, col={4: "red"}, fx={4: "wob"})
        def say(x, t):
            a = 1 - ss(108.41, 108.55, t); sw = 4 * math.sin(2 * math.pi * 0.66 * t)
            x = self.cord(x, (LCX - 170, 590), (LCX - 60, -30), sag=(-150, 60), n=13, r=14, t=t, alpha=a)
            x = self.paste(x, self.spr(("handset", 1.15), lambda: art_handset(1.15)), LCX, 420, a, 1.0, -38 + sw)
            arcs = self.spr(("arcs", 1.0), lambda: art_arcs(1.0))
            for i in (3, 4):                                 # the arcs pulse out on the two words
                d = t - wt(26, i)
                if 0 <= d < 0.7:
                    x = self.paste(x, arcs, LCX + 250 + 90 * d, 230 - 50 * d, a * (1 - ss(0.35, 0.7, d)), 0.7 + 0.7 * d, -52)
            return self.draw_block(x, t, "r26")
        A(105.63, 108.55, say)
        # 17. "hear": rings of sound close in on the word.
        self.block("r28", 28, [[0, 1], [2], [3]], RCX, 480, 124, 115.70, 112.29, fx={2: "grow"}, km={2: 1.7})
        def hear(x, t):
            a = 1 - ss(115.56, 115.70, t); it = self.blocks["r28"]["items"][2]; d = t - it["t"]
            if d >= 0:
                arcs = self.spr(("arcs", 1.0), lambda: art_arcs(1.0))
                for q in range(2):
                    u = ((d * 1.6 + q * 0.5) % 1.0)
                    x = self.paste(x, arcs, 1760 + 70 * u, it["cy"] - 210 + 60 * u, a * math.sin(math.pi * u), 0.8, 35)
                    x = self.paste(x, arcs, 2484 - 70 * u, it["cy"] - 210 + 60 * u, a * math.sin(math.pi * u), 0.8, 145)
            return self.draw_block(x, t, "r28")
        A(114.3, 115.70, hear)

        # 18-21. Chorus 2: the sign full size, the car along the front of the stage, the bush; then the hook on the cord.
        A(119.25, 122.56, lambda x, t: self.marquee(x, t, 30, LCX, 470, 1.05, 122.56, 7.0, t_min=119.25))
        self.ford_wide("c2", 31, 122.69, 124.90, stop_x=1300)
        self.bushes("c2", 32, LCX, 125.00, 127.05, leaves=10)
        self.hook_band("h2", 37, RCX, 138.30, 140.30, size=170, sway=3.0)

        # 22. The spoken cue hands the song to the guitarist: the handset is held out to him. No words (it is not a lyric).
        def handoff(x, t):
            u = ss(141.21, 141.40, t); px = -360 + 860 * u + 26 * math.sin(math.pi * min(1.0, (t - 141.40) / 0.3)) * (t > 141.40)
            py = 600 + 10 * math.sin(2 * math.pi * 2.6 * t)
            x = self.cord(x, (-30, 760), (px - 236, py + 60), sag=(0, 130), n=12, r=15, t=t, wave=10)
            return self.paste(x, self.spr(("handset", 1.2), lambda: art_handset(1.2)), px, py, 1.0, 1.0, -14 + 4 * math.sin(2 * math.pi * 2.6 * t))
        A(141.21, 142.04, handoff)

        # 23. Off the hook: while singer and guitarist dance, the handset dangles at the left edge and swings in time.
        def dangle(x, t):
            ph, i = self.beat_phase(t); L = 430 * (ss(142.04, 142.34, t) + 0.12 * math.sin(math.pi * ss(142.2, 142.7, t))) * (1 - ss(158.38, 158.70, t))
            th = math.radians(7 * math.sin(math.pi * (i + ph)) * ss(142.2, 143.5, t)); L += 16 * (1 - abs(2 * ph - 1))
            return self.hang(x, t, 172, -40, L, th, 0.72)
        A(142.04, 158.70, dangle)

        # 24. The drum feature: the keypad is his drum pad, a key lights on every hit (kick low row, snare middle, cymbals top).
        grp = {"low": [9, 10, 11], "mid": [3, 4, 5, 6, 7, 8], "high": [0, 1, 2]}; cnt = {"low": 0, "mid": 0, "high": 0}; self.pad_hits = []
        for th_, b, s_ in self.hits:
            self.pad_hits.append((th_, grp[b][cnt[b] % len(grp[b])], min(1.0, 0.55 + 0.15 * s_))); cnt[b] += 1
        def pad(x, t):
            small = 169.37 <= t < 170.88                     # the 4:3 shot: the pad moves into the black bar
            k, cx, cy = (0.56, 160, 480) if small else (1.0, LCX, 620)
            a = ss(166.35, 166.45, t) * (1 - ss(173.75, 173.91, t))
            x = self.paste(x, self.spr(("pad", k), lambda: art_keypad(k)), cx, cy, a)
            for th_, n, s_ in self.pad_hits:
                d = t - th_
                if 0 <= d < 0.22:
                    kx, ky = PAD_KEY(n); x = self.paste(x, self.spr(("padkey", n, k), lambda: art_pad_key(n, k)), cx + kx * k, cy + (ky + 6) * k, a * s_ * (1 - ss(0.08, 0.22, d)), 1 + 0.10 * (1 - ss(0, 0.1, d)))
            return x
        A(166.35, 173.91, pad)

        # 25-29. Chorus 3: every place again, bigger (row 38 is skipped by the singer and never shown).
        A(173.91, 176.83, lambda x, t: self.marquee(x, t, 39, RCX, 470, 1.08, 176.83, 10.0, t_min=173.91))
        self.ford_wide("c3", 40, 176.95, 178.78, stop_x=1300, lights=True)
        self.bushes("c3", 41, RCX, 178.85, 181.62, leaves=14)
        self.stairs("c3", 43, LCX, 185.98, 188.60)
        self.door("c3", 44, RCX, 188.70, 191.95, amp=17)
        # 30-31. The hook: on the panels (the cord whips harder), then alone in the silence when the drums stop.
        self.hook_strip("h3", 48, 199.21, 202.72, wave=30)
        self.hook_bar("h4", 50, 205.83, 208.85)

        # 32. The last note: the call is over, the handset is put back on the hook (the picture takes the clack). Gone before the fade.
        TH = 219.80; self.jolts.append((TH, 9))
        def hangup(x, t):
            lift = 1 - ss(TH - 0.13, TH, t); bounce = 0.10 * math.sin(math.pi * min(1.0, (t - TH) / 0.16)) * (t > TH)
            return self.phone(x, t, 2330, 560, 0.74, 1 - ss(223.0, 223.5, t), False, lift + bounce)
        A(219.36, 223.5, hangup)

    def hang(self, x, t, ax, ay, L, th, k, a=1.0):
        """The handset hanging by its cord from (ax, ay): cord length L, swung by th radians."""
        bx, by = ax + L * math.sin(th), ay + L * math.cos(th)
        x = self.cord(x, (ax, ay), (bx, by), sag=(0, 0), n=max(2, int(L / 34)), r=14, t=t, alpha=a)
        cx = bx + 232 * k * math.sin(th) - 30 * k * math.cos(th); cy = by + 232 * k * math.cos(th) + 30 * k * math.sin(th)
        return self.paste(x, self.spr(("handset", k), lambda: art_handset(k)), cx, cy, a, 1.0, 90 - math.degrees(th))

    # ---------------------------------------------------------------- scenes with parameters
    def clock(self, x, t, cx, cy, k, off, mode):
        a = 1 - ss(off - 0.14, off, t); ph, i = self.beat_phase(t)
        x = self.paste(x, self.spr(("clock", k), lambda: art_clock(k)), cx + (3 * math.sin(2 * math.pi * 21 * t) if mode == "race" else 0), cy, a)
        if mode == "tick":                                   # five to twelve; the second hand jumps on every beat
            hh, mm, sec = 357.5 - 30, 330, (i * 30 + 30 * ss(0, 0.16, ph) + 8 * math.sin(math.pi * ss(0, 0.3, ph)) * (ph < 0.3)) % 360
        else:                                                # cannot wait: the minutes race round
            mm = (t * 300) % 360; hh = (300 + t * 25) % 360; sec = (t * 900) % 360
        for kind, ang in (("h", hh), ("m", mm), ("s", sec)):
            x = self.paste(x, self.spr(("hand", kind, k), lambda kind=kind: art_hand(kind, k)), cx, cy, a, 1.0, ang)
        return x

    def ford_band(self, name, row, cx, t0, off):
        """The car pulls into the band from the outside edge and brakes on its word (nose dips, settles)."""
        self.block(name + "f", row, [[0, 1], [2, 3], [4]], cx, 360, 120, off, t0, km={4: 2.0}, col={4: "ford"})
        tf = self.wt(row, 4); k = 1.22
        def fn(x, t):
            a = 1 - ss(off - 0.14, off, t); u = ss(t0, tf, t); u = 1 - (1 - u) ** 2
            px = cx - 900 + 900 * u; d = t - tf
            pitch = 3.2 * math.sin(2 * math.pi * 2.4 * d) * math.exp(-4 * d) if d >= 0 else 0.0
            x = self.car(x, t, px, 1010, k, a, travel=900 * u, pitch=pitch)
            return self.draw_block(x, t, name + "f")
        self.add(t0, off, fn)

    def ford_wide(self, name, row, t0, off, stop_x, lights=False):
        """In the wide shot the car drives along the front of the stage; the words appear in its wake, each on its time."""
        ws = self.rows[row]["words"]; tf = ws[4]["start"]; k = 1.15; cy = 1322
        f = ImageFont.truetype(FONT, 118); x0 = 110; items = []
        for i in (2, 3):
            wl = f.getlength(clean(ws[i]["w"])); items.append(dict(i=i, txt=clean(ws[i]["w"]), size=118, cx=x0 + wl / 2, cy=cy - 2, t=max(ws[i]["start"], t0), t1=ws[i]["end"], fx=None, col="alm", w=wl)); x0 += wl + 34
        f2 = ImageFont.truetype(FONT, 190); wl = f2.getlength(clean(ws[4]["w"]))
        items.append(dict(i=4, txt=clean(ws[4]["w"]), size=190, cx=x0 + wl / 2 + 10, cy=cy - 28, t=tf, t1=ws[4]["end"], fx=None, col="ford", w=wl))
        self.blocks[name + "f"] = dict(items=items, off=off, y1=0); stop = max(stop_x, x0 + wl + 60 + 345 * k)
        def fn(x, t):
            a = 1 - ss(off - 0.14, off, t); u = ss(t0, tf, t); u = 1 - (1 - u) ** 2.2
            px = -420 + (stop + 420) * u; d = t - tf
            pitch = 3.2 * math.sin(2 * math.pi * 2.4 * d) * math.exp(-4 * d) if d >= 0 else 0.0
            for it in items:                                 # a word shows once the car has passed its place and it has been sung
                dd = t - it["t"]
                if dd >= 0 and px - 345 * k > it["cx"] + it["w"] / 2 - 40:
                    x = self.draw_word(x, t, it, dd, a)
            fl = (0.9 if lights and d >= 0 and (int(d * 6) % 2 == 0 or d > 0.5) else 0.0)
            return self.car(x, t, px, cy, k, a, travel=(stop + 420) * u, pitch=pitch, lights=fl)
        self.add(t0, off, fn)

    def bushes(self, name, row, cx, t0, off, leaves=8):
        """The last word of the row is behind the bush: it comes up from behind it while the bush rustles and sheds leaves."""
        ws = self.rows[row]["words"]; self.block(name + "b", row, [[0, 1]], cx, 300, 124, off, t0)
        tb = max(ws[2]["start"], t0); txt = clean(ws[2]["w"]); f = ImageFont.truetype(FONT, 100); size = min(190, 740 / f.getlength(txt) * 100)
        rng = np.random.RandomState(7 + leaves); lv = [(rng.uniform(-260, 260), rng.uniform(-520, -260), rng.uniform(-300, 300), rng.uniform(0, 0.35)) for _ in range(leaves)]
        by = 900
        def fn(x, t):
            a = 1 - ss(off - 0.14, off, t); d = t - tb
            x = self.draw_block(x, t, name + "b")
            if d >= 0:
                up = ss(0, 0.22, d); wy = by - 118 + size * 0.9 * (1 - up) - 12 * math.sin(math.pi * min(1.0, d / 0.4))
                x = self.paste(x, self.word(txt, size, "grn"), cx, wy, a * ss(0, 0.06, d), 1.0, 2.5 * math.sin(2 * math.pi * 3 * d) * math.exp(-3 * d))
            sh = math.exp(-3.2 * d) if d >= 0 else 0.0
            x = self.paste(x, self.spr(("bush", 1.2), lambda: art_bush(1.2)), cx + 12 * sh * math.sin(2 * math.pi * 12 * t), by + 40, a, 1.0, 2.2 * sh * math.sin(2 * math.pi * 9 * t))
            if d >= 0:
                lf = self.spr(("leaf", 1.3), lambda: art_leaf(1.3))
                for vx, vy, sp_, dl in lv:
                    q = d - dl
                    if 0 <= q < 1.3:
                        x = self.paste(x, lf, cx + vx * 0.9 + vx * q, by - 70 + vy * q + 520 * q * q, a * (1 - ss(0.8, 1.3, q)), 1.0, sp_ * q)
            return x
        self.add(t0, off, fn)

    def stairs(self, name, row, cx, t0, off):
        """Down the basement: the word goes down the stairs, one letter per tread, while it is sung."""
        ws = self.rows[row]["words"]; txt = clean(ws[2]["w"]); n = len(txt); sw, sh = 84, 66; k = 1.0
        self.block(name + "s", row, [[0, 1]], cx - 60, 250, 124, off, t0)
        (stw, sth) = (n * sw + 40, n * sh + 70); ox, oy = cx - stw / 2, 560                    # top-left of the stairs box
        tb = max(ws[2]["start"], t0); dur = max(0.5, min(1.0, ws[2]["end"] - ws[2]["start"]))
        def fn(x, t):
            a = 1 - ss(off - 0.14, off, t)
            x = self.paste(x, self.spr(("stairs", n), lambda: art_stairs(n, k, sw, sh)[0]), cx, oy + sth / 2, a * ss(t0 - 0.01, t0 + 0.05, t))
            x = self.draw_block(x, t, name + "s")
            for i, ch in enumerate(txt):
                d = t - (tb + dur * i / n)
                if d < 0:
                    continue
                lx, ly = ox + 20 + i * sw + sw / 2, oy + 30 + i * sh - 12 - 46
                hop = -70 * (1 - ss(0, 0.13, d)) - 14 * math.sin(math.pi * min(1.0, max(0.0, d - 0.13) / 0.16))
                x = self.paste(x, self.word(ch, 96, "alm"), lx, ly + hop, a, 1.0, 14 * (1 - ss(0, 0.2, d)))
            return x
        self.add(t0, off, fn)

    def door(self, name, row, cx, t0, off, amp=12):
        """Lock the cellar door: the bolt slams home on the word and the picture takes the knock."""
        ws = self.rows[row]["words"]; il = next(i for i, w in enumerate(ws) if clean(w["w"]) == "LOCK"); tl = max(ws[il]["start"], t0 + 0.03)
        self.block(name + "d", row, [[il]], cx, 110, 190, off, t0, col={il: "red"}, fx={il: "press"})
        self.block(name + "e", row, [[il + 1, il + 2], [il + 3]], cx, 1040, 112, off, t0, km={il + 3: 1.3})
        self.jolts.append((tl, amp))
        def fn(x, t):
            a = 1 - ss(off - 0.14, off, t); d = t - tl; s_ = ss(0, 0.07, d); k = 1.0; cy = 690
            x = self.paste(x, self.spr(("door", k), lambda: art_door(k)), cx, cy, a)
            x = self.paste(x, self.spr(("bolt", k), lambda: art_bolt(k)), cx + (305 + 68 * s_ - 230) * k, cy + (322 - 320) * k, a)
            return self.draw_block(self.draw_block(x, t, name + "d"), t, name + "e")
        self.add(t0, off, fn)

    def hook_items(self, row, sizes, gap, cx, cy, t_min, vertical=False):
        ws = self.rows[row]["words"]; items = []; tot = 0
        for i in range(4):
            f = ImageFont.truetype(FONT, int(sizes[i])); wl = f.getlength(clean(ws[i]["w"]))
            items.append(dict(i=i, txt=clean(ws[i]["w"]), size=sizes[i], w=wl, t=max(ws[i]["start"], t_min), t1=ws[i]["end"], fx="wob" if i == 1 else None, col="red" if i == 1 else "alm"))
            tot += wl + (gap if i else 0)
        if not vertical:
            xx = cx - tot / 2
            for it in items:
                it["cx"], it["cy"] = xx + it["w"] / 2, cy; xx += it["w"] + gap
        return items, tot

    def hook_strip(self, name, row, t0, off, wave):
        """The hook over the panels: the handset lies low at the left, its cord runs across the stage floor and the words ride it."""
        cy = 1262; items, tot = self.hook_items(row, [150, 200, 150, 150], 44, 1420, cy, t0)
        def fn(x, t):
            a = 1 - ss(off - 0.14, off, t); e = math.exp(-0.9 * max(0.0, t - items[3]["t"] - 0.6))
            x = self.cord(x, (520, 1388), (2620, 1380), sag=(0, 16), n=46, r=15, t=t, wave=wave * (0.35 + 0.65 * e), alpha=a, wspeed=1.5, wlen=0.5)
            x = self.paste(x, self.spr(("handset", 1.0), lambda: art_handset(1.0)), 318, 1296, a, 1.0, -16 + 3 * math.sin(2 * math.pi * 1.3 * t))
            for it in items:
                d = t - it["t"]
                if d >= 0:
                    s_ = (it["cx"] - 430) / 2190; bob = wave * 0.5 * (0.35 + 0.65 * e) * math.sin(2 * math.pi * (s_ / 0.5 - 1.5 * t)) * math.sin(math.pi * s_)
                    x = self.draw_word(x, t, it, d, a, 0, bob - (16 if it["i"] == 1 else 0))
            return x
        self.add(t0, off, fn)

    def hook_bar(self, name, row, t0, off):
        """The hook on a 4:3 shot: the handset hangs in the left black bar, the words stand along the stage floor."""
        items, _ = self.hook_items(row, [160, 215, 160, 160], 46, 1280, 1300, t0)
        def fn(x, t):
            a = ss(t0 - 0.01, t0 + 0.08, t) * (1 - ss(off - 0.14, off, t)); th = math.radians(7 * math.sin(2 * math.pi * 0.66 * (t - t0)))
            x = self.hang(x, t, 150, -40, 330, th, 0.72, a)
            for it in items:
                d = t - it["t"]
                if d >= 0:
                    x = self.draw_word(x, t, it, d, a, 0, -18 if it["i"] == 1 else 0)
            return x
        self.add(t0, off, fn)

    def hook_band(self, name, row, cx, t0, off, size, sway):
        """The hook in a side band: the handset hangs on its cord from the top of the frame and the words hang under it."""
        items, _ = self.hook_items(row, [size, size * 1.32, size, size], 40, cx, 0, t0, vertical=True)
        f = ImageFont.truetype(FONT, int(size)); wa, wb = items[2]["w"], items[3]["w"]; q = min(1.0, 760 / items[1]["w"])
        items[1]["size"] *= q; items[1]["w"] *= q
        ys = [720, 720 + size * 1.22, 720 + size * 2.42, 720 + size * 2.42]
        items[0]["cx"], items[1]["cx"] = cx, cx; items[2]["cx"], items[3]["cx"] = cx - (wa + 40 + wb) / 2 + wa / 2, cx + (wa + 40 + wb) / 2 - wb / 2
        for it, y in zip(items, ys):
            it["cy"] = y
        def fn(x, t):
            a = ss(t0 - 0.01, t0 + 0.08, t) * (1 - ss(off - 0.14, off, t)); th = math.radians(sway * math.sin(2 * math.pi * 0.66 * (t - t0)))
            x = self.hang(x, t, cx, -40, 110, th, 1.0, a)
            for it in items:
                d = t - it["t"]
                if d >= 0:
                    x = self.draw_word(x, t, it, d, a, 600 * math.sin(th) * (it["cy"] / 1440), 0)
            return x
        self.add(t0, off, fn)
