"""08 Fallen Angel: "Her name in lights" (own layer, 2026-12-01).
Everything drawn here is a sign made of marquee bulbs, the one warm light in the venue's blue room: a bus, a suitcase,
a TV set, a coin, casino dice, a stretch limousine, a halo, and the title as a bulb sign that loses bulbs every time the
chorus comes back, breaks on the last title line and lies dark on the floor in the tag. A bus arrives again at the end.
Words: only rows of metadata/lyricist/08.json with a pin (the band leader's reviewed timing), word times from
metadata/lyrics_fix/08.json; rows without real word times are shown whole. Lyric text is never written in this file:
rows and word positions only.
API: L = Layer("08"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda)."""
import json, math, os, re, random
import numpy as np, torch, torch.nn.functional as F
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

dev = "cuda"
R = r"$VIBECUT_SHOW_ROOT"
FONT = R + r"\fonts\08\Limelight-Regular.ttf"
W, H = 2560, 1440
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
AMB_C, AMB_G = (1.0, 0.94, 0.78), (1.0, 0.60, 0.20)          # a warm bulb: core, bloom
BLU_C, BLU_G = (0.90, 0.96, 1.0), (0.42, 0.66, 1.0)           # the TV at home
HAL_C, HAL_G = (1.0, 1.0, 0.92), (1.0, 0.92, 0.62)            # halo
RED_C, RED_G = (1.0, 0.55, 0.45), (1.0, 0.16, 0.10)           # the fall
WHT_C, WHT_G = (1.0, 1.0, 1.0), (0.95, 0.95, 1.0)
SOCK = (0.20, 0.17, 0.15)                                      # a bulb that is off
CLS = {None: ((255, 250, 236), (255, 224, 170), (255, 150, 50)), "marq": ((255, 255, 255), (255, 196, 90), (255, 130, 30)),
       "home": ((236, 244, 255), (150, 190, 240), (100, 150, 255)), "halo": ((255, 255, 255), (255, 238, 186), (255, 240, 200)),
       "fall": ((255, 170, 150), (222, 36, 28), (255, 40, 24))}
UNLIT = (104, 92, 80)
PAD = 60


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def font(size):
    return ImageFont.truetype(FONT, int(size))


def gk(sigma):
    r = max(1, int(sigma * 3)); a = torch.arange(-r, r + 1, device=dev, dtype=torch.float32); k = torch.exp(-a * a / (2 * sigma * sigma)); return k / k.sum()


def blur(x, sigma):                                            # x [C, h, w]
    k = gk(sigma); c = x.shape[0]; r = k.numel() // 2
    x = F.conv2d(x[None], k.view(1, 1, 1, -1).repeat(c, 1, 1, 1), padding=(0, r), groups=c)
    return F.conv2d(x, k.view(1, 1, -1, 1).repeat(c, 1, 1, 1), padding=(r, 0), groups=c)[0]


def along(pts, pitch, closed=False):
    """Evenly spaced points along a polyline."""
    P = [np.array(p, np.float32) for p in pts]
    if closed: P.append(P[0])
    seg = [np.linalg.norm(b - a) for a, b in zip(P, P[1:])]; L = sum(seg)
    n = max(2, int(round(L / pitch))); out = []
    for k in range(n if closed else n + 1):
        d = L * k / n; i = 0
        while i < len(seg) - 1 and d > seg[i]:
            d -= seg[i]; i += 1
        out.append(tuple(P[i] + (P[i + 1] - P[i]) * (d / max(seg[i], 1e-6))))
    return out


def rrect(x0, y0, x1, y1, r, n=7):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def circle(cx, cy, r, n=40, rx=None):
    return [(cx + (rx or r) * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


class Sign:
    """A sign made of lamps: round bulbs and free shapes (tubes, glass). Every lamp has its own brightness per frame."""

    def __init__(self, w, h):
        self.w, self.h = (int(w) + 3) // 4 * 4, (int(h) + 3) // 4 * 4
        self.lab = np.zeros((self.h, self.w), np.int64); self.cov = np.zeros((self.h, self.w), np.float32)
        self.colc, self.colg, self.grp, self.xy = [(0, 0, 0)], [(0, 0, 0)], [], []
        self.back = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0)); self.rs = []

    @property
    def n(self):
        return len(self.grp)

    def bulb(self, x, y, r, c=AMB_C, g=AMB_G, grp=0):
        w, h = self.w, self.h
        x0, x1, y0, y1 = max(0, int(x - r - 2)), min(w, int(x + r + 3)), max(0, int(y - r - 2)), min(h, int(y + r + 3))
        if x1 <= x0 or y1 <= y0: return
        yy, xx = np.mgrid[y0:y1, x0:x1]; a = np.clip(r + 0.5 - np.hypot(xx - x, yy - y), 0, 1).astype(np.float32)
        m = a > self.cov[y0:y1, x0:x1]; self.cov[y0:y1, x0:x1][m] = a[m]; self.lab[y0:y1, x0:x1][m] = self.n + 1
        self.colc.append(c); self.colg.append(g); self.grp.append(grp); self.xy.append((x, y)); self.rs.append(r)

    def bulbs(self, pts, r, **k):
        for x, y in pts: self.bulb(x, y, r, **k)

    def shape(self, mask, c=AMB_C, g=AMB_G, grp=0, k=1.0):
        """A free-form lamp (a neon tube, a lit pane): mask = L image of the canvas."""
        a = np.asarray(mask, np.float32) / 255 * k; m = a > self.cov
        self.cov[m] = a[m]; self.lab[m] = self.n + 1
        ys, xs = np.nonzero(a > 0.3)
        self.colc.append(c); self.colg.append(g); self.grp.append(grp); self.xy.append((float(xs.mean()) if len(xs) else 0, float(ys.mean()) if len(ys) else 0))

    def tube(self, pts, width, closed=False, **k):
        m = Image.new("L", (self.w * 2, self.h * 2), 0); d = ImageDraw.Draw(m); q = [(x * 2, y * 2) for x, y in pts]
        d.line(q + ([q[0]] if closed else []), fill=255, width=int(width * 2), joint="curve")
        self.shape(m.resize((self.w, self.h), Image.LANCZOS), **k)

    def plate(self, pts, fill, outline=None, width=3):
        m = Image.new("RGBA", (self.w * 2, self.h * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(m); q = [(x * 2, y * 2) for x, y in pts]
        d.polygon(q, fill=fill)
        if outline: d.line(q + [q[0]], fill=outline, width=width * 2, joint="curve")
        self.back.alpha_composite(m.resize((self.w, self.h), Image.LANCZOS))

    def done(self, gain=1.0):
        r = float(np.mean(self.rs)) if self.rs else 7.0
        seat = Image.fromarray((np.clip(self.cov, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * 1.4)).point(lambda v: min(255, int(v * 1.5)))
        b = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0)); b.putalpha(seat.point(lambda v: int(v * 0.7))); b.alpha_composite(self.back)
        a = torch.from_numpy(np.asarray(b, np.float32) / 255).to(dev).permute(2, 0, 1)
        self.ba = a[3:4]; self.bp = a[:3] * a[3:4]
        self.tlab = torch.from_numpy(self.lab).to(dev); self.tcov = torch.from_numpy(self.cov).to(dev)
        cc = torch.tensor(self.colc, device=dev, dtype=torch.float32); cg = torch.tensor(self.colg, device=dev, dtype=torch.float32)
        self.cimg = cc[self.tlab].permute(2, 0, 1).contiguous(); self.gimg = cg[self.tlab].permute(2, 0, 1).contiguous()
        self.sock = torch.tensor(SOCK, device=dev).view(3, 1, 1); self.r = r; self.gain = gain
        self.g = torch.tensor(self.grp, device=dev); self.pxy = torch.tensor(self.xy, device=dev, dtype=torch.float32)
        self.rnd = torch.rand(self.n, device=dev, generator=torch.Generator(device=dev).manual_seed(8 + self.n))
        del self.lab, self.cov
        return self

    def render(self, b, tint=None, tk=0.0):
        """b: brightness per lamp (tensor [n] or a float). Returns (premultiplied rgb, alpha, additive glow)."""
        if not torch.is_tensor(b): b = torch.full((self.n,), float(b), device=dev)
        l = torch.cat([b.new_zeros(1), b.clamp(0, 1.3)])[self.tlab]
        ci, gi = self.cimg, self.gimg
        if tint is not None and tk > 0:
            ci = ci + (torch.tensor(tint[0], device=dev).view(3, 1, 1) - ci) * tk; gi = gi + (torch.tensor(tint[1], device=dev).view(3, 1, 1) - gi) * tk
        lc = l.clamp(0, 1); col = self.sock * (1 - lc) + ci * lc
        p = self.bp * (1 - self.tcov) + col * self.tcov; a = self.ba * (1 - self.tcov) + self.tcov
        q = F.avg_pool2d((gi * (l * self.tcov))[None], 4)[0]
        g = 1.1 * blur(q, self.r / 4 + 0.7) + 0.9 * blur(q, self.r * 0.9 + 1.0)
        g = F.interpolate(g[None], size=(self.h, self.w), mode="bilinear", align_corners=False)[0] * self.gain
        return p, a, g


def put(x, lay, cx, cy, alpha=1.0, scale=1.0, rot=0.0, sx=1.0):
    """Composite a layer (premult rgb, alpha, glow or None) centred on (cx, cy); rot in degrees, clockwise on screen."""
    if alpha <= 0.004: return x
    p, a, g = lay
    if scale != 1.0 or rot != 0.0 or sx != 1.0:
        src = torch.cat([p, a] + ([g] if g is not None else []), 0)[None]; _, _, h, w = src.shape
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); kx, ky = scale * max(sx, 0.02), scale
        ow = int(abs(c) * w * kx + abs(s) * h * ky) + 2; oh = int(abs(s) * w * kx + abs(c) * h * ky) + 2
        th = torch.tensor([[c * ow / (w * kx), s * oh / (w * kx), 0.0], [-s * ow / (h * ky), c * oh / (h * ky), 0.0]], device=dev)
        src = F.grid_sample(src, F.affine_grid(th[None], (1, src.shape[1], oh, ow), align_corners=False), mode="bilinear", padding_mode="zeros", align_corners=False)[0]
        p, a, g = src[:3], src[3:4], (src[4:7] if g is not None else None)
    _, h, w = a.shape; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xe <= xs or ye <= ys: return x
    sl = (slice(None), slice(ys - y0, ye - y0), slice(xs - x0, xe - x0)); v = x[:, ys:ye, xs:xe]
    v = v * (1 - a[sl] * alpha) + p[sl] * alpha
    if g is not None:
        v = 1 - (1 - v) * (1 - (g[sl] * alpha).clamp(0, 1))
    x[:, ys:ye, xs:xe] = v
    return x


def flick(d):
    """A bulb catching: on, sputter, on."""
    if d < 0: return 0.0
    fr = int(d * 30 + 1e-6); return 0.6 if fr == 0 else 0.15 if fr == 1 else 1.0


# ------------------------------------------------------------------ painted lettering (the lines)
def word_img(text, size, cls, lit):
    f = font(size); bb = f.getbbox(text); w, h = bb[2] - bb[0], int(size * 1.0); P = 44
    m = Image.new("L", (w + 2 * P, h + 2 * P), 0); asc = f.getmetrics()[0]
    ImageDraw.Draw(m).text((P - bb[0], P + int(size * 0.90) - asc), text, font=f, fill=255)
    out = Image.new("RGBA", m.size, (0, 0, 0, 0)); sh = Image.new("RGBA", m.size, (0, 0, 0, 0))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.10)).point(lambda v: min(255, int(v * 1.6)))); out.alpha_composite(sh)
    top, bot, glow = CLS[cls]
    if lit:
        for rad, al in ((size * 0.24, 0.55), (size * 0.07, 0.8)):
            gl = Image.new("RGBA", m.size, glow + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(rad)).point(lambda v, al=al: min(255, int(v * al * 1.6)))); out.alpha_composite(gl)
        col = np.linspace(0, 1, m.size[1])[:, None, None] * (np.array(bot) - np.array(top)) + np.array(top)
        arr = np.concatenate([np.repeat(col, m.size[0], 1), np.asarray(m, np.float32)[..., None]], 2).astype(np.uint8)
        out.alpha_composite(Image.fromarray(arr, "RGBA"))
    else:
        fl = Image.new("RGBA", m.size, UNLIT + (0,)); fl.putalpha(m.point(lambda v: int(v * 0.72))); out.alpha_composite(fl)
    a = torch.from_numpy(np.asarray(out, np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3] * a[3:4], a[3:4], None


# ------------------------------------------------------------------ bulb lettering (the signs)
def letter_pts(ch, f, p):
    bb = f.getbbox(ch); w, h = bb[2] - bb[0], bb[3] - bb[1]; pad = 8
    m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0); ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), ch, font=f, fill=255)
    a = np.asarray(m); dt = cv2.distanceTransform((a > 127).astype(np.uint8), cv2.DIST_L2, 5); best = None
    for oy in np.arange(0, p, p / 8):
        for ox in np.arange(0, p, p / 8):
            pts = [(x, y) for y in np.arange(oy, a.shape[0], p) for x in np.arange(ox, a.shape[1], p) if dt[int(y), int(x)] >= 0.47 * p]
            sc = sum(min(dt[int(y), int(x)], p) for x, y in pts)
            if best is None or sc > best[0]: best = (sc, pts)
    return [(x - pad + bb[0], y - pad + bb[1]) for x, y in best[1]]


def bulb_word(text, size, face=((0.92, 0.16, 0.12), (1.0, 0.12, 0.08)), edge=(250, 190, 110), c=AMB_C, g=AMB_G, gain=1.0):
    """A word as channel letters: painted face, thin edge, the thick strokes filled with bulbs (grp = letter index)."""
    f = font(size); bb = f.getbbox(text); p = size * 0.074
    S = Sign(bb[2] - bb[0] + 2 * PAD, bb[3] - bb[1] + 2 * PAD); ox, oy = PAD - bb[0], PAD - bb[1]
    m = Image.new("L", (S.w, S.h), 0); ImageDraw.Draw(m).text((ox, oy), text, font=f, fill=255)
    fc = Image.new("RGBA", (S.w, S.h), edge + (0,)); fc.putalpha(m); S.back.alpha_composite(fc)
    for j, ch in enumerate(text):
        x0 = ox + f.getlength(text[:j])
        for x, y in letter_pts(ch, f, p): S.bulb(x0 + x, oy + y, p * 0.40, c=c, g=g, grp=j)
    S.nb = S.n
    for j, ch in enumerate(text):                                # the face of each letter is a lamp too (lights with its bulbs)
        lm = Image.new("L", (S.w, S.h), 0); ImageDraw.Draw(lm).text((ox + f.getlength(text[:j]), oy), ch, font=f, fill=255)
        S.shape(lm.filter(ImageFilter.MinFilter(5)), c=face[0], g=face[1], grp=j, k=0.9)
    S.nl = len(text)
    return S.done(gain)


# ------------------------------------------------------------------ the drawn signs
def make_bus(mirror=False):
    S = Sign(700, 330); X = (lambda x: 700 - x) if mirror else (lambda x: x); T = lambda pts: [(X(x), y) for x, y in pts]
    body = rrect(60, 70, 640, 230, 44)
    S.plate(T(body), (10, 12, 30, 190))
    S.bulbs(T(along(body, 27, True)), 7.5)
    for k in range(6):                                           # the windows: the light inside
        S.plate(T(rrect(100 + k * 80, 98, 160 + k * 80, 150, 12)), (0, 0, 0, 0))
        m = Image.new("L", (S.w, S.h), 0); ImageDraw.Draw(m).rounded_rectangle([min(X(100 + k * 80), X(160 + k * 80)), 98, max(X(100 + k * 80), X(160 + k * 80)), 150], 12, fill=255)
        S.shape(m, c=(1.0, 0.93, 0.74), g=(1.0, 0.72, 0.36), grp=1, k=0.9)
    S.tube(T([(86, 178), (614, 178)]), 5, grp=2)                  # the stripe
    for wx in (185, 515):                                         # wheels
        S.plate(T(circle(wx, 236, 46)), (8, 8, 14, 235)); S.bulbs(T(circle(wx, 236, 34, 10)), 6.5, grp=3 if wx == 185 else 4); S.bulb(X(wx), 236, 8, grp=2)
    S.bulb(X(632), 196, 12, c=WHT_C, g=WHT_G, grp=5)             # headlight
    S.bulb(X(70), 196, 8, c=RED_C, g=RED_G, grp=6)               # tail light
    return S.done()


def make_suitcase():
    S = Sign(460, 420); body = rrect(70, 140, 390, 350, 30)
    S.plate(body, (52, 28, 14, 225)); S.bulbs(along(body, 26, True), 7.5)
    S.tube([(170, 140), (176, 96), (200, 78), (260, 78), (284, 96), (290, 140)], 9, grp=1)          # the handle
    for sx_ in (140, 320):
        S.tube([(sx_, 152), (sx_, 338)], 6, grp=2)                # straps
    for cx_, cy_ in ((92, 162), (368, 162), (92, 328), (368, 328)):
        S.bulb(cx_, cy_, 10, c=HAL_C, g=HAL_G, grp=3)             # corner caps
    return S.done()


def make_tv():
    """The TV stands on the stage (band leader 2026-12-01): a set with depth, seen a little from above and from its left
    (the camera is left of it and above the riser), so the cabinet shows a sliver of its top and left side."""
    S = Sign(520, 500); cab = rrect(70, 170, 450, 430, 34)
    for k in range(10):                                           # the cabinet's top and left side, receding up-left
        S.plate([(x - 0.8 * k, y - 0.9 * k) for x, y in cab], (64, 40, 24, 235))
    S.plate(cab, (40, 24, 14, 235))
    gm = Image.new("L", (S.w * 2, S.h * 2), 0); ImageDraw.Draw(gm).polygon([(x * 2, y * 2) for x, y in cab], fill=255)
    ramp = Image.fromarray(np.repeat(np.clip((np.arange(S.h * 2) / 2 - 170) / 260, 0, 1)[:, None] * 110, S.w * 2, 1).astype(np.uint8))
    sh = Image.new("RGBA", gm.size, (0, 0, 0, 0)); sh.putalpha(ImageChops.multiply(gm, ramp))                     # darker toward the floor
    S.back.alpha_composite(sh.resize((S.w, S.h), Image.LANCZOS))
    S.bulbs(along(cab, 26, True), 7.5)
    m = Image.new("L", (S.w, S.h), 0); ImageDraw.Draw(m).rounded_rectangle([104, 200, 340, 400], 44, fill=255)
    S.shape(m, c=BLU_C, g=BLU_G, grp=1)                           # the screen
    S.bulb(396, 240, 13, grp=2); S.bulb(396, 296, 13, grp=2)      # knobs
    for k in range(4):
        S.tube([(374, 346 + k * 14), (420, 346 + k * 14)], 4, grp=3)
    S.tube([(260, 170), (150, 62)], 5, grp=3); S.tube([(260, 170), (372, 62)], 5, grp=3)             # rabbit ears
    S.bulb(150, 62, 10, grp=2); S.bulb(372, 62, 10, grp=2)
    S.tube([(130, 430), (112, 462)], 7, grp=3); S.tube([(390, 430), (408, 462)], 7, grp=3)
    return S.done(1.15)


def make_coin(ch):
    S = Sign(380, 380); c = 190
    S.plate(circle(c, c, 150, 60), (60, 36, 8, 235))
    S.bulbs(circle(c, c, 134, 34), 7.5); S.tube(circle(c, c, 106, 60), 5, closed=True, grp=1)
    f = font(170); bb = f.getbbox(ch); m = Image.new("L", (S.w, S.h), 0)
    ImageDraw.Draw(m).text((c - (bb[0] + bb[2]) / 2, c - (bb[1] + bb[3]) / 2), ch, font=f, fill=255); S.shape(m, c=HAL_C, g=AMB_G, grp=2)
    return S.done()


PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
        5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}


# faces of a real die (opposite faces add to 7): normal, the two edge directions, value
FACES = [((0, 1, 0), (1, 0, 0), (0, 0, 1), 1), ((0, -1, 0), (1, 0, 0), (0, 0, -1), 6), ((1, 0, 0), (0, 1, 0), (0, 0, 1), 2),
         ((-1, 0, 0), (0, 1, 0), (0, 0, -1), 5), ((0, 0, 1), (1, 0, 0), (0, 1, 0), 3), ((0, 0, -1), (1, 0, 0), (0, -1, 0), 4)]


def rot3(axis, ang):
    a = np.array(axis, float); a /= np.linalg.norm(a); c, s = math.cos(ang), math.sin(ang); x, y, z = a
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def die_img(R, half=78, size=440, shadow=1.0, lift=0.0):
    """A casino die (sharp-edged translucent red acrylic, white pips) seen from above at 38 degrees. R = its 3D rotation."""
    SS = 3; S = size * SS; img = Image.new("RGBA", (S, S), (0, 0, 0, 0)); c = S / 2; V = rot3((1, 0, 0), math.radians(38)) @ R; h = half * SS
    P = lambda p: (c + p[0] * h, c - p[1] * h)
    if shadow > 0:                                               # contact shadow on the felt it does not have: soft, below
        sh = Image.new("L", (S, S), 0); ImageDraw.Draw(sh).ellipse([c - h * 1.5, c + h * (0.75 + lift) , c + h * 1.5, c + h * (1.65 + lift)], fill=int(150 * shadow))
        img.putalpha(sh.filter(ImageFilter.GaussianBlur(h * 0.28)))
    light = np.array([-0.35, 0.8, 0.5]); light /= np.linalg.norm(light); d = ImageDraw.Draw(img)
    vis = [(f, V @ np.array(f[0], float)) for f in FACES]; vis = sorted([(f, n) for f, n in vis if n[2] > 0.02], key=lambda q: q[1][2])
    for (nrm, ua, va, val), n in vis:
        o, u, v = V @ np.array(nrm, float), V @ np.array(ua, float), V @ np.array(va, float)
        quad = [P(o + a * u + b * v) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        k = 0.42 + 0.58 * max(0.0, float(n @ light)); col = (int(214 * k + 16), int(22 * k + 4), int(40 * k + 8), 236)
        d.polygon(quad, fill=col)
        lay = Image.new("RGBA", (S, S), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)                    # the glow of light inside acrylic: brighter toward one corner
        ld.polygon([P(o + a * u + b * v) for a, b in ((-0.92, -0.92), (0.1, -0.92), (-0.92, 0.1))], fill=(255, 120, 130, int(70 * k)))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(h * 0.16))); d = ImageDraw.Draw(img)
        d.line(quad + [quad[0]], fill=(255, 150, 150, int(120 + 110 * k)), width=max(2, SS), joint="curve")            # polished sharp edges catch the light
        for px, py in PIPS[val]:
            ctr = o + px * 0.5 * u + py * 0.5 * v; e = [P(ctr + 0.17 * (math.cos(t) * u + math.sin(t) * v)) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
            g = int(205 + 50 * k); d.polygon(e, fill=(g, g, g, 255))
    return img.resize((size, size), Image.LANCZOS)


def tumble(k, n=22):
    """n frames of one throw: die k tumbles and settles with the 1 on top."""
    yaw = math.radians(-24 if k == 0 else 31); axis = (1, 0.15, 0.5) if k == 0 else (0.9, -0.2, -0.6); turns = 2.5 if k == 0 else 3.0; out = []
    for i in range(n):
        u = i / (n - 1); th = 2 * math.pi * turns * (1 - u) ** 1.7
        a = torch.from_numpy(np.asarray(die_img(rot3(axis, th) @ rot3((0, 1, 0), yaw), shadow=min(1.0, 0.25 + u), lift=0.5 * (1 - u)), np.float32) / 255).to(dev).permute(2, 0, 1)
        out.append((a[:3] * a[3:4], a[3:4], None))
    return out


def make_halo():
    S = Sign(360, 190); S.bulbs(circle(180, 95, 34, 22, rx=118), 7, c=HAL_C, g=HAL_G)
    return S.done(1.1)


def make_limo(L):
    """A stretch limousine, nose to the left; L = body length."""
    S = Sign(L + 140, 300); x0 = 70; x1 = x0 + L; cab0, cab1 = x0 + 170, x1 - 110
    body = [(x0, 205), (x0, 160), (x0 + 14, 140), (cab0 - 50, 128), (cab0, 84), (cab1 - 30, 84), (cab1, 128), (x1 - 8, 132), (x1, 150), (x1, 205)]
    S.plate(body, (8, 8, 16, 240)); S.bulbs(along(body, 25, True), 7)
    n = max(1, int((cab1 - cab0 - 30) // 78)); wd = (cab1 - cab0 - 30) / n
    for k in range(n):
        m = Image.new("L", (S.w, S.h), 0); ImageDraw.Draw(m).rounded_rectangle([cab0 + 8 + k * wd, 96, cab0 + k * wd + wd - 4, 126], 8, fill=255)
        S.shape(m, c=(1.0, 0.86, 0.9), g=(1.0, 0.3, 0.6), grp=1, k=0.9)          # party light behind tinted glass
    for wx in (x0 + 95, x1 - 105):
        S.plate(circle(wx, 208, 44), (8, 8, 14, 240)); S.bulbs(circle(wx, 208, 32, 10), 6, grp=3); S.bulb(wx, 208, 8, grp=2)
    S.bulb(x0 + 4, 172, 11, c=WHT_C, g=WHT_G, grp=5); S.bulb(x1 - 4, 170, 8, c=RED_C, g=RED_G, grp=6)
    return S.done()


def make_strip(n, pitch=30, r=7, sag=0.0):
    S = Sign(n * pitch + 2 * PAD, 2 * PAD + 20 + sag)
    pts = [(PAD + pitch / 2 + k * pitch, PAD + 10 + sag * (1 - (2 * k / (n - 1) - 1) ** 2)) for k in range(n)]
    if sag:
        m = Image.new("RGBA", (S.w, S.h), (0, 0, 0, 0)); ImageDraw.Draw(m).line([(x, y - 9) for x, y in pts], fill=(20, 16, 14, 230), width=3); S.back.alpha_composite(m)
    S.bulbs(pts, r)
    return S.done()


def make_frame():
    """The title sign's board: a dark plate in a border of chasing bulbs, and the small word above the title (grp 1)."""
    S = Sign(1040, 660); fr = rrect(34, 34, 1006, 626, 44)
    S.plate(fr, (14, 8, 24, 205), (120, 70, 30, 255), 3); S.bulbs(along(rrect(40, 40, 1000, 620, 40), 35, True), 9)
    return S


# ------------------------------------------------------------------ what is shown (rows of metadata/lyricist/08.json)
# text rows: w = (first, last+1) shown words; pos = centre; cls/fx by word index in the row
TEXT = {
    0: dict(pos=(440, 320), size=92, maxw=760, off=31.30),
    1: dict(pos=(440, 320), size=92, maxw=760, on=31.31),
    2: dict(pos=(435, 520), size=88, maxw=760, cls={2: "home", 3: "home"}, fx={2: "shrink"}),
    3: dict(pos=(2125, 400), size=88, maxw=760),
    4: dict(pos=(800, 215), size=80, maxw=1450, fx={5: "sputter", 7: "out"}),
    5: dict(pos=(1900, 215), size=84, maxw=1300, cls={2: "home", 3: "home", 4: "home"}),
    6: dict(pos=(435, 640), size=84, maxw=760, on=49.85, brk=[0, 3, 5, 7], fx={}),   # band leader 2026-12-01: do not stretch this word here (it suited another song, not this one)
    9: dict(pos=(2125, 560), size=96, maxw=760, fx={4: "drop"}),
    10: dict(pos=(1760, 200), size=78, maxw=1560),
    11: dict(w=(1, 9), pos=(2125, 300), size=80, maxw=760, on=64.4, off=68.9, cls={5: "fall", 8: "fall"}, fx={8: "drop"}),
    13: dict(pos=(430, 410), size=80, maxw=740, on=72.51, cls={0: "fall", 5: "fall"}),
    15: dict(w=(3, 9), pos=(1930, 200), size=72, maxw=1250, on=80.6),
    16: dict(pos=(450, 660), size=88, maxw=800, cls={6: "marq", 7: "marq"}),
    19: dict(pos=(435, 560), size=88, maxw=760, cls={3: "home"}, fx={4: "slip", 5: "slip"}),
    23: dict(pos=(435, 600), size=84, maxw=760, on=108.13, off=111.37, cls={2: "home", 4: "marq", 6: "marq"}),
    24: dict(pos=(1820, 180), size=76, maxw=1350, cls={9: "fall"}, fx={6: "teeter", 9: "fall"}),
    25: dict(groups=[([0, 1], 2200, 600, 54), ([2], 2200, 470, 104), ([3], 2200, 668, 54), ([4], 2200, 790, 104)], cls={2: "halo", 4: "fall"}, fx={2: "rise", 4: "sink"}),
    26: dict(w=(0, 7), pos=(2125, 600), size=84, maxw=760, off=122.72, clsall="home"),
    28: dict(pos=(420, 400), size=80, maxw=720, cls={0: "fall", 5: "fall"}),
    30: dict(w=(3, 9), pos=(790, 135), size=70, maxw=1300),      # the phone shot (4:3 with black sides): the clear band above the heads
    32: dict(pos=(1850, 230), size=90, maxw=1300, outall=True, cls={3: "fall", 4: "fall"}),
    34: dict(pos=(400, 480), size=70, maxw=600, brk=[0, 3, 5], fx={2: "out"}),
    38: dict(w=(3, 9), pos=(720, 150), size=70, maxw=1300),
    42: dict(w=(3, 9), pos=(260, 480), size=70, maxw=440, on=211.74),
    46: dict(w=(0, 3), pos=(520, 220), size=110, maxw=900, on=224.71, off=227.94, clsall="fall"),
}
# the title sign: row, on, off, centre, scale, stage (how worn), how it lights
SIGNS = [dict(row=12, on=69.25, off=72.51, pos=(1075, 900), sc=0.48, st=0), dict(row=14, on=75.75, off=78.98, pos=(1180, 265), sc=0.68, st=0),
         dict(row=27, on=124.33, off=127.55, pos=(950, 330), sc=0.55, st=1), dict(row=29, on=130.77, off=134.0, pos=(1450, 360), sc=0.75, st=2),
         dict(row=35, on=189.09, off=192.32, pos=(590, 420), sc=0.62, st=3), dict(row=37, on=195.55, off=198.5, pos=(445, 560), sc=0.78, st=4, whole=True),
         dict(row=39, on=202.02, off=205.0, pos=(2150, 240), sc=0.55, st=5, whole=True), dict(row=41, on=208.5, off=211.5, pos=(760, 250), sc=0.62, st=6, whole=True),
         dict(row=43, on=214.99, off=218.0, pos=(950, 260), sc=0.60, st=7, whole=True), dict(row=45, on=221.48, off=224.71, pos=(1990, 300), sc=0.50, st=8, breaks=True),
         dict(row=None, on=236.01, off=242.49, pos=(435, 1090), sc=0.72, st=9, lying=True)]
#        dead bulbs, halo tilt, halo slip, board tilt
STAGE = [(0.0, 0, 0, 0), (0.08, -10, 0, 0), (0.14, -16, 6, 0), (0.22, -22, 10, -1.5), (0.32, -28, 16, 2), (0.42, -36, 24, -3),
         (0.52, -44, 34, 3.5), (0.62, -55, 46, -5), (0.70, -70, 60, 5), (0.95, -80, 150, -7)]
# dice: the throw starts on the word (rows 15, 30, 38, 42; row 46 has no word times: on the bar), from, the two landing spots, scale, off
DICE = [dict(row=15, frm=(1150, -140), land=((1250, 470), (1495, 494)), sc=0.95, off=83.84), dict(row=30, frm=(1560, -160), land=((1450, 150), (1650, 166)), sc=0.75, off=137.25),
        dict(row=38, frm=(-150, 290), land=((715, 300), (925, 314)), sc=0.72, off=202.02), dict(row=42, frm=(-150, 790), land=((155, 800), (368, 818)), sc=0.75, off=214.99),
        dict(t=224.76, frm=(2620, 40), land=((1960, 290), (2230, 316)), sc=1.0, off=227.94)]
DIM = (43.9, 45.9, 46.6, 0.66)                                  # row 4: the lights are weaker (dim from, full dim, the cut, level)
# row 5: the TV stands on the stage (band leader 2026-12-01: "the tv should be in stage, and the person in the dance floor
# should obstruct it"). Shot 15 (46.6-49.85) is one static GoPro2 crop, so a fixed spot: its feet on the drum riser's lit
# deck right of the hi-hat (deck top 1258-1300 here), its right leg and the cabinet's lower right behind the audience
# chair back; between the drums and the bass player, clear of the players and the sign. The audience in front (YOLO11x-seg
# person masks of the no-lyrics video, tracks reaching the frame bottom with real mass low in the frame, not the guitar
# player whose legs also reach it) and the chair back are cut out of the TV, its shadow and its light.
TV_SHOT = (46.6, 49.85)
TV_X, TV_BASE, TV_SC = 1480.0, 1284.0, 0.82                     # cabinet centre x, where its feet stand, scale
TV_Y = TV_BASE - (465 - 250) * TV_SC                            # sprite centre (its feet end at sprite y 465)
TV_SEG = R + r"\_derived\people_seg\ReviewCine-nolyrics\08-Fallen Angel-shot15.npz"
TV_SEG_SAM = TV_SEG[:-4] + "-sam.npz"
CHAIR = [(1466, 1219), (1560, 1218), (1700, 1215), (1780, 1212), (1780, 1440), (1446, 1440), (1452, 1335), (1460, 1280), (1464, 1240)]


class Layer:
    def __init__(self, song="08"):
        L = json.load(open(R + rf"\metadata\lyricist\{song}.json", encoding="utf-8")); FX = json.load(open(R + rf"\metadata\lyrics_fix\{song}.json", encoding="utf-8"))["lines"]
        plan = json.load(open(R + rf"\_derived\check\director\{song}-plan.json", encoding="utf-8")); self.cuts = [s["start"] for s in plan["shots"]] + [plan["shots"][-1]["end"]]
        self.rows = {}
        for i, e in enumerate(L):                                # the reviewed pins + a time for every word
            if e.get("show") == "none" or not e.get("pin") or not e.get("words"): continue
            t0, te = e["pin"]; cand = [l for l in FX if abs(l["start"] - t0) < 0.08]; fw = max(cand, key=lambda l: len(l["words"]))["words"] if cand else []
            ws, k = [], 0
            for w in e["words"]:
                hit = next((j for j in range(k, len(fw)) if norm(fw[j]["w"]) == norm(w)), None)
                if hit is None: ws.append(dict(w=w.strip(",?"), t0=None, t1=None))
                else: ws.append(dict(w=w.strip(",?"), t0=fw[hit]["start"], t1=fw[hit]["end"])); k = hit + 1
            spread = sum(1 for w in ws if w["t0"] is None) > len(ws) / 2
            for j, w in enumerate(ws):
                if w["t0"] is None:
                    a = next((ws[q]["t1"] for q in range(j - 1, -1, -1) if ws[q]["t1"] is not None), t0); b = next((ws[q]["t0"] for q in range(j + 1, len(ws)) if ws[q]["t0"] is not None), te)
                    w["t0"], w["t1"] = a + 0.02, max(a + 0.1, b - 0.02)
            self.rows[i] = dict(t0=t0, te=te, words=ws, spread=spread)
        self.cache = {}; self.texts = []
        for i, sp in TEXT.items():
            self.texts.append(self.layout(i, sp))
        # the signs
        self.bus, self.bus2 = make_bus(), make_bus(); self.suitcase = make_suitcase(); self.tv = make_tv(); self._tv_room()
        self.coin = {"H": make_coin("H"), "T": make_coin("T")}; self.die = [tumble(0), tumble(1)]; self.halo = make_halo()
        self.limo = [make_limo(L_) for L_ in range(560, 921, 45)]; self.lane = make_strip(24, 30, 7); self.string = make_strip(26, 52, 11, sag=34)
        fr = make_frame(); mrow = self.rows[14]["words"]; mi = next(j for j, w in enumerate(mrow) if j == len(mrow) - 3)       # the word before the two title words
        f = font(74); txt = mrow[mi]["w"].upper(); bb = f.getbbox(txt); m = Image.new("L", (fr.w, fr.h), 0)
        ImageDraw.Draw(m).text((520 - (bb[0] + bb[2]) / 2, 112 - (bb[1] + bb[3]) / 2), txt, font=f, fill=255); fr.shape(m, c=BLU_C, g=BLU_G, grp=1); self.frame = fr.done()
        self.tw = [bulb_word(mrow[mi + 1]["w"].upper(), 208), bulb_word(mrow[mi + 2]["w"].upper(), 208)]                       # the two title words in bulbs
        hrow = self.rows[20]["words"]; self.hw_i = max(range(len(hrow)), key=lambda j: len(hrow[j]["w"])); self.hw = bulb_word(hrow[self.hw_i]["w"].upper(), 176, face=((1.0, 0.70, 0.22), (1.0, 0.5, 0.1)))
        rnd = random.Random(8); self.dead = [rnd.sample(range(s.nb), s.nb) for s in self.tw] + [rnd.sample(range(self.frame.n), self.frame.n)]
        for d in DICE:
            if "row" in d: d["t"] = self.word(d["row"], -4)["t0"]
        for s in SIGNS:
            if s["row"] is not None:
                ws = self.rows[s["row"]]["words"]; s["tw"] = [ws[-3]["t0"], ws[-2]["t0"], ws[-1]["t0"]]; s["te"] = self.rows[s["row"]]["te"]

    # ---- the TV's room: who stands in front of it, the chair back, its shadow and the light of its screen on the deck
    def _tv_room(self):
        self.tv_occ = {}
        if os.path.exists(TV_SEG_SAM):                           # setup/seg_refine_sam.py: YOLO's audience masks + SAM 2.1 (hair edge, blurred shoulder)
            z = np.load(TV_SEG_SAM); mw, mh = int(z["mask_w"]), int(z["mask_h"])
            for n, o in zip(z["frame_idx"].tolist(), np.unpackbits(z["occ"], axis=1)[:, :mw * mh].reshape(-1, mh, mw)):
                if o.any(): self.tv_occ[n] = (np.clip(cv2.GaussianBlur(o.astype(np.float32), (0, 0), 1.3), 0, 1) * 255).astype(np.uint8)
        else:                                                    # setup/seg_shot.py: YOLO's masks of the audience tracks
            z = np.load(TV_SEG); fi, tr, box = z["frame_idx"], z["track_id"], z["box"]; mw, mh = int(z["mask_w"]), int(z["mask_h"])
            M = np.unpackbits(z["mask"], axis=1)[:, :mw * mh].reshape(-1, mh, mw)
            low = lambda i: M[i, int(mh * 1300 / H):].sum() / max(1, M[i].sum())
            aud = [k for k in set(tr.tolist()) if np.median(box[tr == k, 3]) >= 1415 and np.median([low(i) for i in np.nonzero(tr == k)[0]]) >= 0.14]
            for n in sorted(set(fi.tolist())):
                sel = np.nonzero((fi == n) & np.isin(tr, aud))[0]
                if len(sel): self.tv_occ[n] = (np.clip(cv2.GaussianBlur(M[sel].max(0).astype(np.float32), (0, 0), 1.3), 0, 1) * 255).astype(np.uint8)
        del z
        ch = Image.new("L", (W, H), 0); ImageDraw.Draw(ch).polygon(CHAIR, fill=255)
        self.tv_chair = torch.from_numpy(np.asarray(ch.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255).to(dev)[None]
        yy, xx = torch.meshgrid(torch.arange(H, device=dev, dtype=torch.float32), torch.arange(W, device=dev, dtype=torch.float32), indexing="ij")
        e = lambda cx, cy, rx, ry: torch.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
        lx, rx_ = TV_X - 148 * TV_SC, TV_X + 148 * TV_SC                                      # the two feet (sprite x 112, 408)
        self.tv_shadow = (0.42 * e(TV_X, TV_BASE - 4, 190 * TV_SC, 13) + 0.35 * e(lx, TV_BASE, 22, 6) + 0.35 * e(rx_, TV_BASE, 22, 6)).clamp(0, 0.7)[None]
        self.tv_spill = (e(TV_X - 40, TV_BASE + 6, 170, 16) * (yy > TV_BASE - 30).float())[None] * torch.tensor(BLU_G, device=dev).view(3, 1, 1)

    def tv_occluder(self, t):
        n = int(round(t * 30)); m = self.tv_occ.get(n)
        if m is None:                                            # a frame with nobody found: the nearest frame's people
            ks = [k for k in self.tv_occ if abs(k - n) <= 1]; m = self.tv_occ[ks[0]] if ks else None
        occ = self.tv_chair
        if m is not None:
            p = F.interpolate(torch.from_numpy(m).to(dev).float()[None, None] / 255, size=(H, W), mode="bilinear", align_corners=False)[0]
            occ = torch.maximum(occ, p)
        return occ

    def word(self, row, j):
        return self.rows[row]["words"][j]

    def spr(self, key, fn):
        if key not in self.cache: self.cache[key] = fn()
        return self.cache[key]

    def shot(self, t):
        k = max(j for j, c in enumerate(self.cuts) if c <= t + 1e-3); return self.cuts[k], self.cuts[min(k + 1, len(self.cuts) - 1)]

    # ---- a row of painted words, laid out in its place
    def layout(self, i, sp):
        row = self.rows[i]; a, b = sp.get("w", (0, len(row["words"]))); idx = list(range(a, b)); ws = row["words"]; items = []
        cls = lambda j: sp.get("clsall") or sp.get("cls", {}).get(j)
        if "groups" in sp:
            groups = [(g[0], g[1], g[2], g[3]) for g in sp["groups"]]
        else:
            size = sp["size"]; f = font(size); gap = size * 0.30; rows_, cur, cw = [], [], 0
            for j in idx:
                wl = f.getlength(ws[j]["w"].upper()); brk = sp.get("brk")
                if cur and ((brk and j in brk) or (not brk and cw + gap + wl > sp["maxw"])): rows_.append(cur); cur, cw = [], 0
                cw += (gap if cur else 0) + wl; cur.append(j)
            rows_.append(cur); pitch = size * 1.10; y0 = sp["pos"][1] - pitch * (len(rows_) - 1) / 2
            groups = [(r, sp["pos"][0], y0 + k * pitch, size) for k, r in enumerate(rows_)]
        for r, cx, cy, size in groups:
            f = font(size); gap = size * 0.30; wl = [f.getlength(ws[j]["w"].upper()) for j in r]; x = cx - (sum(wl) + gap * (len(r) - 1)) / 2
            for j, l in zip(r, wl):
                items.append(dict(j=j, txt=ws[j]["w"].upper(), cx=x + l / 2, cy=cy, size=size, wl=l, cls=cls(j), fx=sp.get("fx", {}).get(j), t0=ws[j]["t0"], t1=ws[j]["t1"])); x += l + gap
        first = min(it["t0"] for it in items); s0, s1 = self.shot(sp.get("on", first))
        on = sp.get("on", max(first - 0.3, s0)); off = sp.get("off", min(row["te"] + 0.7, s1))
        return dict(i=i, items=items, on=on, off=off, whole=row["spread"], outall=sp.get("outall"), te=row["te"])

    def draw_text(self, x, e, t):
        a_line = ss(e["on"], e["on"] + 0.12, t) * (1 - ss(e["off"] - 0.14, e["off"], t)) if e["off"] not in self.cuts else ss(e["on"], e["on"] + 0.12, t)
        if e["on"] in self.cuts or abs(e["on"] - 31.31) < 1e-3: a_line = a_line if t > e["on"] + 0.12 else 1.0
        last_t = max(it["t0"] for it in e["items"])
        for it in e["items"]:
            d = t - (e["on"] if e["whole"] else it["t0"]); l = flick(d); cx, cy, sc, rot, sx, al = it["cx"], it["cy"], 1.0, 0.0, 1.0, 1.0; fx = it["fx"]
            if d >= 0: sc *= 1 + 0.08 * (1 - ss(0, 0.16, d))
            if e["outall"] and t > last_t + 0.7: l *= 1 - ss(last_t + 0.7, last_t + 1.0, t) * (1 if (int(t * 30) % 5) else 0.6)
            if fx == "shrink": sc *= 1 - 0.30 * ss(0, 0.3, d)
            elif fx == "sputter" and d >= 0: l = 1.0 if d < 0.2 else (0.25 + 0.75 * (math.sin(d * 47) * math.sin(d * 13) > -0.2)) * (1 - 0.6 * ss(0.3, 1.6, d))
            elif fx == "out" and d > 0.45: l *= 1 - ss(0.45, 0.9, d)
            elif fx == "stretch" and d >= 0:
                sx = 1 + 0.55 * ss(0, max(0.5, e["te"] - it["t0"]), d)
            elif fx == "drop" and d > 0.12: u = ss(0.12, 0.42, d); cy += 120 * u * u; rot = 5 * u
            elif fx == "slip" and d > 0.2: u = ss(0.2, 1.3, d); cx += 150 * u; cy += 90 * u * u; rot = 9 * u; al *= 1 - ss(0.7, 1.3, d)
            elif fx == "teeter" and d >= 0: rot = 7 * math.sin(2 * math.pi * 2.2 * d) * math.exp(-0.8 * d)
            elif fx == "fall" and d > 0.10: u = d - 0.10; cy += 1500 * u * u; rot = 80 * min(1.0, u * 1.5); al *= 1 - ss(0.30, 0.55, u); l *= 1 - 0.5 * ss(0, 0.3, u)
            elif fx == "rise" and d >= 0: cy -= 70 * ss(0, 0.9, d)
            elif fx == "sink" and d >= 0: cy += 70 * ss(0, 0.9, d)
            if al * a_line <= 0.004: continue
            un = self.spr((it["txt"], it["size"], None, 0), lambda: word_img(it["txt"], it["size"], None, False))
            li = self.spr((it["txt"], it["size"], it["cls"], 1), lambda: word_img(it["txt"], it["size"], it["cls"], True))
            if l < 1: x = put(x, un, cx, cy, a_line * al * (1 - l), sc, rot, sx)
            if l > 0: x = put(x, li, cx, cy, a_line * al * l, sc, rot, sx)
        return x

    # ---- the title sign
    def draw_sign(self, x, s, t):
        dead, htilt, hslip, tilt = STAGE[s["st"]]; cx, cy = s["pos"]; sc = s["sc"]; a = ss(s["on"], s["on"] + 0.1, t) if s["on"] in self.cuts else ss(s["on"], s["on"] + 0.15, t)
        a = 1.0 if (s["on"] in self.cuts and t >= s["on"]) else a
        if s["off"] not in self.cuts: a *= 1 - ss(s["off"] - 0.2, s["off"], t)
        lying = s.get("lying"); rot = tilt
        if lying:
            lit = [0.0, 1.0, 1.0]; die = 1 - ss(241.6, 242.4, t)
        elif s.get("whole"):
            lit = [flick(t - s["on"] - 0.1)] * 3
        else:
            lit = [flick(t - q) for q in s["tw"]]
        fr = self.frame; n = fr.n; ar = torch.arange(n, device=dev)
        b = torch.where(((ar - int(t * 9)) % 3) == 0, 0.30, 1.0); b[fr.g == 1] = lit[0]                # the border chases
        dd = self.dead[2][:int(dead * 0.8 * n)]; b[[q for q in dd if int(fr.g[q]) == 0]] = 0.0
        if lying: b = b * (fr.rnd > 0.9) * (torch.sin(t * 23 + fr.rnd * 40) > -0.3) * die; b[fr.g == 1] = 0
        R_ = lambda dx, dy: (cx + sc * (dx * math.cos(math.radians(rot)) - dy * math.sin(math.radians(rot))), cy + sc * (dx * math.sin(math.radians(rot)) + dy * math.cos(math.radians(rot))))
        x = put(x, fr.render(b), cx, cy, a, sc, rot)
        for k, (S, dy) in enumerate(zip(self.tw, (-52, 168))):
            d0 = t - (s["on"] + 0.1 if s.get("whole") else (s.get("tw") or [0, 0, 0])[k + 1])
            bb = torch.full((S.n,), lit[k + 1], device=dev); dl = self.dead[k][:int(dead * S.nb)]; bb[dl] = 0.0; bb[S.nb:] *= 0.85 - 0.5 * dead
            nsp = max(2, S.nb // 14); sp_ = self.dead[k][int(dead * S.nb):int(dead * S.nb) + (nsp if s["st"] else 0)]             # a few are about to go
            for q in sp_: bb[q] = bb[q] * (0.2 + 0.8 * (math.sin(t * 31 + q) * math.sin(t * 7.3 + q * 1.7) > -0.1))
            if lying: bb = bb * (torch.sin(t * 19 + S.rnd * 50) > 0.2) * die; bb[S.nb:] = 0.12 * die
            px, py, r2, tk = 0.0, dy, 0.0, 0.0
            if s.get("breaks") and k == 0:                                               # the last title line: the first word breaks off the board
                u = t - (s["tw"][2] + 0.75)
                if u > 0:
                    f = min(1.0, u / 0.55); r2 = -14 * f * f - 4 * math.sin(u * 9) * math.exp(-3 * u) * (u > 0.55); py = dy + 560 * f * f; px = -70 * f
                    bb = bb * (1 - 0.75 * ss(0.1, 0.7, u)) * ((torch.sin(t * 27 + S.rnd * 50) > -0.5) if u > 0.3 else 1); tk = ss(0.2, 0.8, u)
            X, Y = R_(px, py); x = put(x, S.render(bb, (RED_C, RED_G), tk * 0.7), X, Y, a, sc, rot + r2)
        hb = lit[2] * (1.0 if not lying else 0.0)
        hbv = torch.full((self.halo.n,), hb, device=dev)
        if s["st"] >= 2: hbv = hbv * (torch.sin(t * 17 + self.halo.rnd * 30) > (-1.0 + 0.16 * s["st"]))
        ha0 = self.tw[1]; hx = -ha0.w / 2 + PAD + 78                                     # above the first letter of the second word
        X, Y = R_(hx + (40 if lying else 0), 168 - 111 + hslip); x = put(x, self.halo.render(hbv), X, Y, a, sc * 0.72, rot + htilt)
        return x

    # ---- dice
    def draw_dice(self, x, d, t):
        t0 = d["t"]; a = 1.0 if d["off"] in self.cuts else 1 - ss(d["off"] - 0.2, d["off"], t); dur = 0.62
        for k, (lx, ly) in enumerate(d["land"]):
            u = min(1.0, max(0.0, (t - t0 - 0.05 * k) / dur)); e = 1 - (1 - u) ** 2
            px = d["frm"][0] + (lx - d["frm"][0]) * e; base = d["frm"][1] + (ly - d["frm"][1]) * min(1.0, u * 2.2)
            py = base - 150 * d["sc"] * abs(math.sin(math.pi * 2.5 * u)) * (1 - u) ** 1.2 if u > 0.45 else base
            fr = self.die[k]; x = put(x, fr[min(len(fr) - 1, int(round(u * (len(fr) - 1))))], px, py, a, d["sc"])       # real casino dice, tumbling in 3D, settling on snake eyes
        return x

    # ---- per frame
    def apply(self, x, t):
        # the picture itself: the lights are weaker than on the TV (row 4); a tip at the edge (row 24)
        if DIM[0] <= t < DIM[2]:
            x = x * (1 - (1 - DIM[3]) * ss(DIM[0], DIM[1], t) * (0.9 + 0.1 * (int(t * 30) % 7 != 0)))
        e24 = self.word(24, 6)["t0"]
        if e24 <= t < e24 + 1.25:
            ang = 1.6 * math.sin(math.pi * ss(e24, e24 + 1.25, t)) + 0.5 * math.sin((t - e24) * 16) * math.exp(-4 * (t - e24)); z = 1.045
            c, s = math.cos(math.radians(ang)) / z, math.sin(math.radians(ang)) / z
            th = torch.tensor([[c, -s * H / W, 0.0], [s * W / H, c, 0.0]], device=dev)[None]
            x = F.grid_sample(x[None], F.affine_grid(th, (1, 3, H, W), align_corners=False), mode="bilinear", padding_mode="border", align_corners=False)[0]
        if 181.0 <= t < 189.09:                                    # the bassist's walk to the drum riser: nothing drawn
            return x
        # the bus (row 0) and the next bus (the end)
        tb = self.word(0, -1)["t0"]
        for (S, t_in, t_stop, t_off, x_to, y_, sc, leave) in ((self.bus, tb - 1.75, tb, 34.0, 440, 660, 1.05, True), (self.bus2, 243.3, 245.5, 251.0, 560, 330, 0.75, False)):
            if t_in <= t < t_off:
                u = ss(t_in, t_stop, t); e = 1 - (1 - u) ** 2.2; bx = -420 + (x_to + 420) * e; by = y_ + (5 * math.sin((t - t_stop) * 22) * math.exp(-6 * (t - t_stop)) if t >= t_stop else 2 * math.sin(t * 30) * (1 - u))
                a = 1.0
                if leave: v = ss(t_off - 0.8, t_off, t); bx += 160 * v * v; a = 1 - v
                b = torch.ones(S.n, device=dev); g = S.g; ph = int(bx / 14)
                for gg in (3, 4):
                    ii = torch.nonzero(g == gg)[:, 0]; b[ii] = torch.where(((torch.arange(len(ii), device=dev) - ph) % 5) < 2, 1.0, 0.25)
                b[g == 1] = 0.55 + 0.45 * flick(t - t_stop)        # the cabin lights come up when it stops
                b[g == 5] = 1.2
                x = put(x, S.render(b), bx, by, a, sc)
        # the suitcase (row 3)
        ts = self.word(3, 3)["t0"]
        if ts - 0.3 <= t < 41.73:
            u = ss(ts - 0.3, ts, t); cy = 930 - 520 * (1 - u * u) + (14 * abs(math.sin((t - ts) * 12)) * math.exp(-7 * (t - ts)) * -1 if t >= ts else 0)
            b = torch.ones(self.suitcase.n, device=dev) * (0.5 + 0.5 * flick(t - ts))
            x = put(x, self.suitcase.render(b), 2125, cy, ss(ts - 0.3, ts - 0.15, t), 1.2, -6 * (1 - u))
        # the string of lights that browns out (row 4)
        r4 = self.rows[4]
        if r4["t0"] - 0.3 <= t < 46.6:
            S = self.string; t5, t7 = self.word(4, 5)["t0"], self.word(4, 7)["t0"]
            gone = ss(t5 + 0.2, t7 + 0.9, t); b = (S.rnd > gone * 1.02).float() * (0.55 + 0.45 * (torch.sin(t * 29 + S.rnd * 60) > -0.6 * (1 - gone)))
            if t < t5: b = torch.ones(S.n, device=dev)
            x = put(x, S.render(b), 800, 345, ss(r4["t0"] - 0.3, r4["t0"] - 0.1, t))
        # the TV (row 5)
        r5 = self.rows[5]; t_on = self.word(5, 2)["t0"]
        if TV_SHOT[0] <= t < TV_SHOT[1]:
            S = self.tv; b = torch.ones(S.n, device=dev); d = t - t_on
            scr = 0.0 if d < 0 else (1.25 if d < 0.1 else 0.9 + 0.16 * math.sin(t * 37) * math.sin(t * 11.3) + 0.12 * (int(t * 30) % 9 == 0))
            b[S.g == 1] = scr; b[S.g == 2] = 0.8; b[S.g == 3] = 0.7
            p, a, g = S.render(b)
            amb = x[:, 880:1300, 1250:1720].mean((1, 2)); amb = (amb / amb.mean().clamp(min=1e-3)).clamp(0.6, 1.5).view(3, 1, 1)   # the room's light on the wood
            plate = S.bp * (1 - S.tcov); p = p - plate + plate * (0.75 + 0.25 * amb)
            y = x * (1 - self.tv_shadow)                          # standing on the deck: its contact shadow
            y = 1 - (1 - y) * (1 - (0.22 * scr * self.tv_spill).clamp(0, 1))       # the screen's light on the deck in front
            y = put(y, (p, a, g), TV_X, TV_Y, 1.0, TV_SC)
            x = x + (y - x) * (1 - self.tv_occluder(t))           # the people in front and the chair back pass in front of it
        # the coin (row 11)
        th_, tt_, tl_ = self.word(11, 2)["t0"], self.word(11, 5)["t0"], self.word(11, 8)["t0"]
        if 64.4 <= t < tl_ + 0.9:
            u = min(1.0, max(0.0, (t - th_) / (tt_ - th_))); phi = math.pi * 9 * u; c_ = math.cos(phi); cy = 1060 - 330 * math.sin(math.pi * u)
            if t >= tt_: cy -= 26 * abs(math.sin((t - tt_) * 11)) * math.exp(-6 * (t - tt_))
            S = self.coin["H" if c_ > 0 else "T"]; die = ss(tl_ + 0.25, tl_ + 0.8, t); red = ss(tl_, tl_ + 0.2, t)
            b = (S.rnd > die * 1.05).float() * (1.0 if t < tl_ else 0.6 + 0.4 * (torch.sin(t * 31 + S.rnd * 50) > -0.4))
            x = put(x, S.render(b, (RED_C, RED_G), red), 2125, cy, ss(64.4, 64.55, t) * (1 - ss(tl_ + 0.75, tl_ + 0.9, t)), 1.2, 0.0, max(0.05, abs(c_)))
        # the fast lane (row 16)
        tf = self.word(16, 6)["t0"]
        if tf - 0.25 <= t < 88.7:
            S = self.lane; ar = torch.arange(S.n, device=dev); b = torch.where(((ar + int(t * 22)) % 6) < 3, 1.0, 0.0) * flick(t - tf) if t >= tf else torch.zeros(S.n, device=dev)
            x = put(x, S.render(b), 450, 835, ss(tf - 0.25, tf - 0.1, t) * (1 - ss(88.2, 88.6, t)))
        # the boulevard word in bulbs (row 20)
        thw = self.word(20, self.hw_i)["t0"]
        if 98.42 <= t < 103.27:
            S = self.hw; d = t - thw; per = 0.05; b = ((d - S.g.float() * per) >= 0).float() if d >= 0 else torch.zeros(S.n, device=dev)
            if d >= S.nl * per + 0.1:                              # then it runs like a marquee
                b = torch.where(((S.pxy[:, 0] / 22 - t * 14).long() % 6) < 4, 1.0, 0.35); b[S.nb:] = 0.9
            if 0 <= d < 0.07: b = b * 0 + 1.2
            x = put(x, S.render(b), 1230, 250, 1.0 if t > 98.6 else ss(98.42, 98.6, t), 1.0 + 0.04 * (1 - ss(0, 0.3, d)) if d >= 0 else 1.0)
        # the limousine (row 21): it stretches while the word is held
        tlm = self.word(21, 5)
        if 103.27 <= t < 108.13:
            k = ss(tlm["t0"] + 0.25, self.rows[21]["te"] + 0.3, t); S = self.limo[int(round(k * (len(self.limo) - 1)))]
            u = ss(103.27, 104.0, t); px = 2900 + (1450 - 2900) * (1 - (1 - u) ** 2) - 140 * ss(106.0, 108.13, t) ** 2
            b = torch.ones(S.n, device=dev); ii = torch.nonzero(S.g == 3)[:, 0]; b[ii] = torch.where(((torch.arange(len(ii), device=dev) + int(px / 14)) % 5) < 2, 1.0, 0.25)
            w1 = torch.nonzero(S.g == 1)[:, 0]; b[w1] = 0.55 + 0.45 * (torch.sin(t * 9 + w1.float() * 2.1) > 0).float(); b[S.g == 5] = 1.2
            x = put(x, S.render(b), px, 1290, 1.0, 1.0)
        # the halo over the high word (row 25)
        t2 = self.word(25, 2)["t0"]; e25 = next(e for e in self.texts if e["i"] == 25)
        if t2 <= t < e25["off"]:
            d = t - t2; x = put(x, self.halo.render(flick(d)), 2200, 470 - 70 * ss(0, 0.9, d) - 92, 1 - ss(e25["off"] - 0.14, e25["off"], t), 1.0, -8)
        for d in DICE:
            if d["t"] <= t < d["off"]: x = self.draw_dice(x, d, t)
        for s in SIGNS:
            if s["on"] <= t < s["off"]: x = self.draw_sign(x, s, t)
        for e in self.texts:
            if e["on"] <= t < e["off"]: x = self.draw_text(x, e, t)
        return x
