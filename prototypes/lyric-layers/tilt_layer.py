"""'Tilt' lyric layer for 05 You Shook Me All Night Long (concept: metadata/specs/05-concept.md, revised with the band
leader's notes of 2026-11-30: words timed by forced alignment, animations that act out the lines, text in each shot's
free space, nothing like a caption strip).
Lamp lettering (heavy serif caps, lit from behind like a pinball glass): a line is printed unlit just before it is sung
and every word lights on its own aligned time. Each lyric image gets its own small act (FX below); the picture itself
shakes, quakes and jolts on the words that say so; at the band stop the picture tilts and TILT burns alone.
Events: _derived/overnight/tilt_05_lines.json (setup/tilt_events.py + setup/tilt_room.py).
API: L = TiltLayer(events); frame = L.apply(frame, t)   (frame: float RGB [3,H,W] on CUDA)."""
import os
import math
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"
FONT = r"C:\Windows\Fonts\BOOKOSB.TTF"
# Palette chosen by the band leader on 2026-11-30 (frame 2 of 05_palettes.jpg): white lamps, AC/DC red key word.
WARM, WARM_HI, GLOW = (238, 238, 240), (255, 255, 255), (255, 255, 255)
KEY, KEY_HI, KEY_GLOW = (225, 20, 28), (255, 120, 110), (255, 30, 40)
UNLIT, ICE, ICE_GLOW, TILT_RED = (132, 108, 84), (190, 235, 255), (90, 190, 255), (227, 20, 27)
KEYK, GAP, PITCH, PAD = 1.18, 0.30, 1.08, 56
TILT_T, CHORD_T = 212.60, 217.33

# What each line does (by index into metadata/lyricist/05.json; words by position in the shown line). Why, per line:
#  0 the machine idles (engine vibration)        1 the O's of the motor word turn like gears; the last word gets a glint
#  4 the "sightless" word goes out of focus      6 the first word punches in, the last one is knocked down
#  7 the line the room shouts: lamp chase        12/31 the walls shake = the picture shakes sideways
# 13/32 the earth quakes = the picture rumbles vertically, harder     14/33 the aching word throbs
# titles: the picture is jolted on the hook word and the held last word stretches while she holds it
# 19 double: the word is seen double             25 the meal word gets eaten (bites)      26 the last word grows
# 27 the cool word freezes to ice blue           28/29 a round card flips to the next round (the boxing rally)
# 30 the swing word swings                       42 knocked: hit, and the last word drops     45 shaking shakes
FX = {0: {"k": "rev"}, 1: {"k": "gears", "glint": -1}, 2: {"k": "pop"}, 4: {"k": "defocus"}, 6: {"k": "punch", "drop": -1},
      7: {"k": "chase"}, 12: {"k": "shake", "amp": 7}, 13: {"k": "quake", "amp": 10}, 14: {"k": "throb"},
      19: {"k": "double"}, 21: {"k": "pop"}, 22: {"k": "pop"}, 25: {"k": "bites"}, 26: {"k": "grow"}, 27: {"k": "ice"},
      28: {"k": "round", "n": 2}, 29: {"k": "round", "n": 3}, 30: {"k": "swing"},
      31: {"k": "shake", "amp": 9}, 32: {"k": "quake", "amp": 13}, 33: {"k": "throb"},
      42: {"k": "punch", "drop": -1, "pw": "key"}, 45: {"k": "shake", "amp": 6, "small": True}, 47: {"k": "jolt"},
      48: {"k": "pop"}, 49: {"k": "pop"}, 55: {"k": "pop"}}
TITLES = {16: 8, 18: 9, 35: 10, 37: 11, 39: 12, 41: 13, 44: 13, 46: 14, 50: 14, 52: 15, 54: 16}   # jolt px, growing
JOLT = [1, -0.62, 0.38, -0.20, 0.09, -0.03, 0]


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def to_t(img):
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3], a[3:4]


def grad_fill(mask, top, bot):
    w, h = mask.size; g = Image.new("RGBA", (w, h))
    col = np.linspace(0, 1, h)[:, None, None] * (np.array(bot) - np.array(top)) + np.array(top)
    arr = np.concatenate([np.repeat(col, w, 1), np.asarray(mask, np.float32)[..., None]], 2).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def gear(d, cx, cy, r, ang, col):
    pts = []; n = 8
    for k in range(n * 4):
        a = ang + k * math.pi * 2 / (n * 4); rr = r if (k % 4) in (0, 1) else r * 0.76
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=col); d.ellipse([cx - r * 0.30, cy - r * 0.30, cx + r * 0.30, cy + r * 0.30], fill=0)


def word_img(text, size, fill_top, fill_bot, glow, lit=True, skip=None, bites=0, glow_k=1.0):
    """One word as RGBA with its glow (lit) or as flat unlit print; skip = letter indices left empty (gears go there)."""
    f = ImageFont.truetype(FONT, size); bb = f.getbbox(text); w, h = bb[2] - bb[0], int(size * 1.08)
    m = Image.new("L", (w + 2 * PAD, h + 2 * PAD), 0); d = ImageDraw.Draw(m); x = PAD - bb[0]; asc = f.getmetrics()[0]
    y = PAD + int(size * 0.98) - asc
    if skip:
        for j, ch in enumerate(text):
            if j not in skip:
                d.text((x + f.getlength(text[:j]), y), ch, font=f, fill=255)
    else:
        d.text((x, y), text, font=f, fill=255)
    for b in range(bites):                                   # bites out of the right side of the word, top then bottom
        bx = PAD + w - (b // 2) * size * 0.50 - size * 0.05; by = PAD + (0.12 if b % 2 == 0 else 0.86) * h; r = size * 0.30
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=0)
        for q in range(5):
            a = math.pi * (0.55 + q * 0.2) if b % 2 == 0 else math.pi * (-0.45 + q * 0.2); d.ellipse([bx + r * math.cos(a) - r * 0.2, by + r * math.sin(a) - r * 0.2, bx + r * math.cos(a) + r * 0.2, by + r * math.sin(a) + r * 0.2], fill=0)
    out = Image.new("RGBA", m.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", m.size, (0, 0, 0, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.10)).point(lambda v: min(255, int(v * 1.5))))
    out.alpha_composite(sh)                                  # a soft dark seat so the word reads on any picture
    if lit:
        for rad, al in ((size * 0.22, 0.55 * glow_k), (size * 0.07, 0.85 * glow_k)):
            gl = Image.new("RGBA", m.size, glow + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(rad)).point(lambda v, al=al: min(255, int(v * al * 1.6))))
            out.alpha_composite(gl)
        out.alpha_composite(grad_fill(m, fill_top, fill_bot))
        edge = m.filter(ImageFilter.GaussianBlur(1.2)); hi = Image.new("RGBA", m.size, (255, 255, 255, 0))
        hi.putalpha(Image.fromarray((np.asarray(edge, np.float32) * np.linspace(0.55, 0.0, m.size[1])[:, None]).astype(np.uint8)))
        out.alpha_composite(hi)                              # a little hot top edge: lit from behind the glass
    else:
        fl = Image.new("RGBA", m.size, fill_top + (0,)); fl.putalpha(m.point(lambda v: int(v * 0.78))); out.alpha_composite(fl)
    return out, (w, h)


class TiltLayer:
    def __init__(self, events, W=2560, H=1440):
        self.W, self.H = W, H
        self.ev = [e for e in events if e.get("box")]
        self.cache = {}
        for e in self.ev:
            self.layout(e)
        self.pic = self.picture_events()
        import json, os
        xp = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), "_derived/overnight/tilt_05_extra.json")
        tb = json.load(open(xp)).get("tilt") if os.path.exists(xp) else None
        if tb:                                                      # TILT + REPLAY as one block centred in the free space
            self.tilt_size = int(min(320, tb["w"] / 2.9, tb["h"] / 1.9)); self.tilt_pos = (tb["cx"], tb["cy"] - int(self.tilt_size * 0.3))
        base = torch.eye(2, 3, device=dev)[None]; self.grid_shape = (1, 3, H, W); self.base = base

    def overlapping(self, a, b):
        return [(e["i"], e["on"], e["off"], e["box"]) for e in self.ev if e["on"] < b and e["off"] > a] + [("pic", p) for p in self.pic if p[0] < b and p[1] > a]

    # ---- layout: rows from the room map, the largest size that fills the free box
    def layout(self, e):
        x0, y0, x1, y1 = e["box"]; bw, bh = x1 - x0 - 60, y1 - y0 - 40; rows = e["rows"]; ws = e["words"]
        f100 = ImageFont.truetype(FONT, 100)
        wl = [f100.getlength(w["w"].upper()) * (KEYK if w["key"] else 1.0) for w in ws]
        roww = [sum(wl[j] for j in r) + 100 * GAP * (len(r) - 1) for r in rows]
        size = min(e.get("size_max", 150), bw / max(roww) * 100, bh / (1 + PITCH * (len(rows) - 1)) / 1.12 * 100)
        size = int(max(40, size)); e["size"] = size; k = size / 100
        th = size * (1 + PITCH * (len(rows) - 1)); cy0 = (y0 + y1) / 2 - th / 2 + size * 0.5
        for ri, r in enumerate(rows):
            x = (x0 + x1) / 2 - roww[ri] * k / 2
            if ws[-1]["w"].lower() == "long":                   # the hook: sit left in the box, the held word stretches right
                x = x0 + 30
            for j in r:
                ws[j]["cx"], ws[j]["cy"], ws[j]["size"] = x + wl[j] * k / 2, cy0 + ri * size * PITCH, int(round(size * (KEYK if ws[j]["key"] else 1.0)))
                x += wl[j] * k + size * GAP

    # ---- the picture's own motion (shake, quake, jolt, tilt): list of (t0, t1, kind, amp)
    def picture_events(self):
        P = []
        for e in self.ev:
            fx = FX.get(e["i"], {}); kw = next((w for w in e["words"] if w["key"]), e["words"][0])
            if fx.get("k") == "shake":
                P.append((kw["t0"], kw["t0"] + 0.75, "shake", fx["amp"] * (0.5 if fx.get("small") else 1)))
            elif fx.get("k") == "quake":
                P.append((kw["t0"], kw["t0"] + 0.95, "quake", fx["amp"]))
            elif fx.get("k") == "jolt":
                P.append((kw["t0"], kw["t0"] + 0.24, "jolt", 13))
            if e["i"] in TITLES:
                P.append((e["words"][0]["t0"], e["words"][0]["t0"] + 0.24, "jolt", TITLES[e["i"]]))
        P.append((TILT_T, CHORD_T + 0.2, "tilt", 2.6)); P.append((CHORD_T, CHORD_T + 0.24, "jolt", 8))
        return P

    def warp(self, x, t):
        dx = dy = rot = 0.0; zoom = 1.0
        for t0, t1, k, amp in self.pic:
            if not (t0 <= t < t1):
                continue
            u = (t - t0) / (t1 - t0)
            if k == "shake":
                dx += amp * math.sin(2 * math.pi * 11 * (t - t0)) * (1 - u) ** 1.2
            elif k == "quake":
                env = math.sin(math.pi * min(1, u * 1.6)) if u < 0.625 else (1 - u) / 0.375
                dy += amp * math.sin(2 * math.pi * 7 * (t - t0)) * env; dx += 0.35 * amp * math.sin(2 * math.pi * 4.3 * (t - t0) + 1) * env
            elif k == "jolt":
                f = min(6, int(round((t - t0) * 30))); dx += amp * JOLT[f]; dy += -0.3 * amp * JOLT[f]
            elif k == "tilt":                                # the machine is tilted: snaps over in 3 frames, snaps back on the chord
                rot += amp * (ss(t0, t0 + 0.10, t) - ss(CHORD_T, CHORD_T + 0.07, t)); zoom *= 1 + 0.085 * (ss(t0, t0 + 0.10, t) - ss(CHORD_T, CHORD_T + 0.07, t))
        if dx == 0 and dy == 0 and rot == 0:
            return x
        if rot == 0:
            zoom = 1 + 2 * max(abs(dx) / self.W, abs(dy) / self.H) + 0.002
        c, s = math.cos(math.radians(rot)) / zoom, math.sin(math.radians(rot)) / zoom
        th = torch.tensor([[c, -s * self.H / self.W, -2 * dx / self.W], [s * self.W / self.H, c, -2 * dy / self.H]], device=dev)[None]
        g = F.affine_grid(th, (1, 3, self.H, self.W), align_corners=False)
        return F.grid_sample(x[None], g, mode="bilinear", padding_mode="border", align_corners=False)[0]

    # ---- sprites
    def spr(self, key, fn):
        if key not in self.cache:
            img = fn(); self.cache[key] = to_t(img[0] if isinstance(img, tuple) else img)
        return self.cache[key]

    def paste(self, x, sp, cx, cy, alpha=1.0, scale=1.0, rot=0.0, sx=1.0, blur=0.0, pivot_top=False):
        if alpha <= 0.004:
            return x
        rgb, a = sp
        if scale != 1.0 or rot != 0.0 or sx != 1.0 or blur > 0:
            src = torch.cat([rgb, a], 0)[None]; _, _, h, w = src.shape
            if blur > 0:
                kk = int(blur) * 2 + 1; src = F.avg_pool2d(F.pad(src, [kk // 2] * 4, mode="replicate"), kk, 1); src = F.avg_pool2d(F.pad(src, [kk // 2] * 4, mode="replicate"), kk, 1)
            if scale != 1.0 or rot != 0.0 or sx != 1.0:
                nw, nh = int(w * max(1.0, scale * sx) * (1.25 if rot else 1.0)) + 2, int(h * max(1.0, scale) * (1.6 if rot else 1.0)) + 2
                pw, ph = (nw - w) // 2, (nh - h) // 2
                src = F.pad(src, [pw, nw - w - pw, ph, nh - h - ph]); _, _, h2, w2 = src.shape
                c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
                th = torch.tensor([[c / (scale * sx), -s * h2 / w2 / (scale * sx), 0.0], [s * w2 / h2 / scale, c / scale, 0.0]], device=dev)
                g = F.affine_grid(th[None], src.shape, align_corners=False)
                src = F.grid_sample(src, g, mode="bilinear", padding_mode="zeros", align_corners=False)
            rgb, a = src[0, :3], src[0, 3:4]
        _, h, w = a.shape
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(self.W, x0 + w), min(self.H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        sa = (a[:, ys - y0:ye - y0, xs - x0:xe - x0] * alpha).clamp(0, 1); sr = rgb[:, ys - y0:ye - y0, xs - x0:xe - x0]
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + sr * sa
        return x

    def word_sprites(self, e, j):
        w = e["words"][j]; txt = w["w"].upper(); size = w["size"]; fx = FX.get(e["i"], {}); k = (e["i"], j)
        skip = [q for q, ch in enumerate(txt) if ch == "O"] if fx.get("k") == "gears" and w["key"] else None
        top, bot, glow = (KEY_HI, KEY, KEY_GLOW) if w["key"] else (WARM_HI, WARM, GLOW)
        if fx.get("k") == "ice" and w["key"]:
            top, bot, glow = (240, 250, 255), ICE, ICE_GLOW
        lit = self.spr(k + ("lit",), lambda: word_img(txt, size, top, bot, glow, True, skip))
        un = self.spr(k + ("un",), lambda: word_img(txt, size, UNLIT, UNLIT, glow, False, skip))
        return lit, un, skip

    # ---- per frame
    def apply(self, x, t):
        x = self.warp(x, t)
        if TILT_T <= t:                                              # the band stops: everything dark but TILT; REPLAY on the chord
            return self.tilt(x, t)
        for e in self.ev:
            if e["on"] <= t < e["off"] + 0.2:
                x = self.line(x, e, t)
        return x

    def line(self, x, e, t):
        fx = FX.get(e["i"], {}); kind = fx.get("k"); ws = e["words"]; n = len(ws)
        a_line = ss(e["on"], e["on"] + 0.13, t) * (1 - ss(e["off"], e["off"] + 0.2, t))
        title = e["i"] in TITLES
        for j, w in enumerate(ws):
            lit, un, skip = self.word_sprites(e, j)
            d = t - w["t0"]; fr = int(math.floor(d * 30 + 1e-6))
            l = 0.0 if d < 0 else (0.6 if fr == 0 else 0.15 if fr == 1 else 1.0)       # filament flicker: full on the syllable
            cx, cy, sc, rot, sx, blur, al, pivot = w["cx"], w["cy"], 1.0, 0.0, 1.0, 0.0, 1.0, False
            keyw = w["key"]; last = j == n - 1
            if d >= 0:
                sc *= 1 + 0.10 * (1 - ss(0, 0.16, d))                                   # every word lands with a small swell
            if kind == "rev" and keyw and d >= 0:                                        # engine idle: fast small vibration
                cx += 2.6 * math.sin(2 * math.pi * 26 * t); cy += 1.8 * math.sin(2 * math.pi * 31 * t + 1)
            if kind == "rev" and j == 0 and -0.14 <= d < 0.1:                            # the first words arrive fast, from the left
                cx -= 420 * (1 - ss(-0.14, 0.02, d)) ** 2
            if kind == "pop" and keyw and d >= 0:
                sc *= 1 + 0.22 * (1 - ss(0, 0.28, d))
            if kind == "defocus" and keyw and d > 0.25:                                  # sightless: out of focus
                blur = 7 * ss(0.25, 0.8, d); al *= 1 - 0.35 * ss(0.25, 0.8, d)
            if kind == "punch":
                tgt = keyw if fx.get("pw") == "key" else j == 0
                if tgt and -0.10 <= d:
                    cx += 520 * (1 - ss(-0.10, 0.0, d)) ** 2; sc *= 1 + 0.25 * (1 - ss(0, 0.2, d)) if d >= 0 else 1
                if tgt and d < -0.10:
                    al = 0
                hit = next((q for q in ws if (q["key"] if fx.get("pw") == "key" else q is ws[0])), ws[0])["t0"]
                if not tgt and 0 <= t - hit < 0.2:                                       # the others take the hit
                    cx -= 14 * JOLT[min(6, int((t - hit) * 30))]
                if last and fx.get("drop") and d > 0.22:                                 # knocked down: falls, turning, bulb dying
                    u = d - 0.22; cy += 900 * u * u; rot = -70 * min(1.0, u * 1.6); al *= 1 - ss(0.25, 0.6, u); l *= 1 - ss(0.0, 0.3, u)
            if kind == "throb" and keyw and d >= 0:
                sc *= 1 + 0.09 * (0.5 - 0.5 * math.cos(2 * math.pi * 3.2 * d))
            if kind in ("shake", "quake") and keyw and 0 <= d < 0.9:
                env = (1 - d / 0.9)
                cx += 9 * math.sin(2 * math.pi * 13 * d) * env * (1 if kind == "shake" else 0.4); cy += 9 * math.sin(2 * math.pi * 9 * d) * env * (0.3 if kind == "shake" else 1)
            if kind == "grow" and last and d >= 0:
                sc *= 1 + 0.42 * ss(0, max(0.4, e["t_end"] - w["t0"]), d)
            if kind == "swing" and keyw and d >= 0:
                rot = 15 * math.sin(2 * math.pi * 1.5 * d) * math.exp(-1.3 * d)                 # hangs from its top edge
                cx += math.sin(math.radians(rot)) * w["size"] * 0.55; cy += (1 - math.cos(math.radians(rot))) * w["size"] * 0.55
            if kind == "jolt" and keyw and 0 <= d < 0.24:
                cx += 22 * JOLT[min(6, fr)]
            if title:
                if j == 0 and 0 <= d < 0.24:                                             # the hook word is hit
                    cx += 2.2 * TITLES[e["i"]] * JOLT[min(6, fr)]; sc *= 1.0 + 0.12 * (1 - ss(0, 0.2, d))
                if last and d >= 0:                                                      # the held word stretches while she holds it
                    sx = 1 + 0.38 * ss(0, max(0.5, e["t_end"] - w["t0"]), d)
                    tw = ImageFont.truetype(FONT, w["size"]).getlength(w["w"].upper())
                    grow = min((sx - 1) * tw, max(0.0, self.W - 50 - (w["cx"] + tw / 2)))      # grows to the right, as far as the frame allows
                    sx = 1 + grow / tw; cx += grow / 2
            if kind == "chase" and keyw and d >= 0:                                      # the shouted word: letter lamp chase
                x = self.chase(x, e, j, w, cx, cy, sc, a_line, d); continue
            if kind == "double" and keyw and d >= 0:                                     # seen double: a ghost splits off and returns
                off = 26 * math.sin(math.pi * min(1.0, d / 0.7))
                x = self.paste(x, lit, cx + off, cy - off * 0.25, a_line * 0.55 * l, sc); cx -= off * 0.4
            if kind == "bites" and keyw and d >= 0:
                nb = min(4, int(d / max(0.18, (e["off"] - w["t0"]) / 5)))
                if nb:
                    lit = self.spr((e["i"], j, "b", nb), lambda nb=nb: word_img(w["w"].upper(), w["size"], KEY_HI, KEY, KEY_GLOW, True, None, nb))
            if al <= 0:
                continue
            if l < 1.0:
                x = self.paste(x, un, cx, cy, a_line * al * (1 - l), sc, rot, sx, blur, pivot)
            if l > 0:
                x = self.paste(x, lit, cx, cy, a_line * al * l, sc, rot, sx, blur, pivot)
            if skip and kind == "gears":                                                 # gears in place of the O's, turning once lit
                f = ImageFont.truetype(FONT, w["size"]); txt = w["w"].upper(); tw = f.getbbox(txt)[2] - f.getbbox(txt)[0]
                for q in skip:
                    gx = cx - tw / 2 + f.getlength(txt[:q]) + f.getlength("O") / 2; ang = (max(0.0, d) * 4.5 * (1 if q % 2 else -1)) % (math.pi / 4)
                    stp = int(ang / (math.pi / 4) * 12)
                    gs = self.spr(("gear", w["size"], stp, l > 0.5), lambda stp=stp: self.gear_img(w["size"], stp * (math.pi / 4) / 12, l > 0.5))
                    x = self.paste(x, gs, gx, cy + w["size"] * 0.02, a_line)
            if fx.get("glint") and last and 0.05 <= d < 0.55:                            # clean: a glint crosses the word
                gl = self.spr(("glint", w["size"]), lambda: self.glint_img(w["size"]))
                f = ImageFont.truetype(FONT, w["size"]); tw = f.getlength(w["w"].upper())
                x = self.paste(x, gl, cx - tw / 2 + tw * ss(0.05, 0.55, d), cy, a_line * math.sin(math.pi * (d - 0.05) / 0.5))
        if kind == "round":                                                              # the round card flips to the next round
            kw = next((w for w in ws if w["key"]), ws[-1]); d = t - kw["t0"]
            if d >= -0.05:
                card = self.spr(("round", fx["n"], e["size"]), lambda: self.round_img(fx["n"], e["size"]))
                bx = max(w["cx"] for w in ws) ; by = min(w["cy"] for w in ws) - e["size"] * 1.05
                flip = max(0.05, abs(math.cos(math.pi * (1 - ss(-0.05, 0.22, d)))))
                cyc = by if by > e["size"] else max(w["cy"] for w in ws) + e["size"] * 1.05
                x = self.paste(x, card, min(self.W - 220, bx), cyc, a_line, 1.0 + 0.15 * (1 - ss(0.2, 0.4, d)), -6, flip)
        return x

    def chase(self, x, e, j, w, cx, cy, sc, a, d):
        """The shouted word: its letters light in a red / white / blue lamp chase, then hold in key red."""
        txt = w["w"].upper(); f = ImageFont.truetype(FONT, w["size"]); tw = f.getbbox(txt)[2] - f.getbbox(txt)[0]
        cols = [((255, 120, 110), (230, 40, 40), (255, 70, 60)), (WARM_HI, WARM, GLOW), ((170, 200, 255), (70, 120, 255), (80, 130, 255))]
        dur = max(0.5, w["t1"] - w["t0"])
        for q, ch in enumerate(txt):
            lx = cx - tw / 2 + f.getlength(txt[:q]) + f.getlength(ch) / 2
            tq = dur * 0.75 * q / len(txt); dq = d - tq
            if dq < 0:
                sp = self.spr(("ch", w["size"], ch, "un"), lambda ch=ch: word_img(ch, w["size"], UNLIT, UNLIT, GLOW, False))
                x = self.paste(x, sp, lx, cy, a, 1.0); continue
            ph = (q + int(d * 7)) % 3 if d < dur + 0.5 else None
            c = cols[ph] if ph is not None else (KEY_HI, KEY, KEY_GLOW)
            sp = self.spr(("ch", w["size"], ch, ph), lambda ch=ch, c=c: word_img(ch, w["size"], c[0], c[1], c[2], True))
            x = self.paste(x, sp, lx, cy - 16 * math.sin(math.pi * min(1.0, dq / 0.22)) * (dq < 0.22), a, sc * (1 + 0.16 * (1 - ss(0, 0.2, dq))))
        return x

    def gear_img(self, size, ang, lit):
        r = size * 0.36; s = int(r * 2 + 2 * PAD); m = Image.new("L", (s, s), 0); gear(ImageDraw.Draw(m), s / 2, s / 2, r, ang, 255)
        out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        sh = Image.new("RGBA", (s, s), (0, 0, 0, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.10))); out.alpha_composite(sh)
        if lit:
            gl = Image.new("RGBA", (s, s), KEY_GLOW + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.2)).point(lambda v: min(255, int(v * 0.9)))); out.alpha_composite(gl)
            out.alpha_composite(grad_fill(m, KEY_HI, KEY))
        else:
            fl = Image.new("RGBA", (s, s), UNLIT + (0,)); fl.putalpha(m.point(lambda v: int(v * 0.78))); out.alpha_composite(fl)
        return out

    def glint_img(self, size):
        s = int(size * 1.6); m = Image.new("L", (s, s), 0); d = ImageDraw.Draw(m); c = s / 2
        d.polygon([(c, c - size * 0.7), (c + size * 0.06, c), (c, c + size * 0.7), (c - size * 0.06, c)], fill=255)
        d.polygon([(c - size * 0.45, c), (c, c - size * 0.05), (c + size * 0.45, c), (c, c + size * 0.05)], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(1.5)); out = Image.new("RGBA", (s, s), (255, 255, 255, 0)); out.putalpha(m); return out

    def round_img(self, nround, size):
        fs = max(40, int(size * 0.62)); f = ImageFont.truetype(FONT, fs); txt = f"ROUND {nround}"; tw = int(f.getlength(txt))
        w, h = tw + fs, int(fs * 1.7); img = Image.new("RGBA", (w + 2 * PAD, h + 2 * PAD), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        sh = Image.new("L", img.size, 0); ImageDraw.Draw(sh).rounded_rectangle([PAD + 6, PAD + 10, PAD + w + 6, PAD + h + 10], 10, fill=170)
        img.putalpha(sh.filter(ImageFilter.GaussianBlur(12))); d = ImageDraw.Draw(img)
        d.rounded_rectangle([PAD, PAD, PAD + w, PAD + h], 10, fill=(244, 238, 222, 255), outline=(30, 26, 24, 255), width=5)
        d.rounded_rectangle([PAD + 12, PAD + 12, PAD + w - 12, PAD + h - 12], 6, outline=(200, 40, 34, 255), width=3)
        d.text((PAD + w / 2, PAD + h / 2), txt, font=f, fill=(30, 26, 24, 255), anchor="mm")
        return img

    def tilt(self, x, t):
        """212.60: the machine has been shaken too hard. The picture is tilted and dimmed; TILT burns, steady, in the free
        space of the still shot; on the final chord the picture snaps level, the knocker flashes, REPLAY lights."""
        dim = 0.62 + 0.38 * ss(CHORD_T, CHORD_T + 0.15, t)
        x = x * dim
        size = getattr(self, "tilt_size", 300); sp = self.spr(("TILT",), lambda: word_img("TILT", size, (255, 90, 80), TILT_RED, TILT_RED, True, glow_k=1.3))
        cx, cy = self.tilt_pos
        x = self.paste(x, sp, cx, cy, 1.0)
        if t >= CHORD_T:
            d = t - CHORD_T; fr = int(d * 30)
            if fr < 2:
                x = x + (0.5 if fr == 0 else 0.2) * (1 - x)                                # the knocker
            l = 0.6 if fr == 0 else 0.15 if fr == 1 else 1.0
            rp = self.spr(("REPLAY",), lambda: word_img("REPLAY", int(size * 0.4), WARM_HI, WARM, GLOW, True))
            blink = 1.0 if d < 0.5 or int((d - 0.5) * 3) % 2 == 0 else 0.25               # the lamp a machine blinks for a free game
            x = self.paste(x, rp, cx, cy + size * 0.82, l * blink)
        return x

    tilt_pos = (1400, 270); tilt_size = 230      # above every head in the still shot and in the final wide (checked on frames)
