"""20 Crazy Train (Ozzy Osbourne, 1980): "Steel on the rails" (own layer, 2026-12-01).
The song's own picture: history as a train on rails that nobody can get off (the bassist-writer's Cold War lyric, research
"underneath"), behind a riff the whole bar knows. Everything drawn is railway STEEL, in the song's 1980 metal code (chrome
type on black, research "genre codes"):
  - the hook rows ride on a drawn length of track (side view: chrome rail, tie plates, sleepers streaming past at the
    riff's eighth notes). On the rails word the word jumps the rail: a hop in chorus 1, a bigger hop that lands crooked
    on the repeat, and in chorus 2 it comes right off the track and tumbles away. Sparks fly where steel hits steel.
  - the wounds rows: the chrome word cracks like a fractured rail, the crack glows hot and does not heal; the second and
    third time it is wider (the second time the halves shake apart while the picture shakes).
  - the hook rows of chorus 2 and 3: the second hook of each chorus derails (the word tumbles off, the rail keeps a gap);
    the last one shakes the whole picture.
  - the derailment: the solo's last hit (203.37, mix hit; the band drops out): a long track runs under the wide shot for
    one bar, then buckles at the hit with a fountain of sparks while the picture quakes and leans. No words there.
  - the plea row: the hate word is struck through with a red bar and fades, the forget word is the venue's lime.
Words: metadata/timing/20.json, every row confirmed by the band leader (2026-12-01). Shown: every sung row except 0 (the
shout sits under the title card), 2 (wordless wails), 16-18 (blank rows); row 32 ends before the solo (its held last word
is left out). Lyric text is never written in this file.
API: L = Layer("20"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, random, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = r"$VIBECUT_SHOW_ROOT"
sys.path[:0] = [R + r"\setup"]
import people_map as PM

dev = "cuda"
FONT = R + r"\fonts\20\Kanit-BlackItalic.ttf"
W, H, SS, PAD, MARGIN = 2560, 1440, 2, 40, 48
KEY, SMALL = 100, 62
# colour ramps (top, mid-high, mid-low, bottom): chrome with a horizon line, like 1980 metal lettering
CHROME = ((255, 255, 255), (196, 206, 226), (84, 94, 118), (214, 222, 236))
SPARK = ((255, 246, 214), (255, 178, 70), (196, 70, 0), (255, 150, 40))
RED = ((255, 205, 196), (226, 46, 40), (120, 8, 10), (214, 40, 34))
VENUE = ((236, 255, 214), (160, 210, 100), (70, 120, 36), (150, 200, 90))
GREY = ((178, 182, 190), (130, 134, 144), (74, 78, 88), (120, 124, 134))
COLS = {"c": CHROME, "s": SPARK, "r": RED, "l": VENUE, "g": GREY}
UNLIT = (70, 76, 90)
HOT = (255, 120, 20)

# Shown rows. Per row: {word index: (class, role)}; words not listed are small chrome.
HK = lambda r: {4: ("c", r), 7: ("s", "key"), 8: ("s", "key")}          # a hook row: the rails word jumps, crazy train in spark
SHOWN = {1: {}, 3: {0: ("s", "rattle")}, 4: {4: ("c", "key")}, 5: {0: ("c", "crowd")}, 6: {2: ("r", "key")},
         7: {0: ("l", "key")}, 8: {3: ("l", "key")}, 9: {4: ("l", "key")}, 10: {1: ("l", "key"), 4: ("r", "strike")},
         11: {1: ("c", "crack1"), 3: ("c", "flicker")}, 12: {3: ("c", "key")},
         13: HK("hop1"), 14: HK("hop2"), 15: {1: ("s", "stamp")},
         19: {3: ("r", "echo")}, 20: {3: ("r", "echo")}, 21: {4: ("c", "dropout")}, 22: {4: ("r", "stamp")},
         23: {2: ("r", "drain")}, 24: {3: ("r", "key")}, 25: {1: ("r", "flicker")}, 26: {4: ("c", "key")},
         27: {1: ("c", "crack2"), 3: ("s", "scream")}, 28: {0: ("c", "key")},
         29: HK("hop2"), 30: HK("derail"), 31: {6: ("r", "key")}, 32: {2: ("l", "key")},
         33: {3: ("r", "key"), 4: ("r", "key")}, 34: {3: ("c", "key")}, 35: {1: ("c", "key")}, 36: {2: ("c", "numb")},
         37: {0: ("s", "rattle")}, 38: {3: ("c", "key")}, 39: {3: ("c", "key")}, 40: {3: ("c", "key")},
         41: {1: ("c", "crack3"), 3: ("c", "flicker")}, 42: {4: ("r", "stamp")}, 43: HK("hop2"), 44: HK("derail")}
HOOKS = (13, 14, 29, 30, 43, 44)
TRIM = {32: 172.0}                                     # row 32's held last word runs into the solo: the line ends before it
DERAIL_T, DERAIL_ON, DERAIL_OFF = 203.37, 202.05, 205.25
JOLT = [1, -0.62, 0.38, -0.20, 0.09, -0.03, 0]
BEAT = 60 / 136.0


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def to_sp(img):
    """PIL RGBA drawn at SS -> (rgb, a) tensors at 1x."""
    img = img.resize((max(1, img.width // SS), max(1, img.height // SS)), Image.LANCZOS)
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3].contiguous(), a[3:4].contiguous()


def font(size):
    return ImageFont.truetype(FONT, int(size * SS))


def ramp(h, c):
    y = np.linspace(0, 1, h)[:, None]
    t, m1, m2, b = [np.array(v, np.float32) for v in c]
    out = np.where(y < 0.52, t + (m1 - t) * (y / 0.52), m2 + (b - m2) * ((y - 0.52) / 0.48))
    return out


def fill(mask, c):
    w, h = mask.size; col = ramp(h, c)[:, None, :].repeat(w, 1)
    arr = np.concatenate([col, np.asarray(mask, np.float32)[..., None]], 2).clip(0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def text_mask(text, size):
    f = font(size); bb = f.getbbox(text); p = PAD * SS
    m = Image.new("L", (bb[2] - bb[0] + 2 * p, int(size * 1.2 * SS) + 2 * p), 0)
    ImageDraw.Draw(m).text((p - bb[0], p - int(size * 0.30 * SS)), text, font=f, fill=255)
    return m


def steel_word(mask, c, lit=True, crack=None, hot=0.0):
    """Chrome-style word: dark seat, thin dark keyline, ramp fill, hot top edge. crack = polyline (SS px) cut through it."""
    if crack:
        cut = Image.new("L", mask.size, 0); ImageDraw.Draw(cut).line(crack, fill=255, width=int(5 * SS), joint="curve")
        mask = Image.fromarray(np.minimum(np.asarray(mask), 255 - np.asarray(cut)).astype(np.uint8))
    out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    seat = Image.new("RGBA", mask.size, (4, 6, 12, 0)); seat.putalpha(mask.filter(ImageFilter.GaussianBlur(9 * SS)).point(lambda v: min(255, int(v * 1.6))))
    out.alpha_composite(seat)
    key = Image.new("RGBA", mask.size, (10, 12, 20, 0)); key.putalpha(mask.filter(ImageFilter.MaxFilter(5)))
    out.alpha_composite(key)
    if lit:
        out.alpha_composite(fill(mask, c))
        hi = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.0 * SS)), np.float32) * np.linspace(0.5, 0, mask.size[1])[:, None]
        hl = Image.new("RGBA", mask.size, (255, 255, 255, 0)); hl.putalpha(Image.fromarray(hi.astype(np.uint8))); out.alpha_composite(hl)
    else:
        fl = Image.new("RGBA", mask.size, UNLIT + (0,)); fl.putalpha(mask.point(lambda v: int(v * 0.85))); out.alpha_composite(fl)
    if crack and hot > 0:                                   # the fracture glows hot inside
        g = Image.new("L", mask.size, 0); ImageDraw.Draw(g).line(crack, fill=255, width=int(3 * SS))
        g = Image.fromarray(np.minimum(np.asarray(g.filter(ImageFilter.GaussianBlur(2.5 * SS)), np.float32) * 2.2 * hot,
                                       np.asarray(mask.filter(ImageFilter.MaxFilter(9)), np.float32)).clip(0, 255).astype(np.uint8))
        hl = Image.new("RGBA", mask.size, HOT + (0,)); hl.putalpha(g); out.alpha_composite(hl)
    return out


def crack_line(mask, seed, branches):
    """A jagged fracture top to bottom through the middle of the word (SS px)."""
    r = random.Random(seed); w, h = mask.size; p = PAD * SS
    x = w * 0.5; pts = [(x + 0.06 * h, p - 6)]; n = 6
    for k in range(1, n + 1):
        y = p - 6 + (h - 2 * p + 12) * k / n; x += (0.16 if k % 2 else -0.16) * h * 0.5 * r.uniform(0.7, 1.2) - 0.05 * h
        pts.append((x, y))
    lines = [pts]
    for b in range(branches):
        k = r.randint(2, n - 2); x0, y0 = pts[k]; d = 1 if b % 2 else -1
        lines.append([(x0, y0), (x0 + d * h * 0.16, y0 - h * 0.06), (x0 + d * h * 0.30, y0 + h * 0.03)])
    return lines


class Layer:
    def __init__(self, song="20"):
        self.W, self.H = W, H; self.cache = {}
        D = json.load(open(R + r"\metadata\timing\20.json", encoding="utf-8"))
        self.pm = PM.load("20")
        LG = json.load(open(R + "/setup/layers/assets_20/logo.json"))     # the band's lit backdrop sign: keep the words off it
        for f in self.pm.d["frames"]:
            k = min(len(LG["t"]) - 1, int(round(f["t"] * 4)))
            f["hl"] = f["heads"] + [bx for bx in LG["boxes"][k] if bx[1] < 576]
        rows = {r["row"]: r for r in D["lines"]}
        self.lines = []
        for i in sorted(SHOWN):
            r = rows[i]; assert r["status"] == "confirmed"
            ws = [dict(w=w["w"].upper().strip(",.'\u2019"), t0=w["start"], t1=w["end"]) for w in r["words"]]
            if i in TRIM:
                ws = [w for w in ws if w["t0"] < TRIM[i]]; ws[-1]["t1"] = min(ws[-1]["t1"], TRIM[i])
            for j, w in enumerate(ws):
                c, role = SHOWN[i].get(j, ("c", None)); w["cls"], w["role"] = c, role
                w["size"] = KEY if role else SMALL
            self.lines.append(dict(i=i, words=ws))
        for k, e in enumerate(self.lines):
            ws = e["words"]; e["on"] = ws[0]["t0"] - 0.35
            nxt = self.lines[k + 1]["words"][0]["t0"] - 0.3 if k + 1 < len(self.lines) else 1e9
            hold = 1.6 if e["i"] in (21, 29, 30, 44) else 1.0
            e["off"] = min(ws[-1]["t1"] + hold, nxt)
            for c in self.pm.cut_in(e["on"] - 0.1, e["off"] + 0.3):     # never a sliver of a line on either side of a cut
                if c <= ws[0]["t0"] + 0.05:
                    e["on"] = max(e["on"], c)
                elif c >= ws[-1]["t1"] - 0.05 or e["off"] + 0.25 - c < 0.7:
                    e["off"] = max(c - 0.25, ws[-1]["t0"] + 0.4)
            self.layout(e)
        self.pic = self.picture_events()
        self.sparks = self.spark_events()

    # ---------- layout: one or two rows, in a free box of the shot(s), away from heads
    def layout(self, e):
        ws = e["words"]; gap = 0.26
        for w in ws:
            w["tw"] = font(w["size"]).getlength(w["w"]) / SS
        tot = sum(w["tw"] for w in ws) + sum(gap * SMALL for _ in ws[1:])
        hook = e["i"] in HOOKS
        rows = [list(range(len(ws)))]
        if not hook and tot > 1250 and len(ws) > 2:
            best = min(range(1, len(ws)), key=lambda k: abs(sum(w["tw"] for w in ws[:k]) - sum(w["tw"] for w in ws[k:])))
            rows = [list(range(best)), list(range(best, len(ws)))]
        roww = [sum(ws[j]["tw"] for j in r) + gap * SMALL * (len(r) - 1) for r in rows]
        rowh = [max(ws[j]["size"] for j in r) * 0.82 for r in rows]
        bw = max(roww) + 60; bh = sum(rowh) + 26 * (len(rows) - 1) + (70 if hook else 30)
        e["rows"] = rows
        segs = self.segments(e["on"], e["off"] + 0.2)
        e["place"] = []
        for a, b in segs:
            pos = None
            for avoid in ("hl", "heads"):                      # first off the heads and the band's sign, then off the heads
                pos = self.pm.free_box(a, b, bw, bh, prefer=(W * 0.5, H * 0.2), avoid=avoid, margin=MARGIN, step=20)
                if pos and pos[1] + bh > H * 0.58:             # never down on the players' hands and bodies
                    pos = None
                if pos:
                    break
            if pos is None:
                pos = self.pm.free_box(a, b, bw, bh, prefer=(W * 0.5, H * 0.2), avoid="heads", margin=MARGIN, step=20) or ((W - bw) / 2, 70)
            x0, y0 = pos; P = {}
            y0 -= min(36, max(0, y0 - MARGIN))                 # the band leader 12-01: train a little higher, off the band's heads
            y = y0 + 15
            for ri, r in enumerate(rows):
                x = x0 + 30 + (bw - 60 - roww[ri]) / 2; base = y + rowh[ri]
                for j in r:
                    P[j] = (x + ws[j]["tw"] / 2, base)          # centre x, baseline y
                    x += ws[j]["tw"] + gap * SMALL
                y = base + 26
            e["place"].append((a, b, P, (x0, y0, bw, bh)))

    def segments(self, a, b):
        cuts = self.pm.cut_in(a, b)
        if cuts and self.pm.free_box(a, b, 900, 200, margin=MARGIN) is not None and len(cuts) == 1:
            pass
        edges = [a] + cuts + [b]
        return [(edges[k], edges[k + 1]) for k in range(len(edges) - 1)]

    def where(self, e, t):
        for a, b, P, box in e["place"]:
            if t < b:
                return P, box
        return e["place"][-1][2], e["place"][-1][3]

    # ---------- the picture's own motion
    def picture_events(self):
        P = [(26.15, 26.39, "jolt", 12), (148.18, 148.42, "jolt", 9), (DERAIL_T, DERAIL_T + 1.3, "quake", 13),
             (DERAIL_T, DERAIL_OFF + 0.6, "tilt", 2.0)]
        for e in self.lines:
            for w in e["words"]:
                if w["role"] == "hop1":
                    P.append((w["t0"] + 0.42, w["t0"] + 0.66, "jolt", 6))
                if w["role"] == "hop2":
                    P.append((w["t0"] + 0.50, w["t0"] + 0.74, "jolt", 9))
                if w["role"] == "derail":
                    P.append((w["t0"] + 0.18, w["t0"] + 0.42, "jolt", 12))
                if w["role"] == "stamp" and e["i"] == 15:      # the train lurches into the riff
                    P.append((w["t0"], w["t0"] + 0.24, "jolt", 10))
                if w["role"] == "derail" and e["i"] == 44:     # the last hook: the whole picture rides the derailment
                    P.append((w["t0"] + 0.1, w["t0"] + 1.3, "quake", 9))
                if w["role"] == "scream":
                    P.append((w["t0"], w["t0"] + 0.9, "shake", 8))
        return P

    def warp(self, x, t):
        dx = dy = rot = 0.0
        for t0, t1, k, amp in self.pic:
            if not (t0 <= t < t1):
                continue
            u = (t - t0) / (t1 - t0)
            if k == "jolt":
                f = min(6, int(round((t - t0) * 30))); dx += amp * JOLT[f]; dy -= 0.3 * amp * JOLT[f]
            elif k == "shake":
                dx += amp * math.sin(2 * math.pi * 11 * (t - t0)) * (1 - u) ** 1.2
            elif k == "quake":
                env = (1 - u) ** 1.3
                dy += amp * math.sin(2 * math.pi * 7 * (t - t0)) * env; dx += 0.45 * amp * math.sin(2 * math.pi * 4.3 * (t - t0) + 1) * env
            elif k == "tilt":                                  # leans off the track at the hit, eases back level
                rot += amp * ss(t0, t0 + 0.12, t) * (1 - ss(t1 - 1.2, t1, t))
        if dx == 0 and dy == 0 and rot == 0:
            return x
        zoom = 1 + 2 * max(abs(dx) / W, abs(dy) / H) + 0.002 + (0.045 * abs(rot) / 2.0)
        c, s = math.cos(math.radians(rot)) / zoom, math.sin(math.radians(rot)) / zoom
        th = torch.tensor([[c, -s * H / W, -2 * dx / W], [s * W / H, c, -2 * dy / H]], device=dev)[None]
        g = F.affine_grid(th, (1, 3, H, W), align_corners=False)
        return F.grid_sample(x[None], g, mode="bilinear", padding_mode="border", align_corners=False)[0]

    # ---------- sprites and compositing
    def spr(self, key, fn):
        if key not in self.cache:
            self.cache[key] = to_sp(fn())
        return self.cache[key]

    def paste(self, x, sp, cx, cy, alpha=1.0, scale=1.0, rot=0.0):
        if alpha <= 0.004:
            return x
        rgb, a = sp
        if scale != 1.0 or rot != 0.0:
            src = torch.cat([rgb, a], 0)[None]; _, _, h, w = src.shape
            k = max(1.0, scale) * (1.3 if rot else 1.0); nw, nh = int(w * k) + 2, int(h * k * (1.6 if rot else 1.0)) + 2
            pw, ph = (nw - w) // 2, (nh - h) // 2
            src = F.pad(src, [pw, nw - w - pw, ph, nh - h - ph]); _, _, h2, w2 = src.shape
            c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            th = torch.tensor([[c / scale, -s * h2 / w2 / scale, 0.0], [s * w2 / h2 / scale, c / scale, 0.0]], device=dev)
            src = F.grid_sample(src, F.affine_grid(th[None], src.shape, align_corners=False), mode="bilinear", padding_mode="zeros", align_corners=False)
            rgb, a = src[0, :3], src[0, 3:4]
        _, h, w = a.shape
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        sa = (a[:, ys - y0:ye - y0, xs - x0:xe - x0] * alpha).clamp(0, 1)
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + rgb[:, ys - y0:ye - y0, xs - x0:xe - x0] * sa
        return x

    def word_sp(self, e, j, lit=True, cls=None, crack=0, hot=0.0, half=None):
        w = e["words"][j]; c = cls or w["cls"]
        key = (e["i"], j, lit, c, crack, round(hot, 1), half)

        def mk():
            m = text_mask(w["w"], w["size"])
            cr = None
            if crack:
                cl = crack_line(m, e["i"] * 7 + j, 1 if crack == 1 else 3)
                cr = [p for p in cl[0]]
                img = steel_word(m, COLS[c], lit, None)
                for ln in cl:                                  # cut every branch
                    img = cut_and_glow(img, m, ln, hot)
                if half is not None:                           # keep only the left or right side of the main crack
                    poly = cr + ([(m.size[0], m.size[1] + 10), (m.size[0], -10)] if half == 1 else [(0, m.size[1] + 10), (0, -10)])
                    hm = Image.new("L", m.size, 0); ImageDraw.Draw(hm).polygon(poly, fill=255)
                    img.putalpha(Image.fromarray((np.asarray(img.getchannel("A"), np.float32) * np.asarray(hm, np.float32) / 255).astype(np.uint8)))
                return img
            return steel_word(m, COLS[c], lit)
        return self.spr(key, mk)

    # ---------- per frame
    def apply(self, x, t):
        x = self.warp(x, t)
        for e in self.lines:
            if e["on"] <= t < e["off"] + 0.25:
                x = self.line(x, e, t)
        if DERAIL_ON <= t < DERAIL_OFF + 0.3:
            x = self.derail(x, t)
        x = self.draw_sparks(x, t)
        return x

    def line(self, x, e, t):
        P, box = self.where(e, t)
        a_line = ss(e["on"], e["on"] + 0.15, t) * (1 - ss(e["off"], e["off"] + 0.25, t))
        if e["i"] in HOOKS:
            x = self.track(x, e, t, P, box, a_line)
        for j, w in enumerate(e["words"]):
            d = t - w["t0"]; role = w["role"]; cx, base = P[j]
            cy = base - 0.2 * w["size"]                                  # sprite centre from the baseline (see text_mask)
            sc, rot, al = 1.0, 0.0, 1.0
            lit = d >= 0
            if lit:
                sc *= 1 + 0.12 * (1 - ss(0, 0.14, d))                      # each word couples on with a bang
            cls = None; crack = 0; hot = 0.0
            if role == "rattle" and lit:                                 # the world's madness: a car on a bad rail
                cx += 3.2 * math.sin(2 * math.pi * 23 * t); cy += 2.2 * math.sin(2 * math.pi * 29 * t + 1)
            if role == "crowd" and lit:                                  # millions: the word repeats into a crowd behind itself
                n = 5
                for k in range(n, 0, -1):
                    u = ss(0.06 * k, 0.06 * k + 0.4, d)
                    x = self.paste(x, self.word_sp(e, j, True, "g"), cx + 70 * k * u, cy - 34 * k * u, a_line * u * 0.6 * (1 - k / (n + 1)), 1 - 0.1 * k * u)
            if role == "echo" and lit:
                for k in (2, 1):
                    u = ss(0.1, 0.6, d)
                    x = self.paste(x, self.word_sp(e, j), cx - 26 * k * u, cy - 16 * k * u, a_line * 0.28 / k * (1 - ss(0.8, 1.6, d)))
            if role == "strike" and lit:                                 # struck out, then forgotten
                al *= 1 - 0.85 * ss(0.75, 1.4, d)
            if role in ("drain", "numb") and lit:                                  # conditioned: the colour drains out to grey
                k = ss(0.35, 0.95, d)
                if k > 0:
                    x = self.paste(x, self.word_sp(e, j, True, "g"), cx, cy, a_line * k, sc)
                    al *= 1 - k
            if role == "stamp":                                          # their own rules: stamped down into place
                if d < -0.08:
                    al = 0
                elif d < 0.1:
                    sc *= 1 + 0.9 * (1 - ss(-0.08, 0.1, d))
            if role == "dropout" and d > 0.55:                           # the word drops out of the line
                u = d - 0.55; cy += 1400 * u * u; rot = -25 * min(1.0, u * 2.2); al *= 1 - ss(0.25, 0.55, u)
            if role == "flicker" and lit:                                # not healing: a bad contact
                fr = int(d * 30)
                if fr % 7 in (2, 5) or (fr % 11 == 8):
                    lit = False
            if role in ("crack1", "crack2", "crack3") and lit:
                crack = 1 if role == "crack1" else 2; hot = round(0.5 + 0.5 * (0.5 + 0.5 * math.sin(2 * math.pi * 1.4 * d)), 1)
            if role == "scream" and lit and d < 0.9:
                cx += 8 * math.sin(2 * math.pi * 13 * d) * (1 - d / 0.9)
            if role in ("hop1", "hop2", "derail") and lit:
                cx, cy, rot, al = self.hop(role, d, cx, cy, al, w)
            if al <= 0:
                continue
            if crack:                                                    # the two halves of the fractured word
                spread = (6 if crack == 1 else 12) * ss(0, 0.3, d)
                if crack == 2 and d < 1.2:
                    spread += 4 * abs(math.sin(2 * math.pi * 9 * d)) * (1 - d / 1.2)
                for hf, sgn in ((0, -1), (1, 1)):
                    x = self.paste(x, self.word_sp(e, j, True, None, crack, hot, hf), cx + sgn * spread, cy + (sgn * spread * 0.3), a_line * al, sc)
                continue
            if not lit:
                x = self.paste(x, self.word_sp(e, j, False), cx, cy, a_line * al * (0.85 if d < 0 else 0.6), sc, rot)
            else:
                x = self.paste(x, self.word_sp(e, j, True, cls), cx, cy, a_line * al, sc, rot)
            if role == "strike" and d > 0.2:                             # a red bar struck across the word
                u = ss(0.2, 0.42, d)
                bar = self.spr(("bar", int(w["tw"])), lambda: self.bar_img(w["tw"]))
                x = self.paste(x, bar, cx - w["tw"] * 0.5 * (1 - u), cy + 4, a_line * al * u, 1.0)
        return x

    def bar_img(self, tw):
        s = SS; im = Image.new("RGBA", (int((tw + 60) * s), int(60 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        y = 30 * s; d.polygon([(14 * s, y - 2 * s), ((tw + 46) * s, y - 11 * s), ((tw + 48) * s, y + 3 * s), (12 * s, y + 11 * s)], fill=(10, 4, 4, 200))
        d.polygon([(16 * s, y - 5 * s), ((tw + 44) * s, y - 13 * s), ((tw + 45) * s, y - 1 * s), (15 * s, y + 7 * s)], fill=(222, 34, 30, 255))
        return im

    # ---------- the hook's track and the rails word jumping it
    def rail_y(self, e, P):
        return max(P[j][1] for j in range(len(e["words"]))) + 12

    def hop(self, role, d, cx, cy, al, w):
        rot = 0.0
        if role == "hop1":                                            # a small hop, lands back on the rail
            u = min(1.0, d / 0.42); cy -= 46 * 4 * u * (1 - u); rot = -4 * math.sin(math.pi * u)
        elif role == "hop2":                                          # higher, and it lands crooked
            u = min(1.0, d / 0.5); cy -= 92 * 4 * u * (1 - u); rot = -9 * math.sin(math.pi * u) + 6 * ss(0.35, 0.5, d)
            cy += 7 * ss(0.4, 0.5, d)
        else:                                                         # chorus 2: it comes right off the track and tumbles away
            if d < 0.18:
                cy -= 70 * math.sin(math.pi / 2 * d / 0.18); rot = -8 * d / 0.18
            else:
                u = d - 0.18; cy += -70 + 1100 * u * u + 120 * u; cx += 260 * u; rot = -8 + 120 * u; al *= 1 - ss(0.5, 0.9, u)
        return cx, cy, rot, al

    def track(self, x, e, t, P, box, a):
        x0, y0, bw, bh = box; ry = self.rail_y(e, P); L = int(bw + 40); cx = x0 + bw / 2
        grow = ss(e["on"], e["on"] + 0.3, t)                          # the track is laid from the left
        if grow <= 0:
            return x
        broken = None
        for j, w in enumerate(e["words"]):
            if w["role"] == "derail" and t >= w["t0"]:
                broken = P[j][0]
        ph = int(((t * 2 / BEAT) % 1.0) * 12)                         # sleepers stream past at eighth notes
        sl = self.spr(("sleepers", L, ph), lambda: self.sleeper_img(L, ph))
        x = self.paste(x, sl, cx, ry + 21, a * grow)
        gf = None if broken is None else round((broken - (cx - L / 2)) / L, 3)    # chorus 2: a gap where the word left the rail
        rl = self.spr(("rail", L, gf), lambda: self.rail_img(L, gf))
        x = self.paste(x, rl, cx, ry + 6, a * grow)
        return x

    def rail_img(self, L, gap=None):
        s = SS; h = 40; im = Image.new("RGBA", (int(L * s), int(h * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        top = 8 * s
        m = Image.new("L", im.size, 0); dm = ImageDraw.Draw(m)
        dm.rectangle([0, top, L * s, top + 11 * s], fill=255)                   # rail head
        dm.rectangle([0, top + 11 * s, L * s, top + 17 * s], fill=170)          # web (in shadow)
        dm.rectangle([0, top + 17 * s, L * s, top + 22 * s], fill=255)          # foot
        seat = Image.new("RGBA", im.size, (4, 6, 12, 0)); seat.putalpha(m.filter(ImageFilter.GaussianBlur(5 * s)).point(lambda v: min(255, int(v * 1.3))))
        im.alpha_composite(seat)
        col = np.zeros((im.size[1], 3), np.float32)
        for y in range(im.size[1]):
            yy = y / s - 8
            if yy < 11:
                col[y] = np.array((255, 255, 255)) * (1 - yy / 11) + np.array((120, 130, 150)) * (yy / 11)
            elif yy < 17:
                col[y] = (52, 56, 66)
            else:
                col[y] = (150, 158, 176)
        arr = np.concatenate([np.repeat(col[:, None, :], im.size[0], 1), np.asarray(m, np.float32)[..., None]], 2)
        im.alpha_composite(Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA"))
        fade = np.minimum(1, np.minimum(np.arange(im.size[0]), im.size[0] - 1 - np.arange(im.size[0])) / (110 * s))
        if gap is not None:
            xs = np.arange(im.size[0]) / s; fade = fade * ((xs < gap * L - 40) | (xs > gap * L + 40))
        im.putalpha(Image.fromarray((np.asarray(im.getchannel("A"), np.float32) * fade[None, :]).astype(np.uint8)))
        return im

    def sleeper_img(self, L, ph):
        s = SS; h = 36; sp = 92; im = Image.new("RGBA", (int(L * s), int(h * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        off = -ph / 12 * sp
        x = off - sp
        while x < L + sp:
            d.rectangle([(x) * s, 4 * s, (x + 50) * s, 30 * s], fill=(16, 13, 12, 230))
            d.rectangle([(x + 3) * s, 6 * s, (x + 47) * s, 27 * s], fill=(84, 70, 60, 255))
            d.rectangle([(x + 8) * s, 2 * s, (x + 42) * s, 8 * s], fill=(120, 126, 138, 255))    # tie plate
            x += sp
        fade = np.minimum(1, np.minimum(np.arange(im.size[0]), im.size[0] - 1 - np.arange(im.size[0])) / (140 * s))
        im.putalpha(Image.fromarray((np.asarray(im.getchannel("A"), np.float32) * fade[None, :]).astype(np.uint8)))
        return im

    # ---------- the derailment after the solo
    def derail(self, x, t):
        if not hasattr(self, "dbox"):
            L = 1150; pos = self.pm.free_box(DERAIL_ON, DERAIL_OFF, int(L * 1.35) + 40, 240, prefer=(W * 0.5, H * 0.3), margin=MARGIN)
            self.dbox = (pos[0] + (int(L * 1.35) + 40) / 2, pos[1] + 120) if pos else (W / 2, 330); self.dL = L
        cx, cy = self.dbox; L = self.dL
        a = ss(DERAIL_ON, DERAIL_ON + 0.25, t) * (1 - ss(DERAIL_OFF - 0.35, DERAIL_OFF, t))
        d = t - DERAIL_T
        if d < 0:                                                     # one bar of track racing past
            ph = int(((t * 2 / BEAT) % 1.0) * 12)
            x = self.paste(x, self.spr(("sleepers", L, ph), lambda: self.sleeper_img(L, ph)), cx, cy + 21, a, 1.35)
            x = self.paste(x, self.spr(("rail", L, False), lambda: self.rail_img(L)), cx, cy, a, 1.35)
            return x
        # at the hit the rail snaps and both halves kick up into a buckle; sleepers jolt and stop
        u = ss(0, 0.16, d); ang = 9 * u + 2.5 * math.sin(2 * math.pi * 5 * d) * math.exp(-4 * d)
        x = self.paste(x, self.spr(("sleepers", L, 0), lambda: self.sleeper_img(L, 0)), cx, cy + 21 + 6 * math.sin(min(d, 0.3) / 0.3 * math.pi), a, 1.35)
        hl = int(L / 2 - 10); half = self.spr(("railhalf", hl), lambda: self.rail_img(hl))
        lift = math.sin(math.radians(ang)) * hl * 1.35 / 2
        x = self.paste(x, half, cx - hl * 1.35 / 2 - 18 * u, cy - lift, a, 1.35, ang)
        x = self.paste(x, half, cx + hl * 1.35 / 2 + 18 * u, cy - lift, a, 1.35, -ang)
        return x

    # ---------- sparks: steel on steel
    def spark_events(self):
        E = []
        for e in self.lines:
            for j, w in enumerate(e["words"]):
                if w["role"] in ("hop1", "hop2", "derail"):
                    tt = w["t0"] + {"hop1": 0.42, "hop2": 0.5, "derail": 0.02}[w["role"]]
                    n = {"hop1": 22, "hop2": 34, "derail": 46}[w["role"]]
                    E.append((tt, e, j, n, 1.0 if w["role"] != "hop1" else 0.8))
        self.derail_sparks = (DERAIL_T, 90)
        r = random.Random(20); out = []
        for tt, e, j, n, k in E:
            ps = [(r.choice((-1, 1)) * r.uniform(0.3, 1) * 760 * k, -r.uniform(200, 820) * k, r.uniform(0.4, 0.9), r.uniform(0.7, 1.4), r.choice((0.1, 0.9))) for _ in range(n)]
            out.append((tt, ("w", e, j), ps))
        ps = [(r.uniform(-1, 1) * 1000, -r.uniform(150, 800), r.uniform(0.5, 1.1), r.uniform(0.9, 1.6), 0.5) for _ in range(70)]
        out.append((DERAIL_T, ("d",), ps))
        return out

    def spark_sp(self, ang_q, size_q):
        def mk():
            s = SS; L = 38 + 12 * size_q; im = Image.new("RGBA", (int(L * 2.2 * s), int(L * 2.2 * s)), (0, 0, 0, 0))
            c = im.size[0] / 2; a = math.radians(ang_q * 15); dx, dy = math.cos(a) * L * s / 2, math.sin(a) * L * s / 2
            g = Image.new("L", im.size, 0); ImageDraw.Draw(g).line([(c - dx, c - dy), (c + dx, c + dy)], fill=255, width=int(8 * s))
            glow = Image.new("RGBA", im.size, (255, 120, 20, 0)); glow.putalpha(g.filter(ImageFilter.GaussianBlur(5 * s)).point(lambda v: min(255, int(v * 1.6))))
            im.alpha_composite(glow)
            core = Image.new("L", im.size, 0); ImageDraw.Draw(core).line([(c - dx * 0.8, c - dy * 0.8), (c + dx, c + dy)], fill=255, width=int(3 * s))
            cc = Image.new("RGBA", im.size, (255, 246, 210, 0)); cc.putalpha(core); im.alpha_composite(cc)
            return im
        return self.spr(("spark", ang_q, size_q), mk)

    def draw_sparks(self, x, t):
        for tt, src, ps in self.sparks:
            d = t - tt
            if d < 0 or d > 1.3:
                continue
            if src[0] == "w":
                e, j = src[1], src[2]; P, box = self.where(e, t)
                if not (e["on"] <= t < e["off"] + 0.25):
                    continue
                ox, oy = P[j][0] - e["words"][j]["tw"] * 0.5, self.rail_y(e, P) + 4; tw = e["words"][j]["tw"]
            else:
                if not hasattr(self, "dbox"):
                    continue
                ox, oy = self.dbox; tw = 0
            for vx, vy, life, sz, fx in ps:
                if d > life:
                    continue
                px, py = ox + fx * tw + vx * d, oy + vy * d + 1500 * d * d
                if not (40 <= px <= W - 40 and 40 <= py <= H - 40):
                    continue
                svx, svy = vx, vy + 3000 * d
                aq = int(round(math.degrees(math.atan2(svy, svx)) / 15)) % 12
                x = self.paste(x, self.spark_sp(aq, int(sz * 2)), px, py, (1 - d / life) ** 0.7)
        return x


def cut_and_glow(img, m, line, hot):
    """Cut one crack line through the word image and glow its edges hot."""
    cut = Image.new("L", m.size, 0); ImageDraw.Draw(cut).line(line, fill=255, width=int(9 * SS), joint="curve")
    al = np.asarray(img.getchannel("A"), np.float32); inside = np.asarray(m, np.float32) / 255
    al = al * (1 - np.asarray(cut, np.float32) / 255 * inside)
    img.putalpha(Image.fromarray(al.clip(0, 255).astype(np.uint8)))
    if hot > 0:
        g = Image.new("L", m.size, 0); ImageDraw.Draw(g).line(line, fill=255, width=int(7 * SS))
        gg = np.asarray(g.filter(ImageFilter.GaussianBlur(4 * SS)), np.float32) * 3.0 * hot
        gg = np.minimum(gg, np.asarray(m.filter(ImageFilter.MaxFilter(11)), np.float32))
        hl = Image.new("RGBA", m.size, HOT + (0,)); hl.putalpha(Image.fromarray(gg.clip(0, 255).astype(np.uint8))); img.alpha_composite(hl)
    return img
