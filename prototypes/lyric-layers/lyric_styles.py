"""Lyric looks for the remaining songs of the show, built from the four approved designs (director 2026-11-29: "use Summer, Hit Me,
Just Like Heaven and Sweet Caroline ideas"; Creep only as learning):
  chalk  (01 Summer Of 69)   Ink Free chalk on a dark slate panel, lime-chalk key words, written on left to right;
  impact (02 Hit Me)         Impact, skewed -0.12, white with a red stroke, key words red, SLAM entrance with a small shake;
  neon   (03 Just Like Heaven) hand-bent lipstick-red neon script for key/her words, warm filament for the narration, hum;
  led    (09 Sweet Caroline) Franklin Gothic chalk-white lead words + an amber 5x7-style LED board for the key words, typed in.
All text is drawn once per line (PIL) and composited per frame on the GPU, low in the picture (faces sit high), centred.
Events json: {"style": ..., "lines": [{"t0", "t1", "words": [...], "key": [...], "voice": "her"|"his" (neon)}]}
API: L = StyleLayer(events); frame = L.apply(frame, t); L.overlapping(a, b) for the renderer's cache key."""
import math, random
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import napkin_layer as NL

dev = "cuda"
FONTS = r"C:\Windows\Fonts"
FT = lambda name, s: ImageFont.truetype(FONTS + "\\" + name, s)


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def words_row(parts, gap, stroke=0):
    """parts = [(word, font, fill, stroke_fill)] on one baseline -> RGBA."""
    bbs = [f.getbbox(w, stroke_width=stroke) for w, f, _, _ in parts]
    width = sum(b[2] - b[0] for b in bbs) + gap * (len(parts) - 1) + 40
    asc = max(f.getmetrics()[0] for _, f, _, _ in parts); hmax = max(f.size for _, f, _, _ in parts)
    L = Image.new("RGBA", (width, int(hmax * 1.6) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(L); x = 20
    for (w, f, fill, sf), b in zip(parts, bbs):
        d.text((x - b[0], 20 + asc - f.getmetrics()[0]), w, font=f, fill=fill, stroke_width=stroke, stroke_fill=sf)
        x += (b[2] - b[0]) + gap
    bb = L.getbbox()
    return L.crop(bb) if bb else L


def glow(layer, color, r, k):
    a = layer.split()[3].filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * k)))
    g = Image.new("RGBA", layer.size, color + (0,)); g.putalpha(a)
    return g


def pad(img, m):
    out = Image.new("RGBA", (img.width + 2 * m, img.height + 2 * m), (0, 0, 0, 0)); out.alpha_composite(img, (m, m)); return out


# ------------------------------------------------------------------ the four looks
def chalk_line(words, key):
    big, small = FT("Inkfree.ttf", 118), FT("Inkfree.ttf", 74)
    parts = [(w, big if w.lower().strip(",.?!'\"") in key else small,
              (167, 203, 68, 255) if w.lower().strip(",.?!'\"") in key else (237, 237, 228, 255), None) for w in words]
    T = words_row(parts, 26)
    r = random.Random(len(words) * 7 + len("".join(words)))                    # chalk: grainy, broken strokes
    a = np.asarray(T.split()[3], dtype=np.float32)
    noise = np.random.default_rng(len(words)).random(a.shape).astype(np.float32)
    a = a * (0.55 + 0.45 * (noise > 0.18)); T.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    m = 46; P = Image.new("RGBA", (T.width + 2 * m, T.height + 2 * m), (0, 0, 0, 0)); d = ImageDraw.Draw(P)
    d.rounded_rectangle([0, 0, P.width - 1, P.height - 1], 22, fill=(30, 36, 33, 215), outline=(120, 86, 52, 255), width=7)
    for _ in range(18):                                                         # chalk dust smudges on the slate
        x, y = r.randint(10, P.width - 10), r.randint(10, P.height - 10)
        d.ellipse([x - 30, y - 6, x + 30, y + 6], fill=(237, 237, 228, 10))
    P.alpha_composite(T, (m, m))
    return NL.shadowed(P, (5, 7), 120, 8)


def impact_line(words, key):
    big, small = FT("impact.ttf", 150), FT("bahnschrift.ttf", 70)
    parts = [(w.upper() if w.lower().strip(",.?!'\"") in key else w,
              big if w.lower().strip(",.?!'\"") in key else small,
              (232, 32, 46, 255) if w.lower().strip(",.?!'\"") in key else (247, 247, 242, 255), (10, 10, 10, 255)) for w in words]
    T = pad(words_row(parts, 22, stroke=5), 30)
    T = T.transform(T.size, Image.AFFINE, (1, 0.12, -0.06 * T.height, 0, 1, 0), resample=Image.BICUBIC)   # skew -0.12
    return NL.shadowed(T, (6, 8), 140, 6)


def neon_line(words, key, voice):
    her = voice != "his"
    if her:
        big, small = FT("segoescb.ttf", 124), FT("segoesc.ttf", 70); fill, core, gl = (232, 40, 60), (255, 208, 216), (255, 45, 75)
    else:
        big, small = FT("Gabriola.ttf", 150), FT("Gabriola.ttf", 92); fill, core, gl = (243, 228, 196), (255, 246, 228), (217, 160, 74)
    parts = [(w, big if w.lower().strip(",.?!'\"") in key else small, fill + (255,), None) for w in words]
    T = pad(words_row(parts, 26), 60)
    out = Image.new("RGBA", T.size, (0, 0, 0, 0))
    out.alpha_composite(glow(T, (8, 4, 10), 22, 1.6))                          # dark halo: reads over busy stage light
    out.alpha_composite(glow(T, gl, 38, 1.1)); out.alpha_composite(glow(T, gl, 12, 1.8)); out.alpha_composite(T)
    c = T.split()[3].filter(ImageFilter.MinFilter(5)); C = Image.new("RGBA", T.size, core + (0,)); C.putalpha(c); out.alpha_composite(C)
    return out


def led_line(words, key):
    """The whole line on an amber LED board (dot matrix), in order; key words bright, the rest dim amber."""
    fk = FT("FRADMCN.TTF", 132); gap = 40
    items = [(w.upper(), w.lower().strip(",.?!'\"") in key) for w in words]
    bbs = [fk.getbbox(w) for w, _ in items]
    tw = sum(b[2] - b[0] for b in bbs) + gap * (len(items) - 1) + 40; th = max(b[3] for b in bbs) - min(b[1] for b in bbs) + 40
    M = Image.new("L", (tw, th), 0); K = Image.new("L", (tw, th), 0); dm, dk = ImageDraw.Draw(M), ImageDraw.Draw(K); x = 20
    top = min(b[1] for b in bbs)
    for (w, isk), b in zip(items, bbs):
        dm.text((x - b[0], 20 - top), w, font=fk, fill=255)
        if isk:
            dk.text((x - b[0], 20 - top), w, font=fk, fill=255)
        x += (b[2] - b[0]) + gap
    cell = 9; gw, gh = tw // cell, th // cell
    sm, sk = np.asarray(M.resize((gw, gh), Image.BOX)), np.asarray(K.resize((gw, gh), Image.BOX))
    B = Image.new("RGBA", (gw * cell + 40, gh * cell + 40), (14, 12, 10, 235)); d = ImageDraw.Draw(B)
    for yy in range(gh):
        for xx in range(gw):
            col = (255, 176, 46, 255) if sk[yy, xx] > 90 else ((170, 112, 40, 255) if sm[yy, xx] > 90 else (44, 32, 18, 255))
            d.ellipse([20 + xx * cell + 1, 20 + yy * cell + 1, 20 + xx * cell + cell - 2, 20 + yy * cell + cell - 2], fill=col)
    Bg = Image.new("RGBA", (B.width + 60, B.height + 60), (0, 0, 0, 0)); Bg.alpha_composite(glow(pad(B, 30), (255, 150, 30), 16, 0.6)); Bg.alpha_composite(B, (30, 30))
    return NL.shadowed(Bg, (6, 8), 120, 8)


class StyleLayer:
    def __init__(self, ev, W=2560, H=1440):
        self.W, self.H, self.style = W, H, ev["style"]; self.lines = ev["lines"]; self.cache = {}
        self.base = NL.NapkinLayer([], W, H)                                    # reuse its GPU paste

    def overlapping(self, a, b):
        return [dict(l, style=self.style) for l in self.lines if l["t0"] - 0.2 < b and l["t1"] + 0.4 > a]

    def sprite(self, i):
        if i not in self.cache:
            l = self.lines[i]; key = [k.lower().strip(",.?!'\"") for k in l.get("key", [])]
            img = {"chalk": lambda: chalk_line(l["words"], key), "impact": lambda: impact_line(l["words"], key),
                   "neon": lambda: neon_line(l["words"], key, l.get("voice", "her")), "led": lambda: led_line(l["words"], key)}[self.style]()
            if img.width > self.W * 0.92:                                       # a long line shrinks to fit
                s = self.W * 0.92 / img.width; img = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
            self.cache[i] = NL.to_t(img)
        return self.cache[i]

    def apply(self, x, t, only=None):
        for i, l in enumerate(self.lines):
            t0, t1 = l["t0"], l["t1"]
            if not (t0 - 0.15 <= t < t1 + 0.3) or (only is not None and i not in only):
                continue
            rgb, a = self.sprite(i); h = a.shape[1]
            fade = ss(t0 - 0.12, t0 + 0.06, t) * (1 - ss(t1, t1 + 0.28, t))
            cy = self.H - 70 - h / 2
            st = self.style
            if st == "impact":                                                  # slam: big -> 1 with a 3-frame shake
                sc = 1.0 + 0.35 * (1 - ss(t0 - 0.03, t0 + 0.1, t)); sh = 6 * math.sin(t * 90) * (1 - ss(t0 + 0.05, t0 + 0.2, t))
                x = self.base.paste(x, rgb, a, self.W / 2 + sh, cy, alpha=fade, scale=sc)
            elif st == "chalk":                                                 # written on left to right
                rev = ss(t0 - 0.05, t0 + min(0.9, 0.12 * len(l["words"]) + 0.2), t)
                x = self.base.paste(x, rgb, a, self.W / 2, cy, alpha=fade, reveal=rev)
            elif st == "neon":                                                  # strike on, then hum
                strike = 1.0 if t > t0 + 0.25 else (0.45 if int((t - t0) * 30) % 3 == 1 else 1.0)
                hum = 0.93 + 0.07 * math.sin(t * 23.0 + i)
                x = self.base.paste(x, rgb, a, self.W / 2, cy, alpha=fade * strike * hum)
            else:                                                               # led: typed in
                rev = ss(t0 - 0.05, t0 + 0.35, t)
                x = self.base.paste(x, rgb, a, self.W / 2, cy, alpha=fade, reveal=rev)
        return x
