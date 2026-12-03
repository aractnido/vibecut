"""13 Separate Ways (Worlds Apart): "Departures" (own layer, 2026-12-01, replaces the night-drive road signs).
The words are built from split-flap tiles, the clattering departure board of an airport or a station. Why: a band named
for a journey wrote this on tour (melody backstage, lyrics the next afternoon) about love lost to the road; the song is
a goodbye at a departure, said with grace. And the song itself departed and came back: 1983, then a new generation
found it in 2022, and tonight it is played at the venue. The flaps rattle on their own like the synth eighths of the riff.
Drawn / animated:
  1. split-flap lettering: every word flips in letter by letter on its sung time, cycling through letters first;
  2. the board housing with a status lamp (steady lime = on time, blinking = boarding);
  3. intro: a 4-digit board rolls the year forward 1983 -> 2022 -> 2026 (the song's two lives, then tonight);
  4. row 4: the time column flips one hour on every beat (sleepless: the night passes in seconds);
  5. row 12: the board splits in two halves that slide apart on the second word;
  6. row 36: the date column shows the show's date (the one night is this night);
  7. row 41: the lamp blinks on the beat, then every tile flips back to blank: the board clears, departed.
Words: only "confirmed" rows of metadata/timing/13.json that sit in a sung section (checked against the lead-voice
stem): rows 4, 5, 12, 31, 36, 41. Rows 25 and 43 are confirmed but the lead stem is silent there (guitar break, solo);
row 10's five word times are squeezed into 0.8 s of a 2 s phrase: not shown. Some words of rows 5 and 41 are left out.
Lyric text is never written in this file: rows and word indices only.
API: L = Layer("13"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda)."""
import json, math, sys, random
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = r"$VIBECUT_SHOW_ROOT"
sys.path[:0] = [R + r"\setup"]
import people_map as PM

dev = "cuda"
FONT = R + r"\fonts\13\Overpass-Bold.ttf"
W, H = 2560, 1440
SS = 3                                        # supersampling of the PIL drawing
FS, TW, TH = 60, 46, 72                       # flap font size, tile width, tile height at scale 1 (cap height ~43 px)
GAPX, ROWGAP, PAD, LAMPW = 4, 8, 16, 30
FD = 0.055                                    # one flap falls in 55 ms
CREAM, AMBER = (238, 232, 212), (255, 176, 66)
VENUE = (134, 188, 77)                         # the venue's own green
ALPH = "ABCDEFGHIJKLMNOPRSTUVWY0123456789"


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def to_t(img):
    """PIL RGBA at SS -> premultiplied (rgb, a) cuda tensors at 1x."""
    img = img.resize((img.width // SS, img.height // SS), Image.LANCZOS)
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3] * a[3:4], a[3:4]


def font(px):
    return ImageFont.truetype(FONT, max(8, int(round(px * SS))))


class Board:
    def __init__(self, name, t_in, t_out, ncols, nrows, lamp="on"):
        self.name, self.t_in, self.t_out, self.ncols, self.nrows, self.lamp = name, t_in, t_out, ncols, nrows, lamp
        self.cells = {}                          # (col, row) -> dict(land=[(T, ch)], col=colour, g=group)
        self.split = None                        # (split col, time) for the dividing board
        self.clear_t = None; self.blink = None; self.place = []   # place: list of (a, b, x0, y0, S)

    def cell(self, c, r, colour=CREAM, g=0):
        k = (c, r)
        if k not in self.cells:
            self.cells[k] = dict(land=[], col=colour, g=g)
        return self.cells[k]


class Layer:
    def __init__(self, song="13"):
        self.dyn = json.load(open(R + rf"\metadata\dynamics\{song}.json", encoding="utf-8"))
        self.beats = np.array(self.dyn["beats"]); self.bars = np.array(self.dyn["bars"])
        self.pm = PM.load(song); self.cuts = list(self.pm.cuts) + [1e9]
        self.pt = np.array([f["t"] for f in self.pm.d["frames"]])
        tim = json.load(open(R + rf"\metadata\timing\{song}.json", encoding="utf-8"))
        self.rows = {}
        for r in tim["lines"]:
            if r["status"] == "confirmed":
                self.rows[r["row"]] = [("".join(ch for ch in w["w"] if ch.isalnum() or ch == "'").upper(), float(w["start"])) for w in r["words"]]
        self.rng = random.Random(1983)
        self.cache = {}; self.matte_t = None; self.matte = None
        self.boards = []; self.build()
        for b in self.boards:
            self.place(b)

    # ---------------------------------------------------------------- timing helpers
    def shot(self, t):
        i = int(np.searchsorted(self.cuts, t + 1e-3)) - 1
        return self.cuts[max(i, 0)], self.cuts[i + 1]

    def land_word(self, b, row, col0, r, widx, colour=CREAM, g=0, lead=0.03):
        """The words widx of a timing row flip in on row r of board b from column col0; returns the next free column."""
        c = col0
        for k, j in enumerate(widx):
            txt, t0 = self.rows[row][j]
            for i, ch in enumerate(txt):
                T = t0 + lead + 0.022 * i; n = 2 + self.rng.randrange(3)
                cl = b.cell(c, r, colour, g)
                for s in range(n, 0, -1):
                    cl["land"].append((T - s * FD, self.rng.choice(ALPH)))
                cl["land"].append((T, ch)); c += 1
            if k < len(widx) - 1:
                b.cell(c, r, colour, g); c += 1          # the blank flap between two words
        return c

    def land_text(self, b, c0, r, text, T, colour=AMBER, roll=False, cycle=None, g=0):
        """Non-lyric board text (a year, a time, a date) lands at T. roll: digits step through 0-9 like a real counter."""
        for i, ch in enumerate(text):
            cl = b.cell(c0 + i, r, colour, g); cur = cl["land"][-1][1] if cl["land"] else " "
            if roll and cur.isdigit() and ch.isdigit():
                steps = (int(ch) - int(cur)) % 10
                for s in range(1, steps + 1):
                    cl["land"].append((T + 0.02 * i - (steps - s) * FD * 1.1, str((int(cur) + s) % 10)))
            elif ch != cur:
                n = 0 if cycle is None else cycle
                for s in range(n, 0, -1):
                    cl["land"].append((T + 0.02 * i - s * FD, self.rng.choice("0123456789")))
                cl["land"].append((T + 0.02 * i, ch))

    # ---------------------------------------------------------------- the boards
    def build(self):
        B = self.boards; bt = self.beats
        # intro: the year rolls forward on the bars where the drums come in: the song's first life, its second, tonight
        b = Board("years", 14.05, 23.12, 4, 1, lamp="on")
        self.land_text(b, 0, 0, "1983", 14.42, cycle=3)
        self.land_text(b, 0, 0, "2022", 18.25, roll=True)
        self.land_text(b, 0, 0, "2026", 21.75, roll=True)
        B.append(b)
        # row 4: the time column turns one hour on every beat while the line is sung
        b = Board("sleep", 48.05, 50.47, 15, 2)
        self.land_text(b, 0, 0, "23:00", 48.15, cycle=2)
        hrs = ["00", "01", "02", "03", "04", "05", "06"]
        for k, tb in enumerate([x for x in bt if 48.55 < x < 50.3]):
            self.land_text(b, 0, 0, hrs[k], float(tb))
        self.land_word(b, 4, 6, 0, [0]); self.land_word(b, 4, 6, 1, [1])
        B.append(b)
        # row 5: two lines of the board, the middle word of the second half left out
        b = Board("reach", 51.9, 55.9, 16, 2)
        self.land_word(b, 5, 0, 0, [0, 1]); self.land_word(b, 5, 0, 1, [3, 4, 5])
        B.append(b)
        # row 12: one line on two half-boards; on the second word they slide apart
        b = Board("divide", 74.62, 76.26, 12, 1)
        self.land_word(b, 12, 0, 0, [0], g=0); self.land_word(b, 12, 5, 0, [1], g=1)
        b.cell(4, 0, CREAM, 0); b.split = (4.5, self.rows[12][1][1] + 0.05)
        B.append(b)
        # row 31
        b = Board("alone", 158.42, 160.86, 12, 2)
        self.land_word(b, 31, 0, 0, [0, 1]); self.land_word(b, 31, 0, 1, [2, 3])
        B.append(b)
        # row 36: the date column is the show's night
        b = Board("night", 176.5, 179.18, 15, 2)
        self.land_text(b, 0, 0, "10/10", 176.6, cycle=2)
        self.land_word(b, 36, 6, 0, [0, 1]); self.land_word(b, 36, 0, 1, [2, 3, 4])
        B.append(b)
        # row 41: boarding (the lamp blinks), the two key halves of the line, then the board clears: departed
        b = Board("depart", 194.5, 199.42, 13, 2, lamp="blink")
        self.land_word(b, 41, 0, 0, [1, 2]); self.land_word(b, 41, 0, 1, [6, 7])
        b.clear_t = 198.72
        for (c, r), cl in b.cells.items():
            T = b.clear_t + 0.03 * c + 0.06 * r
            if cl["land"]:
                cl["land"].append((T - FD, self.rng.choice(ALPH))); cl["land"].append((T, " "))
        B.append(b)
        for b in B:
            for cl in b.cells.values():
                cl["land"].sort()

    # ---------------------------------------------------------------- geometry
    def dims(self, b, S):
        tw, th = int(round(TW * S)), int(round(TH * S)) // 2 * 2
        px, py = tw + max(2, int(round(GAPX * S))), th + int(round(ROWGAP * S))
        pad, lw = int(round(PAD * S)), int(round(LAMPW * S))
        w = lw + 2 * pad + b.ncols * px - (px - tw); h = 2 * pad + b.nrows * py - (py - th)
        return tw, th, px, py, pad, lw, w, h

    def place(self, b):
        """One box for the whole board if the shots allow it (the board stays put across a cut like a real board);
        otherwise one box per shot."""
        def find(a, z):
            for avoid, S in (("people", 1.0), ("people", 0.9), ("heads", 1.0), ("heads", 0.9), ("heads", 0.8), ("heads", 0.7)):
                w, h = self.dims(b, S)[6:8]
                fb = self.pm.free_box(a, z, w + 40, h + 40, prefer=(W / 2, H * 0.30), avoid=avoid, margin=44, step=20)
                if fb:
                    return int(fb[0] + 20), int(fb[1] + 20), S
            return None
        if b.name in WHOLE:
            b.place = [(b.t_in, b.t_out) + WHOLE[b.name]]; return
        f = find(b.t_in + 0.02, b.t_out - 0.02)
        if f and b.name not in SPLIT_PLACE:
            b.place = [(b.t_in, b.t_out) + f]; return
        a = b.t_in
        for c in self.cuts:
            if c <= a + 0.01:
                continue
            z = min(c, b.t_out); f = find(a + 0.02, z - 0.02)
            if f:
                b.place.append((a, z) + f)
            a = z
            if z >= b.t_out:
                break
        if b.name in POS:
            b.place = [(a_, z_) + POS[b.name][i] if i < len(POS[b.name]) and POS[b.name][i] else (a_, z_, x_, y_, s_)
                       for i, (a_, z_, x_, y_, s_) in enumerate(b.place)]

    # ---------------------------------------------------------------- sprites
    def spr(self, key, fn):
        if key not in self.cache:
            self.cache[key] = to_t(fn())
        return self.cache[key]

    def tile(self, ch, colour, tw, th):
        """One flap tile (a split card): returns (top half, bottom half) as premultiplied tensors."""
        key = ("tile", ch, colour, tw, th)
        if key not in self.cache:
            s = SS; w, h = tw * s, th * s; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], int(0.11 * w), fill=255)
            g = np.linspace(0, 1, h)[:, None, None]
            top, bot = np.array((40, 41, 46)), np.array((22, 23, 27))
            col = np.where(g < 0.5, top * (1 - g * 0.5) + bot * g * 0.5, bot * (1.15 - (g - 0.5) * 0.5))
            face = np.concatenate([col * np.ones((1, w, 1)), np.asarray(m, np.float32)[..., None]], 2).astype(np.uint8)
            im = Image.fromarray(face, "RGBA"); d = ImageDraw.Draw(im)
            if ch != " ":
                f = font(FS * th / TH); cap = f.getbbox("H", anchor="ls"); ch_h = cap[3] - cap[1]
                d.text((w / 2, h / 2 + ch_h / 2), ch, font=f, fill=colour + (255,), anchor="ms")
            d.rectangle([0, h / 2 - 1.2 * s, w, h / 2 + 1.2 * s], fill=(4, 4, 6, 255))                      # the split
            for x0 in (0, w - 2.2 * s):
                d.rectangle([x0, h / 2 - 5 * s, x0 + 2.2 * s, h / 2 + 5 * s], fill=(70, 72, 80, 255))        # hinge pins
            d.line([(0.11 * w, 1.2 * s), (w - 0.11 * w, 1.2 * s)], fill=(78, 80, 88, 255), width=max(1, int(1.2 * s)))   # top edge catch-light
            rgb, a = to_t(im); hh = th // 2
            self.cache[key] = ((rgb[:, :hh], a[:, :hh]), (rgb[:, hh:], a[:, hh:]))
        return self.cache[key]

    def housing(self, w, h, S):
        def mk():
            s = SS; m = int(26 * S); im = Image.new("RGBA", ((w + 2 * m) * s, (h + 2 * m) * s), (0, 0, 0, 0))
            sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).rounded_rectangle([m * s, (m + 6) * s, (m + w) * s, (m + h + 6) * s], int(12 * S * s), fill=150)
            shadow = Image.new("RGBA", im.size, (0, 0, 0, 0)); shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(12 * S * s))); im.alpha_composite(shadow)
            d = ImageDraw.Draw(im)
            d.rounded_rectangle([m * s, m * s, (m + w) * s, (m + h) * s], int(12 * S * s), fill=(9, 10, 13, 228), outline=(92, 96, 108, 255), width=max(1, int(2 * S * s)))
            d.rounded_rectangle([(m + 4 * S) * s, (m + 4 * S) * s, (m + w - 4 * S) * s, (m + h - 4 * S) * s], int(9 * S * s), outline=(30, 32, 38, 255), width=max(1, int(1.5 * S * s)))
            return im
        return self.spr(("housing", w, h, S), mk), int(26 * S)

    def lamp(self, on, S):
        def mk():
            s = SS; n = int(48 * S) * s; im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); r = 6.5 * S * s; c = n / 2
            if on:
                g = Image.new("L", (n, n), 0); ImageDraw.Draw(g).ellipse([c - r * 1.6, c - r * 1.6, c + r * 1.6, c + r * 1.6], fill=255)
                gl = Image.new("RGBA", (n, n), VENUE + (0,)); gl.putalpha(g.filter(ImageFilter.GaussianBlur(8 * S * s)).point(lambda v: int(v * 0.8))); im.alpha_composite(gl)
            d = ImageDraw.Draw(im)
            d.ellipse([c - r, c - r, c + r, c + r], fill=(VENUE if on else (34, 40, 30)) + (255,), outline=(16, 18, 20, 255), width=max(1, int(1.2 * S * s)))
            if on:
                d.ellipse([c - r * 0.45, c - r * 0.55, c + r * 0.05, c - r * 0.05], fill=(220, 245, 190, 255))
            return im
        return self.spr(("lamp", on, S), mk)

    # ---------------------------------------------------------------- compositing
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
        self.matte_t = key; return self.matte

    def blit(self, x, sp, x0, y0, k=1.0, M=None, sy=1.0, anchor="top", dark=1.0):
        """Premultiplied sprite with its top-left at (x0, y0); sy squashes it vertically against its top or bottom edge."""
        if k <= 0.004:
            return x
        rgb, a = sp
        if sy < 0.999:
            _, h, w = a.shape; nh = max(1, int(round(h * sy)))
            src = F.interpolate(torch.cat([rgb, a], 0)[None], size=(nh, w), mode="bilinear", align_corners=False, antialias=True)[0]
            if anchor == "bottom":
                y0 = y0 + h - nh
            rgb, a = src[:3], src[3:4]
        if dark != 1.0:
            rgb = rgb * dark
        _, h, w = a.shape
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        kk = k if M is None else M[:, ys:ye, xs:xe] * k
        sa = a[:, ys - y0:ye - y0, xs - x0:xe - x0] * kk; sr = rgb[:, ys - y0:ye - y0, xs - x0:xe - x0] * kk
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + sr
        return x

    def draw_tile(self, x, t, cl, X, Y, tw, th, A, M):
        land = cl["land"]; k = 0
        while k < len(land) and land[k][0] <= t:
            k += 1
        cur = land[k - 1][1] if k else " "
        (ct, cb) = self.tile(cur, cl["col"], tw, th); hh = th // 2
        if k < len(land) and land[k][0] - t < FD:
            nxt = land[k][1]; p = 1 - (land[k][0] - t) / FD
            (nt, nb) = self.tile(nxt, cl["col"], tw, th)
            x = self.blit(x, nt, X, Y, A, M); x = self.blit(x, cb, X, Y + hh, A, M)
            if p < 0.5:
                sy = math.cos(math.pi * p); x = self.blit(x, ct, X, Y, A, M, sy=sy, anchor="bottom", dark=0.55 + 0.45 * sy)
            else:
                sy = -math.cos(math.pi * p); x = self.blit(x, nb, X, Y + hh, A, M, sy=sy, anchor="top", dark=0.55 + 0.45 * sy)
            return x
        x = self.blit(x, ct, X, Y, A, M)
        return self.blit(x, cb, X, Y + hh, A, M)

    def draw_board(self, x, t, b, x0, y0, S, A, M):
        tw, th, px, py, pad, lw, w, h = self.dims(b, S)
        off = 0.0
        if b.split:
            sc, ts = b.split; u = ss(ts, ts + 0.32, t); off = 30 * S * (u + 0.35 * math.sin(math.pi * u) * (1 - u))
            xs = lw + pad + int(sc * px - (px - tw) / 2)                 # the seam between the two half-boards
            for gx, gw, sgn in ((0, xs, -1), (xs, w - xs, 1)):
                sp, m = self.housing(gw, h, S)
                x = self.blit(x, sp, int(x0 + gx + sgn * off) - m, y0 - m, A, M)
        else:
            sp, m = self.housing(w, h, S); x = self.blit(x, sp, x0 - m, y0 - m, A, M)
        on = b.lamp == "on"
        if b.lamp == "blink":
            bp = float(np.interp(t, self.beats, np.arange(len(self.beats))))
            on = (bp % 1.0) < 0.5 and (b.clear_t is None or t < b.clear_t)
        lsp = self.lamp(on, S); lh = lsp[1].shape[1]
        x = self.blit(x, lsp, int(x0 + pad + lw / 2 - off) - lh // 2 - int(4 * S), int(y0 + pad + th / 2) - lh // 2, A, M)
        for (c, r), cl in b.cells.items():
            dx = (-off if cl["g"] == 0 else off) if b.split else 0
            X = int(x0 + lw + pad + c * px + dx); Y = int(y0 + pad + r * py)
            x = self.draw_tile(x, t, cl, X, Y, tw, th, A, M)
        return x

    def apply(self, x, t):
        for b in self.boards:
            if not (b.t_in <= t < b.t_out):
                continue
            for a, z, x0, y0, S in b.place:
                if a <= t < z:
                    A = ss(b.t_in, b.t_in + 0.16, t) * (1 - ss(b.t_out - 0.2, b.t_out, t))
                    x = self.draw_board(x, t, b, x0, y0, S, A, None if b.name in MATTE_OFF else self.head_matte(t))
        return x


# boards that must be placed shot by shot, and manual boxes after looking at frames: name -> [per-shot (x0, y0, S) or None]
SPLIT_PLACE = set()
POS = {}
MATTE_OFF = {"reach"}                 # placed by hand; the map sees false heads on the blurred bands of the vertical shot
WHOLE = {"reach": (60, 66, 1.0),
         "depart": (1500, 244, 1.0)}       # row 41: the map's box clipped the band's sign on the curtain in the 197.7 shot           # row 5 spans a cut into a vertical shot: the upper left is free in both
