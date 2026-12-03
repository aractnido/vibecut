"""13 Separate Ways (Worlds Apart): "The night drive" (own layer, 2026-12-01).
The song was written on the road, about love lost to the road. Here the whole song is one drive at night and everything
is DRAWN as what a driver sees: a patch of night road with her car's red taillights ahead (near in the intro, farther each
chorus, gone after the fork), the road that forks at the title line, the taillights shrinking in a rear-view mirror, an
empty winding road under the solos, his own car stopped on the shoulder with the amber hazards blinking on the beat, and
roadside signs that act out the few rows that are certain: a blue lodging sign whose bed gets struck out, a guide sign
whose arrow reaches out of the sign, a divided-highway diamond that pushes two plaques apart, a walker diamond where a
second walker joins, a fork diagram that lights branch by branch. Without words, timed to the bars: a road barricade with
alternating amber lamps, a traffic light that turns green, winding-road diamonds, street lamps passing overhead once a
bar, and high beams when the drums and the choruses come in.
Words: only rows of metadata/timing/13.json that are "confirmed" AND sit in the right section of the song (checked
against the bar grid, the vocal stem and the concert transcript): rows 4, 5, 12, 31, 36, 41. Rows 25 and 43 are marked
confirmed but fall in the guitar break / the solo (no voice there) and row 10 has squeezed word times: not shown.
Lyric text is never written in this file: rows and word positions only.
API: L = Layer("13"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda)."""
import json, math, os, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = r"$VIBECUT_SHOW_ROOT"
sys.path[:0] = [R + r"\setup"]
import people_map as PM

dev = "cuda"
FONT = R + r"\fonts\13\Overpass-Bold.ttf"
W, H = 2560, 1440
SS = 2                                                  # supersampling of everything drawn with PIL
GREEN, BLUE, YEL, INK = (0, 108, 72), (0, 66, 150), (255, 204, 0), (18, 18, 20)
WHITE, UNLIT_G, UNLIT_B = (250, 251, 255), (104, 150, 128), (96, 128, 186)
WARM, TAIL, AMBER, NIGHT = (255, 236, 196), (255, 36, 30), (255, 160, 24), (5, 8, 18)
SHOWN = (4, 5, 12, 31, 36, 41)                          # rows that may appear as text
CW, CH = 820, 460                                       # the road vignette at scale 1


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def to_sp(img):
    """PIL RGBA (drawn at SS) -> premultiplied (rgb, a) tensors at 1x."""
    img = img.resize((img.width // SS, img.height // SS), Image.LANCZOS)
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3] * a[3:4], a[3:4]


def font(size):
    return ImageFont.truetype(FONT, int(size * SS))


def shadowed(img, blur=10, k=0.55, dy=6):
    """Soft dark seat under a drawn object so it reads on any picture."""
    out = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(img.getchannel("A").filter(ImageFilter.GaussianBlur(blur * SS)).point(lambda v: int(v * k)))
    out.alpha_composite(sh, (0, dy * SS)); out.alpha_composite(img); return out


def panel(w, h, col, r=24, border=6, pad=28):
    """A road sign blank: rounded plate, white inset border, a little sheen from above. Returns (img at SS, pad)."""
    s = SS; im = Image.new("RGBA", ((w + 2 * pad) * s, (h + 2 * pad) * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad * s, pad * s, (pad + w) * s, (pad + h) * s], r * s, fill=col + (244,))
    g = np.linspace(0.16, 0.0, im.height)[:, None] * np.ones((1, im.width)); sheen = Image.fromarray((g * 255).astype(np.uint8))
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([pad * s, pad * s, (pad + w) * s, (pad + h) * s], r * s, fill=255)
    hi = Image.new("RGBA", im.size, (255, 255, 255, 0)); hi.putalpha(Image.fromarray((np.asarray(sheen, np.float32) * np.asarray(m, np.float32) / 255).astype(np.uint8)))
    im.alpha_composite(hi)
    i = 9 * s; d.rounded_rectangle([pad * s + i, pad * s + i, (pad + w) * s - i, (pad + h) * s - i], (r - 8) * s, outline=(236, 240, 236, 255), width=border * s)
    return im, pad


def diamond(size, draw_fn, pad=28):
    """Yellow warning diamond with a black pictogram drawn by draw_fn(d, cx, cy, u) (u = size/100 at SS)."""
    s = SS; n = (size + 2 * pad) * s; im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); c = n / 2; r = size * s / 2
    sq = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(sq); a = r / math.sqrt(2)
    d.rounded_rectangle([c - a, c - a, c + a, c + a], a * 0.13, fill=YEL + (248,))
    d.rounded_rectangle([c - a * 0.9, c - a * 0.9, c + a * 0.9, c + a * 0.9], a * 0.08, outline=INK + (255,), width=int(a * 0.045))
    im.alpha_composite(sq.rotate(45, resample=Image.BICUBIC))
    if draw_fn:
        draw_fn(ImageDraw.Draw(im), c, c, size * s / 100)
    return im, pad


def thick(d, pts, w, col):
    d.line(pts, fill=col, width=int(w), joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)


def arrow_head(d, tip, ang, size, col):
    x, y = tip; pts = []
    for da, rr in ((0, 0), (math.radians(150), size), (math.radians(-150), size)):
        pts.append((x + rr * math.cos(ang + da), y + rr * math.sin(ang + da)))
    d.polygon(pts, fill=col)


def walker(d, cx, cy, u, col=INK + (255,)):
    """A walking figure, about 44u tall, centred on (cx, cy)."""
    d.ellipse([cx - 4.6 * u, cy - 22 * u, cx + 4.6 * u, cy - 12.8 * u], fill=col)
    thick(d, [(cx + 0.5 * u, cy - 10 * u), (cx - 1 * u, cy + 3 * u)], 6.4 * u, col)                                    # body
    thick(d, [(cx - 1 * u, cy + 3 * u), (cx + 5 * u, cy + 11 * u), (cx + 7 * u, cy + 21 * u)], 4.6 * u, col)          # front leg
    thick(d, [(cx - 1 * u, cy + 3 * u), (cx - 4 * u, cy + 12 * u), (cx - 10 * u, cy + 20 * u)], 4.6 * u, col)         # back leg
    thick(d, [(cx + 0.5 * u, cy - 9 * u), (cx + 6.5 * u, cy - 3 * u), (cx + 10 * u, cy - 4.5 * u)], 3.6 * u, col)     # front arm
    thick(d, [(cx + 0.5 * u, cy - 9 * u), (cx - 6 * u, cy - 3.5 * u), (cx - 8.5 * u, cy + 1.5 * u)], 3.6 * u, col)    # back arm


def word_img(text, size, col, glow):
    f = font(size); bb = f.getbbox(text, anchor="ls"); pad = int(size * 0.34) * SS
    w, h = bb[2] - bb[0], int(size * SS * 1.0)
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0)); m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).text((pad - bb[0], pad + int(size * SS * 0.86)), text, font=f, fill=255, anchor="ls")
    if glow:
        for rad, al in ((size * 0.20, 0.50), (size * 0.06, 0.8)):
            g = Image.new("RGBA", im.size, WARM + (0,)); g.putalpha(m.filter(ImageFilter.GaussianBlur(rad * SS)).point(lambda v, al=al: min(255, int(v * al * 1.5)))); im.alpha_composite(g)
    t = Image.new("RGBA", im.size, col + (0,)); t.putalpha(m); im.alpha_composite(t)
    return im, w / SS


class Piece:
    """Something drawn that lives inside one shot: placed once in the shot's free space, arrives, drifts closer, passes."""
    def __init__(self, name, t0, t1, w, h, draw, prefer=None, exit=False, cont=False, ox=0, matte=True, avoid=None):
        self.name, self.t0, self.t1, self.w, self.h, self.draw, self.prefer = name, t0, t1, w, h, draw, prefer
        self.exit, self.cont, self.ox, self.matte, self.avoid = exit, cont, ox, matte and name not in MATTE_OFF, avoid
        self.cx = self.cy = None; self.S = 1.0


# manual placements after looking at the frames (name -> (cx, cy, scale)); everything else is placed from the people map
POS = {"reach.1": (480, 265, 0.8)}
MATTE_OFF = {"reach.1"}                     # pieces on the blurred side bands of vertical shots (the map sees false heads there)


class Layer:
    def __init__(self, song="13"):
        self.dyn = json.load(open(R + rf"\metadata\dynamics\{song}.json", encoding="utf-8"))
        self.beats = np.array(self.dyn["beats"]); self.bars = np.array(self.dyn["bars"])
        self.pm = PM.load(song); self.cuts = list(self.pm.cuts) + [1e9]
        self.pt = np.array([f["t"] for f in self.pm.d["frames"]])
        tim = json.load(open(R + rf"\metadata\timing\{song}.json", encoding="utf-8"))
        self.rows = {}
        for r in tim["lines"]:
            if r["row"] in SHOWN and r["status"] == "confirmed":
                ws = [("".join(ch for ch in (w.get("w") or w.get("text") or w.get("word")) if ch.isalnum() or ch == "'").upper(),
                       float(w.get("t0", w.get("start")))) for w in r["words"]]
                self.rows[r["row"]] = ws
        self.cache = {}; self.pieces = []; self.matte_t = None; self.matte = None
        self.build_lights(); self.build_pieces()
        for p in self.pieces:
            self.place(p)

    # ------------------------------------------------------------------ music helpers
    def beatpos(self, t):
        return float(np.interp(t, self.beats, np.arange(len(self.beats))))

    def shot(self, t):
        i = int(np.searchsorted(self.cuts, t + 1e-3)) - 1
        return self.cuts[max(i, 0)], self.cuts[i + 1]

    # ------------------------------------------------------------------ compositing
    def head_matte(self, t):
        """1 where drawing is allowed, 0 on the heads seen around t in this shot (a safety net under the placement)."""
        key = int(t * 30 + 0.5)
        if self.matte_t == key:
            return self.matte
        c0, c1 = self.shot(t); a, b = max(t - 0.26, c0), min(t + 0.26, c1 - 0.02)
        i0, i1 = int(np.searchsorted(self.pt, a)), int(np.searchsorted(self.pt, b))
        if i1 <= i0:
            i0 = max(0, min(len(self.pt) - 1, int(np.argmin(np.abs(self.pt - min(max(t, c0 + 0.02), c1 - 0.02)))))); i1 = i0 + 1
        m = torch.zeros(1, 1, H // 8, W // 8, device=dev)
        for f in self.pm.d["frames"][i0:i1]:
            for x0, y0, x1, y1 in f["heads"]:
                px, py = (x1 - x0) * 0.10 + 10, (y1 - y0) * 0.10 + 10
                m[0, 0, max(0, int((y0 - py) / 8)):int((y1 + py) / 8) + 1, max(0, int((x0 - px) / 8)):int((x1 + px) / 8) + 1] = 1
        m = F.avg_pool2d(F.pad(m, [2, 2, 2, 2], mode="replicate"), 5, 1)
        self.matte = 1 - F.interpolate(m, size=(H, W), mode="bilinear", align_corners=False)[0]
        wide = F.max_pool2d(m, 9, 1, 4)                                    # for the lights: the same heads with a wide soft edge
        for _ in range(2):
            wide = F.avg_pool2d(F.pad(wide, [10] * 4, mode="replicate"), 21, 1)
        self.soft = 1 - F.interpolate(wide, size=(H, W), mode="bilinear", align_corners=False)[0]
        self.matte_t = key; return self.matte

    def soft_matte(self, t):
        self.head_matte(t); return self.soft

    def paste(self, x, sp, cx, cy, alpha=1.0, scale=1.0, sx=1.0, rot=0.0, matte=None):
        """Premultiplied sprite over the picture, centred on (cx, cy)."""
        if alpha <= 0.004:
            return x
        rgb, a = sp
        if abs(scale - 1) > 1e-3 or abs(sx - 1) > 1e-3:
            _, h, w = a.shape; nh, nw = max(1, int(round(h * scale))), max(1, int(round(w * scale * sx)))
            src = F.interpolate(torch.cat([rgb, a], 0)[None], size=(nh, nw), mode="bilinear", align_corners=False, antialias=True)[0]
            rgb, a = src[:3], src[3:4]
        if rot:
            _, h, w = a.shape; n = int(math.hypot(w, h)) + 2; pw, ph = (n - w) // 2, (n - h) // 2
            src = F.pad(torch.cat([rgb, a], 0)[None], [pw, n - w - pw, ph, n - h - ph])
            c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            g = F.affine_grid(torch.tensor([[c, -s, 0.0], [s, c, 0.0]], device=dev)[None], src.shape, align_corners=False)
            src = F.grid_sample(src, g, mode="bilinear", padding_mode="zeros", align_corners=False)[0]; rgb, a = src[:3], src[3:4]
        _, h, w = a.shape
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        k = alpha if matte is None else matte[:, ys:ye, xs:xe] * alpha
        sa = a[:, ys - y0:ye - y0, xs - x0:xe - x0] * k; sr = rgb[:, ys - y0:ye - y0, xs - x0:xe - x0] * k
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + sr
        return x

    def spr(self, key, fn):
        if key not in self.cache:
            self.cache[key] = to_sp(fn())
        return self.cache[key]

    # ------------------------------------------------------------------ lights (whole picture, timed to the bars)
    def build_lights(self):
        yy, xx = torch.meshgrid(torch.arange(560, device=dev).float(), torch.arange(1200, device=dev).float(), indexing="ij")
        r = torch.sqrt((xx - 600) ** 2 + ((yy + 20) * 1.25) ** 2)
        g = 0.85 * torch.exp(-(r / 380) ** 2) + 0.9 * torch.exp(-(((xx - 600) / 70) ** 2 + ((yy - 6) / 16) ** 2))
        self.lamp = (torch.tensor(WARM, device=dev).view(3, 1, 1) / 255 * g[None], torch.zeros(1, 560, 1200, device=dev))
        hy, hx = torch.meshgrid(torch.linspace(0, 1, H // 4, device=dev), torch.linspace(0, 1, W // 4, device=dev), indexing="ij")
        b = 0
        for ox in (0.36, 0.64):
            dx, dy = (hx - ox) * W / H, 1.12 - hy; ang = torch.atan2(dx, dy); dist = torch.sqrt(dx * dx + dy * dy)
            b = b + torch.exp(-(ang / 0.21) ** 2) * (1.7 - dist).clamp(0, 1)
        self.beam = F.interpolate(b[None, None], size=(H, W), mode="bilinear", align_corners=False)[0].clamp(0, 1.4)
        self.beams = [(14.16, 0.9), (79.99, 1.0), (169.95, 1.0), (255.58, 1.15)]       # drums in; chorus 1, 2; the band slams back
        # street lamps pass overhead once a bar wherever the riff or a chorus drives: (t0, t1, strength)
        self.lamp_spans = [(14.16, 34.13, 0.55), (79.99, 124.44, 0.8), (169.95, 197.65, 0.85), (197.65, 255.58, 0.7),
                           (255.58, 284.65, 0.9), (284.65, 328.4, 0.7)]

    def lights(self, x, t):
        for t0, k in self.beams:
            d = t - t0
            if 0 <= d < 1.5:
                env = (min(1.0, d / 0.07)) * (1 - ss(0.25, 1.5, d)); fl = 0.10 * k * max(0.0, 1 - d / 0.22)
                x = x + (torch.tensor(WARM, device=dev).view(3, 1, 1) / 255) * (self.beam * (0.50 * k * env) + fl) * self.soft_matte(t)
        for t0, t1, k in self.lamp_spans:
            if t0 <= t < t1:
                i = int(np.searchsorted(self.bars, t + 1e-3)) - 1
                if i < 0 or i + 1 >= len(self.bars):
                    break
                u = (t - self.bars[i]) / (self.bars[i + 1] - self.bars[i])
                x = self.paste(x, self.lamp, W + 620 - u * (W + 1240), 280, alpha=k, matte=self.soft_matte(t))
        return x

    # ------------------------------------------------------------------ the road (drawn every frame)
    def road(self, t, mode="ahead", car=None, speed=1.0, cw=CW, ch=CH, fork_t=None, curve=0.0, hazard=False, mirror=False):
        """A patch of night road in perspective. car = (depth, lateral) of the car ahead; the dashes pass once a beat.
        fork_t = time the split reaches her car: the road forks, she takes the right branch, we keep left.
        Returns a premultiplied sprite at 1x."""
        s = SS; w, h = cw * s, ch * s; hy = (0.30 if not mirror else 0.26) * h; vx = 0.5 * w; halfw = 0.78 * w
        L = Image.new("RGBA", (w, h), (0, 0, 0, 0)); G = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L); dg = ImageDraw.Draw(G)
        bp = self.beatpos(t); P = 1.7; ph = (bp * speed) % 1.0 * P
        if mirror:
            ph = P - ph                                                   # in the mirror the road runs away from us
        xc = 0.5; ds = None
        if fork_t is not None:
            v = P / 0.464; ds = max(0.15, 2.6 + v * (fork_t - t)); xc = 0.5 - 0.75 * ss(fork_t - 0.6, fork_t + 0.9, t)

        def bend(dd, k):
            if ds is not None:
                e = dd - ds; return k * 0.5 * (e + math.sqrt(e * e + 0.6)) if dd > ds - 3 else 0.0
            return curve * dd * dd / (dd + 6.0)

        def proj(X, dd, k=0.0):
            sc = 1.0 / (1.0 + dd); return vx + (X - xc + bend(dd, k)) * halfw * sc, hy + (h * 1.03 - hy) * sc, sc

        def strip(X, d0, d1, wid, col, k=0.0, n=22):
            pa = [proj(X, 1.0 / u - 1.0, k) for u in np.linspace(1.0 / (1 + d0), 1.0 / (1 + d1), n)]
            for (xa, ya, sa), (xb, yb, sb) in zip(pa[:-1], pa[1:]):
                wa, wb = max(1.1 * s, wid * halfw * sa), max(1.1 * s, wid * halfw * sb)
                al = int(255 * min(1.0, 0.45 + sa * 5))
                d.polygon([(xa - wa, ya), (xa + wa, ya), (xb + wb, yb), (xb - wb, yb)], fill=col + (al,))

        far = 40.0; edge = (232, 236, 245); KL, KR = 0.0, 1.0
        if ds is None:
            strip(-1, 0, far, 0.026, edge); strip(1, 0, far, 0.026, edge)
        else:
            strip(-1, 0, far, 0.026, edge, KL); strip(1, 0, far, 0.026, edge, KR)
            strip(0, ds, far, 0.022, edge, KL, 16); strip(0, ds, far, 0.022, edge, KR, 16)   # the two inner edges: the gore
        k0 = 0
        while k0 * P - ph < (far if ds is None else ds):                 # lane dashes (they stop where the road splits)
            d0 = k0 * P - ph; d1 = d0 + 0.62; k0 += 1
            if d1 <= 0.02:
                continue
            d0 = max(d0, 0.0)
            if ds is not None:
                d1 = min(d1, ds)
            if d1 > d0:
                strip(0, d0, d1, 0.034, (245, 246, 250), 0.0, 4)
        k0 = 0
        while ds is not None and k0 * P - ph < far:                       # past the split our road has its own lane line
            d0 = max(k0 * P - ph, ds + 0.5); d1 = k0 * P - ph + 0.62; k0 += 1
            if d1 > d0:
                strip(-0.5, d0, d1, 0.03, (245, 246, 250), 0.0, 4)
        if car:
            dc, X = car; kk = KR if ds is not None else 0.0
            x, y, sc = proj(X, dc, kk); cwid = 0.60 * halfw * sc
            body = (13, 16, 27, 250); rim = (86, 104, 150, 255); lw = max(1, int(cwid * 0.014))
            if cwid > 26 * s:
                d.rounded_rectangle([x - cwid / 2, y - cwid * 0.52, x + cwid / 2, y - cwid * 0.03], cwid * 0.07, fill=body, outline=rim, width=lw)
                d.polygon([(x - cwid * 0.36, y - cwid * 0.80), (x + cwid * 0.36, y - cwid * 0.80), (x + cwid * 0.45, y - cwid * 0.50), (x - cwid * 0.45, y - cwid * 0.50)], fill=body, outline=rim)
                d.polygon([(x - cwid * 0.31, y - cwid * 0.75), (x + cwid * 0.31, y - cwid * 0.75), (x + cwid * 0.38, y - cwid * 0.54), (x - cwid * 0.38, y - cwid * 0.54)], fill=(30, 40, 66, 255))
                d.rounded_rectangle([x - cwid * 0.13, y - cwid * 0.25, x + cwid * 0.13, y - cwid * 0.14], cwid * 0.01, fill=(60, 66, 80, 255))   # plate, blank
                for sx_ in (-1, 1):
                    d.ellipse([x + sx_ * cwid * 0.36 - cwid * 0.09, y - cwid * 0.12, x + sx_ * cwid * 0.36 + cwid * 0.09, y + cwid * 0.03], fill=(4, 4, 6, 255))
            on = hazard and (int(math.floor(bp)) % 2 == 0)
            col = AMBER if on else ((120, 16, 14) if hazard else TAIL)
            for sx_ in (-1, 1):
                bx = [x + sx_ * cwid * 0.33 - cwid * 0.14, y - cwid * 0.44, x + sx_ * cwid * 0.33 + cwid * 0.14, y - cwid * 0.30]
                d.rounded_rectangle(bx, cwid * 0.03, fill=col + (255,))
                if not hazard or on:
                    g = cwid * 0.05; dg.rounded_rectangle([bx[0] - g, bx[1] - g, bx[2] + g, bx[3] + g], cwid * 0.06, fill=col + (255,))
        Lt = torch.from_numpy(np.asarray(L, dtype=np.float32) / 255).to(dev).permute(2, 0, 1); Gt = torch.from_numpy(np.asarray(G, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
        Lp = torch.cat([Lt[:3] * Lt[3:4], Lt[3:4]], 0); Gp = torch.cat([Gt[:3] * Gt[3:4], Gt[3:4]], 0)[None]
        glow = 0
        for kk_, gain in ((int(0.030 * w) | 1, 1.1), (int(0.085 * w) | 1, 0.9)):
            b = Gp
            for _ in range(2):
                b = F.avg_pool2d(F.pad(b, [kk_ // 2] * 4), kk_, 1)
            glow = glow + b[0] * gain
        glow = torch.cat([glow[:3], glow[3:4] * 0.45], 0).clamp(0, 1)
        out = Lp + glow * (1 - Lp[3:4])
        out = F.avg_pool2d(out[None], s)[0]
        return out[:3], out[3:4]

    def night(self, cw, ch, rad=54):
        """The dark the road is drawn on: a soft-edged window of night with a thin rim."""
        def mk():
            s = SS; pad = 30; im = Image.new("RGBA", ((cw + 2 * pad) * s, (ch + 2 * pad) * s), (0, 0, 0, 0))
            m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([pad * s, pad * s, (pad + cw) * s, (pad + ch) * s], rad * s, fill=255)
            g = np.linspace(0, 1, im.height)[:, None, None]; col = (np.array((12, 20, 46)) * (1 - g) + np.array(NIGHT) * g) * np.ones((1, im.width, 1))
            a = np.asarray(m.filter(ImageFilter.GaussianBlur(7 * s)), np.float32)[..., None] * 0.88
            im = Image.fromarray(np.concatenate([col, a], 2).astype(np.uint8), "RGBA")
            ImageDraw.Draw(im).rounded_rectangle([pad * s, pad * s, (pad + cw) * s, (pad + ch) * s], rad * s, outline=(150, 172, 220, 190), width=3 * s)
            return im
        return self.spr(("night", cw, ch, rad), mk)

    def road_mask(self, cw, ch, rad=54):
        key = ("rmask", cw, ch, rad)
        if key not in self.cache:
            m = Image.new("L", (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle([3, 3, cw - 3, ch - 3], rad, fill=255)
            self.cache[key] = torch.from_numpy(np.asarray(m.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255).to(dev)[None]
        return self.cache[key]

    def road_piece(self, name, t0, t1, prefer=None, **kw):
        def draw(x, t, cx, cy, S, A, M):
            x = self.paste(x, self.night(CW, CH), cx, cy, A, S, matte=M)
            c = kw.get("car")
            k2 = dict(kw); k2["car"] = c(t) if callable(c) else c
            if callable(kw.get("curve")):
                k2["curve"] = kw["curve"](t)
            rgb, a = self.road(t, **k2); m = self.road_mask(CW, CH)
            return self.paste(x, (rgb * m, a * m), cx, cy, A, S, matte=M)
        self.pieces.append(Piece(name, t0, t1, CW + 40, CH + 40, draw, prefer=prefer, exit=(self.shot(t0 + 0.01)[1] - t1) > 0.05))

    # ------------------------------------------------------------------ sign sprites
    def sp_words(self, row, size, unlit):
        out = []
        for j, (txt, t0) in enumerate(self.rows[row]):
            lit = self.spr(("w", row, j, size, 1), lambda: word_img(txt, size, WHITE, True)[0])
            un = self.spr(("w", row, j, size, 0), lambda: word_img(txt, size, unlit, False)[0])
            out.append((lit, un, font(size).getlength(txt) / SS, t0))
        return out

    def layout(self, row, rows, size, gap=0.30, pitch=1.16):
        """Word centres (relative to the block's top-left) for the given rows of word indices; returns (pos, w, h)."""
        f = font(size); wl = [f.getlength(w) / SS for w, _ in self.rows[row]]
        rw = [sum(wl[j] for j in r) + gap * size * (len(r) - 1) for r in rows]; bw = max(rw); pos = {}
        for ri, r in enumerate(rows):
            x = 0.0
            for j in r:
                pos[j] = (x + wl[j] / 2, size * 0.5 + ri * size * pitch); x += wl[j] + gap * size
        return pos, bw, size * (1 + pitch * (len(rows) - 1))

    def draw_words(self, x, t, row, size, unlit, origin, S, A, M, pos, move=None):
        """Every word printed unlit on the sign; it catches the light on its own sung time (a retroreflective letter is
        dark, then lit at once). move(j, d) -> (dx, dy, rot) lets a word act."""
        ox, oy = origin
        for j, (lit, un, wl, t0) in enumerate(self.sp_words(row, size, unlit)):
            d = t - t0; px, py = pos[j]; dx = dy = rot = 0.0
            if move:
                dx, dy, rot = move(j, d)
            cx, cy = ox + (px + dx) * S, oy + (py + dy) * S
            if d < 0:
                x = self.paste(x, un, cx, cy, A, S, rot=rot, matte=M)
            else:
                x = self.paste(x, lit, cx, cy, A, S * (1 + 0.13 * (1 - ss(0, 0.2, d))), rot=rot, matte=M)
        return x

    # ------------------------------------------------------------------ all the pieces of the drive
    def segs(self, t0, t1):
        """Split [t0, t1] at the shot cuts: a sign never stays on screen across a cut, it is placed again for the new shot."""
        out = []; a = t0
        for c in self.cuts:
            if a < c - 0.01:
                out.append((a, min(c, t1)))
                if c >= t1:
                    break
                a = c
        return [(a, b) for a, b in out if b - a > 0.2]

    def add_sign(self, name, t0, t1, w, h, draw, prefer=None, ox=0, exit_last=True):
        sg = self.segs(t0, t1)
        for i, (a, b) in enumerate(sg):
            last = i == len(sg) - 1
            self.pieces.append(Piece(f"{name}.{i}", a, b, w, h, draw, prefer=prefer, exit=last and exit_last and (self.shot(a + 0.01)[1] - b) > 0.05, cont=i > 0, ox=ox))

    def build_pieces(self):
        # 2026-12-01, relayed from the band leader: the green highway signs stay, the car animation goes. The road window, the
        # car on the shoulder, the mirror with the car, the barricade and the traffic light are no longer placed (road() and the
        # builders stay in the file, unused). What is left: the signs on the six certain rows, and the lights.
        self.sign_bed(); self.sign_reach(); self.sign_divided(); self.sign_walk(); self.sign_mirror(); self.sign_fork()

    # row 4: blue lodging sign, the bed is struck out on the first word
    def sign_bed(self):
        row, size = 4, 84; pos, bw, bh = self.layout(row, [[0], [1]], size); pw, phh = int(bw + 330), int(bh + 96)
        t_a, t_b = self.rows[row][0][1], self.rows[row][1][1]

        def base():
            im, pad = panel(pw, phh, BLUE); d = ImageDraw.Draw(im); s = SS; c = (246, 248, 252, 255)
            x0, y0 = (pad + 54) * s, (pad + phh / 2) * s; u = 2.0 * s                    # bed pictogram, about 190 px wide
            d.rounded_rectangle([x0, y0 - 44 * u, x0 + 8 * u, y0 + 36 * u], 3 * u, fill=c)             # headboard and leg
            d.rounded_rectangle([x0 + 86 * u, y0 - 8 * u, x0 + 94 * u, y0 + 36 * u], 3 * u, fill=c)     # foot and leg
            d.rectangle([x0, y0 + 6 * u, x0 + 94 * u, y0 + 16 * u], fill=c)                               # frame
            d.ellipse([x0 + 13 * u, y0 - 20 * u, x0 + 33 * u, y0], fill=c)                                # head
            d.rounded_rectangle([x0 + 37 * u, y0 - 15 * u, x0 + 84 * u, y0 + 1 * u], 7 * u, fill=c)      # body under the blanket
            return shadowed(im)

        def slash():
            s = SS; im = Image.new("RGBA", (250 * s, 250 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            d.line([(34 * s, 216 * s), (216 * s, 34 * s)], fill=(250, 250, 250, 255), width=34 * s)
            d.line([(40 * s, 210 * s), (210 * s, 40 * s)], fill=(226, 28, 34, 255), width=22 * s)
            return im

        def draw(x, t, cx, cy, S, A, M):
            dim = 1 - 0.0 * (t - t_b)
            x = self.paste(x, self.spr("bed", base), cx, cy, A * dim, S, matte=M)
            d = t - t_a
            if d >= 0:                                                    # the bar is stamped across the bed: no sleep
                x = self.paste(x, self.spr("slash", slash), cx + (-pw / 2 + 54 + 94) * S, cy, A * ss(0, 0.08, d), S * (1 + 0.5 * (1 - ss(0, 0.16, d))), matte=M)
            return self.draw_words(x, t, row, size, UNLIT_B, (cx + (-pw / 2 + 280) * S, cy - bh / 2 * S), S, A, M, pos)
        self.add_sign("bed", 47.6, 50.53, pw + 40, phh + 40, draw)

    # row 5: green guide sign; one word sinks, and the arrow reaches out of the sign on the word that says so
    def sign_reach(self):
        row, size = 5, 76; pos, bw, bh = self.layout(row, [[0, 1], [2, 3, 4, 5]], size, pitch=1.34); pw, phh = int(bw + 110), int(bh + 170)
        tw = [w[1] for w in self.rows[row]]; ext = 300; a0 = 150

        def base():
            return shadowed(panel(pw, phh, GREEN)[0])

        def shaft(col):
            def f():
                im = Image.new("RGBA", (200 * SS, 40 * SS), (0, 0, 0, 0)); ImageDraw.Draw(im).rectangle([0, 9 * SS, 200 * SS, 31 * SS], fill=col + (255,)); return im
            return f

        def head(col):
            def f():
                im = Image.new("RGBA", (80 * SS, 90 * SS), (0, 0, 0, 0)); ImageDraw.Draw(im).polygon([(6 * SS, 6 * SS), (76 * SS, 45 * SS), (6 * SS, 84 * SS)], fill=col + (255,)); return im
            return f

        def move(j, d):
            if j == 1 and d > 0.12:                                       # the word loses ground: it sinks and tips
                u = ss(0.12, 0.6, d); return 0.0, 17 * u, 4.0 * u
            return 0.0, 0.0, 0.0

        def draw(x, t, cx, cy, S, A, M):
            x = self.paste(x, self.spr("reach", base), cx, cy, A, S, matte=M)
            x = self.draw_words(x, t, row, size, UNLIT_G, (cx - bw / 2 * S, cy - (bh / 2 + 36) * S), S, A, M, pos, move)
            d = t - tw[3]; lit = d >= 0
            u = ss(0, 0.55, d); ln = a0 + (pw - 110 - a0 + ext) * (u + 0.10 * math.sin(math.pi * u) * (1 - u))
            xl = cx + (-pw / 2 + 56) * S; ya = cy + (phh / 2 - 60) * S; col = WHITE if lit else UNLIT_G
            x = self.paste(x, self.spr(("shaft", lit), shaft(col)), xl + ln * S / 2, ya, A, S, sx=ln / 200, matte=M)
            return self.paste(x, self.spr(("head", lit), head(col)), xl + (ln + 30) * S, ya, A, S, matte=M)
        self.add_sign("reach", 51.6, 56.3, pw + 40 + ext, phh + 40, draw, ox=ext / 2)

    # row 12: the divided-highway diamond between two plaques; on the second word it pushes them apart
    def sign_divided(self):
        row, size = 12, 84; f = font(size); wl = [f.getlength(w) / SS for w, _ in self.rows[row]]; tw = [w[1] for w in self.rows[row]]
        dsz = 300; gap = 26; plw = [int(w + 84) for w in wl]; plh = 150; push = 54

        def picto(d, cx, cy, u):
            c = INK + (255,)
            d.rounded_rectangle([cx - 5 * u, cy - 30 * u, cx + 5 * u, cy - 2 * u], 5 * u, fill=c)                       # the median
            thick(d, [(cx - 15 * u, cy - 22 * u), (cx - 15 * u, cy + 16 * u)], 5.5 * u, c); arrow_head(d, (cx - 15 * u, cy + 30 * u), math.pi / 2, 16 * u, c)
            thick(d, [(cx + 15 * u, cy + 26 * u), (cx + 15 * u, cy - 12 * u)], 5.5 * u, c); arrow_head(d, (cx + 15 * u, cy - 26 * u), -math.pi / 2, 16 * u, c)

        def draw(x, t, cx, cy, S, A, M):
            d = t - tw[1]; k = ss(0.0, 0.3, d); off = push * (k + 0.25 * math.sin(math.pi * k) * (1 - k))
            for j, sgn in ((0, -1), (1, 1)):
                px = cx + sgn * (dsz / 2 * 0.78 + gap + plw[j] / 2 + off) * S
                x = self.paste(x, self.spr(("plq", j), lambda j=j: shadowed(panel(plw[j], plh, GREEN)[0])), px, cy, A, S, matte=M)
                lit, un, _, t0 = self.sp_words(row, size, UNLIT_G)[j]
                if t < t0:
                    x = self.paste(x, un, px, cy + 4 * S, A, S, matte=M)
                else:
                    x = self.paste(x, lit, px, cy + 4 * S, A, S * (1 + 0.13 * (1 - ss(0, 0.2, t - t0))), matte=M)
            return self.paste(x, self.spr("divided", lambda: shadowed(diamond(dsz, picto)[0])), cx, cy, A, S * (1 + 0.10 * math.sin(math.pi * k) * (1 - k) * 2), matte=M)
        self.add_sign("divided", 74.5, 76.3, dsz * 0.78 + 2 * gap + sum(plw) + 2 * push + 60, dsz + 20, draw)

    # row 31: the walker diamond; on the last word a second walker falls in beside the first
    def sign_walk(self):
        row, size = 31, 76; pos, bw, bh = self.layout(row, [[0, 1], [2, 3]], size); pw, phh = int(bw + 110), int(bh + 100)
        tw = [w[1] for w in self.rows[row]]; dsz = 320; gap = 10; tot = dsz + gap + pw

        def picto(d, cx, cy, u):
            walker(d, cx + 9 * u, cy + 1 * u, u * 1.05)

        def second():
            s = SS; im = Image.new("RGBA", (120 * s, 180 * s), (0, 0, 0, 0)); walker(ImageDraw.Draw(im), 60 * s, 90 * s, dsz * s / 100 * 1.05); return im

        def draw(x, t, cx, cy, S, A, M):
            dx = cx + (-tot / 2 + dsz / 2) * S; px = cx + (tot / 2 - pw / 2) * S
            x = self.paste(x, self.spr("walkplq", lambda: shadowed(panel(pw, phh, GREEN)[0])), px, cy, A, S, matte=M)
            x = self.paste(x, self.spr("walk", lambda: shadowed(diamond(dsz, picto)[0])), dx, cy, A, S, matte=M)
            d = t - tw[3]
            if d >= -0.05:                                                # the second walker steps in from behind
                u = ss(-0.05, 0.3, d); hop = -10 * math.sin(math.pi * min(1.0, max(0.0, d) / 0.3))
                x = self.paste(x, self.spr("walk2", second), dx + (9 - 26 - 30 * (1 - u)) * dsz / 100 * 1.0 * S, cy + (1 * dsz / 100 + hop) * S, A * u, S, matte=M)
            return self.draw_words(x, t, row, size, UNLIT_G, (px - bw / 2 * S, cy - bh / 2 * S), S, A, M, pos)
        self.add_sign("walk", 158.45, 160.9, tot + 40, dsz + 10, draw)

    # row 36: the rear-view mirror; behind us her taillights get smaller on the road we came by
    def sign_mirror(self):
        row, size = 36, 72; pos, bw, bh = self.layout(row, [[0, 1], [2, 3, 4]], size); pw, phh = int(bw + 110), int(bh + 96)
        mw, mh = 700, 230; tot_h = mh + 70 + 26 + phh; t_on = self.rows[row][0][1]

        def frame():
            s = SS; pad = 30; im = Image.new("RGBA", ((mw + 2 * pad) * s, (mh + 70 + 2 * pad) * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            cxm = im.width / 2; top = pad * s
            d.rounded_rectangle([cxm - 20 * s, top, cxm + 20 * s, top + 84 * s], 8 * s, fill=(26, 28, 34, 255), outline=(88, 96, 116, 255), width=2 * s)   # the stalk
            y0 = top + 70 * s
            d.rounded_rectangle([pad * s, y0, (pad + mw) * s, y0 + mh * s], 56 * s, fill=(20, 22, 28, 255), outline=(120, 130, 152, 255), width=3 * s)
            d.rounded_rectangle([(pad + 14) * s, y0 + 14 * s, (pad + mw - 14) * s, y0 + (mh - 14) * s], 44 * s, fill=(4, 7, 16, 255))
            return shadowed(im)

        def draw(x, t, cx, cy, S, A, M):
            my = cy - tot_h / 2 * S + (70 + mh) / 2 * S
            x = self.paste(x, self.spr("mirror", frame), cx, my, A, S, matte=M)
            rgb, a = self.road(t, car=(0.7 + 1.2 * max(0.0, t - t_on), 0.5), cw=mw - 28, ch=mh - 28, mirror=True); m = self.road_mask(mw - 28, mh - 28, 44)
            x = self.paste(x, (rgb * m, a * m), cx, my + 35 * S, A, S, matte=M)
            return plaque(x, t, cx, cy + tot_h / 2 * S - phh / 2 * S, S, A, M)

        def plaque(x, t, cx, py, S, A, M):
            x = self.paste(x, self.spr("mirplq", lambda: shadowed(panel(pw, phh, GREEN)[0])), cx, py, A, S, matte=M)
            return self.draw_words(x, t, row, size, UNLIT_G, (cx - bw / 2 * S, py - bh / 2 * S), S, A, M, pos)
        self.add_sign("remind", 176.45, 179.23, pw + 40, phh + 40, plaque, exit_last=False)       # the plate alone (the mirror showed the car)

    # row 41: the fork diagram; the stem is lit with the line, the two branches light on the last two words and lean apart
    def sign_fork(self):
        row, size = 41, 72; pos, bw, bh = self.layout(row, [[0, 1, 2], [3, 4, 5], [6, 7]], size); aw = 300
        pw, phh = int(bw + aw + 130), int(bh + 100); tw = [w[1] for w in self.rows[row]]

        def part(kind, col):
            def f():
                s = SS; im = Image.new("RGBA", (aw * s, 300 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = col + (255,); cxm = aw * s / 2; wd = 26 * s
                if kind == "stem":
                    thick(d, [(cxm, 286 * s), (cxm, 176 * s)], wd, c)
                else:
                    sg = -1 if kind == "left" else 1
                    pts = [(cxm, 176 * s), (cxm + sg * 16 * s, 132 * s), (cxm + sg * 52 * s, 96 * s), (cxm + sg * 84 * s, 62 * s)]
                    thick(d, pts, wd, c); arrow_head(d, (cxm + sg * 112 * s, 32 * s), math.atan2(-30, sg * 28), 62 * s, c)
                return im
            return f

        def draw(x, t, cx, cy, S, A, M):
            x = self.paste(x, self.spr("forkpanel", lambda: shadowed(panel(pw, phh, GREEN)[0])), cx, cy, A, S, matte=M)
            x = self.draw_words(x, t, row, size, UNLIT_G, (cx + (-pw / 2 + 56) * S, cy - bh / 2 * S), S, A, M, pos)
            ax = cx + (pw / 2 - 40 - aw / 2) * S
            for kind, t0, sg in (("left", tw[7], -1), ("right", tw[6], 1), ("stem", tw[0], 0)):
                d = t - t0; lit = d >= 0; k = ss(0, 0.35, d)
                x = self.paste(x, self.spr(("fk", kind, lit), part(kind, WHITE if lit else UNLIT_G)), ax + sg * 16 * k * S, cy, A, S, rot=-sg * 7 * k, matte=M)
            return x
        self.add_sign("fork", 194.45, 198.95, pw + 40, phh + 40, draw)

    # the road barricade where the pre-chorus says the road is closed (bar 68.89; no words: row 10's word times are squeezed)
    def barricade(self):
        bw_, bh_ = 600, 400

        def base():
            s = SS; im = Image.new("RGBA", (bw_ * s, bh_ * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            for px in (110, 490):
                d.rectangle([(px - 9) * s, 70 * s, (px + 9) * s, 372 * s], fill=(150, 156, 166, 255))
                d.rounded_rectangle([(px - 70) * s, 364 * s, (px + 70) * s, 384 * s], 6 * s, fill=(110, 116, 126, 255))
            for by in (96, 186, 276):
                b = Image.new("RGBA", (540 * s, 60 * s), (248, 248, 246, 255)); bd = ImageDraw.Draw(b)
                for k in range(-2, 12):
                    x0 = k * 104 * s; bd.polygon([(x0, 60 * s), (x0 + 52 * s, 60 * s), (x0 + 112 * s, 0), (x0 + 60 * s, 0)], fill=(255, 112, 0, 255))
                m = Image.new("L", b.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, b.width - 1, b.height - 1], 8 * s, fill=255); b.putalpha(m)
                im.alpha_composite(b, (30 * s, by * s))
            for px in (110, 490):
                d.rounded_rectangle([(px - 22) * s, 58 * s, (px + 22) * s, 78 * s], 4 * s, fill=(40, 42, 48, 255))
                d.ellipse([(px - 30) * s, 4 * s, (px + 30) * s, 64 * s], fill=(34, 30, 24, 255), outline=(90, 80, 60, 255), width=2 * s)
                d.ellipse([(px - 22) * s, 12 * s, (px + 22) * s, 56 * s], fill=(110, 62, 8, 255))
            return shadowed(im)

        def lamp():
            s = SS; n = 260 * s; im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); g = Image.new("L", (n, n), 0)
            ImageDraw.Draw(g).ellipse([n / 2 - 34 * s, n / 2 - 34 * s, n / 2 + 34 * s, n / 2 + 34 * s], fill=255)
            gl = Image.new("RGBA", (n, n), AMBER + (0,)); gl.putalpha(g.filter(ImageFilter.GaussianBlur(26 * s)).point(lambda v: min(255, int(v * 1.5)))); im.alpha_composite(gl)
            ImageDraw.Draw(im).ellipse([n / 2 - 22 * s, n / 2 - 22 * s, n / 2 + 22 * s, n / 2 + 22 * s], fill=(255, 214, 120, 255))
            return im

        def draw(x, t, cx, cy, S, A, M):
            x = self.paste(x, self.spr("barricade", base), cx, cy, A, S, matte=M)
            b = self.beatpos(t); on = int(math.floor(b * 2)) % 2                    # the two lamps alternate on the eighth notes
            px = cx + (-190 if on == 0 else 190) * S
            return self.paste(x, self.spr("barlamp", lamp), px, cy + (34 - 200) * S, A, S, matte=M)
        self.add_sign("barricade", 68.6, 70.73, bw_ + 20, bh_ + 20, draw, exit_last=False)

    # the traffic light of the second pre-chorus (he lets her go): red, then green on the third beat of the bar (153.51)
    def signal(self):
        sw, sh = 200, 440; t_go = float(self.beats[int(np.argmin(np.abs(self.beats - 154.43)))])

        def base():
            s = SS; im = Image.new("RGBA", (sw * s, sh * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            d.rounded_rectangle([14 * s, 14 * s, (sw - 14) * s, (sh - 14) * s], 26 * s, fill=(22, 22, 24, 255), outline=YEL + (255,), width=7 * s)
            d.rounded_rectangle([46 * s, 40 * s, (sw - 46) * s, (sh - 40) * s], 14 * s, fill=(8, 8, 10, 255), outline=(60, 62, 70, 255), width=2 * s)
            for i in range(3):
                cy = (40 + 60 + i * 120) * s
                d.ellipse([58 * s, cy - 42 * s, (sw - 58) * s, cy + 42 * s], fill=((46, 10, 10), (48, 36, 6), (8, 40, 14))[i] + (255,))
                d.pieslice([52 * s, cy - 50 * s, (sw - 52) * s, cy + 46 * s], 180, 360, fill=(20, 20, 22, 255))
                d.ellipse([58 * s, cy - 36 * s, (sw - 58) * s, cy + 48 * s], fill=((46, 10, 10), (48, 36, 6), (8, 40, 14))[i] + (255,))
            return shadowed(im)

        def lens(col):
            def f():
                s = SS; n = 360 * s; im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); g = Image.new("L", (n, n), 0)
                ImageDraw.Draw(g).ellipse([n / 2 - 44 * s, n / 2 - 44 * s, n / 2 + 44 * s, n / 2 + 44 * s], fill=255)
                gl = Image.new("RGBA", (n, n), col + (0,)); gl.putalpha(g.filter(ImageFilter.GaussianBlur(34 * s)).point(lambda v: min(255, int(v * 1.6)))); im.alpha_composite(gl)
                ImageDraw.Draw(im).ellipse([n / 2 - 40 * s, n / 2 - 34 * s, n / 2 + 40 * s, n / 2 + 46 * s], fill=tuple(min(255, int(c * 0.6 + 110)) for c in col) + (255,))
                return im
            return f

        def draw(x, t, cx, cy, S, A, M):
            x = self.paste(x, self.spr("signal", base), cx, cy, A, S, matte=M)
            if t < t_go:
                return self.paste(x, self.spr("lens_r", lens((255, 40, 34))), cx, cy + (100 - 220) * S, A, S, matte=M)
            return self.paste(x, self.spr("lens_g", lens((110, 232, 96))), cx, cy + (340 - 220) * S, A, S * (1 + 0.2 * (1 - ss(0, 0.25, t - t_go))), matte=M)
        self.add_sign("signal", 153.52, 155.33, sw + 20, sh + 20, draw, exit_last=False)

    # winding-road diamonds: the troubled start of verse 2, and the long solo
    def winding(self):
        dsz = 320

        def picto(d, cx, cy, u):
            c = INK + (255,); pts = []
            for k in range(41):
                v = k / 40; pts.append((cx + 11 * u * math.sin(v * 2 * math.pi * 1.25), cy + 27 * u - v * 44 * u))
            thick(d, pts, 6.5 * u, c); dx_, dy_ = pts[-1][0] - pts[-4][0], pts[-1][1] - pts[-4][1]; a = math.atan2(dy_, dx_)
            arrow_head(d, (pts[-1][0] + 13 * u * math.cos(a), pts[-1][1] + 13 * u * math.sin(a)), a, 18 * u, c)

        def draw(x, t, cx, cy, S, A, M):
            sway = 3.0 * math.sin(2 * math.pi * self.beatpos(t) / 4.0)             # it rocks once a bar
            return self.paste(x, self.spr("winding", lambda: shadowed(diamond(dsz, picto)[0])), cx, cy, A, S, rot=sway, matte=M)
        self.add_sign("winding_v2", 124.6, 128.3, dsz + 30, dsz + 30, draw)
        self.add_sign("winding_solo", 206.74, 210.36, dsz + 30, dsz + 30, draw, exit_last=False)

    # ------------------------------------------------------------------ placement
    def place(self, p):
        if p.name in POS:
            p.cx, p.cy, p.S = POS[p.name]; return
        a, b = p.t0 + 0.02, p.t1 - 0.02
        tries = [("people", 1.0), ("people", 0.86), ("people", 0.74), ("heads", 0.86), ("heads", 0.74), ("heads", 0.62), ("heads", 0.5)]
        for avoid, sc in tries:
            w, h = p.w * sc, p.h * sc
            fb = self.pm.free_box(a, b, w + 40, h + 40, prefer=p.prefer or (W / 2, H * 0.34), avoid=avoid, margin=44, step=20)
            if fb:
                p.cx, p.cy, p.S, p.how = fb[0] + (w + 40) / 2 - p.ox * sc, fb[1] + (h + 40) / 2, sc, avoid; return
        p.cx = None                                                       # no room in this shot: the piece is left out

    # ------------------------------------------------------------------ per frame
    def apply(self, x, t):
        x = self.lights(x, t)
        for p in self.pieces:
            if p.cx is None or not (p.t0 <= t < p.t1):
                continue
            d = t - p.t0; A = 1.0 if p.cont else ss(0, 0.2, d); S = p.S * (1.0 if p.cont else 0.88 + 0.12 * ss(0, 0.3, d))
            S *= 1 + 0.035 * (t - p.t0) / max(p.t1 - p.t0, 0.5)             # it keeps coming closer
            if p.exit:
                u = ss(p.t1 - 0.24, p.t1, t); A *= 1 - u; S *= 1 + 0.16 * u
            x = p.draw(x, t, p.cx, p.cy, S, A, self.head_matte(t) if p.matte else None)
        return x
