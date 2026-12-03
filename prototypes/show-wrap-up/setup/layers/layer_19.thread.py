"""19 Home Sweet Home: "One thread home" (own layer, 2026-12-01).
The song is sewn with ONE thread. A needle sews the few lines that are shown (small hand-embroidered script), then the
same thread becomes the road (a running stitch that winds across the room when the band comes in and through the solo)
and, at the end of it, a house drawn in backstitch whose one window is lit: far and small on the first "way", nearer on
the next, and sewn full size, stitch by stitch, over the last minute. The window switches on at the song's only build.
Restrained on purpose (a ballad): cream thread, one warm gold, nothing cute. Words come from metadata/timing/19.json
(confirmed rows only, each checked against the vocal stem's phrase onsets); everything else is timed to the music.
Layer("19").apply(x, t): x = RGB float tensor [3, 1440, 2560] on cuda."""
import json, math, os, sys
import numpy as np, torch
import torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R = r"$VIBECUT_SHOW_ROOT"
sys.path.insert(0, os.path.join(R, "setup"))
import people_map as PM

dev = "cuda"; W, H = 2560, 1440
CREAM = (242, 234, 216); GOLD = (250, 204, 112); STEEL = (214, 222, 234)
KEY, SMALL = 145, 90                      # key words about 100 px tall, small words about 60 px

# ---- the lines that are shown: (row, word indices or None = all, shot start, anchor x, anchor y, key word indices, t_out, extra)
# anchor = top-left of the block. A block lives inside ONE shot; words sung before the shot's cut arrive already sewn.
BLOCKS = [
    dict(rows=[(0, None)], shot=16.17, at=(520, 120), key={0: [4]}, out=22.35, needle=True),
    dict(rows=[(6, None)], shot=35.27, at=(400, 150), key={6: [3]}, out=40.0),
    dict(rows=[(7, None), (8, None)], shot=40.07, at=(640, 110), key={7: [2], 8: [2]}, out=44.8),
    dict(rows=[(9, None)], shot=44.87, at=(1180, 180), key={9: [4]}, out=48.6),
    dict(rows=[(14, None)], shot=60.8, at=(1080, 110), key={14: [3]}, out=63.85, home=0.5, xmax=2200),
    dict(rows=[(24, [0, 1, 2])], shot=92.02, at=(1300, 200), key={24: [0]}, out=95.1, fall=0),
    dict(rows=[(24, [3, 4])], shot=95.13, at=(380, 190), key={24: [3, 4]}, out=97.95),
    dict(rows=[(25, None)], shot=98.23, at=(640, 90), key={25: [4, 5]}, out=101.28, wrap=3),
    dict(rows=[(26, None)], shot=101.33, at=(130, 210), key={26: [3]}, out=104.3, wrap=3),
    dict(rows=[(27, None)], shot=104.47, at=(1000, 180), key={27: [1]}, out=106.9),
    dict(rows=[(28, None)], shot=107.57, at=(420, 180), key={28: [2]}, out=109.1, seam=2, wrap=2),
    dict(rows=[(30, None)], shot=109.13, at=(700, 140), key={30: [3]}, out=112.2, home=0.9, house=(1650, 180)),
]
# ---- the road (running stitch): (t0, t1)
ROADS = [(54.4, 60.8), (149.52, 177.5)]
# ---- the house, sewn full size: shot start -> (x, y, scale) of its box (560 x 340 at scale 1)
BUILD_T0, BUILD_T1, LIGHT_T, PEAK_T = 191.54, 229.48, 231.02, 234.08
HOUSE_AT = {191.5: (1450, 150, 1.0), 196.2: (420, 230, 0.8), 199.4: (1100, 140, 1.0), 204.2: (400, 150, 0.8),
            210.5: (1560, 150, 1.0), 223.3: (850, 130, 1.0), 229.5: (1560, 200, 1.0),
            231.0: (1560, 200, 1.0), 232.6: (130, 280, 0.8), 234.1: (1640, 280, 0.8), 235.6: (1540, 200, 1.0)}


def ss(a, b, x):
    x = min(1.0, max(0.0, (x - a) / (b - a))) if b > a else float(x >= b)
    return x * x * (3 - 2 * x)


def tens(rgba, order=None):
    """PIL RGBA (+ optional float order map) -> premultiplied GPU sprite."""
    a = np.asarray(rgba, np.float32) / 255
    al = torch.from_numpy(a[..., 3:4].copy()).permute(2, 0, 1).to(dev)
    rgb = torch.from_numpy(a[..., :3].copy()).permute(2, 0, 1).to(dev) * al
    o = torch.from_numpy(np.asarray(order, np.float32).copy())[None].to(dev) if order is not None else None
    return dict(rgb=rgb, a=al, o=o, w=rgba.size[0], h=rgba.size[1])


def paste(x, sp, x0, y0, op=1.0, prog=None, soft=1.0, fade=None):
    """Composite a sprite with its top-left at (x0, y0). prog: reveal everything whose order value is below prog
    (soft = width of the edge in order units). fade: (value, width) -> pieces whose order is below value fade out."""
    if op <= 0.004:
        return x
    x0, y0 = int(round(x0)), int(round(y0)); w, h = sp["w"], sp["h"]
    xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xe <= xs or ye <= ys:
        return x
    sl = (slice(None), slice(ys - y0, ye - y0), slice(xs - x0, xe - x0))
    a = sp["a"][sl] * op; rgb = sp["rgb"][sl] * op
    if prog is not None and sp["o"] is not None:
        m = ((prog - sp["o"][sl]) / soft).clamp(0, 1)
        if fade is not None:
            m = m * ((sp["o"][sl] - fade[0]) / fade[1]).clamp(0, 1)
        a = a * m; rgb = rgb * m
    x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - a) + rgb
    return x


def glow(x, cx, cy, rad, col, k):
    if k <= 0.004:
        return x
    x0, y0, x1, y1 = max(0, int(cx - rad)), max(0, int(cy - rad)), min(W, int(cx + rad)), min(H, int(cy + rad))
    if x1 <= x0 or y1 <= y0:
        return x
    gx = torch.arange(x0, x1, device=dev, dtype=torch.float32)[None, :]; gy = torch.arange(y0, y1, device=dev, dtype=torch.float32)[:, None]
    g = (1 - torch.sqrt((gx - cx) ** 2 + (gy - cy) ** 2) / rad).clamp(0, 1) ** 2.2 * k
    c = torch.tensor(col, device=dev, dtype=torch.float32).view(3, 1, 1) / 255
    x[:, y0:y1, x0:x1] = x[:, y0:y1, x0:x1] + c * g[None] * (1 - x[:, y0:y1, x0:x1] * 0.6)
    return x


def seg(x, p0, p1, rad, col, alpha=1.0):
    """A round-ended thread from p0 to p1."""
    x0, y0 = int(min(p0[0], p1[0]) - rad - 2), int(min(p0[1], p1[1]) - rad - 2)
    x1, y1 = int(max(p0[0], p1[0]) + rad + 3), int(max(p0[1], p1[1]) + rad + 3)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.004:
        return x
    gx = torch.arange(x0, x1, device=dev, dtype=torch.float32)[None, :]; gy = torch.arange(y0, y1, device=dev, dtype=torch.float32)[:, None]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L2 = max(dx * dx + dy * dy, 1e-6)
    u = (((gx - p0[0]) * dx + (gy - p0[1]) * dy) / L2).clamp(0, 1)
    dist = torch.sqrt((gx - p0[0] - u * dx) ** 2 + (gy - p0[1] - u * dy) ** 2)
    a = ((rad + 0.5 - dist).clamp(0, 1) * alpha)[None]
    c = torch.tensor(col, device=dev, dtype=torch.float32).view(3, 1, 1) / 255
    x[:, y0:y1, x0:x1] = x[:, y0:y1, x0:x1] * (1 - a) + c * a
    return x


# ------------------------------------------------------------------ drawing (CPU, once)
def stitches(segs, size, col, width, s=3, shadow=0.7):
    """Thread stitches: segs = [((x0, y0), (x1, y1)), ...] in sprite pixels. Each stitch is a round-ended strand with a
    dark edge and a lit core, seated on a soft shadow. The order map runs 0..len(segs), growing along every stitch."""
    w, h = size; im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    od = Image.new("F", (w * s, h * s), 1e6); o = ImageDraw.Draw(od)
    edge = tuple(int(c * 0.42) for c in col); lit = tuple(min(255, int(c * 1.06 + 12)) for c in col)

    def strand(p0, p1, wd, fill, dd=d):
        dd.line([p0, p1], fill=fill, width=wd)
        for p in (p0, p1):
            dd.ellipse([p[0] - wd / 2, p[1] - wd / 2, p[0] + wd / 2, p[1] + wd / 2], fill=fill)
    for i in range(len(segs) - 1, -1, -1):
        (ax, ay), (bx, by) = segs[i]
        for j in range(5, -1, -1):
            u0, u1 = j / 6, (j + 1) / 6
            q0 = ((ax + (bx - ax) * u0) * s, (ay + (by - ay) * u0) * s); q1 = ((ax + (bx - ax) * u1) * s, (ay + (by - ay) * u1) * s)
            strand(q0, q1, int((width + 12) * s), i + u0, o)
    for (ax, ay), (bx, by) in segs:
        p0, p1 = (ax * s, ay * s), (bx * s, by * s)
        strand(p0, p1, int((width + 2.4) * s), edge + (255,))
        strand(p0, p1, int(width * s), col + (255,))
        nx, ny = -(by - ay), (bx - ax); L = math.hypot(nx, ny) or 1; nx, ny = nx / L * width * 0.2 * s, ny / L * width * 0.2 * s
        if ny > 0:
            nx, ny = -nx, -ny
        strand((p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny), max(1, int(width * 0.3 * s)), lit + (255,))
    im = im.resize((w, h), Image.LANCZOS); od = od.resize((w, h), Image.NEAREST)
    if shadow:
        al = im.split()[3]
        sh = Image.new("L", (w, h), 0); sh.paste(al, (2, 3)); sh = sh.filter(ImageFilter.GaussianBlur(3.2)).point(lambda v: min(255, int(v * 1.5 * shadow)))
        base = Image.new("RGBA", (w, h), (4, 4, 10, 0)); base.putalpha(sh); im = Image.alpha_composite(base, im)
    return tens(im, od)


def dash_line(pts, dash, gap):
    """Cut a polyline into stitches of length dash with gaps (a running stitch / backstitch)."""
    out = []; carry = 0.0; on = True; cur = None; n = len(pts) - 1
    for k, ((ax, ay), (bx, by)) in enumerate(zip(pts[:-1], pts[1:])):
        L = math.hypot(bx - ax, by - ay); pos = 0.0
        if L < 1e-6:
            continue
        ux, uy = (bx - ax) / L, (by - ay) / L
        while pos < L:
            need = (dash if on else gap) - carry; step = min(need, L - pos)
            p = (ax + ux * pos, ay + uy * pos); q = (ax + ux * (pos + step), ay + uy * (pos + step))
            if on:
                cur = [cur[0] if cur else p, q]
            pos += step; carry += step
            if carry >= (dash if on else gap) - 1e-6:
                if on and cur:
                    out.append((cur[0], cur[1]))
                cur = None; carry = 0.0; on = not on
        corner = True
        if k + 1 < n:
            cx, cy = pts[k + 2]; L2 = math.hypot(cx - bx, cy - by) or 1
            corner = (ux * (cx - bx) + uy * (cy - by)) / L2 < 0.9
        if on and cur and corner:                        # a corner ends the stitch (the thread goes through the cloth there)
            if math.hypot(cur[1][0] - cur[0][0], cur[1][1] - cur[0][1]) > 3:
                out.append((cur[0], cur[1]))
            cur = None; carry = 0.0
    return out


HOUSE_W, HOUSE_H, PATH_L = 440, 330, 120


def house_segs(sc):
    """The house as one thread: the road arrives from the left, then walls, roof, chimney, door and window."""
    ox, oy = PATH_L + 10, 6
    lines = [[(-PATH_L, 322), (70, 322)],
             [(70, 322), (70, 160)], [(36, 162), (220, 22), (404, 162)], [(370, 160), (370, 322), (70, 322)],
             [(300, 80), (300, 36), (340, 36), (340, 110)],
             [(122, 322), (122, 212), (192, 212), (192, 322)],
             [(246, 196), (326, 196), (326, 276), (246, 276), (246, 196)], [(286, 196), (286, 276)], [(246, 236), (326, 236)]]
    segs = []
    for ln in lines:
        segs += dash_line([((px + ox) * sc, (py + oy) * sc) for px, py in ln], max(11.0, 24 * sc), max(4.5, 8 * sc))
    return segs


def house_sprite(sc):
    w, h = int((HOUSE_W + PATH_L + 20) * sc) + 8, int((HOUSE_H + 12) * sc) + 10
    segs = house_segs(sc); sp = stitches(segs, (w, h), CREAM, max(3.6, 6.4 * sc)); sp["n"] = len(segs); sp["segs"] = segs
    # the window's light: four warm panes, drawn apart so the light can be switched
    s = 3; im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ox, oy = PATH_L + 10, 6
    for (a, b, c, e) in ((250, 200, 282, 232), (290, 200, 322, 232), (250, 240, 282, 272), (290, 240, 322, 272)):
        d.rectangle([(a + ox) * sc * s, (b + oy) * sc * s, (c + ox) * sc * s, (e + oy) * sc * s], fill=(255, 208, 118, 255))
    im = im.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    sp["light"] = tens(im); sp["win"] = ((286 + ox) * sc, (236 + oy) * sc); sp["sc"] = sc
    return sp


def needle_sprite(deg, L=175):
    """A steel sewing needle, eye at the centre of the sprite, point towards deg (screen degrees, 0 = right)."""
    s = 4; size = 2 * L + 40; im = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = size * s / 2
    ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))

    def P(u, v): return (c + (u * ca - v * sa) * s, c + (u * sa + v * ca) * s)
    body = [P(-10, -3.6), P(4, -4.4), P(L * 0.55, -3.2), P(L, 0), P(L * 0.55, 3.2), P(4, 4.4), P(-10, 3.6), P(-14, 0)]
    d.polygon(body, fill=(96, 104, 120, 255))
    d.polygon([P(-9, -2.4), P(4, -3.1), P(L * 0.55, -2.1), P(L - 5, 0), P(L * 0.55, 0.3), P(4, 0.5), P(-9, 0.4)], fill=(232, 238, 248, 255))
    d.polygon([P(-8, 0.9), P(4, 1.1), P(L * 0.55, 0.9), P(L - 8, 0.4), P(L * 0.55, 2.2), P(4, 3.2), P(-8, 2.6)], fill=(150, 160, 178, 255))
    d.line([P(-7, 0), P(5, 0)], fill=(20, 22, 30, 255), width=int(1.9 * s))           # the eye
    im = im.resize((size, size), Image.LANCZOS)
    al = im.split()[3]; sh = Image.new("L", (size, size), 0); sh.paste(al, (3, 5)); sh = sh.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.8))
    base = Image.new("RGBA", (size, size), (2, 2, 8, 0)); base.putalpha(sh)
    return tens(Image.alpha_composite(base, im))


def word_sprite(font, text, col, pad=44):
    """One embroidered word: satin-stitch fill (fine diagonal strands), a darker sewn edge, a soft shadow to sit on.
    Order map = x across the word (0..1), so it can be sewn in from left to right."""
    s = 2; f = ImageFont.truetype(font.path, font.size * s); bb = f.getbbox(text); asc = f.getmetrics()[0]
    w, h = bb[2] + 2 * pad * s, asc + f.getmetrics()[1] + 2 * pad * s
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text((pad * s, pad * s), text, font=f, fill=255)
    a = np.asarray(m, np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w]
    hatch = 0.86 + 0.14 * np.sin((xx * 0.55 - yy) * (2 * math.pi / (5.0 * s)))
    inner = np.asarray(m.filter(ImageFilter.GaussianBlur(2.2 * s)), np.float32) / 255
    shade = (0.62 + 0.38 * np.clip((inner - 0.45) / 0.4, 0, 1)) * hatch
    rgb = np.clip(np.array(col, np.float32)[None, None] * shade[..., None], 0, 255)
    im = Image.fromarray(np.dstack([rgb, a[..., None] * 255]).astype(np.uint8), "RGBA").resize((w // s, h // s), Image.LANCZOS)
    w, h = im.size; al = im.split()[3]
    sh = Image.new("L", (w, h), 0); sh.paste(al, (2, 4)); sh = sh.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 1.9)))
    ring = al.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: min(255, int(v * 2.2)))
    sh = Image.fromarray(np.maximum(np.asarray(sh), (np.asarray(ring) * 0.8).astype(np.uint8)))
    base = Image.new("RGBA", (w, h), (6, 5, 12, 0)); base.putalpha(sh); im = Image.alpha_composite(base, im)
    x0, x1 = pad - 8, pad + bb[2] / s + 8
    o = np.clip((np.arange(w, dtype=np.float32) - x0) / max(1, x1 - x0), 0, 1)[None].repeat(h, 0)
    sp = tens(im, o); sp["pad"] = pad; sp["tw"] = bb[2] / s; sp["img"] = im; sp["onp"] = o
    return sp


class Layer:
    def __init__(self, song="19"):
        tm = json.load(open(os.path.join(R, "metadata", "timing", f"{song}.json"), encoding="utf-8"))
        self.rows = {r["row"]: r for r in tm["lines"] if r["status"] == "confirmed"}
        fx = json.load(open(os.path.join(R, "metadata", "specs", f"{song}-fx.json"), encoding="utf-8"))
        self.fk = ImageFont.truetype(fx["font"], KEY); self.fs = ImageFont.truetype(fx["font"], SMALL)
        dy = json.load(open(os.path.join(R, "metadata", "dynamics", f"{song}.json"), encoding="utf-8"))
        self.beats = np.array(dy["beats"]); self.beat = 60.0 / dy["bpm"] if dy["bpm"] < 110 else 0.398
        plan = json.load(open(os.path.join(R, "_derived", "check", "director", f"{song}-plan.json"), encoding="utf-8"))
        self.cuts = [s["start"] for s in plan["shots"]] + [plan["shots"][-1]["end"]]
        self.framing = {s["start"]: s["framing"] for s in plan["shots"]}
        self.pm = PM.load(song)
        self.needles = {}
        self.houses = {}
        self.build_blocks()
        self.build_roads()

    # ---------------------------------------------------------------- helpers
    def shot(self, t):
        i = int(np.searchsorted(self.cuts, t + 1e-3)) - 1; i = max(0, min(len(self.cuts) - 2, i))
        return self.cuts[i], self.cuts[i + 1]

    def needle(self, x, px, py, deg, op=1.0):
        k = int(round(deg / 6.0)) * 6
        if k not in self.needles:
            self.needles[k] = needle_sprite(k)
        sp = self.needles[k]
        return paste(x, sp, px - sp["w"] / 2, py - sp["h"] / 2, op)

    def house(self, sc):
        k = round(sc, 3)
        if k not in self.houses:
            self.houses[k] = house_sprite(sc)
        return self.houses[k]

    # ---------------------------------------------------------------- the lines
    def build_blocks(self):
        self.blocks = []
        for b in BLOCKS:
            x0, y0 = b["at"]; lines = []; y = y0; t_first = None; wrap = b.get("wrap")
            for rn, idx in b["rows"]:
                row = self.rows[rn]; ws = row["words"]; idx = list(range(len(ws))) if idx is None else idx
                groups = [idx[:wrap], idx[wrap:]] if wrap else [idx]
                for g in groups:
                    xc = x0 + (70 if (wrap and g is groups[1]) else 0); items = []
                    for i in g:
                        key = i in b["key"].get(rn, []); f = self.fk if key else self.fs
                        sp = word_sprite(f, ws[i]["w"].strip(), GOLD if key else CREAM)
                        base = y + 150                                         # one baseline for both sizes
                        items.append(dict(sp=sp, x=xc - sp["pad"], y=base - f.getmetrics()[0] - sp["pad"], t0=ws[i]["start"], t1=ws[i]["end"],
                                          key=key, row=rn, i=i, x_text=xc, base=base))
                        xc += f.getlength(ws[i]["w"].strip() + " ") + (6 if key else 0)
                        t_first = ws[i]["start"] if t_first is None else min(t_first, ws[i]["start"])
                    lines.append(items); y += 150
            t_in = max(b["shot"], t_first - 0.12)
            over = max(w["x_text"] + w["sp"]["tw"] for ln in lines for w in ln) - (W - 56)
            if over > 0:                                                       # keep the block inside the frame
                for ln in lines:
                    for w in ln:
                        w["x"] -= over; w["x_text"] -= over
            blk = dict(b, lines=lines, words=[w for ln in lines for w in ln], t_in=t_in, x_end=max(w["x_text"] + w["sp"]["tw"] for w in lines[-1]))
            if "seam" in b:                                                    # cut the word in two at a glyph boundary
                wd = next(w for w in blk["words"] if w["i"] == b["seam"]); f = self.fk; txt = self.rows[wd["row"]]["words"][wd["i"]]["w"].strip()
                cutx = int(wd["sp"]["pad"] + f.getlength(txt[:len(txt) // 2]) + 2); im = wd["sp"]["img"]
                l = im.copy(); l.paste((0, 0, 0, 0), (cutx, 0, im.size[0], im.size[1])); r = im.copy(); r.paste((0, 0, 0, 0), (0, 0, cutx, im.size[1]))
                wd["halves"] = (tens(l), tens(r)); wd["cutx"] = cutx
            self.blocks.append(blk)

    def draw_block(self, x, b, t):
        if not (b["t_in"] <= t < b["out"]):
            return x
        op = ss(0, 0.25, t - b["t_in"]) * (1 - ss(b["out"] - 0.4, b["out"], t)) if b["out"] < self.shot(b["shot"] + 0.01)[1] - 0.06 else ss(0, 0.25, t - b["t_in"])
        if b["t_in"] <= b["shot"] + 0.01:
            op = 1.0 if b["out"] >= self.shot(b["shot"] + 0.01)[1] - 0.06 else (1 - ss(b["out"] - 0.4, b["out"], t))
        front = None
        for w in b["words"]:
            pre = w["t0"] < b["shot"]                                           # sung before the cut: already sewn
            dur = max(0.22, min(0.9, (w["t1"] - w["t0"]) * 0.9)); p = 1.0 if pre else (t - w["t0"] + 0.06) / dur
            if p <= 0:
                continue
            dy = 0.0; wop = op
            if b.get("fall") == w["i"] and "fall" in b:                         # the word that says it lets go of its line
                u = max(0.0, t - (w["t1"] + 0.05)); dy = min(190.0, 250.0 * u * u + 10 * u); wop = op * (1 - 0.35 * ss(0.6, 1.4, u))
                if u > 0:                                                       # it hangs by its thread
                    x = seg(x, (w["x_text"] + 46, w["base"] - 100), (w["x_text"] + 46, w["base"] - 100 + dy), 1.6, CREAM, 0.8 * op)
            if "halves" in w:
                x = self.seam(x, b, w, t, op); continue
            x = paste(x, w["sp"], w["x"], w["y"] + dy, wop, prog=min(1.0, p) * 1.08, soft=0.08)
            if p < 1.0:
                front = (w["x_text"] + w["sp"]["tw"] * p, w["base"] - (50 if w["key"] else 32))
        if b.get("needle") and front is not None:                               # the needle that sews the first line
            x = self.needle(x, front[0] + 6, front[1], -28, op)
        if "home" in b:
            x = self.way_home(x, b, t, op)
        return x

    def seam(self, x, b, w, t, op):
        """The key word of row 28 is one piece held by four small stitches; the seam gives, stitch by stitch."""
        T0 = b["shot"]; u = ss(T0 + 0.55, b["out"] - 0.05, t); gap = 46.0 * u
        l, r = w["halves"]
        x = paste(x, l, w["x"], w["y"], op); x = paste(x, r, w["x"] + gap, w["y"] - gap * 0.16, op)
        cx = w["x"] + w["cutx"]; ys = [w["base"] - 84, w["base"] - 58, w["base"] - 32, w["base"] - 6]
        snaps = [T0 + 0.75, T0 + 0.98, T0 + 1.2, T0 + 1.42]
        for yv, ts in zip(ys, snaps):
            pl = (cx - 15, yv); pr = (cx + 15 + gap, yv - gap * 0.16)
            if t < ts:
                x = seg(x, pl, pr, 2.5, CREAM, op)
            else:                                                               # snapped: two loose ends hang
                k = min(1.0, (t - ts) / 0.25)
                x = seg(x, pl, (pl[0] + 9 - 4 * k, pl[1] + 13 * k), 2.2, CREAM, op * 0.9)
                x = seg(x, pr, (pr[0] - 9 + 4 * k, pr[1] + 13 * k), 2.2, CREAM, op * 0.9)
        return x

    def way_home(self, x, b, t, op):
        """Under the hook: the thread runs on from the last word as a road, to a small house with its light on."""
        sc = b["home"]; hs = self.house(sc); wlast = b["words"][-1]
        hx = min(b.get("xmax", W - 60) - hs["w"], b["x_end"] + 330 + 240 * sc); hy = wlast["base"] - (HOUSE_H + 6) * sc - 4 + 8
        if "house" in b:                                                        # the house has its own place in this shot
            hx, hy = b["house"]
        x0 = b["x_end"] + 26; x1 = hx + 10 * sc + 4; yb = wlast["base"] + 4; drop = hy + 328 * sc - yb
        key = ("road", id(b))
        if key not in self.houses:
            n = 60; pts = [(20 + (x1 - x0) * i / n, 40 + 16 * math.sin(i / n * math.pi * 2.0) * (1 - i / n) * (abs(drop) < 20) + drop * ss(0.08, 0.92, i / n)) for i in range(n + 1)]
            segs = dash_line(pts, 46, 26); sp = stitches(segs, (int(x1 - x0) + 40, int(80 + abs(drop))), CREAM, 5.4); sp["n"] = len(segs); self.houses[key] = sp
        rd = self.houses[key]
        ta = max(b["t_in"], wlast["t0"] - 0.2); p = ss(ta, ta + 1.1, t)
        x = paste(x, rd, x0 - 20, yb - 40, op, prog=p * (rd["n"] + 1), soft=0.6)
        hop = op * ss(b["t_in"], b["t_in"] + 0.5, t)
        x = paste(x, hs, hx, hy, hop, prog=hs["n"] + 1, soft=1.0)
        fl = 0.82 + 0.10 * math.sin(t * 2.1)
        x = paste(x, hs["light"], hx, hy, hop * fl)
        x = glow(x, hx + hs["win"][0], hy + hs["win"][1], 150 * sc + 40, GOLD, 0.30 * hop * fl)
        if 0.02 < p < 0.98:
            x = self.needle(x, x0 + (x1 - x0) * p, yb + drop * ss(0.08, 0.92, p), -6 + (35 if drop > 20 else 0) * math.sin(math.pi * p), op)
        return x

    # ---------------------------------------------------------------- the road
    def build_roads(self):
        """One running stitch that travels left to right at a steady pace (a stitch every half beat), winding; in every
        shot it takes the height where it crosses no head (the top of the room first)."""
        self.v = 440.0; self.pitch = self.v * 0.398 / 2; self.P = W + 240.0; self.A = 46.0; self.lam = 980.0
        n = int(self.P / 8)
        self.road_spr = []
        for par in (0, 1):
            pts = [(i * 8.0, 80 + self.A * math.sin(2 * math.pi * i * 8.0 / self.lam + par * math.pi)) for i in range(n + 1)]
            segs = dash_line(pts, self.pitch * 0.62, self.pitch * 0.38); sp = stitches(segs, (int(self.P) + 10, 160), CREAM, 5.4)
            sp["n"] = len(segs); sp["segs"] = segs; self.road_spr.append(sp)
        self.road_y = {}
        for (t0, t1) in ROADS:
            for c0, c1 in zip(self.cuts[:-1], self.cuts[1:]):
                if c1 <= t0 or c0 >= t1:
                    continue
                a, b = max(c0, t0) + 0.05, min(c1, t1) - 0.05; best = None
                for avoid, pad in (("people", 20), ("heads", 45)):
                    boxes = [(bx[0], bx[1] - pad, bx[2], bx[3] + pad) for bx in getattr(self.pm, avoid)(a, b)]
                    for yc in range(130, 320, 20):                  # only the top of the room: lower down it would cross hands and instruments
                        if not any(yc + self.A + 14 > bx[1] and yc - self.A - 14 < bx[3] for bx in boxes):
                            best = yc; break
                    if best:
                        break
                self.road_y[c0] = best

    def draw_road(self, x, t):
        for (t0, t1) in ROADS:
            if not (t0 <= t < t1 + 1.2):
                continue
            c0, _ = self.shot(t); yc = self.road_y.get(c0); fr = self.framing.get(c0, "")
            if yc is None or "keysV" in fr or "PORTRAIT" in fr:
                continue
            pill = (x[:, :, :320].clone(), x[:, :, 2240:].clone()) if ("43" in fr or "4:3" in fr) else None
            s = self.v * (min(t, t1) - t0); L = int(s // self.P); out = 1 - ss(t1, t1 + 1.0, t)
            for k in (L - 1, L):
                if k < 0:
                    continue
                sp = self.road_spr[k % 2]; head = (s - k * self.P)
                # order of a stitch ~ x / pitch; reveal up to the head, let the far end fade
                hp = self.stitch_at(sp, head)
                fd = self.stitch_at(sp, head - 1500.0)
                x = paste(x, sp, -120, yc - 80, out, prog=hp, soft=0.5, fade=(fd, 7.0))
            head = s - L * self.P; sp = self.road_spr[L % 2]
            hx = head - 120; ph = 2 * math.pi * head / self.lam + (L % 2) * math.pi
            hy = yc + self.A * math.sin(ph); slope = self.A * 2 * math.pi / self.lam * math.cos(ph)
            if t < t1:
                x = self.needle(x, hx + 4, hy, math.degrees(math.atan(slope)), out)
            if pill is not None:                                                # a 4:3 shot: nothing on the black sides
                x[:, :, :320] = pill[0]; x[:, :, 2240:] = pill[1]
        return x

    def stitch_at(self, sp, xpos):
        """Order value (stitch index + fraction) of the road at sprite x = xpos."""
        return xpos / self.pitch if xpos > 0 else xpos / self.pitch

    # ---------------------------------------------------------------- the house at the end
    def draw_home(self, x, t):
        if t < BUILD_T0:
            return x
        c0, _ = self.shot(t); key = min(HOUSE_AT, key=lambda k: abs(k - c0)); hx, hy, sc = HOUSE_AT[key]
        hs = self.house(sc); n = hs["n"]
        p = min(1.0, (t - BUILD_T0) / (BUILD_T1 - BUILD_T0)); prog = p * (n + 0.5)
        x = paste(x, hs, hx, hy, 1.0, prog=prog, soft=0.25)
        if p < 1.0:                                                             # the needle at the stitch being sewn
            i = min(n - 1, int(prog)); fr = min(1.0, prog - i); (ax, ay), (bx, by) = hs["segs"][i]
            x = self.needle(x, hx + ax + (bx - ax) * fr, hy + ay + (by - ay) * fr, math.degrees(math.atan2(by - ay, bx - ax)), 1.0)
        if t >= LIGHT_T:                                                        # the light is on: someone waited up
            u = t - LIGHT_T; on = min(1.0, u / 0.12) * (0.72 + 0.28 * ss(PEAK_T - 0.4, PEAK_T + 0.5, t))
            on *= 1 + 0.25 * math.exp(-u / 0.25)                                # the switch's first flash
            x = paste(x, hs["light"], hx, hy, min(1.0, on))
            wx, wy = hx + hs["win"][0], hy + hs["win"][1]
            x = glow(x, wx, wy, (150 + 190 * ss(PEAK_T - 0.4, PEAK_T + 1.2, t)) * sc, GOLD, 0.42 * on)
        return x

    def apply(self, x, t):
        x = self.draw_road(x, t)
        for b in self.blocks:
            x = self.draw_block(x, b, t)
        x = self.draw_home(x, t)
        return x
