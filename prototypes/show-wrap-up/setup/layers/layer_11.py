"""11 We're Not Gonna Take It: "House Lights" (own layer, 2026-12-01).
The song refuses an authority it never names. In a bar, the thing that ends the night is the house: the fluorescent
house light that comes on, the LAST CALL sign, the wall clock creeping to closing time, the dimmer on the wall. All four
are DRAWN here (flat, dull, off-white and steel: the house's world) and each one loses to the room:
  tube     a fluorescent batten on chains strikes on (flickers, the picture goes flat and washed) and is knocked out,
           with sparks, by the hook word / the fight line / the "won't do" line (4 times)
  sign     a LAST CALL lightbox drops in on chains with the tube (verse 2); on the last bar it spins on its chains and reads
           ONE MORE in the room's lime
  clock    a bar clock a few minutes before closing; the room spins it backwards (on the destiny line, bar by bar in
           the second bridge, freely at the end)
  dimmer   a HOUSE LIGHTS slider that creeps up in the wordless choruses and is slammed down on the bar; the room
           tapes it down with lime gaffer tape, and it stays taped in the last choruses
Words: only "confirmed" rows of metadata/timing/11.json, read by row and word index (never written here), each word
slamming in on its own time in Metal Mania; the hook word pumps on the beat and jolts the picture.
Everything is placed per shot in space free of heads (setup/people_map.py), objects first, words around them.
API: L = Layer("11"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, os, random, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"
sys.path.insert(0, R + "/setup")
import people_map as PM

dev = "cuda"
W, H = 2560, 1440
FONT = R + "/fonts/11/MetalMania-Regular.ttf"          # the room and the band
PLAIN = "C:/Windows/Fonts/bahnschrift.ttf"             # the house (signage)
COL = {"band": ((255, 255, 255), (168, 182, 214), (52, 104, 255)),
       "room": ((232, 255, 160), (134, 188, 77), (110, 220, 40)),
       "fire": ((255, 228, 150), (255, 96, 36), (255, 70, 20)),
       "house": ((226, 224, 214), (150, 150, 146), None)}
VENUE = (134, 188, 77)
JOLT = [1, -0.62, 0.38, -0.20, 0.09, -0.03, 0]
STRIKE = [1, 0, 0, .7, 0, 0, 0, 1, .4, 0, 0, 1, 1, 0, .8, 1, 0, 1, 1, .6, 1, 1, 1, 1]       # a tube catching, per frame
DIE = [1, .15, 1, 0, .6, 0, 0, .3, 0, 0, .12, 0]

# ---- which words of which confirmed rows are shown, and what each does (words by index in the timing file)
# lines: rows of word indices; k: size factor; c: colour class; fx: act on the word
HOOK = dict(lines=[[0, 1, 2], [3, 4]], k={3: 2.0, 4: 2.0}, c={3: "room", 4: "room"}, fx={3: "take"})     # span: stays over the next cut
NO_TUBE = True                                   # band leader 12-01: no fluorescent tube (the B&W-to-colour dimmer stays)
ROWS = {
    0: dict(HOOK, amp=8),
    2: dict(lines=[[0, 1, 2, 3, 4], [5]], k={5: 2.0}, c={3: "room", 5: "room"}, fx={3: "take", 5: "stretch"}, amp=8),
    4: dict(lines=[[0, 1], [2, 3], [4, 5, 6]], k={2: 2.0, 3: 2.0}, c={2: "room", 3: "room"}, fx={2: "shake"}),
    6: dict(lines=[[0, 1], [2, 3], [4, 5]], k={1: 2.0, 3: 1.3}, c={1: "fire", 3: "house"}, fx={1: "punch", 3: "powerout"}),
    7: dict(lines=[[0, 1, 2], [3]], k={3: 1.9}, c={3: "room"}, fx={1: "struck", 3: "rise"}, xr=(1880, 2490)),   # right of the wall logo
    9: dict(HOOK, amp=9, span=True),
    10: dict(lines=[[0], [1, 2, 3, 4, 5]], k={0: 2.6}, c={0: "room", 4: "room"}, fx={0: "shake", 4: "take"}, amp=9),
    # 14 and 17 span the next cut (12-01 finish pass): "YOU" lands 0.22 s before the cut and "WON'T DO" (with the tube's
    # death) 0.46 s before it; both were cut off with the shot
    14: dict(lines=[[0, 1, 2], [3], [4, 5, 6, 7, 8]], k={3: 2.0}, c={3: "band", 8: "house"}, fx={3: "fadeout"}, span=True),
    17: dict(lines=[[0, 1, 2, 3], [4, 5], [6, 7]], k={6: 1.7, 7: 1.7}, c={3: "house", 5: "house", 6: "room", 7: "room"},
             fx={3: "struck2", 5: "struck", 6: "shake"}, span=True),
    44: dict(HOOK, amp=11, span=True),
    46: dict(lines=[[1, 2, 3, 4, 5], [6]], k={6: 2.0}, c={4: "room", 6: "room"}, fx={4: "take", 6: "stretch"}, amp=11),
    48: dict(HOOK, amp=14, span=True),
}
BRIDGE = [(21, 1, "band", "rise"), (22, 1, "fire", "punch"), (23, 1, "band", "focus")]     # the calls, stacked


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def clean(w):
    return w.replace("’", "'").strip("…,!?()").upper()


def to_sp(img):
    """PIL RGBA -> premultiplied float tensor [4, h, w] on the GPU."""
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return torch.cat([a[:3] * a[3:4], a[3:4]], 0)


def canvas(w, h, fn, k=2):
    """Draw at k times the size and scale down: clean edges for everything drawn."""
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); fn(im, ImageDraw.Draw(im), k)
    return im.resize((w, h), Image.LANCZOS)


def glow_of(im, rad, col, gain=1.0):
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(rad)).point(lambda v: min(255, int(v * gain)))
    g = Image.new("RGBA", im.size, col + (0,)); g.putalpha(a); return g


def shadow_of(im, rad, dx=0, dy=6, gain=0.8):
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(rad)).point(lambda v: int(v * gain))
    s = Image.new("RGBA", im.size, (0, 0, 0, 0)); s.paste(Image.new("RGBA", im.size, (0, 0, 0, 255)), (dx, dy), a); return s


def vgrad(mask, top, bot):
    w, h = mask.size
    col = np.linspace(0, 1, h)[:, None, None] * (np.array(bot, np.float32) - np.array(top, np.float32)) + np.array(top, np.float32)
    arr = np.concatenate([np.repeat(col, w, 1), np.asarray(mask, np.float32)[..., None]], 2).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def plain_font(size, var=b"Bold Condensed"):
    f = ImageFont.truetype(PLAIN, size)
    try:
        f.set_variation_by_name(var)
    except Exception:
        pass
    return f


def chain(d, x, y0, y1, k, col=(120, 124, 132, 255), lw=4):
    """A hanging chain: alternating links seen flat and edge-on."""
    y = y0; i = 0; L = 22 * k
    while y < y1:
        if i % 2 == 0:
            d.ellipse([x - 7 * k, y, x + 7 * k, y + L], outline=col, width=lw * k)
        else:
            d.line([x, y - 4 * k, x, y + L + 4 * k], fill=col, width=(lw + 1) * k)
        y += L - 5 * k; i += 1


# ---------------------------------------------------------------- the drawn things (built once, on the CPU)
def word_img(text, size, cls, lit=1.0):
    top, bot, glow = COL[cls]; f = ImageFont.truetype(FONT, size); pad = int(size * 0.42) + 16; sw = max(3, int(size * 0.05))
    bb = f.getbbox(text); w, h = bb[2] - bb[0], int(size * 1.1)
    m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0); mo = Image.new("L", m.size, 0)
    xy = (pad - bb[0], pad + int(size * 0.98) - f.getmetrics()[0])
    ImageDraw.Draw(m).text(xy, text, font=f, fill=255); ImageDraw.Draw(mo).text(xy, text, font=f, fill=255, stroke_width=sw)
    out = Image.new("RGBA", m.size, (0, 0, 0, 0)); edge = Image.new("RGBA", m.size, (8, 8, 14, 0)); edge.putalpha(mo)
    out.alpha_composite(shadow_of(edge, size * 0.08, 0, int(size * 0.05), 0.9))
    if glow:
        out.alpha_composite(glow_of(edge, size * 0.20, glow, 0.75)); out.alpha_composite(glow_of(edge, size * 0.06, glow, 0.9))
    out.alpha_composite(edge); out.alpha_composite(vgrad(m, top, bot))
    hi = Image.new("RGBA", m.size, (255, 255, 255, 0))
    hi.putalpha(Image.fromarray((np.asarray(m.filter(ImageFilter.GaussianBlur(1.0)), np.float32) * np.linspace(0.5, 0.0, m.size[1])[:, None]).astype(np.uint8)))
    out.alpha_composite(hi)
    return out


def tube_img(lit):
    """Fluorescent batten on two chains. The hang line is the middle of the canvas, so it swings about it."""
    cw, ch = 1040, 560

    def draw(im, d, k):
        cx, y0 = cw * k // 2, ch * k // 2
        for sx in (-290, 290):
            chain(d, cx + sx * k, y0 - 40 * k, y0 + 92 * k, k)
        body = [(cx - 400 * k, y0 + 92 * k), (cx + 400 * k, y0 + 92 * k), (cx + 440 * k, y0 + 140 * k), (cx - 440 * k, y0 + 140 * k)]
        d.polygon(body, fill=(206, 208, 204, 255) if lit else (92, 96, 104, 255), outline=(36, 38, 44, 255), width=3 * k)
        d.line([cx - 396 * k, y0 + 97 * k, cx + 396 * k, y0 + 97 * k], fill=(240, 240, 236, 255) if lit else (140, 144, 152, 255), width=3 * k)
        for ty in (156, 190):
            d.rounded_rectangle([cx - 418 * k, y0 + (ty - 11) * k, cx + 418 * k, y0 + (ty + 11) * k], 11 * k,
                                fill=(255, 255, 250, 255) if lit else (136, 142, 150, 255), outline=(40, 42, 50, 255), width=2 * k)
            for ex in (-1, 1):                                               # end caps and lamp holders
                d.rectangle([cx + ex * 432 * k - 14 * k, y0 + (ty - 14) * k, cx + ex * 432 * k + 14 * k, y0 + (ty + 14) * k], fill=(64, 66, 74, 255), outline=(24, 24, 30, 255), width=2 * k)
                if not lit:
                    d.rectangle([cx + ex * 400 * k - 12 * k, y0 + (ty - 8) * k, cx + ex * 400 * k + 12 * k, y0 + (ty + 8) * k], fill=(70, 70, 76, 255))
        d.rectangle([cx - 436 * k, y0 + 140 * k, cx + 436 * k, y0 + 146 * k], fill=(52, 54, 60, 255))
    im = canvas(cw, ch, draw)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    if lit:
        lamp = Image.new("L", im.size, 0); ImageDraw.Draw(lamp).rounded_rectangle([cw // 2 - 418, ch // 2 + 143, cw // 2 + 418, ch // 2 + 203], 12, fill=255)
        for rad, gain in ((70, 0.55), (22, 0.8)):
            g = Image.new("RGBA", im.size, (235, 244, 255, 0)); g.putalpha(lamp.filter(ImageFilter.GaussianBlur(rad)).point(lambda v, gain=gain: int(v * gain))); out.alpha_composite(g)
    else:
        out.alpha_composite(shadow_of(im, 10, 0, 8, 0.6))
    out.alpha_composite(im)
    return out


def sign_img(face):
    """Lightbox on chains. face: 'on' / 'off' (the house: LAST CALL) or 'room' (ONE MORE)."""
    cw, ch = 760, 330

    def draw(im, d, k):
        cx, cy = cw * k // 2, ch * k // 2
        box = [cx - 320 * k, cy - 105 * k, cx + 320 * k, cy + 105 * k]
        d.rounded_rectangle(box, 14 * k, fill=(34, 36, 42, 255))
        inner = [box[0] + 14 * k, box[1] + 14 * k, box[2] - 14 * k, box[3] - 14 * k]
        fill = {"on": (250, 248, 236, 255), "off": (112, 112, 108, 255), "room": (16, 20, 16, 255)}[face]
        d.rounded_rectangle(inner, 6 * k, fill=fill)
        if face == "room":
            d.rounded_rectangle(inner, 6 * k, outline=VENUE + (255,), width=4 * k)
        else:
            f = plain_font(150 * k); ink = (22, 22, 26, 255) if face == "on" else (40, 40, 42, 255)
            d.text((cx, cy + 4 * k), "LAST CALL", font=f, fill=ink, anchor="mm")
            d.line([inner[0] + 30 * k, inner[3] - 16 * k, inner[2] - 30 * k, inner[3] - 16 * k], fill=ink, width=3 * k)
        for sx in (-250, 250):                                               # the eyes the chains hook into
            d.ellipse([cx + sx * k - 9 * k, box[1] - 12 * k, cx + sx * k + 9 * k, box[1] + 6 * k], outline=(120, 124, 132, 255), width=4 * k)
    im = canvas(cw, ch, draw)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(shadow_of(im, 12, 0, 10, 0.6))
    if face == "on":
        out.alpha_composite(glow_of(im, 34, (240, 244, 255), 0.5))
    if face == "room":
        out.alpha_composite(glow_of(im, 30, (110, 220, 40), 0.55))
    out.alpha_composite(im)
    if face == "room":
        t = word_img("ONE MORE", 132, "room"); out.alpha_composite(t, ((cw - t.size[0]) // 2, (ch - t.size[1]) // 2 - 2))
    return out


def sign_chains(length):
    cw = 760

    def draw(im, d, k):
        for sx in (-250, 250):
            chain(d, cw * k // 2 + sx * k, -10 * k, length * k, k)
    return canvas(cw, length, draw)


def clock_face(room):
    s = 360

    def draw(im, d, k):
        c = s * k // 2; r = 150 * k
        d.ellipse([c - r, c - r, c + r, c + r], fill=(58, 60, 68, 255))
        d.ellipse([c - r + 5 * k, c - r + 5 * k, c + r - 5 * k, c + r - 5 * k], outline=(176, 180, 188, 255), width=7 * k)
        r2 = 128 * k; d.ellipse([c - r2, c - r2, c + r2, c + r2], fill=(240, 238, 226, 255), outline=(30, 30, 36, 255), width=3 * k)
        for i in range(60):
            a = math.radians(i * 6); big = i % 5 == 0
            r0 = r2 - (22 if big else 12) * k; r1 = r2 - 6 * k
            d.line([c + r0 * math.sin(a), c - r0 * math.cos(a), c + r1 * math.sin(a), c - r1 * math.cos(a)], fill=(24, 24, 28, 255), width=(6 if big else 2) * k)
        f = plain_font(38 * k, b"Bold")
        for n, a in ((12, 0), (3, 90), (6, 180), (9, 270)):
            rr = r2 - 46 * k; d.text((c + rr * math.sin(math.radians(a)), c - rr * math.cos(math.radians(a))), str(n), font=f, fill=(24, 24, 28, 255), anchor="mm")
    im = canvas(s, s, draw)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(shadow_of(im, 12, 0, 10, 0.7))
    if room:
        out.alpha_composite(glow_of(im, 26, (110, 220, 40), 0.9))
    out.alpha_composite(im)
    return out


def hand_img(kind):
    s = 300

    def draw(im, d, k):
        c = s * k // 2
        if kind == "min":
            d.polygon([(c - 6 * k, c + 18 * k), (c + 6 * k, c + 18 * k), (c + 3 * k, c - 112 * k), (c - 3 * k, c - 112 * k)], fill=(20, 20, 24, 255))
        elif kind == "hour":
            d.polygon([(c - 8 * k, c + 14 * k), (c + 8 * k, c + 14 * k), (c + 5 * k, c - 72 * k), (c - 5 * k, c - 72 * k)], fill=(20, 20, 24, 255))
        else:
            d.line([c, c + 30 * k, c, c - 118 * k], fill=(214, 40, 34, 255), width=3 * k)
            d.ellipse([c - 7 * k, c + 16 * k, c + 7 * k, c + 30 * k], fill=(214, 40, 34, 255))
            d.ellipse([c - 9 * k, c - 9 * k, c + 9 * k, c + 9 * k], fill=(214, 40, 34, 255)); d.ellipse([c - 3 * k, c - 3 * k, c + 3 * k, c + 3 * k], fill=(240, 238, 226, 255))
    return canvas(s, s, draw)


DW, DH, SLOT0, SLOT1 = 300, 540, 150, 440          # dimmer canvas; slot top / bottom (knob centre at level 1 / 0)


def dimmer_plate():
    def draw(im, d, k):
        cx = DW * k // 2
        d.rounded_rectangle([cx - 100 * k, 40 * k, cx + 100 * k, (DH - 40) * k], 20 * k, fill=(232, 228, 214, 255), outline=(120, 116, 104, 255), width=3 * k)
        d.rounded_rectangle([cx - 92 * k, 48 * k, cx + 92 * k, (DH - 48) * k], 14 * k, outline=(250, 248, 240, 255), width=2 * k)
        for y in (66, DH - 66):                                              # two slotted screws
            d.ellipse([cx - 9 * k, (y - 9) * k, cx + 9 * k, (y + 9) * k], fill=(170, 168, 160, 255), outline=(90, 88, 80, 255), width=2 * k)
            d.line([cx - 6 * k, (y - 3) * k, cx + 6 * k, (y + 3) * k], fill=(70, 68, 62, 255), width=2 * k)
        f = plain_font(27 * k, b"Bold Condensed"); d.text((cx, 104 * k), "HOUSE LIGHTS", font=f, fill=(84, 82, 76, 255), anchor="mm")
        d.rounded_rectangle([cx - 44 * k, (SLOT0 - 24) * k, cx - 18 * k, (SLOT1 + 24) * k], 13 * k, fill=(30, 30, 34, 255))
        fs = plain_font(20 * k, b"SemiBold Condensed")
        for i in range(11):
            y = (SLOT1 - (SLOT1 - SLOT0) * i / 10) * k
            d.line([cx + 4 * k, y, cx + (30 if i % 5 == 0 else 18) * k, y], fill=(84, 82, 76, 255), width=(3 if i % 5 == 0 else 2) * k)
        d.text((cx + 38 * k, SLOT0 * k), "MAX", font=fs, fill=(84, 82, 76, 255), anchor="lm"); d.text((cx + 38 * k, SLOT1 * k), "OFF", font=fs, fill=(84, 82, 76, 255), anchor="lm")
    im = canvas(DW, DH, draw); out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(shadow_of(im, 12, 0, 10, 0.7)); out.alpha_composite(im)
    return out


def dimmer_fill(level):
    """The lit part of the slot under the knob."""
    def draw(im, d, k):
        cx = DW * k // 2; y = (SLOT1 - (SLOT1 - SLOT0) * level) * k
        d.rounded_rectangle([cx - 39 * k, y, cx - 23 * k, (SLOT1 + 19) * k], 8 * k, fill=(250, 250, 240, 255))
    im = canvas(DW, DH, draw); out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(glow_of(im, 10, (240, 244, 255), 1.4)); out.alpha_composite(im)
    return out


def dimmer_knob():
    w, h = 140, 90

    def draw(im, d, k):
        cx, cy = w * k // 2, h * k // 2
        d.rounded_rectangle([cx - 46 * k, cy - 22 * k, cx + 46 * k, cy + 22 * k], 9 * k, fill=(74, 76, 84, 255), outline=(20, 20, 24, 255), width=3 * k)
        d.rounded_rectangle([cx - 42 * k, cy - 18 * k, cx + 42 * k, cy - 8 * k], 5 * k, fill=(120, 124, 134, 255))
        for dx in (-14, 0, 14):
            d.line([cx + dx * k, cy - 4 * k, cx + dx * k, cy + 14 * k], fill=(30, 30, 36, 255), width=3 * k)
    im = canvas(w, h, draw); out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(shadow_of(im, 5, 0, 5, 0.7)); out.alpha_composite(im)
    return out


def tape_img(seed):
    """A strip of the venue-lime gaffer tape, torn at both ends."""
    w, h = 330, 90; rnd = random.Random(seed)

    def draw(im, d, k):
        y0, y1 = 20 * k, 70 * k; pts = []
        for i in range(9):
            pts.append((20 * k + rnd.uniform(-6, 6) * k, y0 + (y1 - y0) * i / 8))
        for i in range(9):
            pts.append(((w - 20) * k + rnd.uniform(-6, 6) * k, y1 - (y1 - y0) * i / 8))
        d.polygon(pts, fill=VENUE + (245,))
        for i in range(14):                                                  # the cloth weave
            y = y0 + (y1 - y0) * (i + 0.5) / 14; d.line([26 * k, y, (w - 26) * k, y], fill=(118, 170, 66, 255), width=k)
        d.line([26 * k, y0 + 3 * k, (w - 26) * k, y0 + 3 * k], fill=(176, 220, 120, 255), width=2 * k)
    im = canvas(w, h, draw); out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(shadow_of(im, 5, 0, 5, 0.6)); out.alpha_composite(im)
    return out


def scrawl_img(w, size, seed):
    """A fast marker stroke through a word (two passes), in the room's lime."""
    h = int(size * 0.7) + 40; rnd = random.Random(seed)

    def draw(im, d, k):
        for p in range(2):
            pts = []; yb = h * k / 2 + (p - 0.5) * size * 0.13 * k
            for i in range(13):
                u = i / 12; x = (16 + (w - 32) * (u if p == 0 else 1 - u)) * k
                pts.append((x, yb + rnd.uniform(-1, 1) * size * 0.05 * k - (u - 0.5) * size * 0.10 * k))
            d.line(pts, fill=(150, 214, 70, 255), width=max(6, int(size * 0.085)) * k, joint="curve")
    im = canvas(int(w), h, draw); out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(shadow_of(im, 4, 0, 4, 0.8)); out.alpha_composite(glow_of(im, 10, (110, 220, 40), 0.6)); out.alpha_composite(im)
    return out


def spark_img():
    s = 56; im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse([21, 21, 35, 35], fill=(255, 255, 255, 255))
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0)); out.alpha_composite(glow_of(im, 6, (255, 220, 120), 2.2)); out.alpha_composite(im)
    return out


# ---------------------------------------------------------------- the layer
class Layer:
    def __init__(self, song="11"):
        T = json.load(open(R + f"/metadata/timing/{song}.json", encoding="utf-8"))
        self.rows = {l["row"]: l for l in T["lines"] if l["status"] == "confirmed"}
        D = json.load(open(R + f"/metadata/dynamics/{song}.json", encoding="utf-8"))
        self.beats = np.array(D["beats"]); self.bars = np.array(D["bars"])
        plan = json.load(open(R + f"/_derived/check/director/{song}-plan.json", encoding="utf-8"))
        # cuts snapped to the frame grid (12-01 finish pass): the plan's 3-decimal times (84.767) sit a hair after the
        # frame the video actually cuts on (84.7667), so things of the old shot leaked one frame into the new one
        fr = lambda v: round(v * 30) / 30
        self.shots = [(fr(s["start"]), fr(s["end"])) for s in plan["shots"]]; self.cuts = [s[0] for s in self.shots]
        self.pm = PM.load(song); self.cache = {}; self.rects = []           # rects: (t0, t1, [x0, y0, x1, y1]) of drawn things
        self.jolts = []; self.tubes = []; self.signs = []; self.clocks = []; self.dimmers = []; self.texts = []; self.sparks = []
        self.build()

    # ---- helpers on the music and the cut
    def wt(self, row, i):
        return self.rows[row]["words"][i]["start"]

    def shot(self, i):
        return self.shots[i]

    def bar_in(self, a, b):
        return [float(x) for x in self.bars if a - 0.02 <= x < b - 0.02]

    def beat_pulse(self, t, decay=0.22):
        i = int(np.searchsorted(self.beats, t + 1e-4)) - 1
        return math.exp(-(t - self.beats[i]) / decay) if i >= 0 else 0.0

    # ---- free space: a w x h box clear of every head seen in [t0, t1] and of the things already drawn there
    def free(self, t0, t1, w, h, prefer, top=False, pad=34, shrink=True, ymax=None, mg=44, xr=None):
        heads = np.array(self.pm.heads(t0 + 0.05, t1 - 0.05) or [[0, 0, 0, 0]], np.float32)
        heads = heads + np.array([-pad, -pad, pad, pad], np.float32)
        extra = [r for a, b, r in self.rects if a < t1 - 0.05 and b > t0 + 0.05]
        if extra:
            heads = np.concatenate([heads, np.array(extra, np.float32) + np.array([-24, -24, 24, 24], np.float32)])
        ppl = np.array(self.pm.people(t0 + 0.05, t1 - 0.05) or [[0, 0, 0, 0]], np.float32)
        nfr = max(1, int((t1 - t0) * 4))
        for _ in range(9):
            xs = np.arange(xr[0] if xr else mg, (xr[1] if xr else W - mg) - w + 1, 16, dtype=np.float32)
            ys = np.array([0.0], np.float32) if top else np.arange(mg, (ymax or H - mg) - h + 1, 16, dtype=np.float32)
            if len(xs) and len(ys):
                X, Y = np.meshgrid(xs, ys)
                hit = np.zeros(X.shape, bool)
                for b in heads:
                    hit |= (X < b[2]) & (X + w > b[0]) & (Y < b[3]) & (Y + h > b[1])
                ov = np.zeros(X.shape, np.float32)
                for b in ppl:
                    ov += np.clip(np.minimum(X + w, b[2]) - np.maximum(X, b[0]), 0, None) * np.clip(np.minimum(Y + h, b[3]) - np.maximum(Y, b[1]), 0, None)
                cost = ((X + w / 2 - prefer[0]) / W) ** 2 + ((Y + h / 2 - prefer[1]) / H) ** 2 + 0.9 * ov / (w * h * nfr)
                cost[hit] = 1e9
                j = int(np.argmin(cost))
                if cost.flat[j] < 1e8:
                    return int(X.flat[j]), int(Y.flat[j]), int(w), int(h)
            if not shrink:
                return None
            w, h = w * 0.88, h * 0.88
        return None

    # ---- the schedule
    def build(self):
        S = self.shot
        # tube sessions: (strike time, death time, hits [(t, degrees)], shots it hangs in)
        t_take0 = self.wt(0, 3); t_pow = self.wt(6, 3) + 0.30; t_wont = self.wt(17, 6); t_take44 = self.wt(44, 3)
        self.add_tube(5.83, t_take0, [], [(5.83, S(1)[1]), S(2), S(3)])
        self.add_tube(S(13)[0], t_pow, [(self.wt(6, 1), 7)], [S(13)])
        # 12-01 finish pass: tubes 3 and 4 die ~0.45 s before a cut; they hang on into the next shot so the sparks and
        # the death swing play out (they were cut off mid-swing)
        self.add_tube(S(26)[0], t_wont, [], [S(26), S(27), S(28)], carry=[S(29)])
        self.add_tube(S(64)[0], t_take44, [(174.31, 5), (177.53, 6), (180.51, 7)], [S(64), S(65), S(66), S(67), S(68)], carry=[S(69)])
        # LAST CALL with the tube and the clock beside it, in verse 2 only (the intro is the tube alone: relayed note
        # of 2026-12-01, the sign at the very start was not understood)
        self.add_sign(S(27)[0], S(27)[1], drop=True); self.add_clock(S(27)[0], S(27)[1], (700, 300))
        # destiny: the clock, turned back by the room
        self.t_dest = self.wt(7, 3)
        self.add_clock(S(14)[0], S(14)[1], (2200, 300))
        # second bridge: bar by bar the room pushes the clock back
        for i in range(58, 64):
            self.add_clock(S(i)[0], S(i)[1], (2250, 260))
        # dimmer: wordless choruses 3 and 4 (creeps up, slammed on the bar), taped in the last shot; taped in the last choruses
        self.t_tape = S(44)[0] + 1.6
        peaks = [0.92, 0.84, 0.74, 0.62, 0.5, 0.38, 0.3]
        for n, i in enumerate(range(38, 39)):                               # band leader 12-01: "probably once is fine": one dimmer
            a, b = S(i); bars = self.bar_in(a + 0.5, b); slam = bars[0] if bars else a + 1.6
            # the whole arc inside its shot (12-01: it was cut off mid-creep, half black and white): creeps up to the
            # bar, slammed down (black and white for two beats, the knob bouncing on OFF), then the room rips the plate
            # off the wall on the beat: it is yanked out to its side wall and the colour comes back with it, gone a
            # beat later and well before the cut
            bts = [float(q) for q in self.beats if q > slam + 0.6]; rel = bts[0] if bts else slam + 0.8
            out = next((float(q) for q in self.beats if q > rel + 0.3), rel + 0.4); out = min(out, b - 0.2)
            self.add_dimmer(a, b, slam, peaks[n], 0.0, tape=False, rel=rel, out=out)
        # the end: the sign once more; on beat 3 of the last bar it spins and the room has re-lettered it
        self.t_flip = 223.11
        self.add_sign(S(86)[0], S(86)[1], drop=True, own=True); self.add_clock(S(86)[0], S(86)[1], (2200, 300))
        self.add_sign(S(87)[0], 226.0, own=True); self.add_clock(S(87)[0], 226.0, (2200, 300))
        # words
        for r, spec in ROWS.items():
            self.add_row(r, spec)
        self.add_bridge()
        self.jolts.sort()

    def add_tube(self, t_on, t_die, hits, spans, carry=()):
        if NO_TUBE:                                                          # band leader 12-01: "remove the lamp"; its times stay for the
            self.tubes.append(dict(on=t_on, die=t_die, hits=[], segs=[], damp=1.5, hidden=True)); return   # words that act with it
        segs = []; self.settle_end = max(b for a, b in list(spans) + list(carry))
        for n, (a, b) in enumerate(list(spans) + list(carry)):
            pref = (segs[-1][2], 0) if n >= len(spans) and segs else (W / 2, 0)    # a carried (dead) tube stays near where it hung
            bx = self.free(a, b, 940, 230, pref, top=True)
            if bx is None:
                continue
            sc = bx[2] / 940; segs.append((a, b, bx[0] + bx[2] / 2, sc)); self.rects.append((a, b, [bx[0], 0, bx[0] + bx[2], 225 * sc]))
        # the death swing is damped so it has settled (to ~1 %) by the time the dead tube leaves with its last shot
        self.tubes.append(dict(on=t_on, die=t_die, hits=hits + [(t_die, 10)], segs=segs,
                               damp=max(1.5, 4.6 / max(0.5, self.settle_end - t_die))))
        self.jolts.append((t_die, 7))
        self.sparks.append(t_die)

    def add_sign(self, a, b, drop=False, own=False):
        bx = self.free(a, b, 700, 330, (W * 0.7, 0), top=True)
        if bx is None:
            return
        sc = bx[2] / 700; self.signs.append(dict(a=a, b=b, cx=bx[0] + bx[2] / 2, sc=sc, drop=drop, own=own))
        self.rects.append((a, b, [bx[0], 0, bx[0] + bx[2], 330 * sc]))

    def add_clock(self, a, b, prefer):
        bx = self.free(a, b, 330, 330, prefer, ymax=900)
        if bx is None:
            return
        self.clocks.append(dict(a=a, b=b, cx=bx[0] + bx[2] / 2, cy=bx[1] + bx[3] / 2, sc=bx[2] / 330))
        self.rects.append((a, b, [bx[0], bx[1], bx[0] + bx[2], bx[1] + bx[3]]))

    def add_dimmer(self, a, b, slam, peak, start, tape=False, taped=False, rel=None, out=None):
        c = [self.free(a, b, 230, 470, p, ymax=1100, shrink=False) for p in ((2360, 420), (200, 420))]
        c = [x for x in c if x]
        if not c:
            bx = self.free(a, b, 230, 470, (2360, 420), ymax=1200)
            if bx is None:
                return
            c = [bx]
        bx = min(c, key=lambda q: min(q[0], W - q[0] - q[2]))                # the one nearest a side wall
        self.dimmers.append(dict(a=a, b=b, cx=bx[0] + bx[2] / 2, cy=bx[1] + bx[3] / 2, sc=bx[2] / 230, slam=slam, peak=peak, start=start, tape=tape, taped=taped,
                                 rel=rel, out=out, side=-1 if bx[0] + bx[2] / 2 < W / 2 else 1))
        self.rects.append((a, b, [bx[0], bx[1], bx[0] + bx[2], bx[1] + bx[3]]))
        if slam:
            self.jolts.append((slam, 6))

    # ---- words: tokens with a time, a place and an act
    def add_row(self, r, spec):
        L = self.rows[r]; ws = L["words"]; shown = [i for ln in spec["lines"] for i in ln]
        a = ws[shown[0]]["start"]
        nxt = [c for c in self.cuts if a < c <= a + 0.25]
        if nxt:
            a = nxt[0]                                                       # a first word a few frames before a cut waits for the cut
        end = ws[shown[-1]]["end"]; b = end + 0.7
        later = [c for c in self.cuts if c > a + 0.05]
        hard = False
        if later and later[0] < b + 0.16 and not spec.get("span"):
            b = later[0]; hard = True                                        # leave with the shot, on the cut (no fade spilling into the next one)
        toks = [[dict(row=r, i=i, text=clean(ws[i]["w"]), t=max(a, ws[i]["start"]), t1=ws[i]["end"], k=spec.get("k", {}).get(i, 1.0),
                      cls=spec.get("c", {}).get(i, "band"), fx=spec.get("fx", {}).get(i)) for i in ln] for ln in spec["lines"]]
        self.place_text(toks, a, b, amp=spec.get("amp", 8), base=132, prefer=spec.get("prefer"), xr=spec.get("xr"), ymax=spec.get("ymax", 840), hard=hard)

    def add_bridge(self):
        a = self.cuts[36]; b = self.cuts[38]; toks = []
        for r, i, cls, fx in BRIDGE:
            w = self.rows[r]["words"][i]; toks.append([dict(row=r, i=i, text=clean(w["w"]) + "!", t=max(a, w["start"]), t1=w["end"], k=1.0, cls=cls, fx=fx)])
        self.place_text(toks, a, b, amp=10, base=230, pitch=0.92, hard=True)

    def place_text(self, toks, a, b, amp, base, pitch=1.0, prefer=None, xr=None, ymax=840, hard=False):
        f100 = ImageFont.truetype(FONT, 100)
        for ln in toks:
            for tk in ln:
                tk["w100"] = f100.getlength(tk["text"]) * tk["k"] * (1.2 if tk["fx"] == "take" else 1.0)     # room for the pump
        gaps = [30 * max(t["k"] for t in ln) for ln in toks]
        lw = [sum(t["w100"] for t in ln) + g * (len(ln) - 1) for ln, g in zip(toks, gaps)]
        lh = [max(t["k"] for t in ln) * 100 * pitch for ln in toks]
        need_w, need_h = max(lw) * base / 100 + 60, sum(lh) * base / 100 + 40
        bx = None
        for q in (1.0, 0.9, 0.8, 0.7, 0.62, 0.55, 0.48):                          # above the band first, as big as it fits; else anywhere
            bx = bx or self.free(a, b, need_w * q, need_h * q, prefer or (W / 2, 300), ymax=ymax, shrink=False, mg=70, xr=xr, pad=52)
        bx = bx or self.free(a, b, need_w * 0.9, need_h * 0.9, (W / 2, 330), mg=70, pad=52)
        if bx is None:
            return
        size = base * bx[2] / need_w; k = size / 100; y = bx[1] + 20 * bx[2] / need_w
        for ln, w_, h_, gap in zip(toks, lw, lh, gaps):
            x = bx[0] + bx[2] / 2 - w_ * k / 2; cy = y + h_ * k / 2
            for tk in ln:
                tk["size"] = int(round(size * tk["k"])); tk["cx"] = x + tk["w100"] * k / 2; tk["cy"] = cy + (h_ / pitch - tk["k"] * 100) * k * 0.30
                tk["wpx"] = tk["w100"] * k; x += tk["w100"] * k + gap * k
            y += h_ * k
        flat = [tk for ln in toks for tk in ln]
        for tk in flat:
            if tk["fx"] == "take":
                self.jolts.append((tk["t"], amp))
            if tk["fx"] == "punch":
                self.jolts.append((tk["t"], amp + 2))
            if tk["fx"] == "stretch":                                        # room to the right for the held word
                tk["grow"] = max(0.0, min(0.36 * tk["wpx"], W - 95 - (tk["cx"] + tk["wpx"] / 2)))
        self.texts.append(dict(a=a, b=b, toks=flat, box=bx, hard=hard))
        self.rects.append((a, b, [bx[0], bx[1], bx[0] + bx[2], bx[1] + bx[3]]))

    # ---- sprites and compositing
    def spr(self, key, fn):
        if key not in self.cache:
            self.cache[key] = to_sp(fn())
        return self.cache[key]

    def paste(self, x, sp, cx, cy, alpha=1.0, scale=1.0, rot=0.0, sx=1.0, sy=1.0, blur=0, clip=None):
        """sp: premultiplied [4, h, w]; rot in degrees, clockwise on screen, about the sprite's centre."""
        if alpha <= 0.004:
            return x
        if clip is not None:                                                 # show only the left part (a stroke being drawn)
            n = int(sp.shape[2] * clip)
            if n < 2:
                return x
            sp = sp.clone(); sp[:, :, n:] = 0
        src = sp[None]; _, _, h, w = src.shape
        if blur > 0:
            kk = int(blur) * 2 + 1
            src = F.avg_pool2d(F.pad(src, [kk // 2] * 4, mode="replicate"), kk, 1); src = F.avg_pool2d(F.pad(src, [kk // 2] * 4, mode="replicate"), kk, 1)
        Sx, Sy = scale * sx, scale * sy
        if Sx != 1.0 or Sy != 1.0 or rot != 0.0:
            Sx, Sy = max(Sx, 0.02), max(Sy, 0.02)
            c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            w2 = int(math.ceil(abs(w * Sx * c) + abs(h * Sy * s))) + 2; h2 = int(math.ceil(abs(w * Sx * s) + abs(h * Sy * c))) + 2
            th = torch.tensor([[c / Sx * w2 / w, s / Sx * h2 / w, 0.0], [-s / Sy * w2 / h, c / Sy * h2 / h, 0.0]], device=dev)
            g = F.affine_grid(th[None], (1, 4, h2, w2), align_corners=False)
            src = F.grid_sample(src, g, mode="bilinear", padding_mode="zeros", align_corners=False); h, w = h2, w2
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        p = src[0, :, ys - y0:ye - y0, xs - x0:xe - x0] * alpha
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - p[3:4]) + p[:3]
        return x

    # ---- the house light: level, swing, veil
    def tube_level(self, tb, t):
        if t < tb["on"]:
            return 0.0
        if t >= tb["die"]:
            f = int((t - tb["die"]) * 30); return DIE[f] if f < len(DIE) else 0.0
        f = int((t - tb["on"]) * 30)
        if f < len(STRIKE):
            return STRIKE[f]
        lv = 0.94 + 0.06 * math.sin(2 * math.pi * 9.7 * t)
        for ht, _ in tb["hits"][:-1]:                                        # it stutters when it is hit
            f = int((t - ht) * 30)
            if 0 <= f < 8:
                lv *= (0.2, 1, 0.1, 0.7, 0.3, 1, 0.5, 1)[f]
        return lv

    def tube_veil(self, tb, t):
        if t < tb["on"] or t > tb["die"] + 0.2:
            return 0.0
        v = ss(tb["on"] + 0.10, tb["on"] + 0.85, t) * (1 - ss(tb["die"], tb["die"] + 0.14, t))
        for ht, _ in tb["hits"][:-1]:
            v *= 1 - 0.5 * (ss(ht, ht + 0.05, t) - ss(ht + 0.1, ht + 0.45, t))
        return v

    def dimmer_level(self, dm, t):
        if dm["taped"]:
            return 0.0
        if t < dm["slam"]:
            return dm["start"] + (dm["peak"] - dm["start"]) * ss(dm["a"], dm["slam"] - 0.05, t) ** 0.8
        d = t - dm["slam"]
        lv = dm["peak"] * max(0.0, 1 - d / 0.07)
        if not dm["tape"] and dm.get("rel") is None:
            lv += dm["peak"] * 0.22 * ss(dm["slam"] + 0.5, dm["b"], t)       # and it starts creeping again
        return lv

    def dimmer_bw(self, dm, t):
        """How black and white the picture is: slider at its peak = the picture as it is, down / off = black and white."""
        if not dm["a"] <= t < dm["b"]:
            return 0.0
        if dm["taped"]:
            return 1.0
        if dm.get("rel") is None or t < dm["slam"]:
            return 1.0 - min(1.0, self.dimmer_level(dm, t) / max(dm["peak"], 0.3))
        if t < dm["rel"]:
            return 1.0                                                       # the black-and-white beat
        return 1.0 - ss(dm["rel"], dm["out"], t)                             # the plate is ripped away: the colour comes back with it

    def veil(self, t):
        v = 0.0
        for tb in self.tubes:
            if tb.get("hidden"):
                continue
            v = max(v, 0.62 * self.tube_veil(tb, t))
        for sg in self.signs:
            if sg["own"] and sg["a"] <= t < self.t_flip:
                v = max(v, 0.5 * ss(sg["a"], sg["a"] + 0.3, t) * (1 - ss(self.t_flip, self.t_flip + 0.08, t)))
        return v

    def warp(self, x, t):
        dx = dy = 0.0
        for jt, amp in self.jolts:
            if jt <= t < jt + 0.23:
                f = min(6, int(round((t - jt) * 30))); dx += amp * JOLT[f]; dy += -0.45 * amp * JOLT[f]
        if dx == 0 and dy == 0:
            return x
        z = 1 + 2 * max(abs(dx) / W, abs(dy) / H) + 0.002
        th = torch.tensor([[1 / z, 0, -2 * dx / W], [0, 1 / z, -2 * dy / H]], device=dev)[None]
        g = F.affine_grid(th, (1, 3, H, W), align_corners=False)
        return F.grid_sample(x[None], g, mode="bilinear", padding_mode="border", align_corners=False)[0]

    # ---- per frame
    def apply(self, x, t):
        v = self.veil(t)
        if v > 0.004:                                                        # the house lights are on: flat, washed, cool white
            g = (0.299 * x[0] + 0.587 * x[1] + 0.114 * x[2])[None]
            flat = (g * 0.78 + 0.17) * torch.tensor([0.97, 1.0, 0.95], device=dev)[:, None, None]
            x = x + (flat - x) * v
        bw = 0.0                                                             # band leader 12-01: the HOUSE LIGHTS slider at max = the
        for dm in self.dimmers:                                              # picture as it is; slid down / off = black and white
            bw = max(bw, self.dimmer_bw(dm, t))
        if bw > 0.004:
            g = (0.299 * x[0] + 0.587 * x[1] + 0.114 * x[2])[None].expand(3, -1, -1)
            x = x + (g - x) * bw
        x = self.warp(x, t)
        for tb in self.tubes:
            if tb.get("hidden"):
                continue
            x = self.draw_tube(x, tb, t)
        for sg in self.signs:
            if sg["a"] <= t < sg["b"]:
                x = self.draw_sign(x, sg, t)
        for ck in self.clocks:
            if ck["a"] <= t < ck["b"]:
                x = self.draw_clock(x, ck, t)
        for dm in self.dimmers:
            if dm["a"] <= t < dm["b"]:
                x = self.draw_dimmer(x, dm, t)
        for tx in self.texts:
            if tx["a"] <= t < tx["b"] + (0.0 if tx["hard"] else 0.15):
                x = self.draw_text(x, tx, t)
        return x

    def draw_tube(self, x, tb, t):
        seg = next((s for s in tb["segs"] if s[0] <= t < s[1]), None)
        if seg is None:
            return x
        a, b, cx, sc = seg; lv = self.tube_level(tb, t); ang = 0.0
        for ht, deg in tb["hits"]:
            d = t - ht
            if d >= 0:
                k = tb["damp"] if ht == tb["die"] else 1.5
                ang += deg * math.exp(-k * d) * math.sin(2 * math.pi * 1.15 * d)
        if t < tb["on"] + 0.6:
            ang += 1.2 * math.sin(2 * math.pi * 1.1 * (t - tb["on"]))
        off = self.spr(("tube", 0), lambda: tube_img(False)); on = self.spr(("tube", 1), lambda: tube_img(True))
        x = self.paste(x, off, cx, 0, 1.0, sc, ang)
        if lv > 0:
            x = self.paste(x, on, cx, 0, lv, sc, ang)
        d = t - tb["die"]
        if 0 <= d < 0.7:                                                     # sparks from the lamp holders
            sp = self.spr(("spark",), spark_img); rnd = random.Random(int(tb["die"] * 100))
            for n in range(16):
                side = -1 if n % 2 else 1; vx = side * rnd.uniform(60, 520); vy = rnd.uniform(-420, 160); life = rnd.uniform(0.3, 0.7)
                if d < life:
                    for q in range(3):
                        dd = max(0.0, d - q * 0.022)
                        px = cx + side * 420 * sc + vx * dd; py = 170 * sc + vy * dd + 1400 * dd * dd
                        x = self.paste(x, sp, px, py, (1 - d / life) * (1 - q * 0.3), 1.0 - q * 0.2)
        return x

    def draw_sign(self, x, sg, t):
        sc, cx = sg["sc"], sg["cx"]; d = t - sg["a"]; yoff = 0.0
        if sg["drop"]:                                                       # it drops in on its chains and bounces once
            yoff = -340 * sc * (1 - ss(0, 0.22, d)) - 26 * sc * math.sin(math.pi * min(1.0, max(0.0, (d - 0.22) / 0.22))) * (d > 0.22)
        if sg["own"]:
            lit = 1.0 if t < self.t_flip else 0.0
            f = int(d * 30)
            if sg["drop"] and f < 5:
                lit = (0, 1, 0, .6, 1)[f]
        else:
            lit = 1.0 if NO_TUBE else max(self.tube_level(tb, t) for tb in self.tubes)
        ch = self.spr(("chains",), lambda: sign_chains(130))
        cy = (130 + 105 - 8) * sc + yoff
        x = self.paste(x, ch, cx, 65 * sc + yoff, 1.0, sc)
        if sg["own"] and t >= self.t_flip:                                   # spins on its chains: the room's side
            u = (t - self.t_flip) / 0.30; turn = min(1.0, u) * 3 * math.pi; c = math.cos(turn)
            face = self.spr(("sign", "room"), lambda: sign_img("room")) if (u >= 1 or c < 0) else self.spr(("sign", "off"), lambda: sign_img("off"))
            pump = 1 + 0.07 * self.beat_pulse(t) if u >= 1 else 1.0
            return self.paste(x, face, cx, cy, 1.0, sc * pump, 0.0, sx=max(0.04, abs(c)) if u < 1 else 1.0)
        x = self.paste(x, self.spr(("sign", "off"), lambda: sign_img("off")), cx, cy, 1.0, sc)
        if lit > 0:
            x = self.paste(x, self.spr(("sign", "on"), lambda: sign_img("on")), cx, cy, lit, sc)
        return x

    def clock_minutes(self, t):
        """Minutes after twelve. Closing time is 2:00 = 120; the house runs it forward, the room runs it back."""
        S = self.shots
        if t < 20:
            return 110 + 8 * ss(S[2][0], S[2][1], t), False
        if t < 60:
            d = t - self.t_dest
            if d < 0:
                return 117 + 1.5 * (t - S[14][0]) / max(0.1, self.t_dest - S[14][0]), False
            return 118.5 - 150 * (1 - math.exp(-d / 0.7)), True
        if t < 100:
            return 112 + 7 * ss(S[27][0], S[27][1], t), False
        if t < 200:
            m = 118.0; room = False
            for bt in self.bar_in(S[58][0] + 0.3, S[63][1]):
                if t >= bt:
                    step = 15 if bt >= 164.7 else 5; d = t - bt; room = True
                    m -= step * (1 - math.exp(-d / 0.07) * math.cos(2 * math.pi * 3.2 * d))
            return m, room
        if t < self.t_flip:
            return 118 + 1.9 * ss(S[86][0], self.t_flip, t), False
        return 119.9 - 60 * (t - self.t_flip) / 0.8, True

    def draw_clock(self, x, ck, t):
        m, room = self.clock_minutes(t); sc = ck["sc"]; cx, cy = ck["cx"], ck["cy"]
        pump = 1 + 0.05 * self.beat_pulse(t) if room else 1.0
        x = self.paste(x, self.spr(("clock", room), lambda: clock_face(room)), cx, cy, 1.0, sc * pump)
        x = self.paste(x, self.spr(("hand", "hour"), lambda: hand_img("hour")), cx, cy, 1.0, sc * pump, (m / 60 * 30) % 360)
        x = self.paste(x, self.spr(("hand", "min"), lambda: hand_img("min")), cx, cy, 1.0, sc * pump, (m * 6) % 360)
        i = int(np.searchsorted(self.beats, t + 1e-4)) - 1; d = t - self.beats[max(i, 0)]
        sec = (i * 6 + 6 * (1 - math.exp(-d / 0.03))) if not room else -t * 360          # ticks on the beat; runs back for the room
        x = self.paste(x, self.spr(("hand", "sec"), lambda: hand_img("sec")), cx, cy, 1.0, sc * pump, sec % 360)
        return x

    def draw_dimmer(self, x, dm, t):
        sc, cx, cy = dm["sc"], dm["cx"], dm["cy"]; lv = self.dimmer_level(dm, t)
        taped = dm["taped"] or (dm["tape"] and t >= self.t_tape)
        if dm["taped"]:                                                      # it still tries, on the bar; the tape holds
            i = int(np.searchsorted(self.bars, t + 1e-4)) - 1; d = t - self.bars[max(i, 0)]
            lv = 0.07 * math.exp(-d / 0.18) * abs(math.sin(2 * math.pi * 5 * d))
        if dm["slam"] and 0 <= t - dm["slam"] < 0.4:                         # the knob bounces off the bottom
            d = t - dm["slam"]; lv += 0.05 * math.exp(-d / 0.1) * abs(math.sin(2 * math.pi * 6 * d)) * (d > 0.07)
        rot = 0.0
        if dm.get("rel") is not None and t >= dm["rel"]:                     # ripped off the wall, out past its side of the frame
            u = (t - dm["rel"]) / max(0.05, dm["out"] - dm["rel"])
            if u >= 1:
                return x
            side = dm["side"]; dist = (cx + 260 * sc) if side < 0 else (W - cx + 260 * sc)
            cx = cx + side * dist * u * u; cy = cy + 70 * sc * u * u; rot = side * 16 * u
        x = self.paste(x, self.spr(("plate",), dimmer_plate), cx, cy, 1.0, sc, rot)
        q = int(round(min(1.0, max(0.0, lv)) * 40))
        if q > 0:
            x = self.paste(x, self.spr(("fill", q), lambda: dimmer_fill(q / 40)), cx, cy, 1.0, sc, rot)
        ox, oy = -31 * sc, (SLOT1 - (SLOT1 - SLOT0) * lv - DH / 2) * sc     # the knob rides with the plate
        c_, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        ky = cy + ox * s_ + oy * c_
        x = self.paste(x, self.spr(("knob",), dimmer_knob), cx + ox * c_ - oy * s_, ky, 1.0, sc, rot)
        if taped:
            for n, (rot, dt) in enumerate(((-24, 0.0), (22, 0.4))):          # two strips, slapped on a beat apart
                d = (t - self.t_tape - dt) if dm["tape"] else 1.0
                if d >= 0:
                    x = self.paste(x, self.spr(("tape", n), lambda n=n: tape_img(n + 3)), cx - 20 * sc, ky + 4 * sc, ss(0, 0.05, d), sc * (1 + 0.5 * (1 - ss(0, 0.10, d))), rot)
        return x

    def draw_text(self, x, tx, t):
        out = 1 - ss(tx["b"], tx["b"] + 0.15, t)
        for tk in tx["toks"]:
            d = t - tk["t"]
            if d < 0:
                continue
            fx = tk["fx"]; cx, cy, sc, rot, sxx, blur, al = tk["cx"], tk["cy"], 1.0, 0.0, 1.0, 0, out
            sc *= 1 + 0.30 * (1 - ss(0, 0.11, d)); al *= ss(-0.01, 0.05, d)                    # every word slams in
            if fx == "take":                                                 # the fist: hits, then pumps on every beat
                sc *= 1 + 0.16 * (1 - ss(0, 0.25, d)) + 0.11 * self.beat_pulse(t)
                if tk["k"] == 1.0:                                           # inside a line it grows to the right, away from the word before it
                    cx += (sc - 1) * tk["wpx"] / 2.4
            elif fx == "shake":                                              # a head saying no
                cx += 26 * math.sin(2 * math.pi * 6.5 * d) * math.exp(-d / 0.5)
            elif fx == "stretch":                                            # held as long as it is sung
                full = min(max(0.5, tk["t1"] - tk["t"]), tx["b"] - tk["t"] - 0.04)          # fully held before the line leaves
                g = tk.get("grow", 0) * ss(0.05, max(0.1, full), d); sxx = 1 + g / max(1.0, tk["wpx"]); cx += g / 2
            elif fx == "punch":                                              # comes in from the side like a punch
                cx += 700 * (1 - ss(0, 0.09, d)) ** 2; sc *= 1 + 0.2 * (1 - ss(0.09, 0.3, d))
            elif fx == "rise":                                               # goes up, out of their hands
                cy -= 46 * ss(0.15, 1.6, d); sc *= 1 + 0.08 * ss(0.15, 1.6, d)
            elif fx == "focus":                                              # comes into focus
                blur = int(9 * (1 - ss(0, 0.45, d)))
            elif fx == "fadeout":                                            # the word becomes nothing
                u = ss(tk["t1"] - tk["t"] + 0.25, tk["t1"] - tk["t"] + 1.0, d); al *= 1 - u; blur = int(8 * u); sc *= 1 - 0.12 * u
            elif fx == "powerout":                                           # the powers lose power with the tube
                tb = self.tubes[1]; lv = 1.0 if NO_TUBE else (self.tube_level(tb, t) if t < tb["die"] + 0.4 else 0.0)
                al *= 0.42 + 0.58 * min(1.0, lv)
                if t > tb["die"]:
                    rot = 5 * ss(tb["die"], tb["die"] + 0.3, t); cy += 14 * ss(tb["die"], tb["die"] + 0.3, t)
            sp = self.spr(("w", tk["text"], tk["size"], tk["cls"]), lambda tk=tk: word_img(tk["text"], tk["size"], tk["cls"]))
            x = self.paste(x, sp, cx, cy, al, sc, rot, sx=sxx, blur=blur)
            if fx in ("struck", "struck2"):                                  # crossed out with a marker, on the word that says so
                ts = tk["t"] + 0.12 if fx == "struck" else next(q["t"] for q in tx["toks"] if q["fx"] == "struck") + 0.12
                if t >= ts:
                    scr = self.spr(("scr", tk["text"], tk["size"]), lambda tk=tk: scrawl_img(tk["wpx"] + 50, tk["size"], tk["size"]))
                    x = self.paste(x, scr, tk["cx"], tk["cy"] + tk["size"] * 0.04, out, clip=ss(ts, ts + 0.16, t))
        return x
