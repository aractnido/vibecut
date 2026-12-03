"""'Napkin Map' lyric layer for 04 When I Come Around (concept: metadata/specs/04-concept.md, kinetic-typography agent;
words: metadata/lyricist/04.json; times re-measured on the vocal stem). Ink, not light: phrases in Sharpie-stroked
marker on the lower third; feature words land on paper props (a napkin map with an X for the hook, a HELLO name tag for
the turn); a wobbly dashed lime path with a strolling doodle; the X labelled THE VENUE 10.10.26 at the last refrain; the
outro repeats pile napkins up. Sprites are drawn once with PIL; per frame only alpha/scale/rotation/reveal change (GPU).
API: L = NapkinLayer(events_json, W=2560, H=1440); frame = L.apply(frame, t)   (frame: float RGB [3,H,W] on CUDA)"""
import json, math, random
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"
NAPKIN, SHARPIE, VENUE, AMBER, PHRASE, EMBOSS = (241, 237, 226), (20, 20, 20), (134, 188, 77), (211, 146, 48), (244, 241, 230), (217, 211, 195)
PRINT, BAHN = r"C:\Windows\Fonts\segoeprb.ttf", r"C:\Windows\Fonts\bahnschrift.ttf"
Fnt = lambda p, s: ImageFont.truetype(p, s)


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def to_t(img):
    """PIL RGBA -> (rgb [3,h,w], alpha [1,h,w]) on the GPU, premultiplied-free."""
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3], a[3:4]


def shadowed(layer, off=(4, 6), alpha=120, blur=6):
    """A copy of the RGBA layer with its soft drop shadow underneath (same size + margin)."""
    m = 24 + max(abs(off[0]), abs(off[1])); W, H = layer.size
    out = Image.new("RGBA", (W + 2 * m, H + 2 * m), (0, 0, 0, 0))
    a = layer.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0)); sh.putalpha(a)
    pad = Image.new("RGBA", out.size, (0, 0, 0, 0)); pad.alpha_composite(sh, (m + off[0], m + off[1]))
    out.alpha_composite(pad.filter(ImageFilter.GaussianBlur(blur))); out.alpha_composite(layer, (m, m))
    return out


def marker_phrase(words, key, big=150, small=72):
    """Phrase-white marker words with a Sharpie stroke on one baseline; key words big. Returns RGBA."""
    parts = [(w, Fnt(PRINT, big if w.lower().strip(",.?!'\"") in key else small)) for w in words]
    gap = int(small * 0.42)
    bbs = [f.getbbox(w, stroke_width=4) for w, f in parts]
    width = sum(b[2] - b[0] for b in bbs) + gap * (len(parts) - 1) + 20
    asc = max(f.getmetrics()[0] for _, f in parts); H = int(big * 1.45) + 20
    L = Image.new("RGBA", (width, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); x = 10
    for (w, f), b in zip(parts, bbs):
        d.text((x - b[0], 10 + asc - f.getmetrics()[0]), w, font=f, fill=PHRASE + (255,), stroke_width=4, stroke_fill=SHARPIE + (255,))
        x += (b[2] - b[0]) + gap
    return L.crop(L.getbbox())


def wobble(x0, y0, x1, y1, amp, n=160, seed=4):
    r = random.Random(seed); p1, p2 = r.uniform(0, 6), r.uniform(0, 6)
    return [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n + amp * (0.6 * math.sin(i / n * 6.3 + p1) + 0.4 * math.sin(i / n * 17 + p2))) for i in range(n + 1)]


def dashed(d, pts, on=28, off=18, w=7):
    acc, drawing = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0); t = 0.0
        while t < L:
            step = min((on if drawing else off) - acc, L - t)
            if drawing:
                a = (x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L); b = (x0 + (x1 - x0) * (t + step) / L, y0 + (y1 - y0) * (t + step) / L)
                d.line([a, b], fill=SHARPIE + (255,), width=w + 4); d.line([a, b], fill=VENUE + (255,), width=w)
            t += step; acc += step
            if acc >= (on if drawing else off) - 1e-6:
                acc, drawing = 0.0, not drawing


def napkin(w, h, seed=7, label=False):
    r = random.Random(seed); N = Image.new("RGBA", (w, h), NAPKIN + (255,)); px = N.load()
    for _ in range(w * h // 6):
        x, y = r.randrange(w), r.randrange(h); v = r.randint(-6, 6); c = px[x, y]; px[x, y] = (c[0] + v, c[1] + v, c[2] + v, 255)
    d = ImageDraw.Draw(N); d.rounded_rectangle([24, 24, w - 24, h - 24], 18, outline=EMBOSS, width=3); d.rounded_rectangle([34, 34, w - 34, h - 34], 14, outline=EMBOSS, width=2)
    for k in range(5):
        y = 150 + k * 50; d.line(wobble(90, y, w - 90, y + 6, 3, 40, k), fill=SHARPIE, width=5)
    for k in range(6):
        x = 170 + k * 140; d.line([(x, 120), (x + 8, 360)], fill=SHARPIE, width=5)
    d.polygon([(110, 300), (150, 260), (190, 300)], outline=SHARPIE, width=4); d.rectangle([120, 300, 180, 345], outline=SHARPIE, width=4)
    d.text((95, 350), "YOUR PLACE", font=Fnt(BAHN, 28), fill=SHARPIE)
    dashed(d, wobble(190, 320, 860, 205, 18, 60, 2), on=22, off=14, w=6)
    f = Fnt(PRINT, 78); tw = f.getlength("you know where"); d.text(((w - tw) / 2, 30), "you know where", font=f, fill=SHARPIE)
    return N


def x_mark(label=False):
    S = Image.new("RGBA", (420 if label else 140, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(S)
    d.line([(35, 35), (105, 105)], fill=VENUE, width=11); d.line([(105, 35), (35, 105)], fill=VENUE, width=11)
    d.ellipse([18, 18, 122, 122], outline=SHARPIE, width=4)
    if label:
        d.text((132, 34), "THE VENUE", font=Fnt(BAHN, 40), fill=SHARPIE); d.text((134, 80), "10.10.26", font=Fnt(BAHN, 32), fill=SHARPIE)
    return S


def hello_tag(word2=True):
    w, h = 720, 420; T = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(T)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 28, fill=PHRASE); d.rounded_rectangle([0, 0, w - 1, 150], 28, fill=AMBER); d.rectangle([0, 120, w - 1, 150], fill=AMBER)
    fb = Fnt(BAHN, 96); d.text(((w - fb.getlength("HELLO")) / 2, 4), "HELLO", font=fb, fill=PHRASE)
    fs = Fnt(BAHN, 38); d.text(((w - fs.getlength("my name is")) / 2, 104), "my name is", font=fs, fill=PHRASE)
    d.polygon([(w - 60, 0), (w - 1, 0), (w - 1, 60)], fill=EMBOSS)
    return T


def tag_word(text, size):
    U = Image.new("RGBA", (700, int(size * 1.5)), (0, 0, 0, 0)); ImageDraw.Draw(U).text((10, 0), text, font=Fnt(PRINT, size), fill=SHARPIE)
    return U.crop(U.getbbox())


def doodle():
    S = Image.new("RGBA", (40, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(S); cx, top, ground = 20, 2, 68
    d.ellipse([cx - 9, top, cx + 9, top + 18], outline=SHARPIE, width=3, fill=NAPKIN)
    for k in range(4):
        d.rectangle([cx - 11, top + 19 + k * 7.5, cx + 11, top + 26.5 + k * 7.5], fill=SHARPIE if k % 2 == 0 else NAPKIN)
    d.rectangle([cx - 11, top + 19, cx + 11, top + 49], outline=SHARPIE, width=2)
    d.line([cx - 5, top + 49, cx - 9, ground], fill=SHARPIE, width=3); d.line([cx + 5, top + 49, cx + 10, ground], fill=SHARPIE, width=3)
    return S.resize((60, 105), Image.LANCZOS)


class NapkinLayer:
    def __init__(self, events, W=2560, H=1440):
        self.W, self.H = W, H
        self.ev = json.load(open(events, encoding="utf-8")) if isinstance(events, str) else events
        self.cache = {}
        pts = wobble(140, 1350, 2420, 1325, 20)
        P = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dashed(ImageDraw.Draw(P), pts)
        self.path_rgb, self.path_a = to_t(P); self.path_pts = pts
        self.doodle = to_t(shadowed(doodle(), (3, 4), 110, 4))

    def overlapping(self, a, b):
        """Events that touch [a, b] (the renderer's per-shot cache key)."""
        return [e for e in self.ev if e["t0"] - 0.2 < b and e["t1"] + 0.4 > a]

    # ---- helpers
    def sprite(self, key, fn):
        if key not in self.cache:
            self.cache[key] = to_t(fn())
        return self.cache[key]

    def paste(self, x, rgb, a, cx, cy, alpha=1.0, scale=1.0, rot=0.0, reveal=1.0):
        """Composite a sprite centred at (cx, cy) with alpha, scale, rotation (deg) and a left-to-right reveal."""
        if alpha <= 0.003:
            return x
        if scale != 1.0 or rot != 0.0:
            th = torch.tensor([[math.cos(math.radians(rot)) / scale, -math.sin(math.radians(rot)) / scale, 0],
                               [math.sin(math.radians(rot)) / scale, math.cos(math.radians(rot)) / scale, 0]], device=dev)[None]
            src = torch.cat([rgb, a], 0)[None]
            g = F.affine_grid(th, src.shape, align_corners=False)
            src = F.grid_sample(src, g, mode="bilinear", padding_mode="zeros", align_corners=False)[0]
            rgb, a = src[:3], src[3:4]
        _, h, w = a.shape
        if reveal < 1.0:
            m = (torch.arange(w, device=dev).float() < reveal * w).float().view(1, 1, w)
            a = a * m
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(self.W, x0 + w), min(self.H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        sa = a[:, ys - y0:ye - y0, xs - x0:xe - x0] * alpha; sr = rgb[:, ys - y0:ye - y0, xs - x0:xe - x0]
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + sr * sa
        return x

    # ---- per frame
    def apply(self, x, t):
        for i, e in enumerate(self.ev):
            t0, t1 = e["t0"], e["t1"]
            if not (t0 - 0.15 <= t < t1 + 0.35):
                continue
            fade = ss(t0 - 0.15, t0 + 0.05, t) * (1 - ss(t1, t1 + 0.3, t))
            k = e["type"]
            if k == "phrase":
                rgb, a = self.sprite(("ph", i), lambda: shadowed(marker_phrase(e["words"], [w.lower() for w in e.get("key", [])])))
                rev = ss(t0 - 0.05, t0 + max(0.25, min(0.9, 0.12 * len(e["words"]))), t)
                cx = e.get("cx", self.W / 2); cy = e.get("cy", 1235)
                x = self.paste(x, rgb, a, cx, cy, alpha=fade, reveal=rev, rot=e.get("rot", 0.0))
            elif k == "path":
                rev = ss(t0, t0 + e.get("draw", 2.0), t)
                m = (torch.arange(self.W, device=dev).float() < rev * self.W).float().view(1, 1, self.W)
                a = self.path_a * m * fade * 0.95
                x = x * (1 - a) + self.path_rgb * a
                if e.get("doodle") and rev > 0.05:
                    u = ss(t0, t1, t); px = 300 + (2200 - 300) * u
                    py = min(self.path_pts, key=lambda p: abs(p[0] - px))[1]
                    bob = 3 * math.sin(t * 9.0)
                    x = self.paste(x, *self.doodle, px, py - 48 + bob, alpha=fade)
            elif k == "napkin":
                rgb, a = self.sprite(("napkin",), lambda: shadowed(napkin(1040, 400), (8, 10), 140, 14))
                sc = 1.10 - 0.10 * ss(t0, t0 + 0.07, t); rot = -3.0 + (6.0 if t < t0 + 0.07 else 0) * (1 - ss(t0 + 0.07, t0 + 0.2, t))
                x = self.paste(x, rgb, a, e.get("cx", 1280), e.get("cy", 1080), alpha=fade, scale=sc, rot=rot)
                if e.get("x_t") and t >= e["x_t"]:
                    xr, xa = self.sprite(("x", bool(e.get("label"))), lambda: x_mark(bool(e.get("label"))))
                    s2 = 1.4 - 0.4 * ss(e["x_t"], e["x_t"] + 0.12, t)
                    x = self.paste(x, xr, xa, e.get("cx", 1280) + 330 + (140 if e.get("label") else 0), e.get("cy", 1080) + 25, alpha=fade, scale=s2, rot=-3)
            elif k == "tag":
                rgb, a = self.sprite(("tag",), lambda: hello_tag())
                tilt = 5 + 5 * ss(e.get("t2", t1), e.get("t2", t1) + 0.15, t)
                cx, cy = e.get("cx", 560), e.get("cy", 1130)
                sc = 1.10 - 0.10 * ss(t0, t0 + 0.07, t)
                x = self.paste(x, *to_t(shadowed(Image.new("RGBA", (1, 1)))), cx, cy, alpha=0)  # no-op keeps API symmetric
                x = self.paste(x, rgb, a, cx, cy, alpha=fade, scale=sc, rot=-tilt)
                w1r, w1a = self.sprite(("tagw1", e["w1"]), lambda: tag_word(e["w1"], 140))
                x = self.paste(x, w1r, w1a, cx + 10 * math.sin(math.radians(tilt)), cy + 55, alpha=fade, rot=-tilt, reveal=ss(t0, t0 + 0.2, t))
                if e.get("w2") and t >= e.get("t2", t1):
                    w2r, w2a = self.sprite(("tagw2", e["w2"]), lambda: tag_word(e["w2"], 92))
                    x = self.paste(x, w2r, w2a, cx + 30, cy + 150, alpha=fade, rot=-tilt + 4, reveal=ss(e["t2"], e["t2"] + 0.25, t))
            elif k == "pile":
                for j, tj in enumerate(e["times"]):
                    if t < tj:
                        break
                    rgb, a = self.sprite(("pn", j), lambda j=j: shadowed(napkin(1040, 400, seed=11 + j), (8, 10), 140, 14))
                    sc = (1.10 - 0.10 * ss(tj, tj + 0.07, t)) * 0.62
                    ang = [-6, 5, -2, 8][j % 4]
                    x = self.paste(x, rgb, a, 1280 + [-420, 380, -40, 520][j % 4], 1110 + [10, -20, 30, -10][j % 4], alpha=fade, scale=sc, rot=ang)
        return x
