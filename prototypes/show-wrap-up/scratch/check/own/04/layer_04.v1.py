"""04 When I Come Around (Green Day, 1994): "The Long Way Round".
The song is a man out roaming the town at night who tells her she knows where to find him; its video is people walking
the city at night on separate paths. So one thing is drawn here, in marker, the way you sketch directions at a bar: his
ROUTE. It runs across the frame when she hears him across town, wanders aimlessly when he is roaming, comes around in a
loop when the band drops out and the voice holds the title alone, and ends on a bar napkin, at an X: you know where.
The X is labelled with the room the band played it in.
Only rows the timing file confirms AND that sit where they are sung (checked 2026-12-01 against the vocal stem, whisper
word times and the chorus repeats: chorus 3 = chorus 2 + 29.4 s): rows 0, 7, 12, 26. Row 26's first word is moved from
123.31 to 123.80 (measured onset; the rest of its words agree). Rows 4 and 20 are confirmed but not shown (4 straddles a
cut on a weak line; 20 lands on a panels shot with no free space); row 28 is confirmed but its first words are ~0.7 s late.
Lettering: Permanent Marker (Apache 2.0, assets_04/): marker scrawl of 90s East Bay flyers. Paint-marker white words
with a thin ink edge; the route in the venue's lime. Key words 100 px, small words 60 px.
API: Layer("04").apply(x, t) with x = RGB float [3, 1440, 2560] on cuda."""
import math, os, random
import numpy as np, torch
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "assets_04", "PermanentMarker-Regular.ttf")
PAINT, INK, VENUE, NAPKIN, SHARPIE = (246, 244, 236), (16, 16, 20), (134, 188, 77), (236, 232, 221), (26, 26, 30)
KEY, SMALL = 100, 60
W, H = 2560, 1440


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def to_t(img):
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3].contiguous(), a[3:4].contiguous()


def F(size):
    return ImageFont.truetype(FONT, size)


def word_img(text, size, fill=PAINT, edge=INK, shadow=True):
    """One marker word: paint fill, thin ink edge, soft dark seat so it reads on any light. Returns RGBA, (ink x0, ink x1)."""
    f = F(size); sw = max(2, size // 30); pad = int(size * 0.35)
    bb = f.getbbox(text, stroke_width=sw); w, h = bb[2] - bb[0], bb[3] - bb[1]
    img = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    m = Image.new("L", img.size, 0); ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), text, font=f, fill=255, stroke_width=sw + 2)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.12)).point(lambda v: int(v * 0.75)))
        img.alpha_composite(sh)
    ImageDraw.Draw(img).text((pad - bb[0], pad - bb[1]), text, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=edge + (255,))
    return img, (pad, pad + w)


def wobble_path(pts, seed, amp=2.5, step=6):
    """Resample a polyline every `step` px with a slow hand wobble (a marker line drawn freehand, not a ruler)."""
    r = random.Random(seed); out = []; ph1, ph2 = r.uniform(0, 6), r.uniform(0, 6); s = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / step)); nx, ny = -(y1 - y0) / max(L, 1e-6), (x1 - x0) / max(L, 1e-6)
        for i in range(n):
            u = i / n; s += L / n; o = amp * (0.6 * math.sin(s / 97 + ph1) + 0.4 * math.sin(s / 31 + ph2))
            out.append((x0 + (x1 - x0) * u + nx * o, y0 + (y1 - y0) * u + ny * o))
    out.append(pts[-1]); return out


def rounded(pts, r=26, n=6):
    """Round the corners of a polyline (a hand turning a street corner)."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        la, lc = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(c[0] - b[0], c[1] - b[1]); rr = min(r, la / 2, lc / 2)
        p = (b[0] + (a[0] - b[0]) * rr / la, b[1] + (a[1] - b[1]) * rr / la); q = (b[0] + (c[0] - b[0]) * rr / lc, b[1] + (c[1] - b[1]) * rr / lc)
        for k in range(n + 1):
            u = k / n; out.append(((1 - u) ** 2 * p[0] + 2 * (1 - u) * u * b[0] + u * u * q[0], (1 - u) ** 2 * p[1] + 2 * (1 - u) * u * b[1] + u * u * q[1]))
    out.append(pts[-1]); return out


class Stroke:
    """A marker stroke (or several, drawn in order) that is drawn on over time: RGBA sprite + per-pixel draw order 0..1."""

    def __init__(self, polys, width, col, dash=None, edge=INK, shadow=True, arrow=False):
        allp = [p for poly in polys for p in poly]
        x0, y0 = int(min(p[0] for p in allp)) - 60, int(min(p[1] for p in allp)) - 60
        x1, y1 = int(max(p[0] for p in allp)) + 60, int(max(p[1] for p in allp)) + 60
        self.x0, self.y0 = x0, y0; size = (x1 - x0, y1 - y0)
        segs = []                                             # (a, b, poly index) in drawing order, with arc length
        for poly in polys:
            for a, b in zip(poly, poly[1:]):
                segs.append(((a[0] - x0, a[1] - y0), (b[0] - x0, b[1] - y0)))
        if arrow:                                             # an arrowhead on the last poly's end, drawn last
            (ax, ay), (bx, by) = segs[-1][0], segs[-1][1]
            for k in range(1, 12):
                if math.hypot(bx - ax, by - ay) > 20:
                    break
                ax, ay = segs[-1 - k][0]
            ang = math.atan2(by - ay, bx - ax); L = width * 3.2
            for s in (+1, -1):
                tip = (bx - L * math.cos(ang + s * 0.55), by - L * math.sin(ang + s * 0.55)); segs.append(((bx, by), tip))
        lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]; tot = sum(lens); acc = 0.0
        order = Image.new("I", size, 0); od = ImageDraw.Draw(order)
        ink = Image.new("L", size, 0); idr = ImageDraw.Draw(ink); edge_m = Image.new("L", size, 0); ed = ImageDraw.Draw(edge_m)
        dpos = 0.0
        for (a, b), L in zip(segs, lens):
            on = True
            if dash:                                          # dash pattern along the arc length
                on = (dpos % (dash[0] + dash[1])) < dash[0]
            dpos += L
            v = int(1 + 65000 * (acc + L) / tot); acc += L
            if on:
                idr.line([a, b], fill=255, width=width); ed.line([a, b], fill=255, width=width + 5)
                for m_, w_ in ((idr, width), (ed, width + 5)):
                    r = w_ / 2; m_.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=255)
                od.line([a, b], fill=v, width=width + 8); r = (width + 8) / 2; od.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=v)
        img = Image.new("RGBA", size, (0, 0, 0, 0))
        if shadow:
            sh = Image.new("RGBA", size, (0, 0, 0, 0)); sh.putalpha(edge_m.filter(ImageFilter.GaussianBlur(7)).point(lambda q: int(q * 0.6))); img.alpha_composite(sh)
        e = Image.new("RGBA", size, edge + (0,)); e.putalpha(edge_m.point(lambda q: int(q * 0.85))); img.alpha_composite(e)
        c = Image.new("RGBA", size, col + (0,)); c.putalpha(ink); img.alpha_composite(c)
        self.rgb, self.a = to_t(img)
        o = np.asarray(order, dtype=np.float32) / 65001.0
        o = np.asarray(Image.fromarray(o).filter(ImageFilter.MaxFilter(5)))          # cover the shadow's soft rim too
        self.order = torch.from_numpy(o.copy()).to(dev)[None]

    def draw(self, x, p, alpha=1.0):
        if p <= 0 or alpha <= 0.004:
            return x
        a = self.a * ((self.order <= p) & (self.order > 0)).float() * alpha if p < 1 else self.a * alpha
        _, h, w = a.shape; xs, ys = max(0, self.x0), max(0, self.y0); xe, ye = min(W, self.x0 + w), min(H, self.y0 + h)
        sa = a[:, ys - self.y0:ye - self.y0, xs - self.x0:xe - self.x0]; sr = self.rgb[:, ys - self.y0:ye - self.y0, xs - self.x0:xe - self.x0]
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + sr * sa
        return x


def paste(x, sp, X0, Y0, alpha=1.0, reveal=1.0, ink=None):
    """Composite RGBA sprite with its top-left at (X0, Y0); reveal = left-to-right write-on over the ink span."""
    rgb, a = sp
    if alpha <= 0.004 or reveal <= 0:
        return x
    _, h, w = a.shape
    if reveal < 1:
        i0, i1 = ink or (0, w); edge = i0 + (i1 - i0) * reveal
        col = torch.arange(w, device=dev).float()
        a = a * ((edge + 14 - col) / 14).clamp(0, 1).view(1, 1, w)
    X0, Y0 = int(round(X0)), int(round(Y0)); xs, ys, xe, ye = max(0, X0), max(0, Y0), min(W, X0 + w), min(H, Y0 + h)
    if xe <= xs or ye <= ys:
        return x
    sa = a[:, ys - Y0:ye - Y0, xs - X0:xe - X0] * alpha; sr = rgb[:, ys - Y0:ye - Y0, xs - X0:xe - X0]
    x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + sr * sa
    return x


class Words:
    """A shown row: words (text, size, t0, t1) laid out in rows inside a box, each written on at its own sung time."""

    def __init__(self, rows, box, align="left", pitch=1.02, gap=0.30, ghost=None):
        self.items = []; x0, y0, x1, y1 = box; self.ghost = ghost
        lines = []
        for r in rows:
            ws = []
            for text, size, t0, t1 in r:
                img, ink = word_img(text, size); ws.append([text, size, t0, t1, to_t(img), ink, img.size])
                if ghost:
                    ws[-1].append(to_t(word_img(text, size, fill=(200, 200, 206), edge=(40, 40, 46), shadow=False)[0]))
            lines.append(ws)
        y = y0
        for ws in lines:
            hmax = max(w[1] for w in ws); width = sum(w[5][1] - w[5][0] for w in ws) + gap * SMALL * (len(ws) - 1)
            x = x0 if align == "left" else (x1 - width if align == "right" else (x0 + x1 - width) / 2)
            for text, size, t0, t1, sp, ink, (sw, sh), *gh in ws:
                base = y + hmax * 0.80                            # common font baseline for the row
                f = F(size); asc = f.getmetrics()[0]
                pad = int(size * 0.35); bb = f.getbbox(text, stroke_width=max(2, size // 30))
                self.items.append(dict(text=text, t0=t0, t1=t1, sp=sp, ink=ink, X=x - ink[0], Y=base - (pad - bb[1] + asc), cx=x + (ink[1] - ink[0]) / 2,
                                       cy=base - size * 0.40, w=ink[1] - ink[0], gh=gh[0] if gh else None))
                x += (ink[1] - ink[0]) + gap * SMALL
            y += hmax * pitch

    def draw(self, x, t, alpha):
        for it in self.items:
            d = t - it["t0"]
            if self.ghost and d < 0.3:                       # the whole line sketched faintly first, inked word by word
                x = paste(x, it["gh"], it["X"], it["Y"], alpha * self.ghost * ss(self.ghost_t, self.ghost_t + 0.2, t))
            if d < -0.03:
                continue
            rev = ss(-0.03, min(0.30, max(0.08, 0.6 * (it["t1"] - it["t0"]))), d)
            x = paste(x, it["sp"], it["X"], it["Y"], alpha, rev, it["ink"])
        return x

    def item(self, text):
        return next(i for i in self.items if i["text"] == text)


def napkin_img(w, h, seed=4):
    """A square paper cocktail napkin, seen from above: embossed border, a soft fold, a few streets in sharpie."""
    r = np.random.default_rng(seed)
    base = np.ones((h, w, 3), np.float32) * np.array(NAPKIN, np.float32)
    base += r.normal(0, 3.2, (h, w, 1))                              # paper tooth
    yy, xx = np.mgrid[0:h, 0:w]; base *= (1 - 0.07 * (np.abs(xx - w / 2) < 3))[..., None]            # the fold down the middle
    base *= (0.94 + 0.06 * (xx / w))[..., None]                                                   # the fold's two halves catch light differently
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(img)
    emb = (214, 209, 196)
    d.rectangle([22, 22, w - 23, h - 23], outline=emb, width=3); d.rectangle([34, 34, w - 35, h - 35], outline=emb, width=2)
    for k in range(0, w, 14):                                        # crimped edge
        d.line([(k, 0), (k + 7, 12)], fill=emb, width=2); d.line([(k, h - 1), (k + 7, h - 13)], fill=emb, width=2)
    for k in range(0, h, 14):
        d.line([(0, k), (12, k + 7)], fill=emb, width=2); d.line([(w - 1, k), (w - 13, k + 7)], fill=emb, width=2)
    m = Image.new("L", (w, h), 0); md = ImageDraw.Draw(m)
    for pts in ([(70, 190), (w - 70, 176)], [(64, 352), (w - 64, 362)], [(80, 470), (w - 90, 462)],
                [(170, 70), (182, h - 80)], [(330, 64), (322, h - 70)], [(462, 90), (470, h - 64)]):
        md.line(wobble_path(pts, seed=int(pts[0][0] + pts[0][1]), amp=3), fill=255, width=6)
    ink = Image.new("RGBA", (w, h), SHARPIE + (0,)); ink.putalpha(m.filter(ImageFilter.GaussianBlur(0.8)).point(lambda v: int(v * 0.88)))
    img.alpha_composite(ink)
    out = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); sh = Image.new("L", out.size, 0)
    ImageDraw.Draw(sh).rectangle([46, 52, 46 + w, 52 + h], fill=200); out.putalpha(sh.filter(ImageFilter.GaussianBlur(16)))
    out.alpha_composite(img, (40, 40)); return out


class Layer:
    def __init__(self, song="04"):
        # ---- 1. row 0, shot 20.55-25.43 (the singer and the keys left, the bassist walks in right): words top-left,
        # then the route leaves the last word and crosses the whole town (the frame), above every head, off the edge.
        self.e1 = Words([[("I", SMALL, 21.01, 21.05), ("heard", SMALL, 21.05, 21.17), ("you", SMALL, 21.17, 21.31), ("crying", SMALL, 21.31, 21.56)],
                         [("loud", KEY, 21.72, 22.04)]], (150, 46, 700, 300))
        lw = self.e1.item("loud")
        p = [(lw["X"] + lw["ink"][1] + 26, lw["cy"] + 10), (lw["X"] + lw["ink"][1] + 120, lw["cy"] + 10), (lw["X"] + lw["ink"][1] + 120, 112),
             (1380, 112), (1380, 146), (1880, 146), (1880, 84), (2620, 84)]
        self.r1 = Stroke([wobble_path(rounded(p, 30), 3)], 9, VENUE, dash=(30, 20), arrow=False)
        self.t_r1 = (22.05, 24.95); self.end1 = 25.42
        # ---- 2. row 7, verticals 47.59-50.06-52.55 (same layout both shots): left band; ROAMING wanders off in a
        # meandering trail that doubles back on itself: no destination.
        self.e2 = Words([[("I'm", SMALL, 48.87, 48.93), ("just", SMALL, 48.93, 49.35)], [("roaming", KEY, 49.35, 50.02)],
                         [("for", SMALL, 50.02, 50.48), ("the", SMALL, 50.48, 50.56), ("moment", SMALL, 50.56, 50.70)]], (120, 640, 830, 1000))
        rw = self.e2.item("roaming"); sx, sy = rw["X"] + rw["ink"][1] + 10, rw["cy"] + 20
        base = rounded([(sx, sy), (760, sy + 120), (700, 1180), (260, 1200), (190, 1330), (560, 1340)], 120, 20)
        bl = wobble_path(base, 2, amp=0, step=4); n = len(bl); pts = []
        for i, (bx, by) in enumerate(bl):                      # the walk curls back on itself now and then: no destination
            u = i / (n - 1); k = 6 * 2 * math.pi * u; r_ = 40 * math.sin(math.pi * u) ** 0.5
            pts.append((bx + r_ * math.sin(k), by - r_ * (1 - math.cos(k)) * 0.8))
        self.r2 = Stroke([wobble_path(pts, 5, amp=1.5)], 8, VENUE, dash=(26, 18))
        self.t_r2 = (49.45, 51.55); self.off2 = (51.7, 52.1)
        # ---- 3. row 12, the break: vertical 66.62-68.00, held frame 68.00-68.95, cut on the drums' return. Right band.
        # The band drops out, the voice holds the title alone, and the line comes around: a loop around AROUND,
        # closing with an arrowhead just as the drums come back in.
        self.e3 = Words([[("when", SMALL, 67.71, 68.23), ("I", SMALL, 68.23, 68.31)], [("come", KEY, 68.31, 68.80)], [("around", KEY, 68.80, 69.06)]],
                        (1830, 690, 2470, 1200), ghost=0.35); self.e3.ghost_t = 67.66
        aw, cw = self.e3.item("around"), self.e3.item("come"); cx = (aw["X"] + aw["ink"][0] + max(aw["w"], cw["w"]) / 2); cy = (aw["cy"] + cw["cy"]) / 2
        rx, ry = max(aw["w"], cw["w"]) / 2 + 70, (aw["cy"] - cw["cy"]) / 2 + 105
        loop = [(cx - rx * 1.05 * math.cos(a) * (1 + 0.04 * math.sin(3 * a)), cy + ry * math.sin(a) * (1 + 0.05 * math.cos(2 * a)) - 10 * (a / (2 * math.pi)))
                for a in np.linspace(-0.25, 2 * math.pi * 1.02, 120)]
        self.r3 = Stroke([wobble_path(loop, 8, amp=2)], 10, VENUE, arrow=True)
        self.t_r3 = (68.31, 68.90); self.cut3 = 68.92        # measured cut: frame 2068 = 68.933
        # ---- 4. row 26, vertical 123.77-125.90: the napkin in the left band. The route walks the napkin's streets,
        # the X lands on the sung "where", the room's name is written next to it on "found". Words in the right band.
        self.e4 = Words([[("'cause", SMALL, 123.80, 124.05), ("you", SMALL, 124.05, 124.13), ("know", SMALL, 124.13, 124.63)], [("where", KEY, 124.63, 125.28)],
                         [("I'll", SMALL, 125.28, 125.38), ("be", SMALL, 125.38, 125.52), ("found", KEY, 125.52, 126.08)]], (1830, 650, 2470, 1200))
        NW = 560; self.nap = to_t(napkin_img(NW, NW).rotate(-5, resample=Image.BICUBIC, expand=True))
        nh = self.nap[1].shape[1]; nw = self.nap[1].shape[2]; self.nap_pos = (440 - nw / 2, 930 - nh / 2)
        ox, oy = 440 - NW / 2, 930 - NW / 2; c5, s5 = math.cos(math.radians(5)), math.sin(math.radians(5))

        def on_nap(px, py):                                         # napkin coords -> frame (the napkin is turned 5 deg clockwise)
            u, v = px - NW / 2, py - NW / 2; return (440 + u * c5 - v * s5, 930 + u * s5 + v * c5)
        route = [(70, 420), (176, 418), (178, 268), (326, 270), (326, 120), (466, 124), (468, 300)]
        self.r4 = Stroke([[on_nap(*p) for p in wobble_path(rounded(route, 20), 9, amp=2)]], 8, VENUE, dash=(22, 14))
        xc = on_nap(468, 340); L = 34
        self.x4 = Stroke([[(xc[0] - L, xc[1] - L), (xc[0] + L, xc[1] + L)], [(xc[0] + L, xc[1] - L), (xc[0] - L, xc[1] + L)]], 11, VENUE)
        lab, lab_ink = word_img("THE VENUE", 46, fill=SHARPIE, edge=SHARPIE, shadow=False)
        self.lab = to_t(lab.rotate(-5, resample=Image.BICUBIC, expand=True)); self.lab_ink = None
        lp = on_nap(318, 412); self.lab_pos = (lp[0] - lab.size[0] / 2, lp[1] - lab.size[1] / 2)     # between two streets, clear of the route
        self.t_r4 = (123.80, 124.60); self.t_x4 = (124.63, 124.85); self.t_lab = (125.52, 125.75); self.win4 = (123.76, 127.90)    # cut 123.767; shot held to 127.93 (band leader 12-01: "you cut the animation too soon")

    def apply(self, x, t):
        if 20.9 <= t < self.end1:                                     # 1. across town
            a = 1 - ss(self.end1 - 0.30, self.end1 - 0.02, t)
            x = self.e1.draw(x, t, a)
            x = self.r1.draw(x, ss(self.t_r1[0], self.t_r1[1], t) if t < self.t_r1[1] else 1.0, a)
        if 48.8 <= t < self.off2[1]:                                  # 2. roaming
            a = 1 - ss(*self.off2, t)
            x = self.r2.draw(x, (t - self.t_r2[0]) / (self.t_r2[1] - self.t_r2[0]), a)
            x = self.e2.draw(x, t, a)
        if 67.6 <= t < self.cut3:                                     # 3. comes around
            x = self.r3.draw(x, ss(self.t_r3[0], self.t_r3[1], t) if t < self.t_r3[1] else 1.0, 1.0)
            x = self.e3.draw(x, t, 1.0)
        if self.win4[0] <= t < self.win4[1]:                          # 4. you know where
            d = t - self.win4[0]; drop = 26 * (1 - ss(0, 0.16, d))
            x = paste(x, self.nap, self.nap_pos[0], self.nap_pos[1] - drop, ss(0, 0.08, d))
            if t >= self.t_r4[0]:
                x = self.r4.draw(x, ss(self.t_r4[0], self.t_r4[1], t) if t < self.t_r4[1] else 1.0)
            if t >= self.t_x4[0]:
                x = self.x4.draw(x, min(1.0, (t - self.t_x4[0]) / (self.t_x4[1] - self.t_x4[0])))
            if t >= self.t_lab[0] - 0.03:
                x = paste(x, self.lab, self.lab_pos[0], self.lab_pos[1], 1.0, ss(self.t_lab[0] - 0.03, self.t_lab[1], t))
            x = self.e4.draw(x, t, 1.0)
        return x
