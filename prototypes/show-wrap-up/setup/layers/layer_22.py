"""22 Sweet Child O' Mine (Guns N' Roses, 1987): "Flash Sheet" (own layer, 2026-12-01).
Idea: the band's look grew out of tattoo flash (research.md: the Appetite cross began as a tattoo design for the singer;
genre codes: tattoo flash, roses, thorns, grit), and the title is the line people actually get inked: a sweetheart
piece, a heart with a scroll banner. So over the song a flash sheet is made, in the order a tattoo artist makes one:
  1. 164.77-168.62 (portrait shot, the long riff, its first two bars): the paper sheet is taped up and the design is
     sketched in violet col-erase pencil (scroll, heart, the banner letters).
  2. 168.62-182.13 (same shot): the black line is inked over the sketch, one stroke, with the pen point travelling
     the outline while the guitar plays the riff.
  3. 195.63-207.25 (portrait shot, chorus 3): colour goes in on the sung words (the scroll on the pickup row 27, the
     heart's red on row 28's second word, black shading and the white flash highlight on its last word) and the banner
     lettering is inked word by word on row 30, finished on its last word, as the shot ends.
  The sheet lives only in the blurred side of the two 9:16 phone shots (x < 875), never over the picture.
Words: tattoo lettering (New Rocker, cream with a black flash outline, key words in flash red / blue / yellow / green /
grey), each word inked on its tapped time, in the free space of each shot. Verses and the first two choruses show some
rows. In the "where do we go" coda the question is only ever SKETCHED: violet pencil outline letters traced on the
word, never inked (it has no answer). The last row (52) is inked in red: the only answer the song gives is the title.
Not reused: nothing of the earlier show's design (no clouds, rain streaks, thunder bloom, halo, question mark, hammered
nows, beads), no logo, cross, skulls, guns, roses badge or likeness.
API: L = Layer("22"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440; M = 40
sys.path.insert(0, R + "/setup")
import people_map as PM

FONT = json.load(open(f"{R}/metadata/specs/22-fx.json", encoding="utf-8"))["font"]
KEY, SMALL = 100, 62                         # px: key words, small words
INK = (18, 12, 14)
COL = {                                      # flash colours: (top, bottom) of the fill
    "cream": ((255, 246, 226), (232, 212, 172)),
    "red": ((240, 70, 62), (186, 14, 30)),
    "blue": ((150, 200, 250), (44, 108, 206)),
    "yellow": ((255, 222, 110), (226, 160, 24)),
    "green": ((176, 222, 120), (110, 170, 60)),
    "grey": ((214, 214, 220), (122, 124, 134)),
}
VIOLET = (192, 168, 255)                     # the pencil sketch on the picture (brighter than on paper)
VIOLET_P = (112, 84, 214)                    # col-erase violet on the paper

# row -> (rows of word indices, {word index: colour}, style). style "ink" = tattoo lettering, "sketch" = pencil only
SHOW = {
    0: ([[0, 1, 2, 3], [4, 5, 6, 7, 8]], {3: "red"}, "ink"),
    1: ([[0, 1, 2], [3, 4]], {3: "yellow", 4: "yellow"}, "ink"),          # words_spread: shown whole
    3: ([[0, 1, 2], [3, 4]], {3: "blue", 4: "blue"}, "ink"),
    4: ([[0, 1, 2, 3, 4, 5, 6], [7]], {7: "red"}, "ink"),
    5: ([[0, 1, 2, 3, 4, 5], [6, 7]], {6: "green", 7: "green"}, "ink"),
    7: ([[0, 1], [2, 3, 4, 5]], {5: "grey"}, "ink"),
    9: ([[0, 1, 2, 3]], {1: "red", 3: "red"}, "ink"),
    11: ([[0, 1, 2, 3]], {1: "red", 3: "red"}, "ink"),
    12: ([[0, 1, 2, 3], [4, 5, 6]], {2: "red", 5: "blue", 6: "blue"}, "ink"),
    13: ([[0, 1, 2, 3, 4], [5]], {5: "grey"}, "ink"),
    15: ([[0, 1, 2, 3, 4], [5]], {5: "grey"}, "ink"),
    16: ([[0, 1, 2, 3], [4, 5, 6, 7, 8]], {1: "red", 7: "green", 8: "green"}, "ink"),
    17: ([[0, 1, 2, 3], [4, 5]], {3: "red"}, "ink"),
    18: ([[0, 1, 2, 3], [4]], {4: "grey"}, "ink"),
    19: ([[0, 1, 2, 3, 4], [5, 6, 7]], {2: "grey"}, "ink"),
    21: ([[0, 1, 2, 3]], {1: "red", 3: "red"}, "ink"),
    26: ([[0, 1, 2, 3]], {1: "red", 3: "red"}, "ink"),
    33: ([[0, 1, 2, 3]], {3: "k"}, "sketch"),
    34: ([[0, 1, 2], [3, 4]], {3: "k", 4: "k"}, "sketch"),
    37: ([[0, 1, 2], [3, 4]], {3: "k", 4: "k"}, "sketch"),
    38: ([[1, 2, 3], [4, 5]], {4: "k", 5: "k"}, "sketch"),
    42: ([[1, 2, 3], [4, 5]], {4: "k", 5: "k"}, "sketch"),
    45: ([[1, 2, 3], [4, 5]], {4: "k", 5: "k"}, "sketch"),
    47: ([[0, 1, 2], [3, 4]], {3: "k", 4: "k"}, "sketch"),
    49: ([[1, 2, 3, 4]], {4: "k"}, "sketch"),
    52: ([[0, 1, 2, 3]], {1: "red", 3: "red"}, "ink"),
}
ACT = {(3, 4): "rise", (7, 3): "sink", (13, 5): "drip", (19, 2): "drip", (17, 5): "hide"}   # small acts on single words
END_HOLD = 349.9
PREFER = {16: (560, 250)}

# the flash sheet: three stages, each exactly one portrait shot
# 2026-12-01: the 151.19 phone shot was cut (band leader), so stages 1 and 2 share the 164.77-182.13 phone shot:
# taped up + sketched over its first two bars, inked from the third bar (168.62) on
S1, S2, S3 = (164.77, 168.62), (168.62, 182.13), (195.63, 207.25)
SKETCH = (165.05, 167.75); SKETCH_TXT = (167.75, 168.4)
LINE = (168.7, 181.0)
BANNER_PAINT = (195.93, 197.6)               # row 27 (the pickup)
HEART_PAINT = (198.41, 199.3)                # row 28, second word
SHADE = (199.73, 200.25)                     # row 28, last word
LETTERS = [205.68, 206.18, 206.34, 206.92]   # row 30 word starts
SHEET_C = (448, 735)                          # canvas centre on the frame (left blurred side of the 9:16 shots)
ROT = -1.4


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def A(img):
    return np.asarray(img, np.float32) / 255.0


def grad(mask, top, bot):
    h = mask.shape[0]; g = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    return (np.array(top, np.float32) + (np.array(bot, np.float32) - np.array(top, np.float32)) * g) / 255.0 * np.ones((1, mask.shape[1], 1), np.float32)


# ---------------------------------------------------------------------------------------------------------- lettering
def word_ink(text, size, col):
    """Tattoo lettering: flash fill with a bold black outline and a soft dark seat. -> (rgb[3,h,w], a[1,h,w]) torch."""
    f = ImageFont.truetype(FONT, size); sw = max(3, round(size * 0.075)); pad = sw + int(size * 0.25)
    bb = f.getbbox(text); w, h = bb[2] - bb[0] + 2 * pad, int(size * 1.25) + 2 * pad
    org = (pad - bb[0], pad)
    fill = Image.new("L", (w, h), 0); ImageDraw.Draw(fill).text(org, text, font=f, fill=255)
    outer = Image.new("L", (w, h), 0); ImageDraw.Draw(outer).text(org, text, font=f, fill=255, stroke_width=sw, stroke_fill=255)
    fa, oa = A(fill), A(outer)
    sh = Image.new("L", (w, h), 0); sh.paste(outer, (0, int(size * 0.05))); sa = A(sh.filter(ImageFilter.GaussianBlur(size * 0.09))) * 0.7
    top, bot = COL[col]; g = grad(fa, top, bot)
    yv = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    shine = np.clip(1 - np.abs(yv - 0.36) / 0.07, 0, 1) * 0.18                     # a thin flash highlight band
    rgb = np.zeros((h, w, 3), np.float32) + np.array(INK, np.float32) / 255
    rgb = rgb * (1 - fa[..., None]) + (g + shine[..., None] * (1 - g)) * fa[..., None]
    a = np.clip(oa + sa * (1 - oa), 0, 1)
    rgb = rgb * (oa / np.maximum(a, 1e-4))[..., None]                                  # the seat is black, unpremultiplied
    return torch.from_numpy(rgb).permute(2, 0, 1).to(dev), torch.from_numpy(a)[None].to(dev)


def word_sketch(text, size, col=VIOLET):
    """Pencil sketch: thin violet outline of the letters only, a faint tint inside, a dark seat to read on the picture."""
    f = ImageFont.truetype(FONT, size); pad = int(size * 0.3); bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + 2 * pad, int(size * 1.25) + 2 * pad; org = (pad - bb[0], pad)
    fill = Image.new("L", (w, h), 0); ImageDraw.Draw(fill).text(org, text, font=f, fill=255)
    outer = Image.new("L", (w, h), 0); ImageDraw.Draw(outer).text(org, text, font=f, fill=255, stroke_width=3, stroke_fill=255)
    ring = np.clip(A(outer) - A(fill.filter(ImageFilter.MinFilter(3))), 0, 1)
    ring2 = np.roll(ring, (1, 2), (0, 1)) * 0.45                                       # a second, lighter pass of the pencil
    line = np.clip(ring + ring2, 0, 1)
    seat = A(outer.filter(ImageFilter.GaussianBlur(size * 0.10))) * 0.7
    tint = A(fill) * 0.16
    a = np.clip(line + tint + seat * (1 - line), 0, 1)
    lum = np.clip(line + tint, 0, 1) / np.maximum(a, 1e-4)
    rgb = np.array(col, np.float32)[None, None] / 255 * lum[..., None]
    return torch.from_numpy(rgb).permute(2, 0, 1).to(dev), torch.from_numpy(a)[None].to(dev)


# ---------------------------------------------------------------------------------------------------------- the sheet
class Sheet:
    """The flash sheet as static layers (built once with PIL, rotated, on the GPU)."""
    SW, SH = 790, 570                       # paper
    CWD, CHT = 880, 660                     # canvas (paper + shadow room)

    def __init__(self):
        S = 3; cw, ch = self.CWD, self.CHT
        px, py = 45, 45                                                              # paper top-left in the canvas
        ox, oy = px + 15, py - 62                                                    # piece origin (piece coordinates: heart top ~140, tip ~525)
        big = lambda: Image.new("L", (cw * S, ch * S), 0)
        P = lambda pts: [((ox + x) * S, (oy + y) * S) for x, y in pts]
        # -- geometry (piece coordinates)
        tt = np.linspace(0, 2 * np.pi, 720, endpoint=False); sc = 13.2; hcx, hcy = 380, 300
        heart = [(hcx + sc * 16 * math.sin(a) ** 3, hcy - sc * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in tt]
        x0, x1, bh, arch, yc = 112, 648, 100, 16, 345
        topy = lambda x: yc - bh / 2 - arch * (1 - ((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2)
        xs = np.linspace(x0, x1, 60)
        front = [(x, topy(x)) for x in xs] + [(x, topy(x) + bh) for x in xs[::-1]]
        dy, ext, inset, notch = 36, 88, 42, 30
        lt0, lb0 = topy(x0) + dy, topy(x0) + bh + dy
        tailL = [(x0 + inset, lt0), (x0 - ext, lt0 + 6), (x0 - ext + notch, (lt0 + lb0) / 2 + 3), (x0 - ext, lb0 + 6), (x0 + inset, lb0)]
        foldL = [(x0, topy(x0) + bh), (x0 + inset, lb0), (x0 + inset, lt0)]
        rt0, rb0 = topy(x1) + dy, topy(x1) + bh + dy
        tailR = [(x1 - inset, rt0), (x1 + ext, rt0 + 6), (x1 + ext - notch, (rt0 + rb0) / 2 + 3), (x1 + ext, rb0 + 6), (x1 - inset, rb0)]
        foldR = [(x1, topy(x1) + bh), (x1 - inset, rb0), (x1 - inset, rt0)]
        paths = {"heart": heart, "front": front, "tailL": tailL, "foldL": foldL, "tailR": tailR, "foldR": foldR}
        line_order = ["front", "foldL", "tailL", "foldR", "tailR", "heart"]          # foreground first, like a tattooist lines
        paint_order = ["heart", "tailL", "tailR", "foldL", "foldR", "front"]
        # -- the paper
        paper = big(); ImageDraw.Draw(paper).rectangle([px * S, py * S, (px + self.SW) * S, (py + self.SH) * S], fill=255)
        paper = paper.resize((cw, ch), Image.LANCZOS); pa = A(paper)
        rng = np.random.default_rng(22)
        nz = Image.fromarray((rng.normal(128, 40, (ch, cw)).clip(0, 255)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
        nz2 = Image.fromarray((rng.normal(128, 60, (ch // 16, cw // 16)).clip(0, 255)).astype(np.uint8)).resize((cw, ch), Image.BICUBIC).filter(ImageFilter.GaussianBlur(20))
        n1, n2 = (A(nz) - 0.5), (A(nz2) - 0.5)
        edge = A(paper.filter(ImageFilter.GaussianBlur(26)))                          # 1 inside .. lower near the edges
        age = np.clip(1 - edge, 0, 1) * 1.6
        base = np.array([226, 213, 184], np.float32) / 255
        prgb = base[None, None] * (1 + 0.035 * n1[..., None] + 0.07 * n2[..., None]) - age[..., None] * np.array([0.20, 0.24, 0.30], np.float32)
        shp = Image.new("L", (cw, ch), 0); shp.paste(paper, (8, 14)); shadow = A(shp.filter(ImageFilter.GaussianBlur(16))) * 0.75
        # tape: two strips at the top corners
        tape = big(); td = ImageDraw.Draw(tape)
        for (cx, cy, ang) in ((px + 40, py + 8, 38), (px + self.SW - 40, py + 8, -38)):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang)); hw, hh = 72, 19
            pts = [(cx + ca * u - sa * v, cy + sa * u + ca * v) for u, v in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
            td.polygon([(x * S, y * S) for x, y in pts], fill=255)
        ta = A(tape.resize((cw, ch), Image.LANCZOS))
        # -- masks by painter's order (supersampled): outline and fills
        ow = 8 * S
        ol = big(); od = ImageDraw.Draw(ol)
        fills = {k: big() for k in paths}
        for k in paint_order:
            pts = P(paths[k]); od.polygon(pts, fill=0); od.line(pts + [pts[0]], fill=255, width=ow, joint="curve")
            ImageDraw.Draw(fills[k]).polygon(pts, fill=255)
        vis = {}; cover = np.zeros((ch, cw), np.float32)
        for k in reversed(paint_order):                                              # visible part of each fill
            m = A(fills[k].resize((cw, ch), Image.LANCZOS)); vis[k] = m * (1 - cover); cover = np.clip(cover + m, 0, 1)
        outline = A(ol.resize((cw, ch), Image.LANCZOS))
        # -- sketch: thin violet lines, two loose passes
        sk = big(); sd = ImageDraw.Draw(sk)
        for k in paint_order:
            pts = P(paths[k]); sd.polygon(pts, fill=0)
            for j, (jx, jy) in enumerate(((0, 0), (2.2, -1.6))):
                pj = [(x + jx * S, y + jy * S) for x, y in pts]; sd.line(pj + [pj[0]], fill=255 if j == 0 else 150, width=int(2.4 * S))
        sketch = A(sk.resize((cw, ch), Image.LANCZOS))
        # -- order map for the line (and sketch): arc length along line_order, painted in paint order at canvas res
        lens = {}; tot = 0.0; offs = {}
        for k in line_order:
            pts = paths[k] + [paths[k][0]]; L = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)); offs[k] = tot; lens[k] = L; tot += L
        self.total = tot
        om = Image.new("I", (cw, ch), 0); omd = ImageDraw.Draw(om)
        self.track = []                                                             # (arc length, x, y) in canvas px for the pen point
        for k in line_order:
            pts = paths[k] + [paths[k][0]]; acc = offs[k]
            for i in range(len(pts) - 1):
                self.track.append((acc, ox + pts[i][0], oy + pts[i][1])); acc += math.dist(pts[i], pts[i + 1])
        self.track.append((tot, ox + paths["heart"][0][0], oy + paths["heart"][0][1]))
        for k in paint_order:
            pts = [(ox + x, oy + y) for x, y in paths[k]] + [(ox + paths[k][0][0], oy + paths[k][0][1])]
            omd.polygon(pts[:-1], fill=0); acc = offs[k]
            for i in range(len(pts) - 1):
                omd.line([pts[i], pts[i + 1]], fill=int(1 + acc * 10), width=14); acc += math.dist(pts[i], pts[i + 1])
        order = np.asarray(om, np.float32) / 10.0
        big_v = order.max() + 1; o2 = np.where(order > 0, order, big_v)
        for _ in range(4):                                                          # fill gaps (vertices, joins) from the neighbours
            o2 = np.minimum(o2, np.asarray(Image.fromarray(o2, "F").filter(ImageFilter.MinFilter(5)), np.float32))
        order = np.where(o2 >= big_v, tot, o2)
        # -- the banner lettering (arched along the scroll), per word
        words = ["Sweet", "Child", "O'", "Mine"]
        fs = 100; f = ImageFont.truetype(FONT, fs); gap = 0.28 * fs
        wl = [f.getlength(w) for w in words]; totw = sum(wl) + gap * 3
        fs = int(fs * min(1.0, (x1 - x0 - 64) / totw)); f = ImageFont.truetype(FONT, fs * S); gap = 0.28 * fs
        wl = [f.getlength(w) / S for w in words]; totw = sum(wl) + gap * 3
        self.letters = []; let_sk = big(); lsd = ImageDraw.Draw(let_sk); xx = (x0 + x1) / 2 - totw / 2
        for w, l in zip(words, wl):
            cxw = xx + l / 2; cyw = topy(cxw) + bh / 2 + 2
            m = big(); ImageDraw.Draw(m).text(((ox + cxw) * S, (oy + cyw) * S), w, font=f, fill=255, anchor="mm")
            self.letters.append(A(m.resize((cw, ch), Image.LANCZOS)))
            lsd.text(((ox + cxw) * S, (oy + cyw) * S), w, font=f, fill=0, anchor="mm", stroke_width=int(1.6 * S), stroke_fill=255)
            xx += l + gap
        let_sketch = A(let_sk.resize((cw, ch), Image.LANCZOS))
        self.let_x = (ox + x0, ox + x1)
        # -- paint: colours and shading
        hm = vis["heart"]; yy = np.arange(ch, dtype=np.float32)[:, None] * np.ones((1, cw), np.float32); xxg = np.arange(cw, dtype=np.float32)[None, :] * np.ones((ch, 1), np.float32)
        htop, hbot = oy + hcy - 165, oy + hcy + 230
        hg = np.clip((yy - htop) / (hbot - htop), 0, 1)[..., None]
        heart_rgb = np.array([232, 44, 44], np.float32) / 255 * (1 - hg) + np.array([170, 10, 26], np.float32) / 255 * hg
        hfull = A(fills["heart"].resize((cw, ch), Image.LANCZOS))
        inner = A(fills["heart"].resize((cw, ch), Image.LANCZOS).filter(ImageFilter.GaussianBlur(26)))
        # whip shading: black packed along the lower edges, fading inward; heavier toward the tip and the right lobe
        shade = np.clip((1 - inner) * 3.0 - 0.35, 0, 1) * np.clip((yy - (oy + hcy - 90)) / 200, 0, 1) * hm
        shade = np.clip(shade * (0.75 + 0.35 * np.clip((xxg - (ox + hcx - 100)) / 300, 0, 1)), 0, 0.95)
        heart_rgb = heart_rgb * (1 + 0.05 * n2[..., None] + 0.025 * n1[..., None])               # watercolour, not flat
        hl = big(); hd = ImageDraw.Draw(hl); lx, ly, lr = ox + hcx - 6.2 * sc, oy + hcy - 6.6 * sc, 4.4 * sc
        hd.arc([(lx - lr) * S, (ly - lr) * S, (lx + lr) * S, (ly + lr) * S], 192, 262, fill=255, width=int(9 * S))
        hd.ellipse([(lx - lr * 0.98 - 5) * S, (ly + lr * 0.32 - 5) * S, (lx - lr * 0.98 + 5) * S, (ly + lr * 0.32 + 5) * S], fill=255)
        hilite = A(hl.resize((cw, ch), Image.LANCZOS)) * hm
        ban_rgb = np.zeros((ch, cw, 3), np.float32); ban_a = np.zeros((ch, cw), np.float32)
        for k, c in (("tailL", (222, 176, 86)), ("tailR", (222, 176, 86)), ("foldL", (118, 40, 30)), ("foldR", (118, 40, 30)), ("front", (250, 242, 222))):
            ban_rgb += vis[k][..., None] * np.array(c, np.float32) / 255; ban_a += vis[k]
        fb = vis["front"]; endsh = np.clip(1 - np.minimum(np.abs(xxg - (ox + x0)), np.abs(xxg - (ox + x1))) / 90, 0, 1) * fb   # yellow shading at the ends
        ban_rgb = ban_rgb * (1 - 0.5 * endsh[..., None]) + endsh[..., None] * 0.5 * np.array([226, 180, 70], np.float32) / 255
        # -- rotate everything by ROT about the canvas centre, push to the GPU
        def rot(a, nearest=False):
            im = Image.fromarray(a.astype(np.float32), "F")
            return np.asarray(im.rotate(ROT, resample=Image.NEAREST if nearest else Image.BICUBIC), np.float32)
        def rot3(a):
            return np.stack([rot(a[..., c]) for c in range(3)], 0)
        T = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(dev)
        self.pa = T(rot(pa))[None].clamp(0, 1); self.prgb = T(rot3(prgb)).clamp(0, 1); self.shadow = T(rot(shadow))[None].clamp(0, 1)
        self.tape = T(rot(ta))[None].clamp(0, 1)
        self.outline = T(rot(outline))[None].clamp(0, 1); self.sketch = T(rot(sketch))[None].clamp(0, 1)
        self.let_sketch = T(rot(let_sketch))[None].clamp(0, 1)
        self.order = T(rot(order, True))[None]
        self.letters = [T(rot(m))[None].clamp(0, 1) for m in self.letters]
        self.heart_a = T(rot(hm))[None].clamp(0, 1); self.heart_rgb = T(rot3(heart_rgb)).clamp(0, 1)
        self.shade = T(rot(shade))[None].clamp(0, 1); self.hilite = T(rot(hilite))[None].clamp(0, 1)
        self.ban_a = T(rot(ban_a))[None].clamp(0, 1); self.ban_rgb = T(rot3(np.where(ban_a[..., None] > 0, ban_rgb / np.maximum(ban_a[..., None], 1e-4), 0))).clamp(0, 1)
        self.yn = T(rot((yy - htop) / (hbot - htop)))[None]                    # 0 top of the heart .. 1 its tip
        self.xn = T(rot((xxg - (ox + x0 - ext)) / (x1 - x0 + 2 * ext)))[None]   # 0 left tail .. 1 right tail
        c, s = math.cos(math.radians(-ROT)), math.sin(math.radians(-ROT))      # PIL rotates counter-clockwise for positive angles
        self._rc = (c, s); self.cw, self.ch = cw, ch
        self.X0, self.Y0 = int(SHEET_C[0] - cw / 2), int(SHEET_C[1] - ch / 2)

    def pen_at(self, p):
        """Pen point (frame px) at arc length p, rotated like the layers."""
        tr = self.track; lo = 0; hi = len(tr) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if tr[mid][0] <= p: lo = mid
            else: hi = mid
        a, b = tr[lo], tr[hi]; u = 0 if b[0] == a[0] else (p - a[0]) / (b[0] - a[0])
        x, y = a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
        cx, cy = self.cw / 2, self.ch / 2; c, s = self._rc
        # PIL rotate(angle) turns the image counter-clockwise by angle (y down) -> point maps with angle -ROT in maths sense
        th = math.radians(ROT); dx, dy = x - cx, y - cy
        rx, ry = dx * math.cos(th) + dy * math.sin(th), -dx * math.sin(th) + dy * math.cos(th)
        return self.X0 + cx + rx, self.Y0 + cy + ry

    def draw(self, x, t):
        if S1[0] <= t < S1[1]: stage = 1
        elif S2[0] <= t < S2[1]: stage = 2
        elif S3[0] <= t < S3[1]: stage = 3
        else: return x
        X0, Y0 = self.X0, self.Y0; reg = x[:, Y0:Y0 + self.ch, X0:X0 + self.cw]
        drop = 0.0
        if stage == 1:                                                     # pinned up: a small settle
            drop = 1 - ss(S1[0] + 0.02, S1[0] + 0.30, t)
        a_all = 1.0 if stage != 1 else ss(S1[0], S1[0] + 0.12, t)
        lerp = lambda r, c, a: r.mul_(1 - a).add_(c * a)
        if drop > 0.01:                                                    # shift the paper layers by a few px (cheap: roll)
            sh = int(round(-26 * drop))
            roll = lambda tns: torch.roll(tns, sh, 1)
        else:
            roll = lambda tns: tns
        reg.mul_(1 - roll(self.shadow) * 0.55 * a_all)
        lerp(reg, roll(self.prgb), roll(self.pa) * a_all)
        # sketch
        if stage == 1:
            p = self.total * ss(SKETCH[0], SKETCH[1], t) if t < SKETCH[1] else self.total + 1
            sk_vis = roll(self.sketch) * (roll(self.order) <= p).float()
            lt = ss(SKETCH_TXT[0], SKETCH_TXT[1], t); ltm = roll(self.let_sketch) * (roll(self.xn) <= lt * 1.05).float() if lt > 0 else None
            k_sk = 0.85
        else:
            sk_vis = self.sketch; ltm = self.let_sketch; k_sk = 0.75 if stage == 2 else 0.28
        vio = torch.tensor(VIOLET_P, device=dev).view(3, 1, 1) / 255
        lerp(reg, vio, sk_vis * k_sk * a_all)
        if ltm is not None:
            lerp(reg, vio, ltm * k_sk * a_all * (1.0 if stage < 3 else 0.9))
        ink = torch.tensor(INK, device=dev).view(3, 1, 1) / 255
        if stage == 3:                                                     # paint, under the line
            bp = ss(BANNER_PAINT[0], BANNER_PAINT[1], t)
            if bp > 0:
                m = ((bp * 1.08 - self.xn) / 0.06).clamp(0, 1)
                lerp(reg, self.ban_rgb, self.ban_a * m * 0.96)
            hp = ss(HEART_PAINT[0], HEART_PAINT[1], t)
            if hp > 0:
                m = ((self.yn - (1 - hp * 1.12)) / 0.07).clamp(0, 1)
                lerp(reg, self.heart_rgb, self.heart_a * m * 0.97)
            sp = ss(SHADE[0], SHADE[1], t)
            if sp > 0:
                lerp(reg, ink, self.shade * sp)
                lerp(reg, torch.ones_like(vio), self.hilite * sp * 0.95)
            for wt, m in zip(LETTERS, self.letters):
                k = ss(wt - 0.02, wt + 0.10, t)
                if k > 0:
                    lerp(reg, ink, m * k)
        # the black line
        if stage == 2:
            p = self.total * ((t - LINE[0]) / (LINE[1] - LINE[0])) if t < LINE[1] else self.total + 1
            if p > 0:
                lerp(reg, ink, self.outline * (self.order <= p).float())
                if p <= self.total:                                        # the pen point at the head of the line
                    qx, qy = self.pen_at(p); qx += 1.2 * math.sin(t * 2 * math.pi * 23); qy += 1.2 * math.cos(t * 2 * math.pi * 19)
                    self._pen(x, qx, qy)
        elif stage == 3:
            lerp(reg, ink, self.outline)
        lerp(reg, torch.tensor((0.93, 0.90, 0.80), device=dev).view(3, 1, 1), roll(self.tape) * 0.55 * a_all)
        return x

    def _pen(self, x, qx, qy):
        r = 26; X0, Y0 = int(qx) - r, int(qy) - r
        yy, xx = torch.meshgrid(torch.arange(2 * r, device=dev, dtype=torch.float32) + Y0 + 0.5 - qy,
                                torch.arange(2 * r, device=dev, dtype=torch.float32) + X0 + 0.5 - qx, indexing="ij")
        d = torch.sqrt(xx ** 2 + yy ** 2)
        core = (1 - (d - 4.5).clamp(0, 1.5) / 1.5)                      # the ink dot under the needle
        sh = torch.exp(-(((xx - 5) ** 2 + (yy - 7) ** 2) / 120))  * 0.35  # its shadow on the paper
        reg = x[:, Y0:Y0 + 2 * r, X0:X0 + 2 * r]
        reg.mul_(1 - sh[None]); reg.mul_(1 - core[None]).add_(core[None] * torch.tensor((0.05, 0.04, 0.07), device=dev).view(3, 1, 1))
        glint = (1 - (torch.sqrt((xx + 1.6) ** 2 + (yy + 1.6) ** 2) - 1.0).clamp(0, 1.2) / 1.2)
        reg.mul_(1 - glint[None] * 0.8).add_(glint[None] * 0.8)


# ---------------------------------------------------------------------------------------------------------- the layer
class Layer:
    def __init__(self, song="22"):
        tm = json.load(open(f"{R}/metadata/timing/22.json", encoding="utf-8"))
        self.rows = {r["row"]: r for r in tm["lines"]}
        plan = json.load(open(f"{R}/_derived/check/director/22-plan.json", encoding="utf-8"))
        self.cuts = [s["start"] for s in plan["shots"]][1:]
        self.pm = PM.load("22")
        self.sheet = Sheet()
        self.lines = []; shown = sorted(SHOW)
        for n, r in enumerate(shown):
            self.lines.append(self._layout(r, shown[n + 1] if n + 1 < len(shown) else None, n))

    def _off(self, r, nxt):
        row = self.rows[r]; last = row["words"][-1]["end"]
        off = last + 0.9
        if r == 52:
            return END_HOLD
        c = [c for c in self.cuts if last - 0.05 <= c < off]
        if c: off = c[0]
        if nxt is not None: off = min(off, self.rows[nxt]["start"] - 0.05)
        return max(off, last + 0.2)

    def _layout(self, r, nxt, n):
        rows, keys, style = SHOW[r]; row = self.rows[r]; ws = row["words"]; spread = row.get("words_spread")
        mk = word_sketch if style == "sketch" else word_ink
        items = []
        for ri, idxs in enumerate(rows):
            for j in idxs:
                key = j in keys; size = KEY if key else (70 if style == "sketch" else SMALL)
                col = keys.get(j, "cream") if style == "ink" else None
                col = "cream" if col == "k" else col
                spr = mk(ws[j]["w"], size) if style == "sketch" else mk(ws[j]["w"], size, col)
                pad = int(size * 0.3) if style == "sketch" else max(3, round(size * 0.075)) + int(size * 0.25)
                items.append(dict(j=j, ri=ri, size=size, spr=spr, pad=pad, t0=(row["start"] if spread else ws[j]["start"]),
                                  t1=(row["end"] if spread else ws[j]["end"])))
        # rows: width and height
        gap = 0.26
        rw, rh = [], []
        for ri in range(len(rows)):
            its = [i for i in items if i["ri"] == ri]
            wsum = sum(i["spr"][1].shape[2] for i in its) - sum(2 * i["pad"] for i in its) + gap * SMALL * (len(its) - 1)
            rw.append(wsum); rh.append(max(i["size"] for i in its) * 1.02)
        bw, bh = max(rw) + 40, sum(rh) + 30
        on = items[0]["t0"] - 0.02; off = self._off(r, nxt)
        prefs = [(560, 250), (2000, 250)] if n % 2 == 0 else [(2000, 250), (560, 250)]
        if r in PREFER: prefs = [PREFER[r]]                                          # checked by eye: keeps it off the lit band sign
        pos = None
        for avoid in ("people", "heads"):
            for pf in prefs:
                pos = self.pm.free_box(on, off, bw, bh, prefer=pf, avoid=avoid)
                if pos: break
            if pos: break
        if pos is None:
            pos = (M, M)
        bx, by = pos; y = by + 15
        for ri in range(len(rows)):
            its = [i for i in items if i["ri"] == ri]; x = bx + 20 + (bw - 40 - rw[ri]) / 2
            for i in its:
                pw = i["spr"][1].shape[2] - 2 * i["pad"]
                i["cx"] = x + pw / 2; i["cy"] = y + rh[ri] * 0.5 + (rh[ri] - i["size"] * 1.02) * 0.35
                x += pw + gap * SMALL
            y += rh[ri]
        return dict(row=r, on=on, off=off, items=items, style=style, box=(bx, by, bw, bh))

    def paste(self, x, spr, cx, cy, alpha, wipe=None):
        if alpha <= 0.004: return x
        rgb, a = spr; _, h, w = a.shape
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys: return x
        sa = a[:, ys - y0:ye - y0, xs - x0:xe - x0] * alpha
        if wipe is not None and wipe < 1:
            ramp = ((wipe * (w + 40) - torch.arange(xs - x0, xe - x0, device=dev, dtype=torch.float32)) / 40).clamp(0, 1)
            sa = sa * ramp[None, None]
        reg = x[:, ys:ye, xs:xe]; reg.mul_(1 - sa).add_(rgb[:, ys - y0:ye - y0, xs - x0:xe - x0] * sa)
        return x

    def apply(self, x, t):
        x = self.sheet.draw(x, t)
        for L in self.lines:
            if not (L["on"] <= t < L["off"]): continue
            fade = 1 - ss(L["off"] - 0.22, L["off"], t)
            for i in L["items"]:
                d = t - i["t0"]
                if d < -0.02: continue
                dx = dy = 0.0; al = fade
                if L["style"] == "ink":
                    al *= ss(-0.02, 0.08, d); dy -= 5 * (1 - ss(0, 0.16, d))       # the ink lands
                    wipe = None
                else:
                    wipe = ss(0, max(0.22, min(0.45, i["t1"] - i["t0"])), d)        # traced left to right
                act = ACT.get((L["row"], i["j"]))
                if act == "rise": dy -= 24 * ss(0.05, 0.5, d)
                elif act == "sink": dy += 30 * ss(0.05, 0.4, d)
                elif act == "drip": dy += 16 * ss(0.1, 0.9, d)
                elif act == "hide": al *= 1 - 0.75 * ss(0.45, 0.9, d)
                x = self.paste(x, i["spr"], i["cx"] + dx, i["cy"] + dy, al, wipe)
        return x
