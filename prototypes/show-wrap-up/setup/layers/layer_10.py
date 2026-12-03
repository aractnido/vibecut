"""10 You Give Love A Bad Name: "The can" (own layer, 2026-12-01; lyrics from the band leader's taps, 2026-12-01).
The song is sprayed on the room with an aerosol can: the dark side walls of the vertical shots are the wall. Words are
sprayed in the same paint at the tapped word times (metadata/timing/10.json, source "taps": every line confirmed; a
line is addressed by its index in "lines", since a row tapped twice appears twice); a lyricist's choice of lines, no
caption of every repeat. The drawn elements carry the lines they act out:
a heart that gets crossed out when the band crashes in, a halo with a price tag, prison tally marks, a dead end for RUN,
a crack for DAMAGE, a paint splat for SHOT, a name sticker where LOVE is struck and BAD sprayed over it, a painted smile
that runs blood red, flames beside the solo, clap marks in the venue's lime, and a wall that fills with crossed hearts.
Everything is a "piece": a picture plus a per-pixel time map (when the can reaches that pixel), so it is drawn on screen
stroke by stroke. Built once on the CPU (PIL / numpy), composited per frame with torch.
API: L = Layer("10"); frame = L.apply(frame, t)   (frame: float RGB [3,1440,2560] on cuda, 0..1)."""
import json, math
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440
FONT = R + "/fonts/10/RubikSprayPaint-Regular.ttf"
BLK, ARB = r"C:\Windows\Fonts\ariblk.ttf", r"C:\Windows\Fonts\arialbd.ttf"
WHT = ((255, 252, 238), (255, 218, 228)); PNK = ((255, 150, 190), (255, 60, 150)); RED = ((255, 96, 110), (232, 24, 72))
YEL = (255, 220, 60); GOLD = (255, 205, 70); VENUE = (150, 215, 80); CHALK = (255, 246, 222); INK = (22, 12, 26)
JOLT = [1, -0.62, 0.38, -0.20, 0.09, -0.03, 0]
# lines used: (index in timing/10.json "lines", its row). Index, not row: row 50 was tapped twice (indices 50, 51; the
# second tap, whose words are spread over the line, is used). The words keep their tapped times.
LINES = ((2, 2), (3, 3), (6, 6), (7, 7), (8, 8), (10, 10), (13, 13), (16, 16), (17, 17), (18, 18), (19, 19), (21, 21),
         (23, 23), (25, 25), (26, 26), (28, 28), (33, 33), (34, 34), (36, 36), (38, 38), (40, 40), (42, 42), (46, 46),
         (47, 47), (48, 48), (49, 49), (51, 50), (54, 53), (55, 54), (57, 56), (59, 58), (61, 60), (65, 64), (68, 67),
         (72, 71), (78, 77))


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def blur(a, r):
    if r <= 0.2:
        return a
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def smooth(pts, it=3):
    p = np.asarray(pts, np.float32)
    for _ in range(it):
        q = np.empty((2 * len(p) - 2, 2), np.float32); q[0::2] = 0.75 * p[:-1] + 0.25 * p[1:]; q[1::2] = 0.25 * p[:-1] + 0.75 * p[1:]
        p = np.concatenate([p[:1], q, p[-1:]])
    return p


def resample(pts, step):
    p = np.asarray(pts, np.float32); d = np.concatenate([[0], np.cumsum(np.hypot(*(p[1:] - p[:-1]).T))])
    n = max(2, int(d[-1] / step) + 1); u = np.linspace(0, d[-1], n)
    return np.stack([np.interp(u, d, p[:, 0]), np.interp(u, d, p[:, 1])], 1), d[-1]


class Piece:
    def __init__(s, rgb, a, tm, x0, y0):
        s.rgb, s.a, s.tm, s.x0, s.y0 = rgb, a, tm, x0, y0

    def split(s, frac=0.5):
        k = int(s.a.shape[1] * frac)
        return Piece(s.rgb[:, :k], s.a[:, :k], s.tm[:, :k], s.x0, s.y0), Piece(s.rgb[:, k:], s.a[:, k:], s.tm[:, k:], s.x0, s.y0 + k)

    def draw(s, x, te, g=1.0, dx=0, dy=0, soft=0.07):
        if g <= 0.004 or te <= 0:
            return x
        _, h, w = s.a.shape; x0, y0 = s.x0 + int(round(dx)), s.y0 + int(round(dy))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        sl = (slice(None), slice(ys - y0, ye - y0), slice(xs - x0, xe - x0))
        a = s.a[sl] * ((te - s.tm[sl]) / soft).clamp(0, 1) * g
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - a) + s.rgb[sl] * a
        return x


class Can:
    """A canvas being sprayed: colour, alpha and the time each pixel is reached."""
    def __init__(s, seed=0, w=W, h=H):
        s.W, s.H = w, h; s.rgb = np.zeros((h, w, 3), np.float32); s.a = np.zeros((h, w), np.float32)
        s.tm = np.full((h, w), 1e6, np.float32); s.rng = np.random.default_rng(seed)

    def comp(s, win, m, col, tf):
        x0, y0, x1, y1 = win; a0 = s.a[y0:y1, x0:x1]; out = m + a0 * (1 - m)
        col = np.asarray(col, np.float32); col = col if col.ndim == 3 else col[None, None]
        s.rgb[y0:y1, x0:x1] = (col * m[..., None] + s.rgb[y0:y1, x0:x1] * (a0 * (1 - m))[..., None]) / np.maximum(out, 1e-6)[..., None]
        s.tm[y0:y1, x0:x1] = np.where((m > 0.01) & (m >= a0 * 0.5), tf, s.tm[y0:y1, x0:x1]); s.a[y0:y1, x0:x1] = out

    def stroke(s, pts, width, col, t0, dur, speck=1.0, haze=0.34, taper=None, sm=True):
        """One pass of the can along pts: wobbly core, soft overspray, specks; reached from t0 to t0 + dur."""
        p, length = resample(smooth(pts) if sm and len(pts) > 2 else pts, max(2.5, width / 4 * (min(max(taper), 1) * 0.25 if taper is not None else 1))); n = len(p)
        mg = int(width * 2.6 + 10)
        x0, y0 = max(0, int(p[:, 0].min()) - mg), max(0, int(p[:, 1].min()) - mg); x1, y1 = min(s.W, int(p[:, 0].max()) + mg), min(s.H, int(p[:, 1].max()) + mg)
        if x1 <= x0 or y1 <= y0:
            return
        core = Image.new("L", (x1 - x0, y1 - y0), 0); dc = ImageDraw.Draw(core); tI = Image.new("F", core.size, 1e6); dt = ImageDraw.Draw(tI)
        wob = np.interp(np.arange(n), np.linspace(0, n, max(2, n // 9 + 2)), s.rng.normal(0, 0.07, max(2, n // 9 + 2)))
        tp = np.ones(n) if taper is None else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(taper)), taper)
        for i in range(n - 1, -1, -1):
            cx, cy = p[i, 0] - x0, p[i, 1] - y0; rt = max(width * 2.2 * max(tp[i], 0.3), 6)
            dt.ellipse([cx - rt, cy - rt, cx + rt, cy + rt], fill=float(t0 + dur * i / max(n - 1, 1)))
        for i in range(n):
            cx, cy = p[i, 0] - x0, p[i, 1] - y0; r = max(0.8, width / 2 * (1 + wob[i]) * tp[i])
            dc.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        c = np.asarray(core, np.float32) / 255; m = blur(c, 1.0)
        if haze > 0:
            m = np.maximum(m, np.minimum(blur(c, width * 0.5) * 1.5, 1) * haze)
        if speck > 0:
            sp = Image.new("L", core.size, 0); dsp = ImageDraw.Draw(sp)
            for _ in range(int(length * 0.55 * speck)):
                i = int(s.rng.integers(0, n)); off = s.rng.normal(0, width * 0.8 * max(tp[i], 0.35), 2); r = s.rng.uniform(0.7, 2.5)
                cx, cy = p[i, 0] - x0 + off[0], p[i, 1] - y0 + off[1]
                dsp.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(s.rng.uniform(110, 235)))
            m = np.maximum(m, np.asarray(sp, np.float32) / 255)
        s.comp((x0, y0, x1, y1), m, col, np.asarray(tI, np.float32))

    def drip(s, x, y, length, w, col, t0, dur):
        """Paint running down from (x, y): a thin run with a bead at the end."""
        k = 8; ys = np.linspace(y, y + length, k); xs = x + np.cumsum(s.rng.normal(0, 0.9, k))
        s.stroke(np.stack([xs, ys], 1), w, col, t0, dur, speck=0, haze=0.12, taper=[1.0, 0.72, 0.62, 0.6, 0.62, 0.8, 1.25], sm=False)

    def text(s, txt, x, cy, size, cols, t0, dur, seat=0.5, font=FONT, anchor="lm", glow=0.4):
        """A word sprayed left to right from t0 over dur; returns its (x0, x1)."""
        f = ImageFont.truetype(font, int(size)); pad = int(size * 0.45) + 4
        bb = ImageDraw.Draw(Image.new("L", (8, 8))).textbbox((x, cy), txt, font=f, anchor=anchor)
        assert bb[0] >= 40 and bb[1] >= 40 and bb[2] <= s.W - 40 and bb[3] <= s.H - 40 or s.W < W, (txt, bb)   # 40 px from every edge
        x0, y0, x1, y1 = max(0, int(bb[0]) - pad), max(0, int(bb[1]) - pad), min(s.W, int(bb[2]) + pad), min(s.H, int(bb[3]) + pad)
        im = Image.new("L", (x1 - x0, y1 - y0), 0); ImageDraw.Draw(im).text((x - x0, cy - y0), txt, font=f, fill=255, anchor=anchor)
        gm = np.asarray(im, np.float32) / 255; yy, xx = np.mgrid[y0:y1, x0:x1]
        tf = (t0 + dur * np.clip((xx - bb[0]) / max(bb[2] - bb[0], 1), 0, 1)).astype(np.float32)
        top, bot = (cols, cols) if isinstance(cols[0], (int, float)) else cols
        u = np.clip((yy - bb[1]) / max(bb[3] - bb[1], 1), 0, 1)[..., None]; col = np.array(top, np.float32) * (1 - u) + np.array(bot, np.float32) * u
        if seat > 0:
            s.comp((x0, y0, x1, y1), np.minimum(blur(gm, size * 0.10) * 1.6, 1) * seat, (0, 0, 0), tf)
        if glow > 0:
            s.comp((x0, y0, x1, y1), np.minimum(blur(gm, size * 0.05) * 1.3, 1) * glow, bot, tf)
        s.comp((x0, y0, x1, y1), gm, col, tf)
        return bb[0], bb[2]

    def shape(s, fn, col, tf, soft=1.2, alpha=1.0):
        im = Image.new("L", (s.W, s.H), 0); fn(ImageDraw.Draw(im)); m = blur(np.asarray(im, np.float32) / 255, soft) * alpha
        ys, xs = np.nonzero(m > 0.003)
        if len(xs):
            win = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
            s.comp(win, m[win[1]:win[3], win[0]:win[2]], col, tf if np.isscalar(tf) else tf[win[1]:win[3], win[0]:win[2]])

    def rotate(s, ang, cx, cy):
        def rot(a, res, fill):
            return np.asarray(Image.fromarray(a.astype(np.float32), "F").rotate(ang, resample=res, center=(cx, cy), fillcolor=fill), np.float32)
        pm = s.rgb * s.a[..., None]; a = rot(s.a, Image.BILINEAR, 0)
        s.rgb = np.stack([rot(pm[..., k], Image.BILINEAR, 0) for k in range(3)], 2) / np.maximum(a, 1e-6)[..., None]
        s.tm = rot(s.tm, Image.NEAREST, 1e6); s.a = a; return s

    def piece(s):
        ys, xs = np.nonzero(s.a > 0.003)
        if not len(xs):
            return Piece(torch.zeros(3, 1, 1, device=dev), torch.zeros(1, 1, 1, device=dev), torch.zeros(1, 1, 1, device=dev), 0, 0)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        t = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(dev)
        return Piece(t(s.rgb[y0:y1, x0:x1] / 255).permute(2, 0, 1), t(s.a[y0:y1, x0:x1])[None], t(s.tm[y0:y1, x0:x1])[None], int(x0), int(y0))


def heart_pts(cx, cy, sc, side, rot=0.0, over=0.10):
    t = np.linspace(0.04, math.pi * (1 + over), 60) * side
    x = 16 * np.sin(t) ** 3; y = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    c, s_ = math.cos(rot), math.sin(rot)
    return np.stack([cx + sc * (c * x - s_ * y), cy + sc * (s_ * x + c * y)], 1)


def heart(can, cx, cy, sc, col, w, t0, dur, rot=0.0):
    can.stroke(heart_pts(cx, cy, sc, -1, rot), w, col, t0, dur * 0.46, sm=False)
    can.stroke(heart_pts(cx, cy, sc, 1, rot), w, col, t0 + dur * 0.54, dur * 0.46, sm=False)


def cross(can, cx, cy, r, col, w, t0, dur=0.12, gap=0.06):
    j = can.rng.normal(0, r * 0.06, 8)
    can.stroke([(cx - r + j[0], cy - r + j[1]), (cx + j[4] * 0.5, cy + j[5] * 0.5), (cx + r + j[2], cy + r + j[3])], w, col, t0, dur)
    can.stroke([(cx + r + j[4], cy - r + j[5]), (cx - j[0] * 0.5, cy + j[1] * 0.5), (cx - r + j[6], cy + r + j[7])], w, col, t0 + dur + gap, dur)


class Scene:
    def __init__(s, t0, t1, items, fade=0.0, fn=None):
        s.t0, s.t1, s.items, s.fade, s.fn = t0, t1, items, fade, fn      # items: [(piece, tstart)] ; fn(i, t) -> (dx, dy, g)


class Layer:
    def __init__(self, song="10"):
        tim = json.load(open(R + "/metadata/timing/10.json", encoding="utf-8")); self.lines = tim["lines"]
        assert tim["source"] == "taps", tim["source"]
        for i, r in LINES:
            assert self.lines[i]["row"] == r and self.lines[i]["status"] == "confirmed", (i, r)
        dyn = json.load(open(R + "/metadata/dynamics/10.json", encoding="utf-8")); self.beats = dyn["beats"]
        self.sc = []; self.pic = []; self.boxes = []
        for b in (self.intro, self.halo, self.verse1, self.tally, self.gun, self.run, self.save, self.damage, self.shot,
                  self.strike, self.part, self.sticker, self.bad_name, self.smile, self.verse2, self.chorus2, self.strike2,
                  self.love_runs, self.flames, self.claps, self.last_choruses, self.wall, self.call, self.chant, self.last):
            b()

    def w(self, i, k):
        """Tapped start of word k of line i (index in timing/10.json "lines")."""
        return self.lines[i]["words"][k]["start"]

    def say(self, seed, i, parts, t1, fade=0.2, fn=None, extra=None):
        """Spray words of line i on the wall. parts: [(k, text, size, colour, x, cy)]: k = word index (its tapped start);
        k None = a line whose words were not timed (words_spread): the whole line at the line's start, all parts at once;
        x None = after the previous part on the same baseline. Holds until t1 (the shot's cut or earlier)."""
        c = Can(seed); ln = self.lines[i]; px = 0; ts = []
        for k, txt, size, col, x, cy in parts:
            assert (k is None) == bool(ln.get("words_spread")), (i, k)
            t = ln["start"] if k is None else self.w(i, k); x = px + 22 if x is None else x
            x0, px = c.text(txt, x, cy, size, col, t, 0.28 if k is None else 0.16, seat=0.6); ts.append(t)
            self.boxes.append((txt, (x0, cy - size * 0.45, px, cy + size * 0.45), t, t1))
        if extra:
            extra(c)
        self.add(min(ts) - 0.02, t1, [(c.piece(), 0)], fade=fade, fn=fn)
        return c

    def beat(self, t):
        return min(self.beats, key=lambda b: abs(b - t))

    def beats_from(self, t, n):
        return [b for b in self.beats if b >= t - 0.02][:n]

    def add(self, t0, t1, items, fade=0.0, fn=None):
        self.sc.append(Scene(t0, t1, items, fade, fn))

    # ---- 4.79 line 2 on the wide shot, then the heart on the wall (three vertical shots), crossed out as the band crashes in
    def intro(self):
        c = Can(1); x = 90
        for k, (txt, size, col) in enumerate((("DARLIN'", 62, WHT), ("YOU", 62, WHT), ("GIVE", 62, WHT), ("LOVE", 102, PNK))):
            _, x1 = c.text(txt, x, 170, size, col, self.w(2, k), 0.16, seat=0.6); x = x1 + 24
        self.add(self.w(2, 0) - 0.02, 6.31, [(c.piece(), 0)])
        # line 3 above the heart (same wall through the three vertical shots), gone soon after the cross lands
        self.say(100, 3, [(0, "A", 60, WHT, 120, 240), (1, "BAD", 96, YEL, None, 240), (2, "NAME", 96, YEL, None, 240)], 8.66, fade=0.25)
        h = Can(2); heart(h, 440, 600, 17, PNK[1], 46, 6.50, 0.85)
        h.drip(452, 905, 150, 20, PNK[1], 7.5, 1.6); h.drip(250, 640, 110, 16, PNK[1], 7.8, 1.5)
        xx = Can(3); cross(xx, 440, 640, 300, YEL, 56, 8.34, 0.11, 0.05)
        for dx, dy, ln, t in ((-262, 300, 240, 8.75), (20, 40, 330, 8.7), (255, 290, 170, 8.9), (270, -270, 150, 9.0)):
            xx.drip(440 + dx, 640 + dy, ln, 22, YEL, t, 1.3)
        self.add(6.42, 10.24, [(h.piece(), 0), (xx.piece(), 0)]); self.pic.append((8.34, 0.24, "jolt", 16))

    # ---- 31.8 verse 1 (he sings of an angel's smile for sale): a halo with a price tag, on the wall beside the bass
    def halo(self):
        c = Can(4); a = np.linspace(-0.5, 2 * math.pi * 1.06 - 0.5, 70); rot = math.radians(-9)
        ex, ey = 235 * np.cos(a), 72 * np.sin(a)
        c.stroke(np.stack([440 + ex * math.cos(rot) - ey * math.sin(rot), 400 + ex * math.sin(rot) + ey * math.cos(rot)], 1), 34, GOLD, 32.2, 0.8, sm=False)
        for k, (sx, sy, r) in enumerate(((150, 250, 46), (700, 262, 34), (455, 215, 28))):       # glints
            c.stroke([(sx - r, sy), (sx + r, sy)], 9, CHALK, 33.1 + 0.12 * k, 0.06, speck=0.3); c.stroke([(sx, sy - r), (sx, sy + r)], 9, CHALK, 33.14 + 0.12 * k, 0.06, speck=0.3)
        c.stroke([(640, 452), (662, 560), (610, 650), (590, 716)], 9, CHALK, 33.9, 0.3, speck=0.3)                # the string
        tag = [(590, 700), (700, 760), (668, 1030), (452, 1004), (478, 762), (590, 700)]
        c.stroke(tag, 17, CHALK, 34.2, 0.6, sm=False); c.stroke([(586, 752), (592, 758)], 20, CHALK, 34.8, 0.03, speck=0)
        t = Can(5); t.text("$", 575, 890, 190, (GOLD, (240, 160, 30)), 34.9, 0.2, anchor="mm"); t.rotate(-6, 575, 890)
        self.add(31.86, 35.63, [(c.piece(), 0), (t.piece(), 0)])

    # ---- 36.3 lines 6-7 on the dark curtain right of the bass: HEAVEN up in gold, HELL below in red, and the red runs;
    #      40.5 line 8 top left of the same shot; 45.15 PRISON beside the tally marks (line 10's last word)
    def verse1(self):
        def runs(c):
            x0, x1 = self.hell
            for dx, ln, tt in ((0.18, 90, 39.8), (0.55, 150, 39.95), (0.86, 70, 40.1)):
                c.drip(x0 + (x1 - x0) * dx, 548, ln, 13, RED[1], tt, 1.2)
        self.hell = (1830, 1830 + 261)
        self.say(101, 6, [(0, "YOU", 58, WHT, 1830, 170), (1, "PROMISE", 58, WHT, None, 170), (2, "ME", 58, WHT, None, 170),
                          (3, "HEAVEN", 96, (GOLD, (240, 160, 30)), 1830, 265)], 41.5, fade=0.15)
        self.say(102, 7, [(1, "PUT", 58, WHT, 1830, 410), (2, "ME", 58, WHT, None, 410), (3, "THROUGH", 58, WHT, None, 410),
                          (4, "HELL", 96, RED, 1830, 505)], 41.5, fade=0.15, extra=runs)
        self.say(103, 8, [(0, "CHAINS", 58, WHT, 320, 150), (1, "OF", 58, WHT, None, 150), (2, "LOVE", 96, PNK, None, 150)], 41.52, fade=0.1)
        self.say(104, 10, [(3, "PRISON", 96, CHALK, 1010, 200)], 47.32, fade=0.12)

    # ---- 49.3 / 109.4 lines 13 and 38 (the loaded gun): the words kick back on "gun"
    def gun(self):
        for seed, i, x, y, t1 in ((105, 13, 1320, 200, 51.32), (106, 38, 80, 200, 112.04)):
            tg = self.w(i, 3)

            def fn(_, tt, tg=tg):
                d = tt - tg
                return (-16 * JOLT[min(6, int(d * 30))] if 0 <= d < 0.22 else 0, 0, 1)
            self.say(seed, i, [(0, "YOU'RE", 58, WHT, x, y), (1, "A", 58, WHT, None, y), (2, "LOADED", 96, WHT, x, y + 95),
                               (3, "GUN", 96, (YEL, (255, 150, 40)), x, y + 190)], t1, fade=0.2, fn=fn)
            self.pic.append((tg, 0.2, "jolt", 6))

    # ---- 43.5 (the prison lines) and 211.6 (the chant): tally marks on the beat, top left of the wide shot
    def tally(self):
        for seed, t_in, cut, x0, y0 in ((6, 43.51, 47.34, 150, 80), (7, 211.6, 215.45, 150, 80)):
            c = Can(seed); bs = self.beats_from(t_in, 8); k = 0
            for g in range(2):
                gx = x0 + g * 520
                for i in range(4 if g == 0 else 3):
                    lean = c.rng.normal(0, 9); xx = gx + i * 92 + c.rng.normal(0, 6)
                    c.stroke([(xx + lean, y0 + c.rng.normal(0, 8)), (xx - lean, y0 + 230 + c.rng.normal(0, 8))], 28, CHALK, bs[k], 0.09); k += 1
                    if c.rng.random() < 0.5:
                        c.drip(xx - lean, y0 + 232, c.rng.uniform(40, 90), 13, CHALK, bs[k - 1] + 0.3, 1.0)
                if g == 0:
                    c.stroke([(gx - 62, y0 + 178), (gx + 150, y0 + 108), (gx + 345, y0 + 44)], 28, CHALK, bs[k], 0.11); k += 1
            self.add(t_in - 0.02, cut, [(c.piece(), 0)])

    # ---- 57.86 line 16 on the right wall: RUN dashes for the edge and hits a sprayed dead end (holds over the cut: same wall)
    def run(self):
        c = Can(8); t = [self.w(16, k) for k in range(4)]
        c.text("THERE'S", 1800, 560, 60, WHT, t[0], 0.2); c.text("NOWHERE", 1800, 640, 60, WHT, t[1], 0.25)
        c.text("TO", 1800, 752, 60, WHT, t[2], 0.1)
        c.stroke([(2262, 676), (2266, 750), (2260, 826)], 20, YEL, t[2] + 0.02, 0.12)                          # the dead end
        for k in range(3):
            c.stroke([(2238, 700 + k * 46), (2288, 676 + k * 46)], 9, YEL, t[2] + 0.14 + 0.03 * k, 0.03, speck=0.4)
        r = Can(9); x0, x1 = r.text("RUN", 1930, 746, 104, (YEL, (255, 150, 40)), 0, 0.06)
        self.run_dx = 2236 - x1; t_r = t[3]

        def fn(i, tt):
            if i != 1:
                d = tt - t_r - 0.16
                return (10 * JOLT[min(6, int(d * 30))] if 0 <= d < 0.22 else 0, 0, 1)
            d = tt - t_r
            dx = -300 * (1 - ss(0, 0.16, d)) ** 1.5 + 22 * math.sin(math.pi * ss(0.14, 0.2, d)) - 46 * math.sin(math.pi * ss(0.18, 0.42, d))
            if d > 0.45:
                dx += 5 * math.sin(2 * math.pi * 9 * d) * (1 - ss(0.45, 1.0, d))
            return (self.run_dx + dx, 0, 1)
        self.add(t[0] - 0.02, 60.15, [(c.piece(), 0), (r.piece(), t_r)], fade=0.2, fn=fn)

    # ---- 61.97 line 18 on the left wall: DAMAGE lands, the wall cracks, the word splits, the picture quakes
    def damage(self):
        t = [self.w(18, k) for k in range(2)]
        c = Can(10); c.text("THE", 190, 566, 60, WHT, t[0], 0.12)
        d = Can(11); d.text("DAMAGE", 190, 660, 104, (YEL, (255, 120, 40)), 0, 0.10)
        k = Can(12); rng = k.rng

        def crack(p0, ang, length, tt, wd, depth=0):
            n = max(3, int(length / 60)); pts = [p0]; a = ang
            for i in range(n):
                a = ang + rng.normal(0, 0.45); pts.append((pts[-1][0] + 60 * math.cos(a), pts[-1][1] + 60 * math.sin(a)))
                if depth < 2 and rng.random() < 0.3:
                    crack(pts[-1], ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.0), length * 0.4, tt + 0.5 * (i + 1) / n * 0.6, wd * 0.7, depth + 1)
            ok = [60 <= x <= 800 and 60 <= y <= 1380 for x, y in pts]; pts = pts[:ok.index(False)] if False in ok else pts
            if len(pts) < 2:
                return
            k.stroke(pts, wd, CHALK, tt, 0.5 * length / 700, speck=0.25, haze=0.2, sm=False, taper=[1, 0.8, 0.35])
        for ang, ln in ((-2.05, 620), (0.95, 700), (-0.5, 420), (2.6, 380), (1.9, 520)):
            crack((430, 660), ang, ln, t[1] + 0.03, 8)
        top, bot = d.piece().split(0.52); td = t[1]

        def fn(i, tt):
            if i in (2, 3):
                o = ss(td + 0.08, td + 0.2, tt) * (-9 if i == 2 else 9); return (o, o * 0.4, 1)
            return (0, 0, 1)
        self.add(t[0] - 0.02, 62.97, [(c.piece(), 0), (k.piece(), 0), (top, td), (bot, td)], fn=fn)
        self.pic.append((td, 0.65, "quake", 11))

    # ---- 63.90 line 19: a paint shot bursts on the floor of the middle panel, SHOT inside it
    def shot(self):
        t = [self.w(19, k) for k in range(4)]; cx, cy, Rr = 1280, 1090, 150
        s = Can(13); rng = s.rng; th = np.linspace(0, 2 * math.pi, 220, endpoint=False)
        r = Rr * (0.78 + 0.07 * np.interp(th, np.linspace(0, 2 * math.pi, 14), rng.normal(0, 1, 14)))
        spikes = np.sort(rng.uniform(0, 2 * math.pi, 13)); dots = []
        for a in spikes:
            ln = rng.uniform(0.25, 0.62); dd = np.angle(np.exp(1j * (th - a))); r += Rr * ln * np.exp(-(dd / 0.055) ** 2)
            for q in range(int(rng.integers(1, 3))):
                dist = Rr * (0.78 + ln + 0.12 + 0.17 * q + rng.uniform(0, 0.08)); dots.append((cx + dist * math.cos(a), cy + dist * math.sin(a) * 0.9, rng.uniform(7, 19) / (1 + q * 0.5)))
        poly = [(cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.9) for a, rr in zip(th, r)]
        yy, xx = np.mgrid[0:H, 0:W]; tf = (np.hypot(xx - cx, yy - cy) / (Rr * 1.6) * 0.09).astype(np.float32)

        def fn_d(d):
            d.polygon(poly, fill=255)
            for x, y, q in dots:
                d.ellipse([x - q, y - q, x + q, y + q], fill=255)
        s.shape(lambda d: [d.ellipse([x + 7 - q, y + 9 - q, x + 7 + q, y + 9 + q], fill=255) for x, y, q in dots] and d.polygon([(x + 8, y + 10) for x, y in poly], fill=255), (0, 0, 0), tf, soft=9, alpha=0.5)
        s.shape(fn_d, RED[1], tf, soft=1.6)
        for dx, ln in ((-80, 70), (40, 100), (100, 55)):
            s.drip(cx + dx, cy + 100, ln, 14, RED[1], 0.25, 1.2)
        w = Can(14); w.text("SHOT", cx, cy - 4, 100, CHALK, 0, 0.05, seat=0.35, anchor="mm", glow=0)
        l = Can(15); x = 880        # two lines at the panel's left foot: an audience member's back fills its right side
        for k_, (txt, col, y) in enumerate((("THROUGH", WHT, 1296), ("THE", WHT, 1296), ("HEART", PNK, 1364))):
            x = 880 if txt == "HEART" else x
            _, x1 = l.text(txt, x, y, 60, col, t[k_ + 1], 0.12, seat=0.6); x = x1 + 22
        t0 = t[0]

        def fn(i, tt):
            d = tt - t0
            return (0, 0, 1) if i == 2 else (0, -26 * (1 - ss(0, 0.12, d)) if i == 1 else 0, 1)
        self.add(t0 - 0.02, 65.72, [(s.piece(), t0), (w.piece(), t0), (l.piece(), 0)], fade=0.22, fn=fn)
        self.pic.append((t0, 0.24, "jolt", 18))

    # ---- 67.91 line 21 above the band; on the beat where the title's verdict falls, LOVE is struck through and runs
    def _love_line(self, seed, row, x, cy, t_strike, t_first=None):
        c = Can(seed); t = [self.w(row, k) for k in range(3)]
        if t_first:
            t[0] = max(t[0], t_first)
        for k, (txt, size, col) in enumerate((("YOU", 62, WHT), ("GIVE", 62, WHT), ("LOVE", 104, PNK))):
            x0, x1 = c.text(txt, x, cy, size, col, t[k], 0.16, seat=0.6); x = x1 + 24
        s = Can(seed + 50)
        s.stroke([(x0 - 24, cy + 13), ((x0 + x1) / 2, cy - 3), (x1 + 26, cy - 17)], 18, YEL, t_strike, 0.10)
        s.drip(x0 + 34, cy + 42, 60, 11, PNK[1], t_strike + 0.12, 1.0); s.drip(x1 - 84, cy + 44, 86, 12, PNK[1], t_strike + 0.2, 1.1)
        s.drip(x1 - 20, cy + 16, 70, 10, YEL, t_strike + 0.25, 1.0)
        return [(c.piece(), 0), (s.piece(), 0)], t[0]

    def strike(self):
        ts = self.beat(69.93); it, t0 = self._love_line(16, 21, 300, 215, ts)
        self.add(t0 - 0.02, 70.84, it); self.pic.append((ts, 0.2, "jolt", 9))

    def strike2(self):
        ts = self.beat(136.88); it, t0 = self._love_line(17, 49, 150, 215, ts, t_first=135.43)
        self.add(t0 - 0.02, 138.9, it, fade=0.25); self.pic.append((ts, 0.2, "jolt", 9))

    # ---- 74.83 lines 25-26: a name sticker on the wall. LOVE goes in the name field, then it is struck and BAD sprayed over it
    def _sticker(self, cx, cy, k, ang, seed, tl=None, tb=None, tn=None):
        """Returns pieces (sticker, LOVE, strike + BAD, underline of 'name'); all times 0 when tl is None (the finished sticker)."""
        w, h = 660 * k, 440 * k; x0, y0 = cx - w / 2, cy - h / 2; st = Can(seed)
        st.shape(lambda d: d.rounded_rectangle([x0 + 10 * k, y0 + 16 * k, x0 + w + 10 * k, y0 + h + 16 * k], 46 * k, fill=255), (0, 0, 0), 0.0, soft=14 * k, alpha=0.55)
        st.shape(lambda d: d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 46 * k, fill=255), (222, 30, 44), 0.0)
        st.shape(lambda d: d.rounded_rectangle([x0 + 22 * k, y0 + 168 * k, x0 + w - 22 * k, y0 + h - 44 * k], 26 * k, fill=255), (250, 246, 236), 0.0)
        st.text("HELLO", cx, y0 + 66 * k, 92 * k, (255, 255, 255), 0, 0, seat=0, font=BLK, anchor="mm", glow=0)
        f = ImageFont.truetype(ARB, int(42 * k)); full = "my name is"; lx = cx - f.getlength(full) / 2
        st.text(full, cx, y0 + 134 * k, 42 * k, (255, 255, 255), 0, 0, seat=0, font=ARB, anchor="mm", glow=0)
        n0, n1 = lx + f.getlength("my "), lx + f.getlength("my name")
        lv = Can(seed + 1); fy = y0 + 285 * k; z = (lambda v: 0.0) if tl is None else (lambda v: v)
        a0, a1 = lv.text("LOVE", cx, fy, 176 * k, RED, z(tl or 0), 0.0 if tl is None else 0.22, seat=0, anchor="mm", glow=0.25)
        bd = Can(seed + 2)
        bd.stroke([(a0 - 20 * k, fy + 16 * k), (cx, fy - 4 * k), (a1 + 24 * k, fy - 22 * k)], 22 * k, INK, z((tb or 0) - 0.16), 0.0 if tl is None else 0.1, haze=0.2)
        bd.text("BAD", cx + 8 * k, fy + 4 * k, 180 * k, (INK, (70, 0, 40)), z(tb or 0), 0.0 if tl is None else 0.14, seat=0, anchor="mm", glow=0.3)
        for dx, ln in ((-110, 70), (-10, 96), (100, 60)):
            bd.drip(cx + dx * k, fy + 62 * k, ln * k, 16 * k, INK, z((tb or 0) + 0.2), 0.0 if tl is None else 0.9)
        bd.rotate(7, cx, fy)
        un = Can(seed + 3); un.stroke([(n0 - 6 * k, y0 + 160 * k), ((n0 + n1) / 2, y0 + 164 * k), (n1 + 8 * k, y0 + 158 * k)], 11 * k, YEL, z(tn or 0), 0.0 if tl is None else 0.08, speck=0.4, haze=0.2)
        return [c.rotate(ang, cx, cy).piece() for c in (st, lv, bd, un)]

    def sticker(self):
        t = [self.w(25, k) for k in range(3)] + [self.w(26, k) for k in range(5)]; ps = self._sticker(440, 800, 0.62, 5, 20, tl=t[2], tb=t[4], tn=t[5])
        y = Can(24); _, x1 = y.text("YOU", 300, 606, 62, WHT, t[0], 0.16); y.text("GIVE", x1 + 24, 606, 62, WHT, t[1], 0.16)
        t_on = 74.95; echo = (t[6], t[7])

        def fn(i, tt):
            if i == 4:
                return (0, 0, 1)
            d = tt - t_on; dy = -34 * (1 - ss(0, 0.1, d)); dx = 0
            for e in echo:
                if 0 <= tt - e < 0.22:
                    dx += 12 * JOLT[min(6, int((tt - e) * 30))]
            return (dx, dy, 1)
        self.add(t_on, 78.67, [(ps[0], t_on), (ps[1], 0), (ps[2], 0), (ps[3], 0), (y.piece(), 0)], fn=fn)
        self.pic.append((t[4], 0.24, "jolt", 14))

    # ---- 60.06 line 17 on the right wall of the keys shot, after RUN has gone (DAMAGE takes the left wall)
    def save(self):
        self.say(107, 17, [(0, "NO", 58, WHT, 1800, 990), (1, "ONE", 58, WHT, None, 990), (2, "CAN", 58, WHT, None, 990),
                           (3, "SAVE", 96, WHT, 1800, 1085), (4, "ME", 96, WHT, None, 1085)], 62.95, fade=0.3)

    # ---- 71.44 line 23 above the band (its answer, line 24, lands on the cut: not shown)
    def part(self):
        self.say(108, 23, [(0, "I", 58, WHT, 150, 180), (1, "PLAY", 58, WHT, None, 180), (2, "MY", 58, WHT, None, 180),
                           (3, "PART", 96, YEL, None, 180)], 74.4, fade=0.3)

    # ---- 83.38 line 28 on the green curtain beside the bass, the chorus' last word
    def bad_name(self):
        self.say(109, 28, [(0, "A", 60, WHT, 380, 480), (1, "BAD", 96, YEL, None, 480), (2, "NAME", 96, YEL, None, 480)], 84.64, fade=0.15)

    # ---- verse 2 after the painted face: line 33 on the keys wall, line 34 small and shy, line 36 (untimed words: whole)
    def verse2(self):
        self.say(110, 33, [(0, "A", 58, WHT, 100, 560), (1, "SCHOOL", 58, WHT, None, 560), (2, "BOY'S", 58, WHT, None, 560),
                           (3, "DREAM", 96, PNK, 100, 655)], 102.26, fade=0.15)
        self.say(111, 34, [(1, "ACT", 58, WHT, 1820, 600), (2, "SO", 58, WHT, None, 600), (3, "SHY", 58, PNK, None, 600)], 103.95, fade=0.4)
        self.say(112, 36, [(None, "YOUR FIRST KISS", 58, WHT, 100, 600), (None, "GOODBYE", 96, PNK, 100, 695)], 108.13, fade=0.2)

    # ---- chorus 2 in words only (its drawings were in chorus 1): lines 40, 42, 46; lines 47 and 48 start before a cut,
    #      so only their last words, each on its own wall (guitar, then bass)
    def chorus2(self):
        self.say(113, 40, [(0, "THERE'S", 58, WHT, 100, 600), (1, "NOWHERE", 58, WHT, None, 600), (2, "TO", 58, WHT, None, 600),
                           (3, "RUN", 96, (YEL, (255, 150, 40)), 100, 695)], 119.82, fade=0.15)
        self.say(114, 42, [(0, "THE", 58, WHT, 1800, 600), (1, "DAMAGE", 58, WHT, None, 600), (2, "IS", 58, WHT, None, 600),
                           (3, "DONE", 96, (YEL, (255, 120, 40)), 1800, 695)], 123.67, fade=0.15)
        self.say(115, 46, [(0, "A", 60, WHT, 80, 420), (1, "BAD", 96, YEL, None, 420), (2, "NAME", 96, YEL, 80, 515),
                           (3, "(BAD", 58, WHT, 80, 610), (4, "NAME)", 58, WHT, None, 610)], 131.49, fade=0.15)
        self.say(116, 47, [(2, "MY", 58, WHT, 100, 650), (3, "PART", 96, YEL, None, 650)], 133.45, fade=0.15)
        self.say(117, 48, [(3, "YOUR", 58, WHT, 1820, 650), (4, "GAME", 96, YEL, None, 650)], 135.40, fade=0.15)

    # ---- the last choruses: line 54 (bridge), the whole title once over the room (55), lines 57 and 59 at the foot of the
    #      wall while the room claps, 61, 65
    def last_choruses(self):
        self.say(118, 54, [(0, "AND", 58, WHT, 100, 430), (1, "YOU'RE", 58, WHT, None, 430), (2, "TO", 58, WHT, None, 430),
                           (3, "BLAME", 96, YEL, 100, 525)], 164.77, fade=0.15)
        self.say(119, 55, [(0, "YOU", 58, WHT, 620, 170), (1, "GIVE", 58, WHT, None, 170), (2, "LOVE", 96, PNK, None, 170),
                           (3, "A", 58, WHT, None, 170), (4, "BAD", 96, YEL, None, 170), (5, "NAME", 96, YEL, None, 170)], 168.59, fade=0.15)
        self.say(120, 57, [(0, "AND", 58, WHT, 100, 1250), (1, "YOU", 58, WHT, None, 1250), (2, "PLAY", 58, WHT, None, 1250),
                           (3, "YOUR", 58, WHT, 100, 1340), (4, "GAME", 96, YEL, None, 1340)], 172.69, fade=0.15)
        self.say(121, 59, [(0, "A", 60, WHT, 100, 1320), (1, "BAD", 96, YEL, None, 1320), (2, "NAME", 96, YEL, None, 1320)], 176.58, fade=0.15)
        self.say(122, 61, [(0, "AND", 58, WHT, 100, 260), (1, "YOU'RE", 58, WHT, None, 260), (2, "TO", 58, WHT, None, 260),
                           (3, "BLAME", 96, YEL, 100, 355)], 180.47, fade=0.15)
        self.say(123, 65, [(0, "AND", 58, WHT, 450, 150), (1, "YOU", 58, WHT, None, 150), (2, "PLAY", 58, WHT, None, 150),
                           (3, "YOUR", 96, WHT, 450, 245), (4, "GAME", 96, YEL, None, 245)], 188.29, fade=0.15)

    # ---- the chant (its "you give love" calls start just before each cut; the hearts carry them): line 72 from its second
    #      word, and line 78, the room's answer (untimed words: whole) beside the tally marks
    def chant(self):
        self.say(124, 72, [(1, "GIVE", 58, WHT, 150, 180), (2, "LOVE", 96, PNK, None, 180)], 203.85, fade=0.2)
        self.say(125, 78, [(None, "(BAD NAME)", 92, CHALK, 1010, 200)], 215.50, fade=0.1)

    # ---- 92.5 verse 2 (paint your smile; blood red): a face sprayed on the curtain, its smile painted red, and the red runs
    def smile(self):
        c = Can(25); cx, cy, r = 2085, 380, 240; a = np.linspace(-1.9, -1.9 + 2 * math.pi * 1.05, 80)
        c.stroke(np.stack([cx + r * np.cos(a) * (1 + 0.03 * np.sin(3 * a)), cy + r * np.sin(a)], 1), 34, YEL, 92.75, 0.95, sm=False)
        c.stroke([(cx - 84, cy - 100), (cx - 80, cy - 30)], 34, YEL, 93.95, 0.07); c.stroke([(cx + 84, cy - 100), (cx + 88, cy - 30)], 34, YEL, 94.2, 0.07)
        m = Can(26); b = np.linspace(math.pi * 0.86, math.pi * 0.14, 30)
        m.stroke(np.stack([cx + 150 * np.cos(b), cy + 20 + 120 * np.sin(b)], 1), 40, (230, 0, 40), 94.6, 0.5, sm=False)
        for dx, dy, ln, tt in ((-128, 80, 250, 95.5), (-40, 138, 330, 95.3), (52, 136, 200, 95.8), (130, 78, 290, 96.1)):
            m.drip(cx + dx, cy + dy, ln, 21, (230, 0, 40), tt, 2.0)
        self.add(92.56, 98.29, [(c.piece(), 0), (m.piece(), 0)])

    # ---- 139.40 line 51 (row 50, second tap): only LOVE, alone and huge on the wall before the solo, already running
    def love_runs(self):
        c = Can(27); t = self.w(51, 2); x0, x1 = c.text("LOVE", 440, 600, 105, PNK, t, 0.3, anchor="mm")
        for k in range(9):
            xx = x0 + 14 + (x1 - x0 - 28) * k / 8 + c.rng.normal(0, 6)
            c.drip(xx, 600 + 40, c.rng.uniform(70, 300), c.rng.uniform(9, 13), PNK[1], t + 0.3 + c.rng.uniform(0, 0.3), 1.3)
        self.add(t - 0.02, 141.2, [(c.piece(), 0)])

    # ---- the solo: flames climb both walls beside the guitar (twice, higher the second time)
    def flames(self):
        for seed, a, b, hmax in ((30, 143.24, 147.17, 760), (34, 153.03, 156.92, 1060)):
            items = []
            for side, xa, xb in ((0, 70, 800), (1, 1760, 2490)):
                c = Can(seed + side); rng = c.rng; n = 5
                for layer, (col, wk, hk) in enumerate((((225, 20, 30), 1.0, 1.0), ((255, 120, 20), 0.6, 0.84), ((255, 226, 80), 0.28, 0.62))):
                    rr = np.random.default_rng(seed + side)
                    for i in range(n):
                        bx = xa + (xb - xa) * (i + 0.5) / n + rr.normal(0, 20); hh = hmax * rr.uniform(0.5, 1.0) * hk; sw = rr.uniform(40, 95) * rr.choice([-1, 1]); ph = rr.uniform(0, 3)
                        u = np.linspace(0, 1, 26); pts = np.stack([bx + sw * np.sin(u * 3.4 + ph) * u, (H + 30) - hh * u], 1)
                        c.stroke(pts, 150 * wk, col, 0, 0, speck=0.5 if layer == 0 else 0.15, haze=0.25, taper=[1.0, 0.92, 0.7, 0.42, 0.2, 0.05], sm=False)
                yy = np.mgrid[0:H, 0:W][0]; c.tm = np.where(c.a > 0.003, 0.8 * (H - yy) / hmax, 1e6).astype(np.float32)
                items.append((c.piece(), a + 0.03))

            def fn(i, tt, a=a):
                return (7 * math.sin(2 * math.pi * 2.6 * tt + i * 2), 9 * math.sin(2 * math.pi * 4.1 * tt + i), 0.86 + 0.14 * math.sin(2 * math.pi * 7 * tt + i))
            self.add(a + 0.03, b - 0.07, items, fn=fn)

    # ---- 168.6 the band drops out and the room keeps time: a clap mark on every beat, in the venue's lime, on the walls
    def claps(self):
        marks = []
        for v in range(3):
            c = Can(40 + v, 640, 640); rng = c.rng
            for i in range(10):
                a = i * 2 * math.pi / 10 + rng.normal(0, 0.07) + v; r0, r1 = 105 + rng.normal(0, 8), (235 if i % 2 == 0 else 180) + rng.normal(0, 14)
                c.stroke([(320 + r0 * math.cos(a), 320 + r0 * math.sin(a)), (320 + r1 * math.cos(a), 320 + r1 * math.sin(a))], 30, VENUE, 0.03 * (i % 2), 0.05, taper=[1, 0.9, 0.5])
            marks.append(c.piece())
        spots = [(330, 420), (2230, 520), (520, 830), (2040, 980), (300, 950), (2200, 380), (500, 400), (2060, 660)]   # left foot kept for lines 57, 59
        self.clap = [(b, marks[k % 3], spots[k % len(spots)]) for k, b in enumerate(self.beats_from(168.66, 40)) if b < 176.5]

    # ---- 188.3 to the end: every vertical shot shows the same wall with one more heart, each crossed out in lime
    def wall(self):
        shots = [(188.31, 190.26, 1), (194.17, 196.12, 1), (196.12, 199.99, 2), (203.87, 205.8, 1), (205.8, 207.74, 1), (219.43, 220.4, 1), (220.4, 221.37, 1), (223.31, 225.25, 1)]
        slots = [(250, 330), (2300, 370), (620, 770), (1950, 830), (300, 1130), (2250, 1120), (640, 340), (1940, 340), (240, 740)]
        cols = [PNK[1], (232, 24, 72), CHALK, (255, 120, 170), PNK[1], (232, 24, 72), (255, 120, 170), CHALK, PNK[1]]
        self.wall_items = []; self.wall_shots = [(a + 0.04, b - 0.07) for a, b, _ in shots]; k = 0
        for a, b, n in shots:
            for j in range(n):
                th = a + 0.06 + j * (b - a) / n; short = (b - a) / n < 1.2
                tx = self.beat(th + (0.5 if short else 1.0)); tx = min(tx, a + (j + 1) * (b - a) / n - 0.3)
                cx, cy = slots[k]; c = Can(60 + k); rot = c.rng.normal(0, 0.12); sc = c.rng.uniform(8.6, 10.4)
                heart(c, cx, cy - 10, sc, cols[k], 26, th, 0.34 if short else 0.5, rot)
                x = Can(80 + k); cross(x, cx, cy + 6, 150, VENUE, 30, tx, 0.07, 0.03)
                x.drip(cx + 148, cy + 150, x.rng.uniform(40, 110), 13, VENUE, tx + 0.2, 0.9)
                self.wall_items += [c.piece(), x.piece()]; k += 1

    # ---- 192.01 line 68: the call that starts the chant, above the band
    def call(self):
        c = Can(28); x = 150; t = [self.w(68, k) for k in range(3)]
        for k, (txt, size, col) in enumerate((("YOU", 62, WHT), ("GIVE", 62, WHT), ("LOVE", 104, PNK))):
            _, x1 = c.text(txt, x, 180, size, col, t[k], 0.18, seat=0.6); x = x1 + 24
        self.add(t[0] - 0.02, 194.1, [(c.piece(), 0)])

    # ---- 227.18 the last bar line of the song: the finished sticker is slapped on the picture
    def last(self):
        ps = self._sticker(430, 280, 0.6, 5, 90); t_on = 227.18
        self.add(t_on, 240.0, [(p, t_on - 1) for p in ps], fn=lambda i, tt: (0, -30 * (1 - ss(0, 0.1, tt - t_on)), ss(0, 0.05, tt - t_on)))
        self.pic.append((t_on, 0.2, "jolt", 8))

    # ---- the picture's own motion
    def warp(self, x, t):
        dx = dy = 0.0
        for t0, dur, k, amp in self.pic:
            if not (t0 <= t < t0 + dur):
                continue
            u = (t - t0) / dur
            if k == "jolt":
                f = min(6, int(round((t - t0) * 30))); dx += amp * JOLT[f]; dy += -0.3 * amp * JOLT[f]
            else:
                env = math.sin(math.pi * min(1, u * 1.6)) if u < 0.625 else (1 - u) / 0.375
                dy += amp * math.sin(2 * math.pi * 7 * (t - t0)) * env; dx += 0.4 * amp * math.sin(2 * math.pi * 4.3 * (t - t0) + 1) * env
        if dx == 0 and dy == 0:
            return x
        z = 1 + 2 * max(abs(dx) / W, abs(dy) / H) + 0.002
        th = torch.tensor([[1 / z, 0, -2 * dx / W], [0, 1 / z, -2 * dy / H]], device=dev)[None]
        return F.grid_sample(x[None], F.affine_grid(th, (1, 3, H, W), align_corners=False), mode="bilinear", padding_mode="border", align_corners=False)[0]

    def apply(self, x, t):
        x = self.warp(x, t)
        for s in self.sc:
            if s.t0 <= t < s.t1:
                g = 1 - ss(s.t1 - s.fade, s.t1, t) if s.fade else 1.0
                for i, (p, ts) in enumerate(s.items):
                    dx, dy, gi = s.fn(i, t) if s.fn else (0, 0, 1)
                    x = p.draw(x, t - ts, g * gi, dx, dy)
        if 168.6 <= t < 176.55:
            for b, p, (cx, cy) in self.clap:
                d = t - b
                if 0 <= d < 0.44:
                    x = p.draw(x, d + 0.03, 1 - ss(0.22, 0.44, d), cx - 320, cy - 320, soft=0.03)
        for a, b in self.wall_shots:
            if a <= t < b:
                for p in self.wall_items:
                    x = p.draw(x, t)
        return x
