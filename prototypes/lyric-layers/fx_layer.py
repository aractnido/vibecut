"""Lyric effects engine: one song's design = one spec file (metadata/specs/NN-fx.json), played on the song's lyric events
(_derived/overnight/lines_NN.json from setup/lyric_events.py + setup/tilt_room.py). Built 2026-11-30 from 05 ("Tilt") and
06 ("Made For") so that every song can have its own design overnight without sharing a look: the engine has NO look of its
own; font, colours, how words light and every effect come from the song's spec, each with its why.
What the band leader asked for (memory feedback_lyrics_act_out_the_words): every word lit on its forced-alignment time,
animations that act out what the line says on the word that says it, text in each shot's free space, never a caption strip.

SPEC (all keys optional except font):
{
 "song": "10", "concept": "<one sentence>", "why": "<why this idea for this song>",
 "font": "C:\\Windows\\Fonts\\X.TTF",   "upper": true,   "glow": 1.0,
 "colors": {"base": [[top rgb], [bottom rgb], [glow rgb]], "unlit": [r,g,b], "classes": {"love": [[..],[..],[..]], ...}},
 "light": "flicker" | "fade" | "pop" | "type",        # how a word turns on at its sung time
 "pulse": [[t0, t1, amount]],                         # the picture lifts on every beat inside these spans
 "lines": {"<lyricist index>": {
      "kcls": {"WORD": "class"},                       # key words and their colour class
      "fx":  [{"kind": "<word effect>", "word": "WORD" | "key" | "first" | "last" | "all", "p": {...}, "why": "..."}],
      "pic": [{"kind": "<picture effect>", "word": "WORD" | "key" | "first" | "last", "p": {...}, "why": "..."}]}},
 "moments": [{"t0": s, "t1": s, "kind": "word", "text": "TILT", "class": "red", "size": 260, "pos": "top" | "center" | "low",
              "fx": "<word effect>", "dim": 0.6, "why": "..."}],
 "title": {"font": "...", "color": [r,g,b] (0-1), "size": 110, "why": "..."}       # the plan's title card (render_song.py)
}
WORD EFFECTS (on the target word, starting when it is sung): pop, vibrate, defocus, punch, drop, throb, shake, quake, grow,
stretch, swing, jolt, double, recolor (p.class, p.after s), chase (p.colors list), heartbeat, glint, twinkle, echo (p.n),
rise, fall, flicker, blur_in, spin, wave, bounce, shrink, fade_out (p.after s), glow_burst, strike.
PICTURE EFFECTS (the whole frame, at the target word): shake, quake, jolt, dim (p.depth), flash (p.color), tint (p.color,
p.amount), zoom (p.amount), tilt (p.deg), blur (p.amount), mono (p.amount).
Usage: L = FxLayer(events, spec); frame = L.apply(frame, t)"""
import os
import json, math, random
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import tilt_layer as TL

dev = "cuda"; ss = TL.ss; PAD = 56; JOLT = [1, -0.62, 0.38, -0.20, 0.09, -0.03, 0]
WORD_FX = {"pop", "vibrate", "defocus", "punch", "drop", "throb", "shake", "quake", "grow", "stretch", "swing", "jolt", "double",
           "recolor", "chase", "heartbeat", "glint", "twinkle", "echo", "rise", "fall", "flicker", "blur_in", "spin", "wave",
           "bounce", "shrink", "fade_out", "glow_burst", "strike"}
PIC_FX = {"shake", "quake", "jolt", "dim", "flash", "tint", "zoom", "tilt", "blur", "mono"}


def word_img(font, text, size, top, bot, glow, lit=True, glow_k=1.0, strike=False):
    f = ImageFont.truetype(font, max(8, int(size))); bb = f.getbbox(text); w, h = max(1, bb[2] - bb[0]), int(size * 1.12)
    pad = max(PAD, int(size * 0.7))                                  # room for the glow at any size (big words clipped at 56 px)
    m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0); d = ImageDraw.Draw(m); asc = f.getmetrics()[0]
    d.text((pad - bb[0], pad + int(size * 0.98) - asc), text, font=f, fill=255)
    if strike:
        d.rectangle([pad - 6, pad + h * 0.48, pad + w + 6, pad + h * 0.48 + max(3, size * 0.07)], fill=255)
    out = Image.new("RGBA", m.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", m.size, (0, 0, 0, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.10)).point(lambda v: min(255, int(v * 1.5))))
    out.alpha_composite(sh)
    if lit:
        for rad, al in ((size * 0.22, 0.55 * glow_k), (size * 0.07, 0.85 * glow_k)):
            if al > 0.01:
                gl = Image.new("RGBA", m.size, tuple(glow) + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(rad)).point(lambda v, al=al: min(255, int(v * al * 1.6))))
                out.alpha_composite(gl)
        out.alpha_composite(TL.grad_fill(m, tuple(top), tuple(bot)))
    else:
        fl = Image.new("RGBA", m.size, tuple(top) + (0,)); fl.putalpha(m.point(lambda v: int(v * 0.78))); out.alpha_composite(fl)
    return out


def star_img(size, col=(255, 240, 210)):
    s = int(size * 2.4); m = Image.new("L", (s, s), 0); d = ImageDraw.Draw(m); c = s / 2
    for ang, l, w in ((0, 1.0, 0.032), (90, 1.0, 0.032), (45, 0.5, 0.022), (135, 0.5, 0.022)):
        a = math.radians(ang); dx, dy = math.cos(a), math.sin(a); L_, W_ = size * l, size * w
        d.polygon([(c + dx * L_, c + dy * L_), (c - dy * W_, c + dx * W_), (c - dx * L_, c - dy * L_), (c + dy * W_, c - dx * W_)], fill=255)
    d.ellipse([c - size * .09, c - size * .09, c + size * .09, c + size * .09], fill=255)
    core = Image.new("RGBA", (s, s), (255, 255, 255, 0)); core.putalpha(m.filter(ImageFilter.GaussianBlur(1.6)))
    gl = Image.new("RGBA", (s, s), tuple(col) + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(size * .11)).point(lambda v: int(v * .85)))
    gl.alpha_composite(core); return gl


class FxLayer(TL.TiltLayer):
    def __init__(self, events, spec, W=2560, H=1440):
        self.W, self.H, self.S = W, H, spec
        self.font = spec["font"]; self.upper = spec.get("upper", True); self.glowk = float(spec.get("glow", 1.0))
        C = spec.get("colors", {}); self.base = C.get("base", [[255, 255, 255], [225, 225, 230], [255, 255, 255]])
        self.unlit = C.get("unlit", [110, 105, 100]); self.classes = C.get("classes", {})
        self.ev = [e for e in events if e.get("box")]; self.cache = {}
        self.lines = {int(k): v for k, v in spec.get("lines", {}).items()}
        for e in self.ev:
            cfg = self.lines.get(e["i"], {}); kc = {self.norm(k): v for k, v in (cfg.get("kcls") or {}).items()}
            for w in e["words"]:
                c = kc.get(self.norm(w["w"]));
                if c: w["cls"] = c; w["key"] = True
            self.layout(e)
        self.moments = spec.get("moments", []); self.pulse = spec.get("pulse", [])
        try:
            D = json.load(open(os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), f"metadata/dynamics/{spec['song']}.json"), encoding="utf-8")); self.beats = np.array(D["beats"], float)
        except Exception:
            self.beats = np.array([0.0])
        self.pic = self.picture_events()
        r = random.Random(7); self.tw = [(r.uniform(-0.6, 0.6), r.uniform(-0.9, 0.9), r.uniform(0, 6.28), r.uniform(0.35, 0.7)) for _ in range(7)]

    norm = staticmethod(lambda w: "".join(ch for ch in w.lower() if ch.isalnum()))

    def txt(self, w):
        return w.upper() if self.upper else w

    def layout(self, e):
        x0, y0, x1, y1 = e["box"]; bw, bh = x1 - x0 - 60, y1 - y0 - 40; rows = e["rows"]; ws = e["words"]
        f100 = ImageFont.truetype(self.font, 100); KEYK, GAP, PITCH = 1.18, 0.30, 1.08
        wl = [f100.getlength(self.txt(w["w"])) * (KEYK if w.get("key") else 1.0) for w in ws]
        roww = [sum(wl[j] for j in r) + 100 * GAP * (len(r) - 1) for r in rows]
        size = int(max(40, min(e.get("size_max", 150), bw / max(roww) * 100, bh / (1 + PITCH * (len(rows) - 1)) / 1.12 * 100)))
        e["size"] = size; k = size / 100; th = size * (1 + PITCH * (len(rows) - 1)); cy0 = (y0 + y1) / 2 - th / 2 + size * 0.5
        for ri, r in enumerate(rows):
            x = (x0 + x1) / 2 - roww[ri] * k / 2
            for j in r:
                ws[j]["cx"], ws[j]["cy"], ws[j]["size"] = x + wl[j] * k / 2, cy0 + ri * size * PITCH, int(round(size * (KEYK if ws[j].get("key") else 1.0)))
                x += wl[j] * k + size * GAP

    def target(self, e, sel):
        ws = e["words"]
        if sel in (None, "key"):
            return [j for j, w in enumerate(ws) if w.get("key")] or [len(ws) - 1]
        if sel == "first": return [0]
        if sel == "last": return [len(ws) - 1]
        if sel == "all": return list(range(len(ws)))
        n = self.norm(sel); return [j for j, w in enumerate(ws) if self.norm(w["w"]) == n] or [len(ws) - 1]

    def picture_events(self):
        P = []
        for e in self.ev:
            for fx in self.lines.get(e["i"], {}).get("pic", []):
                k = fx.get("kind")
                if k not in PIC_FX: continue
                j = self.target(e, fx.get("word"))[0]; t0 = e["words"][j]["t0"]; p = fx.get("p", {})
                dur = float(p.get("dur", {"jolt": 0.24, "flash": 0.2, "shake": 0.75, "quake": 0.95}.get(k, max(0.6, e["off"] - t0))))
                P.append((t0, t0 + dur, k, p))
        for m in self.moments:
            if m.get("dim"): P.append((m["t0"], m["t1"], "dim", {"depth": m["dim"]}))
            if m.get("pic") in PIC_FX: P.append((m["t0"], m["t1"], m["pic"], m.get("p", {})))
        return P

    def beat(self, t):
        k = int(np.searchsorted(self.beats, t + 1e-4)) - 1
        return math.exp(-8 * (t - self.beats[k])) if k >= 0 else 0.0

    def warp(self, x, t):
        dx = dy = rot = 0.0; zoom = 1.0; f = 1.0; tint = None; blur = 0.0; mono = 0.0; flash = 0.0
        for t0, t1, k, p in self.pic:
            if not (t0 <= t < t1): continue
            u = (t - t0) / max(1e-6, t1 - t0); env = math.sin(math.pi * min(1.0, u * 2)) if u < 0.5 else 1.0 - (u - 0.5) * 2 * 0.0
            if k == "shake": dx += float(p.get("amp", 8)) * math.sin(2 * math.pi * 11 * (t - t0)) * (1 - u) ** 1.2
            elif k == "quake":
                a = float(p.get("amp", 10)); e_ = math.sin(math.pi * min(1, u * 1.6)) if u < 0.625 else (1 - u) / 0.375
                dy += a * math.sin(2 * math.pi * 7 * (t - t0)) * e_; dx += 0.35 * a * math.sin(2 * math.pi * 4.3 * (t - t0) + 1) * e_
            elif k == "jolt":
                fr = min(6, int((t - t0) * 30)); a = float(p.get("amp", 10)); dx += a * JOLT[fr]; dy -= 0.3 * a * JOLT[fr]
            elif k == "dim": f = min(f, 1 - (1 - float(p.get("depth", 0.6))) * ss(t0, t0 + 0.3, t) * (1 - ss(t1 - 0.3, t1, t)))
            elif k == "flash": flash = max(flash, float(p.get("amount", 0.5)) * (1 - u))
            elif k == "tint": tint = (p.get("color", [255, 0, 0]), float(p.get("amount", 0.25)) * ss(t0, t0 + 0.25, t) * (1 - ss(t1 - 0.3, t1, t)))
            elif k == "zoom": zoom *= 1 + float(p.get("amount", 0.06)) * math.sin(math.pi * u)
            elif k == "tilt": rot += float(p.get("deg", 2.5)) * (ss(t0, t0 + 0.1, t) - ss(t1 - 0.08, t1, t))
            elif k == "blur": blur = max(blur, float(p.get("amount", 6)) * math.sin(math.pi * u))
            elif k == "mono": mono = max(mono, float(p.get("amount", 0.8)) * ss(t0, t0 + 0.3, t) * (1 - ss(t1 - 0.3, t1, t)))
        for a, b, amt in self.pulse:
            if a <= t < b: f *= 1 + float(amt) * self.beat(t)
        if dx or dy or rot or zoom != 1.0:
            z = zoom * (1 + 2 * max(abs(dx) / self.W, abs(dy) / self.H) + 0.002 + (0.06 if rot else 0))
            c, s = math.cos(math.radians(rot)) / z, math.sin(math.radians(rot)) / z
            th = torch.tensor([[c, -s * self.H / self.W, -2 * dx / self.W], [s * self.W / self.H, c, -2 * dy / self.H]], device=dev)[None]
            x = F.grid_sample(x[None], F.affine_grid(th, (1, 3, self.H, self.W), align_corners=False), mode="bilinear", padding_mode="border", align_corners=False)[0]
        if blur > 0.5:
            k_ = int(blur) * 2 + 1; x = F.avg_pool2d(F.pad(x[None], [k_ // 2] * 4, mode="replicate"), k_, 1)[0]
        if mono > 0:
            g = (0.2126 * x[0] + 0.7152 * x[1] + 0.0722 * x[2])[None]; x = x + mono * (g - x)
        if tint:
            col = torch.tensor(tint[0], device=dev, dtype=torch.float32).view(3, 1, 1) / 255; x = x * (1 - tint[1]) + x * col * tint[1] * 1.6
        if f != 1.0: x = x * f
        if flash > 0: x = x + flash * (1 - x)
        return x.clamp(0, 1)

    def colors(self, cls):
        return self.classes.get(cls, self.base) if cls else self.base

    def spr_word(self, text, size, cls, lit, strike=False):
        c = self.colors(cls)
        return self.spr(("w", text, size, cls, lit, strike), lambda: word_img(self.font, text, size, c[0] if lit else self.unlit, c[1] if lit else self.unlit, c[2], lit, self.glowk, strike))

    def apply(self, x, t):
        x = self.warp(x, t)
        for e in self.ev:
            if e["on"] <= t < e["off"] + 0.2:
                x = self.line(x, e, t)
        for m in self.moments:
            if m["t0"] <= t < m["t1"]:
                x = self.moment(x, m, t)
        return x

    def light(self, d):
        mode = self.S.get("light", "flicker"); fr = int(math.floor(d * 30 + 1e-6))
        if d < 0: return 0.0
        if mode == "fade": return ss(0, 0.12, d)
        if mode == "pop": return 1.0
        if mode == "type": return 1.0
        return 0.6 if fr == 0 else (0.15 if fr == 1 else 1.0)

    def line(self, x, e, t):
        ws = e["words"]; n = len(ws); cfg = self.lines.get(e["i"], {})
        a_line = ss(e["on"], e["on"] + 0.13, t) * (1 - ss(e["off"], e["off"] + 0.2, t))
        fxs = {}
        for fx in cfg.get("fx", []):
            if fx.get("kind") in WORD_FX:
                for j in self.target(e, fx.get("word")): fxs.setdefault(j, []).append(fx)
        for j, w in enumerate(ws):
            d = t - w["t0"]; l = self.light(d); txt = self.txt(w["w"]); size = w["size"]; cls = w.get("cls")
            cx, cy, sc, rot, sx, blur, al, strike = w["cx"], w["cy"], 1.0, 0.0, 1.0, 0.0, 1.0, False
            if self.S.get("light") == "type" and d < 0: al = 0.0
            if d >= 0: sc *= 1 + 0.08 * (1 - ss(0, 0.16, d))
            extra = []
            for fx in fxs.get(j, []):
                k = fx["kind"]; p = fx.get("p", {}); hold = max(0.4, e["t_end"] - w["t0"])
                if d < -0.15 and k not in ("punch", "blur_in"): continue
                if k == "pop" and d >= 0: sc *= 1 + float(p.get("amount", 0.22)) * (1 - ss(0, 0.28, d))
                elif k == "vibrate" and d >= 0: cx += 2.6 * math.sin(2 * math.pi * 26 * t); cy += 1.8 * math.sin(2 * math.pi * 31 * t + 1)
                elif k == "defocus" and d > 0.25: blur = 7 * ss(0.25, 0.8, d); al *= 1 - 0.35 * ss(0.25, 0.8, d)
                elif k == "punch":
                    if d < -0.1: al = 0
                    elif d < 0: cx += float(p.get("dist", 500)) * (ss(-0.1, 0.0, d) - 1) * -1
                elif k == "drop" and d > float(p.get("after", 0.25)):
                    u = d - float(p.get("after", 0.25)); cy += 900 * u * u; rot = -60 * min(1.0, u * 1.6); al *= 1 - ss(0.25, 0.6, u)
                elif k == "throb" and d >= 0: sc *= 1 + 0.09 * (0.5 - 0.5 * math.cos(2 * math.pi * 3.2 * d))
                elif k == "shake" and 0 <= d < 0.9: cx += 9 * math.sin(2 * math.pi * 13 * d) * (1 - d / 0.9)
                elif k == "quake" and 0 <= d < 0.9: cy += 9 * math.sin(2 * math.pi * 9 * d) * (1 - d / 0.9)
                elif k == "grow" and d >= 0: sc *= 1 + float(p.get("amount", 0.4)) * ss(0, hold, d)
                elif k == "stretch" and d >= 0:
                    tw = ImageFont.truetype(self.font, size).getlength(txt); grow = min(0.38 * ss(0, hold, d) * tw, max(0.0, self.W - 50 - (w["cx"] + tw / 2)))
                    sx = 1 + grow / max(1, tw); cx += grow / 2
                elif k == "swing" and d >= 0:
                    rot = 15 * math.sin(2 * math.pi * 1.5 * d) * math.exp(-1.3 * d); cx += math.sin(math.radians(rot)) * size * 0.55
                elif k == "jolt" and 0 <= d < 0.24: cx += float(p.get("amp", 22)) * JOLT[min(6, int(d * 30))]
                elif k == "double" and d >= 0: o = 26 * math.sin(math.pi * min(1.0, d / 0.7)); extra.append(("ghost", o, -o * 0.25, 0.55))
                elif k == "recolor" and d >= float(p.get("after", 0.3)): cls = p.get("class", cls)
                elif k == "heartbeat" and d >= 0: sc *= 1 + 0.11 * self.beat(t)
                elif k == "glint" and 0 <= d < 0.45: extra.append(("star", 0.46, -0.40, math.sin(math.pi * d / 0.45)))
                elif k == "twinkle" and d >= 0: extra.append(("twinkle", 0, 0, ss(0, 0.2, d)))
                elif k == "echo" and d >= 0:
                    for q in range(int(p.get("n", 3)), 0, -1): extra.append(("ghost", q * 7 * ss(0, 0.35, d), -q * 20 * ss(0, 0.35, d), 0.38 / q ** 0.6))
                elif k == "rise" and d >= 0: cy -= float(p.get("dist", 120)) * ss(0, max(0.6, hold), d)
                elif k == "fall" and d >= 0: cy += float(p.get("dist", 120)) * ss(0, max(0.6, hold), d)
                elif k == "flicker" and d >= 0: al *= 0.35 if (int(t * 17) * 7919 % 11) < 2 else 1.0
                elif k == "blur_in": blur = max(blur, 9 * (1 - ss(-0.1, 0.25, d))); al *= ss(-0.15, 0.1, d)
                elif k == "spin" and d >= 0: rot = 360 * (1 - ss(0, 0.45, d))
                elif k == "bounce" and d >= 0: cy -= abs(math.sin(2 * math.pi * 1.8 * d)) * 26 * math.exp(-2.2 * d)
                elif k == "shrink" and d >= 0: sc *= 1 - 0.35 * ss(0, hold, d)
                elif k == "fade_out" and d >= float(p.get("after", 0.4)): al *= 1 - ss(0, 0.6, d - float(p.get("after", 0.4)))
                elif k == "glow_burst" and 0 <= d < 0.5: extra.append(("burst", 0, 0, 1 - d / 0.5))
                elif k == "strike" and d >= float(p.get("after", 0.2)): strike = True
                elif k == "wave" and d >= 0: extra.append(("wave", 0, 0, 1.0))
                elif k == "chase" and d >= 0: extra.append(("chase", 0, 0, 1.0, p.get("colors")))
            if al <= 0: continue
            if any(z[0] in ("wave", "chase") for z in extra):
                x = self.letters(x, txt, size, cls, cx, cy, d, a_line * al, extra); continue
            for z in extra:
                if z[0] == "ghost": x = self.paste(x, self.spr_word(txt, size, cls, True), cx + z[1], cy + z[2], a_line * z[3] * max(l, 0.0001), sc)
            if l < 1.0: x = self.paste(x, self.spr_word(txt, size, cls, False), cx, cy, a_line * al * (1 - l), sc, rot, sx, blur)
            if l > 0: x = self.paste(x, self.spr_word(txt, size, cls, True, strike), cx, cy, a_line * al * l, sc, rot, sx, blur)
            tw = None
            for z in extra:
                if z[0] in ("star", "burst", "twinkle"):
                    tw = tw or ImageFont.truetype(self.font, size).getlength(txt); col = tuple(self.colors(cls)[2])
                    if z[0] == "star": x = self.paste(x, self.spr(("star", int(size * 0.6), col), lambda: star_img(int(size * 0.6), col)), cx + tw * z[1], cy + size * z[2], a_line * z[3])
                    elif z[0] == "burst": x = self.paste(x, self.spr(("star", int(size * 1.4), col), lambda: star_img(int(size * 1.4), col)), cx, cy, a_line * z[3] * 0.7, 1 + (1 - z[3]))
                    else:
                        for ox, oy, ph, kk in self.tw:
                            x = self.paste(x, self.spr(("star", int(size * kk * 0.6), col), lambda kk=kk: star_img(int(size * kk * 0.6), col)), cx + ox * tw, cy + oy * size * 0.7, a_line * z[3] * max(0.0, math.sin(2 * math.pi * 1.3 * d + ph)))
        return x

    def letters(self, x, txt, size, cls, cx, cy, d, a, extra):
        f = ImageFont.truetype(self.font, size); tw = f.getlength(txt); chase = next((z for z in extra if z[0] == "chase"), None)
        cols = (chase[4] if chase and chase[4] else None)
        for q, ch in enumerate(txt):
            if ch == " ": continue
            lx = cx - tw / 2 + f.getlength(txt[:q]) + f.getlength(ch) / 2; ly = cy
            if any(z[0] == "wave" for z in extra): ly -= 14 * math.sin(2 * math.pi * (1.6 * d - q * 0.12))
            c = cls
            if cols:
                k = (q + int(d * 7)) % len(cols); key = ("chase", tuple(cols[k]))
                self.classes.setdefault("__c%d" % k, [cols[k], cols[k], cols[k]]); c = "__c%d" % k
            x = self.paste(x, self.spr_word(ch, size, c, d >= q * 0.03), lx, ly, a)
        return x

    def moment(self, x, m, t):
        size = int(m.get("size", 260)); text = m["text"]; cls = m.get("class")
        if not text.strip():
            return x                                                     # a picture-only moment (its "pic"/"dim" acts in warp)
        pp = m.get("pos", "top")
        pos = tuple(pp) if isinstance(pp, (list, tuple)) else {"top": (self.W * 0.55, self.H * 0.2), "center": (self.W / 2, self.H * 0.45), "low": (self.W / 2, self.H * 0.8)}.get(pp, (self.W / 2, self.H * 0.2))
        d = t - m["t0"]; sc = 1.0; al = ss(0, 0.06, d) * (1 - ss(m["t1"] - 0.25, m["t1"], t))
        fx = m.get("fx")
        if fx == "pop": sc *= 1 + 0.25 * (1 - ss(0, 0.3, d))
        if fx == "throb": sc *= 1 + 0.06 * (0.5 - 0.5 * math.cos(2 * math.pi * 1.5 * d))
        if fx == "heartbeat": sc *= 1 + 0.1 * self.beat(t)
        return self.paste(x, self.spr_word(text, size, cls, True), pos[0], pos[1], al, sc)
