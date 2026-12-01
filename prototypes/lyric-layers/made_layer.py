"""'Made For' lyric layer for 06 I Was Made For Lovin' You (KISS, 1979, the disco-era hit; the bassist sings).
Decisions and who made them (2026-11-30):
- Lettering: Die Nasty (CC0, library artists/KISS): the band leader's choice ("that font belongs to KISS band"). The one
  word with a double S is drawn with plain S's (two lightning S's side by side read as the SS runes).
- Colour says what kind of word the key word is (the band leader's idea): MAGENTA = love (the title word, the you / me of
  the made-for-each-other pair), RED = passion (enough, giving it all), deep VIOLET = the night (tonight, darkness,
  magic). Everything else GOLD: the official video is gold light on black with purple-magenta accents (seen first-hand).
- Motif: the starburst glint of that video's star filter (an idea borrowed, nothing copied).
- Every word lights on its forced-alignment time; text sits in each shot's free space (setup/tilt_room.py).
What each class of word does (the animation acts out the word):
  night   the picture dims as the word lights: night falls, and a star comes out on the word
  love    the word beats like a heart on the kick (four-on-the-floor: the song's disco pulse)
  passion the word grows hotter; "enough" leaves one more echo each chorus (he can't get enough: it keeps piling up)
  forge   "made": the word is struck into place with a flash
  eyes    the word blinks once          magic   glints twinkle around the word
  hook    the crowd's doo-doo line bobs on the beat, one glint per syllable
  lime    the bassist's shout to the venue at 3:08: its name in the venue's lime, landing big, pulsing on the kick
Events: _derived/overnight/lines_06.json (setup/lyric_events.py 06 + setup/tilt_room.py 06).
API: L = MadeLayer(events); frame = L.apply(frame, t)."""
import os
import json, math, random
import numpy as np, torch
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import tilt_layer as TL

DIE = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"fonts\dienasty\Die Nasty.otf")
PLAIN_S = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"fonts\Staatliches-Regular.ttf")
TL.FONT = DIE
GOLD = ((255, 244, 200), (236, 178, 60), (255, 190, 70))
COL = {"love": ((255, 170, 225), (232, 40, 150), (255, 60, 170)), "passion": ((255, 140, 120), (225, 24, 32), (255, 40, 40)),
       "night": ((215, 185, 255), (120, 60, 225), (130, 70, 240)), "magic": ((215, 185, 255), (120, 60, 225), (130, 70, 240)),
       "eyes": ((215, 185, 255), (120, 60, 225), (130, 70, 240)), "forge": ((255, 255, 240), (255, 205, 90), (255, 215, 120)),
       "lime": ((222, 255, 170), (134, 188, 77), (167, 203, 68))}   # the venue's own lime (logo #86BC4D / #A7CB44): "come on, the venue!"
UNLIT = (120, 100, 70)
ss = TL.ss


def star_img(size, col=(255, 236, 190)):
    s = int(size * 2.4); m = Image.new("L", (s, s), 0); d = ImageDraw.Draw(m); c = s / 2
    for ang, l, w in ((0, 1.0, 0.032), (90, 1.0, 0.032), (45, 0.5, 0.022), (135, 0.5, 0.022)):
        a = math.radians(ang); dx, dy = math.cos(a), math.sin(a); L_, W_ = size * l, size * w
        d.polygon([(c + dx * L_, c + dy * L_), (c - dy * W_, c + dx * W_), (c - dx * L_, c - dy * L_), (c + dy * W_, c - dx * W_)], fill=255)
    d.ellipse([c - size * .09, c - size * .09, c + size * .09, c + size * .09], fill=255)
    core = Image.new("RGBA", (s, s), (255, 255, 255, 0)); core.putalpha(m.filter(ImageFilter.GaussianBlur(1.6)))
    gl = Image.new("RGBA", (s, s), col + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(size * .11)).point(lambda v: int(v * .85)))
    gl.alpha_composite(core); return gl


def word_img(text, size, top, bot, glow, lit=True):
    """Die Nasty; a double S is set with plain angular S's of the same height."""
    if "SS" not in text:
        return TL.word_img(text, size, top, bot, glow, lit)[0]
    k = text.index("SS"); parts = [(text[:k], DIE, size), ("SS", PLAIN_S, int(size * 1.02)), (text[k + 2:], DIE, size)]
    ims = []
    for tx, f, sz in parts:
        if tx:
            TL.FONT = f; ims.append(TL.word_img(tx, sz, top, bot, glow, lit)[0]); TL.FONT = DIE
    P = TL.PAD; w = sum(im.size[0] - 2 * P for im in ims) + 2 * P + 6 * (len(ims) - 1); h = max(im.size[1] for im in ims)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); x = 0
    for im in ims:
        out.alpha_composite(im, (x, (h - im.size[1]) // 2)); x += im.size[0] - 2 * P + 6
    return out


class MadeLayer(TL.TiltLayer):
    def __init__(self, events, W=2560, H=1440):
        self.W, self.H = W, H
        self.ev = [e for e in events if e.get("box")]
        self.cache = {}
        for e in self.ev:
            self.layout(e)
        D = json.load(open(os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), "metadata/dynamics/06.json"), encoding="utf-8"))
        self.beats = np.array(D["beats"], float)
        self.dim = []                                          # (t0, t1, depth): night falls on the violet words
        for e in self.ev:
            for w in e["words"]:
                if w.get("cls") == "night":
                    self.dim.append((w["t0"], e["off"], 0.42 if "DARK" in w["w"].upper() else 0.60))
        self.pulse = [(e["on"], e["off"]) for e in self.ev if str(e.get("role", "")).startswith("chorus") or e.get("role") == "hook"]
        r = random.Random(6)
        self.tw = [(r.uniform(-0.6, 0.6), r.uniform(-0.9, 0.9), r.uniform(0, 6.28), r.uniform(0.35, 0.7)) for _ in range(7)]

    def overlapping(self, a, b):
        return [(e["i"], e["on"], e["off"], e["box"]) for e in self.ev if e["on"] < b and e["off"] > a]

    def beat_dt(self, t):
        k = int(np.searchsorted(self.beats, t + 1e-4)) - 1
        return t - self.beats[k] if k >= 0 else 9.0

    def grade(self, x, t):
        f = 1.0
        for t0, t1, depth in self.dim:                          # night falls
            if t0 - 0.05 <= t < t1 + 0.35:
                f = min(f, 1 - (1 - depth) * ss(t0 - 0.05, t0 + 0.3, t) * (1 - ss(t1, t1 + 0.35, t)))
        if any(a <= t < b for a, b in self.pulse):              # the disco pulse: a small lift on every kick
            f *= 1 + 0.05 * math.exp(-7 * self.beat_dt(t))
        return x if f == 1.0 else (x * f).clamp(0, 1)

    def apply(self, x, t):
        x = self.grade(x, t)
        for e in self.ev:
            if e["on"] <= t < e["off"] + 0.2:
                x = self.line(x, e, t)
        return x

    def sprites(self, e, j):
        w = e["words"][j]; txt = w["w"].upper(); size = w["size"]; c = COL.get(w.get("cls"), GOLD); k = (e["i"], j)
        lit = self.spr(k + ("lit",), lambda: word_img(txt, size, c[0], c[1], c[2], True))
        un = self.spr(k + ("un",), lambda: word_img(txt, size, UNLIT, UNLIT, c[2], False))
        return lit, un

    def star(self, x, cx, cy, size, alpha, rot=0.0, col=(255, 236, 190)):
        sp = self.spr(("star", int(size), col), lambda: star_img(int(size), col))
        return self.paste(x, sp, cx, cy, alpha, 1.0, rot)

    def line(self, x, e, t):
        ws = e["words"]; role = str(e.get("role", ""))
        a_line = ss(e["on"], e["on"] + 0.13, t) * (1 - ss(e["off"], e["off"] + 0.2, t))
        bdt = self.beat_dt(t); beat = math.exp(-8 * bdt)
        nch = int(role[6:]) if role.startswith("chorus") else (3 if role == "breakdown" else 0)
        dark_t = next((w["t0"] for w in ws if w.get("cls") == "night" and "DARK" in w["w"].upper()), None)
        for j, w in enumerate(ws):
            lit, un = self.sprites(e, j); cls = w.get("cls"); size = w["size"]
            d = t - w["t0"]; fr = int(math.floor(d * 30 + 1e-6))
            l = 0.0 if d < 0 else (0.7 if fr == 0 else 1.0)
            cx, cy, sc, rot, sx, al = w["cx"], w["cy"], 1.0, 0.0, 1.0, 1.0
            if d >= 0:
                sc *= 1 + 0.10 * (1 - ss(0, 0.16, d))                               # every word lands with a small swell
            if role == "hook":                                                       # the crowd's line bobs on the kick
                cy -= 9 * beat
            if dark_t is not None and t >= dark_t and cls != "night":               # in the darkness only that word stays
                al *= 1 - 0.6 * ss(dark_t, dark_t + 0.3, t)
            if cls == "love" and d >= 0:                                            # a heartbeat on the kick
                sc *= 1 + 0.11 * beat
            if cls == "passion" and d >= 0:
                hold = max(0.5, e["t_end"] - w["t0"])
                if "FEET" in w["w"].upper():                                         # laid at her feet: it drops and lands
                    u = min(1.0, d / 0.32); cy += 44 * (1 - (1 - u) ** 2) - 10 * math.sin(math.pi * ss(0.32, 0.5, d))
                else:
                    sc *= 1 + 0.10 * ss(0, hold, d); cy += 2.0 * math.sin(2 * math.pi * 19 * t)   # hotter and hotter
                    for kk in range(min(5, max(0, nch - 1)), 0, -1):                 # one more echo each chorus
                        x = self.paste(x, lit, cx + kk * 7 * ss(0, 0.35, d), cy - kk * 20 * ss(0, 0.35, d), a_line * 0.38 / kk ** 0.6, sc)
            if cls == "forge":                                                      # struck into place
                if -0.06 <= d < 0:
                    al = 0
                elif d >= 0:
                    sc *= 1 + 0.6 * (1 - ss(0, 0.12, d))
            if cls == "lime" and d >= 0:                                            # the shout to the room: the venue's name lands big and pulses
                sc *= 1 + 0.30 * (1 - ss(0, 0.25, d)) + 0.06 * beat
            if cls == "eyes" and 0.45 <= d < 0.75:                                   # a blink
                q = 1 - 0.85 * math.sin(math.pi * (d - 0.45) / 0.3); sc *= q; sx = 1 / q
            if al <= 0:
                continue
            if l < 1.0:
                x = self.paste(x, un, cx, cy, a_line * al * (1 - l), sc, rot, sx)
            if l > 0:
                x = self.paste(x, lit, cx, cy, a_line * al * l, sc, rot, sx)
            if d < 0:
                continue
            tw = ImageFont.truetype(DIE, size).getlength(w["w"].upper())
            if role == "hook" and d < 0.3:                                           # one glint per syllable
                x = self.star(x, cx + tw * 0.42, cy - size * 0.42, size * 0.42, a_line * math.sin(math.pi * d / 0.3))
            if cls in ("love", "forge") and d < 0.45:                                # the glint of the video's star filter
                x = self.star(x, cx + tw * 0.46, cy - size * 0.40, size * (0.75 if cls == "forge" else 0.6), a_line * math.sin(math.pi * d / 0.45), 20 * d)
            if cls == "night":                                                       # a star comes out
                x = self.star(x, cx - tw * 0.5, cy - size * 0.46, size * 0.55, a_line * (0.55 + 0.45 * math.sin(2 * math.pi * 0.9 * d)) * ss(0, 0.3, d), 0, (225, 205, 255))
            if cls == "magic":                                                       # glints twinkle around the word
                for ox, oy, ph, k_ in self.tw:
                    x = self.star(x, cx + ox * tw, cy + oy * size * 0.7, size * k_ * 0.6, a_line * max(0.0, math.sin(2 * math.pi * 1.3 * d + ph)) * ss(0, 0.2, d), 0, (225, 205, 255))
        return x
