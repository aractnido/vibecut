"""16 Don't Cry: "Searchlight" (own layer, 2026-12-01, second version: the candle, match, moth and room lighting of the
first version were rejected by the band leader as unrelated to the band or the video, and are gone).
What is drawn now comes from the song's own video and words (research.md / music_video.md, "Borrow as an idea": searchlight
beams over the type, falling snow; palette "night blue and searchlight white with one warm rose-red accent"):
  searchlight  every row that is shown is found by one searchlight beam that comes down from above the frame, swings onto
               the words and rests on them, swaying a little, as a pool of cold light. It only crosses the empty space
               above the words (checked on frames), never a person.
  snow         snow falls through the beam and is only visible where the beam lights it.
  the tear     on the title rows the apostrophe of the first word is a blue tear drop. Chorus 1: it trembles and holds.
               From chorus 2 on it lets go and falls. On the last title row shown, the crying word itself runs down.
  small acts   row 3: the hung word sinks and is lifted again. Rows 0 and 15: the soft words come out of a blur.
               Row 17: the kissing word is the one rose-red word and pops. Row 35: the last word is the one warm,
               dawn-coloured word and the beam warms with it.
Words: rows of metadata/timing/16.json that are "confirmed" AND were checked against the bar grid, the vocal stem and
the concert transcript (see metadata/specs/16-own.md). Key words are set about 100 px tall, the small words about
60 px. Lyric text is never written in this file: rows and word indexes.
API: L = Layer("16"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440
KEY, SMALL = 150, 92                      # font sizes: key words (about 100 px tall), small words (about 60 px)
CLS = {  # top, bottom, glow
    "white": ((255, 255, 255), (208, 224, 250), (110, 160, 255)),
    "tear": ((238, 247, 255), (120, 172, 244), (60, 125, 255)),
    "rose": ((255, 206, 196), (232, 62, 84), (255, 50, 70)),
    "dawn": ((255, 253, 240), (255, 216, 140), (255, 190, 110)),
}
# rows shown. pos = (x, baseline y of the first line); lines = word indexes per line; key = the big words.
# on / off: when the row may be on screen (inside ONE shot). Positions checked on frames. beam = which side the
# searchlight comes from (-1 left, +1 right of the words).
ROWS = {
    0: dict(on=24.03, off=27.6, pos=(2150, 400), lines=[[0, 1], [2, 3]], key=[3], soft=[3], beam=-1),
    3: dict(off=35.5, pos=(580, 300), lines=[[0, 1], [2, 3], [4, 5]], key=[3, 5], droop=3, beam=1),
    9: dict(on=54.78, off=58.4, pos=(560, 330), lines=[[0, 1], [2, 3]], key=[0, 2], cls={2: "tear"}, tear="hold", t_cry=55.07, beam=1),
    14: dict(on=77.67, off=81.3, pos=(2100, 520), lines=[[0, 1, 2], [3, 4]], key=[1, 3], cls={3: "tear"}, tear="hold", beam=1),
    15: dict(off=88.6, pos=(2130, 400), lines=[[0, 1], [2, 3]], key=[3], whole=True, soft=[0, 1, 2, 3], beam=-1),
    17: dict(off=96.7, pos=(580, 300), lines=[[0, 1], [2, 3], [4, 5]], key=[3], cls={3: "rose"}, pop=3, beam=1),
    21: dict(on=108.51, off=112.2, pos=(1950, 250), lines=[[0, 1, 2], [3, 4, 5]], key=[3], beam=-1),
    24: dict(on=118.15, off=121.9, pos=(2120, 400), lines=[[0, 1, 2], [3, 4]], key=[1, 3], whole=True, cls={3: "tear"}, tear="fall", t_cry=118.45, drop=330, beam=-1),
    26: dict(off=135.4, pos=(2010, 520), lines=[[0, 1], [2, 3]], key=[0, 2], cls={2: "tear"}, tear="fall", drop=520, beam=1),
    35: dict(off=205.19, fade=0.2, pos=(2125, 400), lines=[[0, 1, 2], [3]], key=[3], cls={3: "dawn"}, warm=3, beam=-1),
    37: dict(off=212.9, fade=0.3, pos=(480, 300), lines=[[0, 1, 2], [3]], key=[1, 3], cls={3: "tear"}, tear="fall", drop=330, beam=-1),
    42: dict(off=239.85, pos=(960, 290), lines=[[0, 1], [2, 3]], key=[0, 3], cls={3: "tear"}, tear="fall", drop=200, beam=1),
    45: dict(on=249.61, off=251.48, pos=(2080, 340), lines=[[0, 1, 2]], key=[0, 2], whole=True, cls={2: "tear"}, tear="fall", t_cry=249.81, drop=380, run=2, beam=-1),
}
TEAR_WORD = {14: 1, 24: 1, 37: 1}          # which word carries the tear (default: the first)


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def to_t(img):
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3].contiguous(), a[3:4].contiguous()


def paste_tl(x, rgb, a, x0, y0, op=1.0, ymax=None):
    h, w = a.shape[1:]; X0 = max(x0, 0); Y0 = max(y0, 0); X1 = min(x0 + w, W); Y1 = min(y0 + h, H if ymax is None else min(H, ymax))
    if X1 <= X0 or Y1 <= Y0 or op <= 0:
        return
    aa = a[:, Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * op; reg = x[:, Y0:Y1, X0:X1]
    reg += (rgb[:, Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] - reg) * aa


def paste(x, spr, cx, cy, op=1.0, scale=1.0):
    rgb, a = spr
    if abs(scale - 1.0) > 1e-3:
        hh, ww = max(1, int(round(a.shape[1] * scale))), max(1, int(round(a.shape[2] * scale)))
        rgb = F.interpolate(rgb[None], (hh, ww), mode="bilinear", align_corners=False)[0]; a = F.interpolate(a[None], (hh, ww), mode="bilinear", align_corners=False)[0]
    paste_tl(x, rgb, a, int(round(cx - a.shape[2] / 2)), int(round(cy - a.shape[1] / 2)), op)


def draw_tear(size):
    th, tw = size * 0.40, size * 0.24; r = tw / 2; pad = int(size * 0.3); s = 4
    w, h = int(tw + 2 * pad), int(th + 2 * pad); m = Image.new("L", (w * s, h * s), 0); d = ImageDraw.Draw(m); cx, top = w / 2, pad
    cy = top + th - r; d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=255)
    d.polygon([((cx + r * 0.25) * s, top * s), ((cx - r * 0.97) * s, (cy - r * 0.2) * s), ((cx + r * 0.97) * s, (cy - r * 0.2) * s)], fill=255)
    m = m.resize((w, h), Image.LANCZOS); c0, c1, g = (246, 251, 255), (120, 172, 244), (70, 135, 255)
    col = np.linspace(0, 1, h)[:, None, None] * (np.array(c1) - np.array(c0)) + np.array(c0)
    fill = Image.fromarray(np.concatenate([np.repeat(col, w, 1), np.asarray(m, np.float32)[..., None]], 2).astype(np.uint8), "RGBA")
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (4, 6, 14, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.05)).point(lambda v: min(255, int(v * 1.5)))); out.alpha_composite(sh)
    gl = Image.new("RGBA", (w, h), g + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.09)).point(lambda v: min(255, int(v * 1.1)))); out.alpha_composite(gl)
    out.alpha_composite(fill); d = ImageDraw.Draw(out); d.ellipse([cx - r * 0.55, cy - r * 0.35, cx - r * 0.1, cy + r * 0.25], fill=(255, 255, 255, 235))
    return to_t(out)


def word_img(font, text, size, cls, apos=False, blur=0.0):
    """one word as RGBA (dark seat, cool glow, gradient fill). apos: drawn without its apostrophe (the tear sits there).
    Returns sprite, core mask (L image), pad, ascent, and the apostrophe's centre x (from the word's left)."""
    c0, c1, g = CLS[cls]; pad = int(size * 0.55); asc = int(size * 0.98); wl = font.getlength(text)
    w, h = int(wl + 2 * pad), int(size * 1.45 + 2 * pad); m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m); ax = None
    if apos and "'" in text:
        i = text.index("'"); a, b = text[:i], text[i + 1:]; xa = font.getlength(a); xb = font.getlength(text[:i + 1])
        d.text((pad, pad + asc), a, font=font, fill=255, anchor="ls"); d.text((pad + xb, pad + asc), b, font=font, fill=255, anchor="ls"); ax = (xa + xb) / 2
    else:
        d.text((pad, pad + asc), text, font=font, fill=255, anchor="ls")
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (2, 3, 8, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.085)).point(lambda v: min(255, int(v * 2.0)))); out.alpha_composite(sh)
    for rad, al in ((size * 0.20, 0.34), (size * 0.06, 0.5)):
        gl = Image.new("RGBA", (w, h), g + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(rad)).point(lambda v, al=al: min(255, int(v * al * 1.5)))); out.alpha_composite(gl)
    y0, y1 = pad + asc - size * 0.72, pad + asc + size * 0.22
    gy = np.clip((np.arange(h) - y0) / (y1 - y0), 0, 1)[:, None, None]; col = gy * (np.array(c1) - np.array(c0)) + np.array(c0)
    out.alpha_composite(Image.fromarray(np.concatenate([np.repeat(col, w, 1), np.asarray(m, np.float32)[..., None]], 2).astype(np.uint8), "RGBA"))
    return to_t(out), m, pad, asc, ax


def flake(r):
    s = int(r * 2 + 5); yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); d = np.sqrt((xx - s / 2 + .5) ** 2 + (yy - s / 2 + .5) ** 2)
    a = np.clip((r - d) / 1.6 + 0.5, 0, 1)
    return torch.ones(3, s, s, device=dev), torch.from_numpy(a[None]).to(dev)


class Layer:
    def __init__(self, song="16"):
        self.T = {r["row"]: r for r in json.load(open(R + f"/metadata/timing/{song}.json", encoding="utf-8"))["lines"]}
        self.font_path = json.load(open(R + f"/metadata/specs/{song}-fx.json", encoding="utf-8"))["font"]
        self.tearcol = torch.tensor([132, 180, 240], device=dev).float().view(3, 1, 1) / 255
        self.cold = torch.tensor([0.80, 0.89, 1.0], device=dev).view(3, 1, 1); self.warmc = torch.tensor([1.0, 0.86, 0.62], device=dev).view(3, 1, 1)
        self.flakes = [flake(r) for r in (2.2, 3.0, 3.8)]
        self.build_rows()

    # ---------------------------------------------------------------- words
    def build_rows(self):
        self.rows = []; fonts = {s: ImageFont.truetype(self.font_path, s) for s in (KEY, SMALL)}
        for rn, c in ROWS.items():
            r = self.T[rn]
            if r["status"] != "confirmed":
                continue
            ws = r["words"]; on = c.get("on", r["start"] - 0.02); words = []; y = c["pos"][1]; tj = None
            if c.get("tear"):
                tj = TEAR_WORD.get(rn, c["lines"][0][0])
            for li, line in enumerate(c["lines"]):
                sz = [KEY if j in c["key"] else SMALL for j in line]; wl = [fonts[s].getlength(ws[j]["w"]) for j, s in zip(line, sz)]
                gap = fonts[SMALL].getlength(" ") * 1.25; tot = sum(wl) + gap * (len(line) - 1)
                if li:
                    y += max(sz) * 0.80 + 34                                   # line pitch from the tallest word of this line
                x = c["pos"][0] - tot / 2
                for j, wlen, size in zip(line, wl, sz):
                    txt = ws[j]["w"]; cls = c.get("cls", {}).get(j, "white"); is_t = (j == tj)
                    spr, mask, pad, asc, ax = word_img(fonts[size], txt, size, cls, apos=is_t)
                    wd = dict(j=j, spr=spr, x=int(x - pad), y=int(y - asc - pad), size=size, cx=x + wlen / 2, base=y, w=wlen,
                              t=max(on + 0.05 * len(words), ws[j]["start"]) if not c.get("whole") else on + 0.07 * len(words))
                    if j in c.get("soft", []):
                        wd["blur"] = word_img(fonts[size], txt, size, cls, blur=size * 0.09)[0]
                    if is_t:
                        wd["tear_xy"] = (x + ax + size * 0.02, y - size * 0.60)
                    if c.get("run") == j:
                        wd["mask"] = torch.from_numpy(np.asarray(mask, np.float32) / 255).to(dev)[None]
                        rng = np.random.RandomState(45); n = mask.size[0]; L = np.zeros(n); xs = np.arange(n); inkc = np.where(np.asarray(mask).max(0) > 128)[0]
                        for _ in range(9):
                            L = np.maximum(L, rng.uniform(0.35, 1.0) * np.exp(-((xs - rng.choice(inkc)) / rng.uniform(4, 8)) ** 2))
                        wd["runL"] = torch.from_numpy(L.astype(np.float32)).to(dev)[None, None, :]
                    words.append(wd); x += wlen + gap
            row = dict(n=rn, c=c, on=on, off=c["off"], words=words)
            row["bbox"] = (min(w["cx"] - w["w"] / 2 for w in words), min(w["base"] - w["size"] * 0.72 for w in words), max(w["cx"] + w["w"] / 2 for w in words), max(w["base"] + w["size"] * 0.25 for w in words))
            if tj is not None:
                tw = next(w for w in words if "tear_xy" in w); row["tear"] = draw_tear(tw["size"]); row["tear_xy"] = tw["tear_xy"]; row["tear_t"] = tw["t"]; row["tear_size"] = tw["size"]
                cj = next(j for j, v in c["cls"].items() if v == "tear"); row["t_cry"] = c.get("t_cry", next(w["t"] for w in words if w["j"] == cj))
            b = row["bbox"]; rng = np.random.RandomState(rn)                    # snow for this row's beam
            row["snow"] = [(rng.uniform(b[0] - 320, b[2] + 320), rng.uniform(0, 1), rng.uniform(110, 230), rng.uniform(0, 6.28), rng.randint(0, 3)) for _ in range(90)]
            self.rows.append(row)

    def draw_row(self, x, row, t):
        c = row["c"]; out = 1 - ss(row["off"] - c.get("fade", 0.45), row["off"], t)
        for w in row["words"]:
            size = w["size"]; p = ss(w["t"] - 0.03, w["t"] + (0.55 if "blur" in w else 0.2), t)
            if p <= 0:
                continue
            dy = (1 - p) * size * 0.06
            if c.get("droop") == w["j"]:                                      # sinks, and is lifted again
                nxt = min([q["t"] for q in row["words"] if q["t"] > w["t"]] or [w["t"] + 0.7])
                dy += size * 0.26 * ss(w["t"] + 0.05, w["t"] + 0.5, t) - size * 0.36 * ss(nxt + 0.25, nxt + 1.0, t) + size * 0.10 * ss(nxt + 1.0, nxt + 1.5, t)
            if "mask" in w and t > row["t_cry"] + 0.25:                       # the word runs
                self.run_word(x, w, ss(row["t_cry"] + 0.25, row["off"] - 0.1, t), out, size)
            if "blur" in w and p < 1:
                paste_tl(x, w["blur"][0], w["blur"][1], w["x"], int(w["y"] + dy), (1 - p) * min(1.0, p * 3) * out)
                paste_tl(x, w["spr"][0], w["spr"][1], w["x"], int(w["y"] + dy), p * p * out)
            elif c.get("pop") == w["j"] and t < w["t"] + 0.5:
                sc = 1 + 0.28 * (1 - ss(w["t"], w["t"] + 0.45, t)); a = w["spr"][1]
                paste(x, w["spr"], w["x"] + a.shape[2] / 2, w["y"] + a.shape[1] / 2 + dy, p * out, sc)
            else:
                paste_tl(x, w["spr"][0], w["spr"][1], w["x"], int(round(w["y"] + dy)), p * out)
        if "tear" in row:
            self.draw_tear(x, row, t, out)

    def run_word(self, x, w, p, out, size):
        m = w["mask"]; h, wd = m.shape[1:]; D = int(size * 1.5); ext = torch.zeros(1, h + D, wd, device=dev); ext[:, :h] = m; res = torch.zeros_like(ext)
        Lc = w["runL"] * D * p
        for d in range(3, int(D * p) + 1, 3):
            res[:, d:] = torch.maximum(res[:, d:], ext[:, :-d] * (Lc >= d) * (1 - 0.45 * d / Lc.clamp(min=1.0)))
        res = res * (1 - ext.clamp(0, 1))
        paste_tl(x, self.tearcol.expand(3, h + D, wd), res, w["x"], w["y"], 0.92 * out)

    def draw_tear(self, x, row, t, out):
        c = row["c"]; p = ss(row["tear_t"] - 0.03, row["tear_t"] + 0.25, t)
        if p <= 0:
            return
        tx, ty = row["tear_xy"]; tc = row["t_cry"]; size = row["tear_size"]; amp = 0.6 + 2.6 * ss(tc - 0.5, tc + 0.1, t) * (1 - 0.7 * ss(tc + 0.9, tc + 1.6, t))
        jx, jy = amp * math.sin(t * 41.0), amp * 0.6 * math.sin(t * 33.0 + 1.0); sc = 1.0; op = p * out
        if c["tear"] == "fall" and t > tc + 0.12:
            tau = t - tc - 0.12; D = c["drop"]; d = min(D, 0.5 * 1500 * tau * tau); k = d / D; sc = 1 + 0.35 * min(1.0, tau * 4); jx *= (1 - k)
            op *= 1 - ss(0.72, 1.0, k)
            if d > 6:                                                         # the wet line it leaves
                hh = int(d); a = (torch.linspace(0.0, 0.5, hh, device=dev) ** 1.5).view(1, hh, 1).expand(1, hh, 5) * (1 - ss(0.6, 1.0, k)) * out
                paste_tl(x, self.tearcol.expand(3, hh, 5), a, int(tx - 2), int(ty), 1.0)
            ty = ty + d
        elif c["tear"] == "fall":
            ty += size * 0.03 * ss(tc - 0.4, tc + 0.12, t)                     # it gathers before it goes
        paste(x, row["tear"], tx + jx, ty + jy, op, sc)

    # ---------------------------------------------------------------- the searchlight and the snow in it
    def beam_geo(self, row, t):
        """apex above the frame, the point the beam rests on (it swings in, then sways), the beam's width there"""
        c = row["c"]; b = row["bbox"]; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; sd = c["beam"]
        k = 1 - ss(row["on"] - 0.05, row["on"] + 0.6, t); k = k * k
        tx = cx - sd * 620 * k + 16 * math.sin(t * 0.9 + row["n"]); ty = cy + 10 * math.sin(t * 0.7 + 2 * row["n"])
        ax, ay = cx + sd * 230, -340.0
        return ax, ay, tx, ty, max(b[2] - b[0], (b[3] - b[1]) * 1.3) * 0.5 + 70

    def beam_I(self, X, Y, ax, ay, tx, ty, wend):
        L = math.hypot(tx - ax, ty - ay); ux, uy = (tx - ax) / L, (ty - ay) / L
        dx, dy = X - ax, Y - ay; s = dx * ux + dy * uy; r = (dx * uy - dy * ux).abs(); w = 36 + (wend - 36) * (s / L).clamp(0, 1.4)
        I = torch.exp(-((r / w) ** 2) * 1.7) * (0.55 + 0.45 * (s / L).clamp(0, 1))
        end = ((L + wend * 0.95 - s) / (wend * 0.9)).clamp(0, 1); return I * end * end * (3 - 2 * end)

    def draw_beam(self, x, row, t):
        c = row["c"]; op = ss(row["on"] - 0.05, row["on"] + 0.25, t) * (1 - ss(row["off"] - c.get("fade", 0.45), row["off"], t))
        if op <= 0:
            return
        ax, ay, tx, ty, wend = self.beam_geo(row, t); b = row["bbox"]
        X0, X1 = int(max(0, min(ax, tx) - wend * 1.5)), int(min(W, max(ax, tx) + wend * 1.5)); Y0, Y1 = 0, int(min(H, b[3] + wend * 1.1))
        ys = torch.arange(Y0, Y1, device=dev).float()[:, None]; xs = torch.arange(X0, X1, device=dev).float()[None, :]
        I = self.beam_I(xs, ys, ax, ay, tx, ty, wend)
        pool = torch.exp(-(((xs - tx) / (wend * 1.05)) ** 2 + ((ys - ty) / (wend * 0.62)) ** 2) * 1.5)
        col = self.cold
        if "warm" in c:                                                       # the beam warms with the dawn word
            wt = next(w["t"] for w in row["words"] if w["j"] == c["warm"]); col = self.cold + (self.warmc - self.cold) * ss(wt - 0.15, wt + 0.3, t)
        x[:, Y0:Y1, X0:X1] += col * ((0.17 * I + 0.09 * pool) * op)[None]
        # snow: only where the beam lights it
        P = row["snow"]; px = torch.tensor([p[0] + 26 * math.sin(t * 0.8 + p[3]) for p in P], device=dev)
        span = b[3] + 60; py = torch.tensor([((p[1] * span + p[2] * t) % span) for p in P], device=dev)
        a = (self.beam_I(px, py, ax, ay, tx, ty, wend) * 1.5).clamp(0, 0.85) * op
        for k in range(len(P)):
            ak = float(a[k])
            if ak > 0.06:
                paste(x, self.flakes[P[k][4]], float(px[k]), float(py[k]), ak)

    # ---------------------------------------------------------------- one frame
    def apply(self, x, t):
        for row in self.rows:
            if row["on"] - 0.06 < t < row["off"]:
                self.draw_beam(x, row, t); self.draw_row(x, row, t)
        return x
