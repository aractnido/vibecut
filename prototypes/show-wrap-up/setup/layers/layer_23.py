"""23 Enter Sandman (Metallica, 1991): "Haze" (own layer, 2026-12-01, v3; replaces "Exit Light" v2, kept as
layer_23.exitlight.py).
Idea: the Sandman's sand is what you breathe in to fall asleep; in this room the thing hanging in the air is the stage
haze, lit by the band's own lights. So the words are made of that haze: each shown line condenses out of the smoke on
its sung words, lit in the colour the stage light has at that spot at that moment (purple, blue, green, as the rig
changes), and breathes with the singer's voice (brightness and glow follow the vocal stem). Dreams do not hold still:
held words keep drifting, and when a line is done its smoke lifts and thins away. The song's turns are acted by the
smoke itself, not by drawn objects:
  the hook    the riff blows it apart: on the riff's downbeat after each hook the letters burst outward and up like smoke
              hit by the PA (the stadium jump on the riff, research.md), rows 8, 19, 34, 36.
  the prayer  call and echo (research: "the prayer exchange"): the call condenses, and the echo is the same smoke
              sinking off the call and re-forming under it, smaller and dimmer (rows 22-29).
  the beast   the one word that sinks: its smoke settles DOWN, under the line (row 32); dragons' fire is the one word
              lit from inside in ember (row 15); the Sandman forms slowest, out of a wide cloud (row 5).
  the end     the "off to" lines drift up and away (rows 10, 38) and the last line shown (row 47) rises off the frame.
No drawn objects, no sign, no room dimming, no stencil, nothing from the official video or the earlier show's design.
Words: timing/23.json is "taps" (all rows confirmed); words appear at their tapped times; rows with words_spread
(8, 34, 47) appear whole. Lettering: Anton (OFL, fonts/Anton-Regular.ttf) caps, key words about 79 px cap height, the
rest about 53 px; prayer call about 60 px, echo about 46 px. Placed per card and shot in the darkest free space, never
on a head, 40 px margins (people map). Lyric text is never written in this file: rows and word indexes only.
API: L = Layer("23"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, sys, wave
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440; M = 40
sys.path.insert(0, R + "/setup")
import people_map as PM
FONT = R + "/fonts/23/MetalMania-Regular.ttf"      # 12-02: "a better font that looks more Metallica brand": Metal Mania (OFL,
                                                   # fonts/23/MetalMania-OFL.txt), sharp metal caps, not their logo
KEY, SMALL, CALL, ECHO = 104, 70, 79, 61           # font sizes: cap height about 79 / 53 / 60 / 46 px (cap = 0.76 size)
SIDE_W = 280                                       # 4:3 band-zoom shots: the card sits in a 320 px side band, one word a line

# cards: one row each (prayer: call + echo). lines = word indexes per line; key = big words; whole = all words at the
# row start (words_spread); blow = the riff's downbeat that blows the hook away; away = the smoke drifts up and off;
# acts: per word index "fire" | "beast" | "slow"
CARDS = [
    dict(row=0, lines=[[0, 1, 2], [3, 4]], key=[2]),
    dict(row=3, lines=[[0, 1, 2, 3], [4, 5]], key=[4]),
    dict(row=5, lines=[[0, 1, 2], [3, 4]], key=[2], acts={2: "slow"}),
    dict(row=8, lines=[[0, 1], [3, 4]], key=[0, 1, 3, 4], whole=True, blow=99.92),
    dict(row=9, lines=[[0, 1, 2]], key=[2]),
    dict(row=10, lines=[[0, 1, 2], [3]], key=[3], away=True),
    dict(row=14, lines=[[0, 1, 2], [3, 4, 5]], key=[2, 5]),
    dict(row=15, lines=[[0, 1, 2], [3]], key=[3], acts={3: "fire"}),
    dict(row=19, lines=[[0, 1], [3, 4]], key=[0, 1, 3, 4], blow=156.99),
    dict(row=22, lines=[[0, 1, 2, 3, 4, 5, 6]], prayer=True, echo=23),
    dict(row=24, lines=[[0, 1, 2, 3, 4, 5, 6]], prayer=True, echo=25),
    dict(row=26, lines=[[0, 1, 2, 3, 4, 5]], prayer=True, echo=27),
    dict(row=28, lines=[[0, 1, 2, 3, 4, 5, 6]], prayer=True, echo=29),
    dict(row=30, lines=[[0, 1, 2], [3, 4, 5, 6]], key=[0]),
    dict(row=32, lines=[[0, 1, 2, 3], [4, 5, 6]], key=[3], acts={3: "beast"}),
    dict(row=33, lines=[[0, 1, 2], [3, 4, 5]], key=[5]),
    dict(row=34, lines=[[0, 1], [3, 4]], key=[0, 1, 3, 4], whole=True, blow=244.29),
    dict(row=36, lines=[[0, 1], [3, 4]], key=[0, 1, 3, 4], blow=260.37),
    dict(row=38, lines=[[0, 1, 2], [3]], key=[3], away=True),
    dict(row=43, lines=[[0, 1, 2]], key=[2]),
    dict(row=47, lines=[[0, 1, 2]], key=[2], whole=True, away=True),
    # 12-02 "more lyrics in general" (the lyricist's picks): 45 of 48 rows; repeats show fewer words
    dict(row=1, lines=[[0, 1], [2, 3]], key=[1]),
    dict(row=2, lines=[[0, 1, 2]], key=[2]),
    dict(row=4, lines=[[0, 1, 2], [3, 4]], key=[4]),
    dict(row=6, lines=[[0, 1], [2, 3, 4]], key=[3, 4]),
    dict(row=7, lines=[[0, 1, 2], [3]], key=[3]),
    dict(row=11, lines=[[0, 1], [2, 3, 4]], key=[1, 4]),
    dict(row=12, lines=[[0, 1], [2]], key=[0]),
    dict(row=13, lines=[[0, 1, 2], [3, 4, 5]], key=[4, 5]),
    dict(row=16, lines=[[2, 3], [4, 5]], key=[5], side=[[2], [3, 4], [5]]),
    dict(row=17, lines=[[2, 3, 4]], key=[3, 4]),
    dict(row=18, lines=[[2, 3]], key=[3]),
    dict(row=20, lines=[[0, 1, 2]], key=[2], whole=True),
    dict(row=21, lines=[[0, 1, 2], [3]], key=[3], away=True),
    dict(row=31, lines=[[1, 2], [4, 5, 6]], key=[1, 4]),
    dict(row=35, lines=[[0, 1, 2]], key=[0, 2]),
    dict(row=37, lines=[[0, 1, 2]], key=[2]),
    dict(row=42, lines=[[3]], key=[3]),
    dict(row=44, lines=[[3]], key=[3]),
    dict(row=45, lines=[[0, 1, 2]], key=[2]),
    dict(row=46, lines=[[3]], key=[3]),
]
for _c in CARDS:
    if _c["row"] == 15:
        _c["side"] = [[0, 1], [2], [3]]
CARDS.sort(key=lambda c: c["row"])
OVR = {(24, 69): (120, 50), (26, 69): (120, 50), (28, 69): (120, 50), (43, 87): (60, 44)}   # (row, shot) -> card top-left, set by eye: the prayer in the blue haze over the stage, not on the floor


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def _blur(m, r):
    return m.filter(ImageFilter.GaussianBlur(r)) if r > 0 else m


def _noise(n, ch, lam, seed, width=0.55):
    """tileable band-limited noise, wavelength about lam texels, unit std"""
    g = torch.Generator(device=dev).manual_seed(seed)
    z = torch.randn(ch, n, n, device=dev, generator=g)
    fy = torch.fft.fftfreq(n, device=dev)[:, None]; fx = torch.fft.fftfreq(n, device=dev)[None, :]
    f = (fx ** 2 + fy ** 2).sqrt().clamp_min(1e-6)
    band = torch.exp(-((torch.log(f) - math.log(1.0 / lam)) / width) ** 2)
    out = torch.fft.ifft2(torch.fft.fft2(z) * band).real
    return out / out.std(dim=(1, 2), keepdim=True)


class Layer:
    def __init__(self, song="23"):
        _P = json.load(open(f"{R}/_derived/check/director/23-plan.json", encoding="utf-8")); self.shots = _P["shots"]
        for _k, _s in enumerate(self.shots):                  # 12-02b: the shot numbers before the recut (OVR keys)
            _s["i_old"] = (_P.get("redo_1202b_i_old") or [])[_k] if _k < len(_P.get("redo_1202b_i_old") or []) else _k
        self.rows = json.load(open(f"{R}/metadata/timing/23.json", encoding="utf-8"))["lines"]
        self.pm = PM.load("23")
        self._fonts = {}
        self.NT = 1024
        self.ndisp = _noise(self.NT, 2, 150, 7)           # displacement (dx, dy)
        self.ndens = _noise(self.NT, 3, 90, 11)           # density: the haze texture
        self.ndens2 = _noise(self.NT, 1, 40, 13)
        self._env()
        self.cards = sorted([self._card(c) for c in CARDS], key=lambda c: c["t0"])
        # 12-02b (band leader: "you are cutting the lyrics too soon and not letting the smoke finish"): a card's life
        # (condense -> hold to the sung end -> lift/thin) depends only on the voice, never on the cuts. The plan's cuts
        # were moved to the breaks between cards; where a cut still falls inside a card, the card carries over formed
        # (same state, same place when that place is free in the new shot); it never fades at a cut or re-forms after it.
        for i, c in enumerate(self.cards):                # end of the line: when the smoke starts to go, and for how long
            sp = c["spec"]
            last_w = max(q["t"] for q in c["words"])
            if sp.get("blow"):
                c["te"], c["D"] = sp["blow"], 0.75
            else:
                c["te"] = c["end"] + (0.35 if sp.get("prayer") else 0.5)
                c["D"] = 1.6 if sp.get("away") else 1.0
            nxt = self.cards[i + 1]["t0"] if i + 1 < len(self.cards) else 1e9
            if c["te"] + c["D"] > nxt - 0.12:
                c["D"] = max(0.45, nxt - 0.12 - c["te"])
                if c["te"] + c["D"] > nxt - 0.12:
                    c["te"] = max(last_w + 0.3, nxt - 0.12 - c["D"])
            c["tg"] = c["te"] + c["D"]
        self.place = {}; self.col = {}

    # ---- the voice: a smoothed level of the vocal stem, 30 per second, 0..1 -------------------------------------
    def _env(self):
        w = wave.open(f"{R}/_derived/overnight/voc_23_16k.wav"); sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; w.close()
        hop = sr // 30; n = len(a) // hop
        rms = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-9)
        db = 20 * np.log10(rms); ref = np.percentile(db, 97)
        lv = np.clip((db - (ref - 30)) / 30, 0, 1)
        out = np.zeros_like(lv); e = 0.0
        for i, v in enumerate(lv):                          # attack about 60 ms, release about 350 ms
            k = 0.45 if v > e else 0.09; e += (v - e) * k; out[i] = e
        self.env = out

    def breath(self, t):
        i = int(t * 30)
        return float(self.env[i]) if 0 <= i < len(self.env) else 0.0

    # ---- lettering: each word its own sprite stack (sharp, three blurs, a wisp up, a wisp down) -----------------
    def _f(self, size):
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(FONT, size * 2)
        return self._fonts[size]

    def _word(self, txt, size):
        f = self._f(size); s = 2
        bb = f.getbbox(txt); pad = int(size * 0.95)
        w, h = (bb[2] - bb[0]) // s + 2 * pad, (bb[3] - bb[1]) // s + 2 * pad
        m = Image.new("L", (w * s, h * s), 0); ImageDraw.Draw(m).text((pad * s - bb[0], pad * s - bb[1]), txt, font=f, fill=255)
        m = m.resize((w, h), Image.LANCZOS)
        A = lambda im: np.asarray(im, np.float32) / 255
        a = A(m); b1 = A(_blur(m, size * 0.04)); b2 = A(_blur(m, size * 0.12)); b3 = A(_blur(m, size * 0.30))
        b2 = np.clip(b2 / max(b2.max(), 1e-3), 0, 1); b3 = np.clip(b3 / max(b3.max(), 1e-3), 0, 1)
        dec = math.exp(-1.0 / (size * 0.30))
        up = b1.copy(); dn = b1.copy()
        for y in range(h - 2, -1, -1):
            up[y] = np.maximum(up[y], up[y + 1] * dec)
        for y in range(1, h):
            dn[y] = np.maximum(dn[y], dn[y - 1] * dec)
        sm = lambda v: A(_blur(Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8)), size * 0.10))
        up = np.clip(sm(up) - a * 0.8, 0, 1); dn = np.clip(sm(dn) - a * 0.8, 0, 1)
        st = np.stack([a, b2, b3, up, dn])
        return dict(S=torch.from_numpy(np.ascontiguousarray(st)).to(dev), w=w, h=h, pad=pad, cap=(bb[3] - bb[1]) // s)

    def _txt(self, row, i):
        return self.rows[row]["words"][i]["w"].upper().strip(",.()…!?").replace("…", "")

    def _layout(self, row, lines, sizes, y0, x0=0):
        out = []; y = y0; maxw = 0; ys = []
        for ln in lines:
            ws = [(i, self._word(self._txt(row, i), sizes[i])) for i in ln]
            capmax = max(w["cap"] for _, w in ws); xcur = x0
            for i, w in ws:
                out.append(dict(row=row, i=i, spr=w, x=xcur - w["pad"], y=y + capmax - w["cap"] - w["pad"], size=sizes[i]))
                xcur += w["w"] - 2 * w["pad"] + int(sizes[i] * 0.24)
            maxw = max(maxw, xcur - int(sizes[ln[-1]] * 0.24)); ys.append(y); y += int(capmax * 1.36)
        return out, maxw, y, ys

    def _card(self, c):
        r = c["row"]; n = len(self.rows[r]["words"])
        if c.get("prayer"):
            sizes = {i: CALL for i in range(n)}
        else:
            sizes = {i: (KEY if i in c.get("key", []) else SMALL) for i in range(n)}
        words, w, y, ys = self._layout(r, c["lines"], sizes, 0)
        rows = [r]
        for q in words:
            q["act"] = c.get("acts", {}).get(q["i"])
        if c.get("echo") is not None:
            e = c["echo"]; ne = len(self.rows[e]["words"])
            ew, w2, y2, ys2 = self._layout(e, c["lines"], {i: ECHO for i in range(ne)}, y + 4, x0=40)
            for q in ew:
                q["act"] = "echo"; q["rise"] = (ys2[0] - ys[0])           # the echo starts at the call's line and sinks
            words += ew; w = max(w, w2); y = y2; rows.append(e)
        for q in words:
            rw = self.rows[q["row"]]
            q["t"] = rw["start"] if (c.get("whole") or rw.get("words_spread")) else rw["words"][q["i"]]["start"]
        t0 = min(q["t"] for q in words) - 0.06
        end = max(self.rows[q].get("sung_end", self.rows[q]["end"]) for q in rows)   # 12-02b: held notes (vocal envelope)
        side = None
        if not c.get("prayer"):                                  # the narrow version for the 4:3 side bands
            sl = c.get("side") or [[i] for ln in c["lines"] for i in ln]
            k = 1.0
            for _ in range(8):
                sz = {i: max(30, int(v * k)) for i, v in sizes.items()}
                sw_, sww, sy, _ys = self._layout(r, sl, sz, 0)
                if sww <= SIDE_W:
                    break
                k *= 0.88
            for q in sw_:
                q["act"] = c.get("acts", {}).get(q["i"]); q["t"] = next(o["t"] for o in words if o["i"] == q["i"] and o["row"] == r)
            side = dict(words=sw_, w=sww, h=sy)
        return dict(spec=c, words=words, w=w, h=y, t0=t0, end=end, side=side)

    # ---- placement: per card and shot, the darkest free place, never on a head ---------------------------------
    def _place(self, ci, si, x):
        key = (ci, si)
        if key in self.place:
            return self.place[key]
        c = self.cards[ci]; sh = self.shots[si]
        so = sh.get("i_old", si)                                  # OVR keys are the shot numbers of the plan before 12-02b
        if (c["spec"]["row"], so) in OVR:
            self.place[key] = OVR[(c["spec"]["row"], so)]; return self.place[key]
        a, b = max(c["t0"], sh["start"]), min(c["tg"], sh["end"])
        asp = sh.get("aspect", "16:9")
        narrow = self._narrow(ci)
        if c["t0"] < sh["start"] - 0.02 and (ci, si - 1) in self.place:            # carried over a cut: keep its place if free here
            if True:
                qx, qy = self.place[(ci, si - 1)]
                cw_, ch_ = (c["side"]["w"], c["side"]["h"]) if narrow else (c["w"], c["h"])
                bl = [(h[0] - 60, h[1] - 70, h[2] + 60, h[3] + 60) for h in self.pm.heads(a, b) if (h[2] - h[0]) < 700]
                if asp == "9:16":
                    bl.append((W // 2 - 405 - 10, 0, W // 2 + 405 + 10, H))
                if narrow or not any(qx < q[2] and qx + cw_ > q[0] and qy < q[3] and qy + ch_ > q[1] for q in bl):
                    self.place[key] = (qx, qy); return self.place[key]
        if narrow:                                                # in the black side band, never over the picture
            sd = c["side"]; left = (ci % 2 == 0)
            px = (320 - sd["w"]) // 2 if left else W - 320 + (320 - sd["w"]) // 2
            p = (px, int(H * 0.30)); self.place[key] = p; return p
        bw, bh = c["w"] + 40, c["h"] + 40
        lum = (0.3 * x[0] + 0.59 * x[1] + 0.11 * x[2])[None, None]
        lum = F.avg_pool2d(lum, 16)[0, 0].cpu().numpy()
        heads = [h for h in self.pm.heads(a, b) if (h[2] - h[0]) < 700]
        ppl = [p for p in self.pm.people(a, b) if (p[2] - p[0]) < 1300]
        block = [(h[0] - 60, h[1] - 70, h[2] + 60, h[3] + 60) for h in heads]
        soft = [(p[0], p[1], p[2], p[3]) for p in ppl]
        if asp == "9:16":                                       # vertical slice: the words go to the blurred side bands
            block.append((W // 2 - 405 - 10, 0, W // 2 + 405 + 10, H))
        for (cj, sj), (qx, qy) in self.place.items():           # never on top of another card in the same shot
            if sj == si and cj != ci and self.cards[cj]["t0"] < c["tg"] and c["t0"] < self.cards[cj]["tg"]:
                block.append((qx - 30, qy - 30, qx + self.cards[cj]["w"] + 30, qy + self.cards[cj]["h"] + 30))
        best = self._search(block + [(q[0] - 20, q[1] - 20, q[2] + 20, q[3]) for q in soft], soft, lum, bw, bh)
        if best is None:
            best = self._search(block, soft, lum, bw, bh)
        p = (best[1] + 20, best[2] + 20) if best else (M + 20, M + 20)
        self.place[key] = p
        return p

    def _narrow(self, ci):
        """the card's layout is set by the shot it condenses in (a card carried over a cut keeps its layout and place)"""
        c = self.cards[ci]
        if c["side"] is None:
            return False
        t = c["t0"] + 0.06
        s0 = next((s for s in self.shots if s["start"] <= t < s["end"]), self.shots[-1])
        return s0.get("aspect") == "4:3"

    def _search(self, block, soft, lum, bw, bh):
        best = None
        for yy in range(M, H - M - bh + 1, 20):
            for xx in range(M, W - M - bw + 1, 20):
                if any(xx < q[2] and xx + bw > q[0] and yy < q[3] and yy + bh > q[1] for q in block):
                    continue
                ov = sum(max(0, min(xx + bw, q[2]) - max(xx, q[0])) * max(0, min(yy + bh, q[3]) - max(yy, q[1])) for q in soft) / (bw * bh)
                cell = lum[yy // 16:(yy + bh) // 16 + 1, xx // 16:(xx + bw) // 16 + 1]
                L = 0.5 * cell.mean() + 0.5 * np.percentile(cell, 92)
                sc = L + 0.5 * ov + 0.00012 * yy
                if best is None or sc < best[0]:
                    best = (sc, xx, yy)
        return best

    # ---- the room's light at a place: the colour of the brightest light around it --------------------------------
    def _light(self, small, cx, cy):
        gx, gy = int(cx / 32), int(cy / 32)
        win = small[:, max(gy - 14, 0):gy + 15, max(gx - 22, 0):gx + 23]
        lum = 0.3 * win[0] + 0.59 * win[1] + 0.11 * win[2]
        wgt = lum ** 3 + 1e-5
        c = (win * wgt).sum((1, 2)) / wgt.sum()
        c = c / c.max().clamp_min(1e-4)
        g = c.mean(); c = (g + (c - g) * 1.5).clamp(0, 1); c = c / c.max().clamp_min(1e-4)
        return c

    def _nsamp(self, tex, X0, Y0, X1, Y1, ox, oy):
        n = self.NT
        gx = (((torch.arange(X0, X1, device=dev, dtype=torch.float32) + ox) % n) + 0.5) / n * 2 - 1
        gy = (((torch.arange(Y0, Y1, device=dev, dtype=torch.float32) + oy) % n) + 0.5) / n * 2 - 1
        g = torch.stack(torch.meshgrid(gy, gx, indexing="ij")[::-1], -1)[None]
        return F.grid_sample(tex[None], g, mode="bilinear", padding_mode="border", align_corners=False)[0]

    # ---- one word of smoke --------------------------------------------------------------------------------------
    def _draw_word(self, x, q, px, py, t, st, cc, hc, br, card_c):
        s = q["spr"]; ac, ah, offx, offy, sharp, a, wup, wdn, blow, flash = st
        x0, y0 = px + q["x"] + offx, py + q["y"] + offy
        ext = int(ah * 1.2 + 6 + blow * 300)
        X0, Y0 = max(int(x0) - ext, 0), max(int(y0) - ext, 0)
        X1, Y1 = min(int(x0 + s["w"]) + ext, W), min(int(y0 + s["h"]) + ext, H)
        if X1 <= X0 or Y1 <= Y0 or a <= 0.003:
            return
        d = self._nsamp(self.ndisp, X0, Y0, X1, Y1, 17 * t, 46 * t)                      # the haze moves, mostly up
        d2 = self._nsamp(self.ndisp, X0, Y0, X1, Y1, -11 * t + 400, 31 * t + 300)
        k = 0.5 + 0.5 * math.sin(t * 0.7)
        dx, dy = d[0] * k + d2[0] * (1 - k), d[1] * k + d2[1] * (1 - k)
        Xs = torch.arange(X0, X1, device=dev, dtype=torch.float32)[None, :].expand(Y1 - Y0, -1)
        Ys = torch.arange(Y0, Y1, device=dev, dtype=torch.float32)[:, None].expand(-1, X1 - X0)
        if blow > 0:                                                                       # burst outward and up from the card centre
            ccx, ccy = card_c
            bx = ccx + (Xs - ccx) / (1 + 0.55 * blow); by = ccy + (Ys - ccy) / (1 + 0.40 * blow) + 120 * blow
        else:
            bx, by = Xs, Ys

        def samp(ch, amp):
            gx = (bx - amp * dx - x0 + 0.5) / s["w"] * 2 - 1; gy = (by - amp * dy - y0 + 0.5) / s["h"] * 2 - 1
            return F.grid_sample(s["S"][ch][None], torch.stack([gx, gy], -1)[None], mode="bilinear", padding_mode="zeros", align_corners=False)[0]
        C = samp(slice(0, 2), ac); Hh = samp(slice(2, 5), ah)
        sh_, b2, b3, up, dn = C[0], C[1], Hh[0], Hh[1], Hh[2]
        nd = self._nsamp(self.ndens, X0, Y0, X1, Y1, 9 * t, 38 * t)
        n2 = self._nsamp(self.ndens2, X0, Y0, X1, Y1, -6 * t, 55 * t)[0]
        haze = (0.5 + 0.24 * nd[0] + 0.08 * n2).clamp(0, 1)                                # the haze's own texture
        core = sh_ * sharp ** 1.6 + b2 * 0.75 * (1 - sharp ** 1.6)
        core = core * (0.90 + 0.10 * (0.5 + 0.3 * nd[1]).clamp(0, 1)) * (1 - (1 - sharp) * 0.5 * (1 - haze))
        halo = b3 * (0.26 + 0.30 * br) * (0.35 + 0.9 * haze)
        wisp = (wup * up + wdn * dn) * (0.15 + 1.1 * haze * haze) * (0.55 + 0.45 * br)
        reg = x[:, Y0:Y1, X0:X1]
        reg.mul_(1 - 0.38 * b2 * a * sharp)                                                # a soft dark bed under the letters
        Lc = core * a * (0.80 + 0.20 * br) * flash * 0.96
        light = cc.view(3, 1, 1) * Lc + hc.view(3, 1, 1) * ((halo + wisp) * a * flash)
        reg.copy_(1 - (1 - reg) * (1 - light.clamp(0, 1)))

    def _state(self, c, q, si, t):
        """amp letters, amp haze, offx, offy, sharpness, alpha, wisp up, wisp down, blow, flash"""
        sp = c["spec"]; sh = self.shots[si]
        tw = q["t"]; fdur = 0.35; amp0 = 30.0
        if q["act"] == "slow":
            fdur, amp0 = 0.8, 45.0
        if q["act"] == "echo":
            fdur = 0.6
        if t < tw - 0.06:
            return None
        u = ss(tw - 0.06, tw + fdur, t)
        a = ss(tw - 0.06, tw + (0.30 if q["act"] == "slow" else 0.16), t)
        v = ss(c["te"], c["te"] + c["D"], t) if not sp.get("blow") else 0.0
        b = ss(c["te"], c["te"] + c["D"], t) if sp.get("blow") else 0.0
        ac = 0.5 + amp0 * 0.2 * (1 - u) ** 2 + 5 * v + 8 * b                                # the letters: almost still
        ah = 9 + amp0 * (1 - u) + 45 * v + 60 * b                                             # the haze around them: moving
        offy = 16 * (1 - u)                                                                   # smoke rises into place
        sharp = u * (1 - v) ** 2.5 * (1 - b) ** 2
        wup, wdn = 0.42, 0.0
        if q["act"] == "echo":
            offy = -q["rise"] * (1 - u) ** 1.5; a *= 0.62
        if q["act"] == "beast":
            wup, wdn = 0.0, 0.70; offy += 26 * ss(tw, c["end"] + 0.4, t)                     # it sinks: under the bed
        if q["act"] == "fire":
            wup = 0.75
        rise = 70.0 if not sp.get("away") else 230.0
        offy -= rise * v ** 1.4
        a *= (1 - v) ** 1.3 * (1 - b) ** 1.6
        flash = 1.0 + (0.45 * math.exp(-(t - c["te"]) / 0.18) if (sp.get("blow") and t >= c["te"]) else 0.0)
        return (ac, ah, 0.0, offy, sharp, a, wup, wdn, b, flash)

    def _draw_card(self, x, ci, si, t, small):
        c = self.cards[ci]
        px, py = self._place(ci, si, x)
        narrow = self._narrow(ci)
        cw_, ch_ = (c["side"]["w"], c["side"]["h"]) if narrow else (c["w"], c["h"])
        cx, cy = px + cw_ / 2, py + ch_ / 2
        key = (ci, si)
        new = self._light(small, cx, cy)
        self.col[key] = new if key not in self.col else self.col[key] * 0.85 + new * 0.15
        lc = self.col[key]; br = self.breath(t)
        for q in (c["side"]["words"] if narrow else c["words"]):
            st = self._state(c, q, si, t)
            if st is None:
                continue
            if q["act"] == "fire":
                fl = 0.88 + 0.12 * math.sin(t * 23.0) * math.sin(t * 9.1)
                cc = torch.tensor((1.0, 0.80, 0.56), device=dev) * fl; hc = torch.tensor((1.0, 0.36, 0.08), device=dev) * fl
            elif q["act"] == "beast":
                cc = 0.40 + 0.30 * lc; hc = 0.30 * lc
            else:
                cc = 0.66 + 0.34 * lc; hc = 0.20 + 0.80 * lc
            self._draw_word(x, q, px, py, t, st, cc, hc, br, (cx, cy))

    # ---- per frame ----------------------------------------------------------------------------------------------
    def apply(self, x, t):
        si = next((i for i, s in enumerate(self.shots) if s["start"] <= t < s["end"]), None)
        if si is None:
            return x
        act = [ci for ci, c in enumerate(self.cards) if c["t0"] - 0.05 <= t < c["tg"]]
        if not act:
            return x
        small = F.avg_pool2d(x[None], 32)[0]
        for ci in act:
            self._draw_card(x, ci, si, t, small)
        return x
