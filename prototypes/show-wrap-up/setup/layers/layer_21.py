"""21 Zombie (YUNGBLUD, 2025; not the Cranberries song): "Hollow", second pass 2026-12-02b ("lyrics look fine" kept;
colours and the letters' life redone; backup layer_21.pre-1202b.py).
Idea (band leader 12-02 + research 21.md): the zombie is not a monster, it is a person hollowed out, numb, no longer
recognisable to himself, afraid of being a burden, asking whether he is still wanted at his worst ("going out like a
lamp", the researcher's words). The letters are a failing light: cold fluorescent white ONLY while he sings, driven by
the vocal stem's envelope (bright on the sung peaks, a cold bloom on the loudest), sinking to dark steel between words
and stuttering like a tube that is dying when the voice drops (the struggle). A hollow word is sung lit, then its light
dies in a few stutters until only a dark outline is left (hollowed out); a plea word ("want") is an empty outline that
fills with a dim tungsten amber as he asks (the hope of being wanted), and the last plea's three ambers go out again,
unanswered. Every word sits on a deep dark bed (strong dark contrast). No red or pink anywhere (band leader 12-02).
The picture goes a little numb (drained of colour) under the hollow words. Words: timing/21.json "taps"; a shown line
comes in whole and softly (never typed word by word) and is NEVER re-animated at a cut: a line that spans a cut keeps
its place and state (placed once over its whole time). The cut plan (12-02b) puts cuts in the gaps between lines.
Narrow shots (4:3 band zoom, 9:16): the side band, one word a line. Lyric text is never written in this file.
API: L = Layer("21"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440; M = 40
sys.path.insert(0, R + "/setup")
import people_map as PM

FONT = R + "/fonts/21/CormorantGaramond-Italic.ttf"      # OFL, fonts/21/CormorantGaramond-OFL.txt
KEY_PX, SMALL_PX = 124, 82                              # x-height-light italic: key cap about 80 px, small about 54 px
# the light of the letters (no red, no pink): dark steel when unlit -> cold fluorescent white when sung, a cold bloom
STEEL = (0.20, 0.24, 0.30)                              # unlit / dying
COLD = (0.78, 0.87, 0.95)                               # lit by the voice
WHITE = (0.97, 0.99, 1.00)                              # the sung peak
BLOOM = (0.55, 0.75, 0.95)                              # the tube's glow on the peaks (additive)
AMBER = (0.93, 0.60, 0.16)                              # a dim tungsten filament: the want (dark gold, not red)
AMBER_LO = (0.36, 0.22, 0.06)                           # the filament barely glowing
HOLLOW = (0.34, 0.38, 0.45)                             # the outline left when the light inside has died
STEM = R + "/_derived/scratch/stems/21/vocals_roformer.flac"

# rows shown: {row: dict(br=[word indexes where a new line starts], hollow=[word idx], warm=[word idx], key=[...],
#              hold_to=time, numb=strength of the picture drain under the hollow word)}
SHOW = {                                                # the lyricist's picks (12-02): 18 of 34 rows; the gap 191.66-204.52 stays empty
    1: dict(key=[2]),                                   # the confession of silence
    3: dict(drop=[0], br=[5], key=[8]),
    4: dict(hollow=[2], key=[2], numb=0.18),            # the lie drains (it comes late: the shame)
    7: dict(key=[2]),                                   # the clock
    8: dict(key=[2, 3]),
    10: dict(drop=[0], br=[5], key=[7, 8]),             # dependence, pale
    11: dict(br=[5], key=[5]),                          # the world goes on without him (the burden)
    12: dict(br=[5], hollow=[8], key=[8], numb=0.40),   # first zombie: drains, the room greys
    13: dict(br=[5], warm=[3], key=[3]),                # first plea: one want fills
    14: dict(br=[5], key=[7]),                          # the escape
    15: dict(key=[2]),                                  # the crash (no word times: shown whole)
    18: dict(hollow=[1, 2], key=[1, 2], numb=0.45),     # the blank stare: the zombie state
    27: dict(br=[5], warm=[3, 5], key=[3]),             # second plea: two fill
    28: dict(br=[5], hollow=[8], key=[8], numb=0.40),   # after the empty gap, numb again
    30: dict(drop=[0], br=[6], key=[6]),                # who he will become
    31: dict(br=[5], warm=[2, 5], key=[2], glow=0.5),   # the turn: the one steady warmth
    32: dict(br=[5], warm=[3], key=[8]),                # asked with hope now: the zombie word stays full
    33: dict(br=[5], warm=[3, 5, 7], key=[3], hold_to=244.42, unanswered={3: 240.3, 5: 240.6, 7: 240.9}),   # no answer: they empty
}


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


class Layer:
    def __init__(self, song="21"):
        plan = json.load(open(f"{R}/_derived/check/director/21-plan.json", encoding="utf-8"))
        self.shots = plan["shots"]
        self.cuts = sorted(set(s["start"] for s in self.shots[1:]))
        self.pm = PM.load("21")
        self.font = {}
        self._lum_init()
        self._lines_init()
        self._env_init()
        self.place = {}

    def _f(self, px):
        if px not in self.font:
            f = ImageFont.truetype(FONT, px); f.set_variation_by_name("SemiBold Italic"); self.font[px] = f   # never thin letters (research caution)
        return self.font[px]

    # ---- one word: fill mask, thin outline mask, soft halo ---------------------------------------------------------
    def _word(self, txt, px):
        """fill, thin outline and halo masks; every word of one size shares the same baseline (cap = ascent)."""
        f = self._f(px * 2); asc, dsc = f.getmetrics(); pad = int(px * 0.5)
        w2 = int(f.getlength(txt)) + 4 * pad; h2 = asc + dsc + 4 * pad
        org = (2 * pad, 2 * pad + asc)
        A = Image.new("L", (w2, h2), 0); ImageDraw.Draw(A).text(org, txt, font=f, fill=255, anchor="ls")
        O = Image.new("L", (w2, h2), 0); ImageDraw.Draw(O).text(org, txt, font=f, fill=255, anchor="ls",
                                                                stroke_width=max(2, px // 26), stroke_fill=255)
        inner = A.filter(ImageFilter.MinFilter(3))
        w, h = w2 // 2, h2 // 2
        a = np.asarray(A.resize((w, h), Image.LANCZOS), np.float32) / 255
        o = np.clip(np.asarray(O.resize((w, h), Image.LANCZOS), np.float32) / 255
                    - np.asarray(inner.resize((w, h), Image.LANCZOS), np.float32) / 255, 0, 1)
        Ah = A.resize((w, h), Image.LANCZOS)
        halo = np.asarray(Ah.filter(ImageFilter.GaussianBlur(px * 0.10)), np.float32) / 255     # the bloom
        halo = halo / max(halo.max(), 1e-3)
        bed = np.asarray(Ah.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(px * 0.36)), np.float32) / 255   # the dark bed
        bed = bed / max(bed.max(), 1e-3)
        T = lambda v: torch.from_numpy(np.ascontiguousarray(v)).to(dev)
        return dict(a=T(a), o=T(o), halo=T(halo), bed=T(bed), w=w, h=h, pad=pad, cap=asc // 2, adv=f.getlength(txt) / 2)

    def _layout(self, row, words, parts, key):
        """parts: list of word-index lists, one per text line; returns placed words and the box size."""
        out = []; y = 0; maxw = 0; lines = []
        for pt in parts:
            ws = [(i, self._word(words[i], KEY_PX if i in key else SMALL_PX)) for i in pt]
            cap = max(s["cap"] for _, s in ws); x = 0; cur = []
            for i, s in ws:
                cur.append(dict(i=i, s=s, x=x - s["pad"], y=y + cap - s["cap"] - s["pad"]))
                x += s["adv"] + SMALL_PX * 0.26
            lw = x - SMALL_PX * 0.26; maxw = max(maxw, lw); lines.append((cur, lw)); y += int(cap * 1.12)
        for cur, lw in lines:                                           # centre each text line
            for q in cur:
                q["x"] += (maxw - lw) / 2; out.append(q)
        return out, int(maxw), int(y)

    def _lines_init(self):
        tm = json.load(open(f"{R}/metadata/timing/21.json", encoding="utf-8"))
        assert tm["source"] == "taps"
        rows = {r["row"]: r for r in tm["lines"] if r["status"] == "confirmed"}
        self.lines = []
        for row, sp in sorted(SHOW.items()):
            r = rows[row]; ws = [w["w"] for w in r["words"]]
            if sp.get("skip"):
                ws = ws
            idx = [i for i in range(len(ws)) if i not in sp.get("drop", [])]
            br = sp.get("br", [])
            parts = []; cur = []
            for i in idx:
                if i in br and cur:
                    parts.append(cur); cur = []
                cur.append(i)
            parts.append(cur)
            key = set(sp.get("key", [])) | set(sp.get("hollow", [])) | set(sp.get("warm", []))
            wide = self._layout(row, ws, parts, key)
            narrow = self._layout(row, ws, [[i] for i in idx] if len(idx) > 1 else parts, key)
            on = r["start"] - 0.45
            off = sp.get("hold_to", r["end"] + 1.0)
            wt = {i: r["words"][i]["start"] for i in idx}
            we = {i: r["words"][i]["end"] for i in idx}
            if r.get("words_spread"):
                wt = {i: r["start"] for i in idx}; we = {i: r["end"] for i in idx}
            self.lines.append(dict(row=row, sp=sp, wide=wide, narrow=narrow, on=on, off=off, end=r["end"], wt=wt, we=we))
        for A_, B_ in zip(self.lines, self.lines[1:]):                  # one line at a time
            if A_["off"] > B_["on"] + 0.3:
                A_["off"] = B_["on"] + 0.3
        for L in self.lines:                                            # a cut in the gap after the line ends it (it is sung
            nx = [c for c in self.cuts if L["end"] + 0.2 < c < L["off"]]  # and read); a line is never re-animated by a cut
            if nx and not L["sp"].get("hold_to"):
                L["off"] = nx[0]
            L["fd"] = min(0.9, max(0.3, L["off"] - L["end"]))           # the fade out never starts before the line is sung
            L["span"] = [i for i, s_ in enumerate(self.shots) if s_["start"] < L["off"] and s_["end"] > L["on"]]

    # ---- the voice: vocal stem envelope (250-3500 Hz band energy, 100 a second), normalised per shown line --------
    def _env_init(self):
        import soundfile as sf
        x, sr = sf.read(STEM, dtype="float32"); x = x.mean(1) if x.ndim > 1 else x
        hop, nf = sr // 100, 2048; n = (len(x) - nf) // hop
        win = np.hanning(nf).astype(np.float32); fr = np.fft.rfftfreq(nf, 1 / sr); band = (fr > 250) & (fr < 3500)
        db = np.empty(n, np.float32)
        for k0 in range(0, n, 4000):
            k1 = min(n, k0 + 4000); idx = np.arange(k0, k1)[:, None] * hop + np.arange(nf)[None]
            Sp = np.abs(np.fft.rfft(x[idx] * win, axis=1)) ** 2
            db[k0:k1] = 10 * np.log10(Sp[:, band].sum(1) + 1e-9)
        tt = (np.arange(n) * hop + nf / 2) / sr
        v = np.zeros(n, np.float32)
        for L in self.lines:                                            # bleed-heavy stem: normalise inside each line
            a, b = np.searchsorted(tt, [L["on"] + 0.45, L["end"]])
            if b - a < 10:
                continue
            lo, hi = np.percentile(db[a:b], [20, 97])
            a2, b2 = np.searchsorted(tt, [L["on"], L["off"]])
            v[a2:b2] = np.clip((db[a2:b2] - lo) / max(hi - lo, 3.0), 0, 1) ** 1.3
        e = np.zeros_like(v); c = 0.0                                   # fast attack, slower release (a tube catching)
        for k in range(n):
            c += (v[k] - c) * (0.65 if v[k] > c else 0.10); e[k] = c
        self.env_t, self.env = tt, e
        # the struggle: short dropouts of a failing tube, more of them when the voice falls away (30 a second grid)
        r = np.random.default_rng(2121); K = int(260 * 30)
        self.st_u, self.st_d = r.random((4, K)), r.integers(2, 5, (4, K))
        self.st_depth = r.uniform(0.25, 0.65, (4, K))

    def voice(self, t):
        return float(np.interp(t, self.env_t, self.env))

    def stutter(self, t, ch, rate):
        """1 = steady; < 1 for 2-4 frames when the tube drops out. rate = chance per frame of a dropout starting."""
        k = int(round(t * 30)); m = 1.0
        for j in range(0, 5):
            q = k - j
            if 0 <= q < self.st_u.shape[1] and j < self.st_d[ch, q] and self.st_u[ch, q] < rate:
                m = min(m, self.st_depth[ch, q])
        return m

    # ---- the no-lyrics picture, 4 a second, 128x72 grey: text avoids the bright parts -----------------------------
    def _lum_init(self):
        import subprocess
        src = f"{R}/_derived/ReviewCine-nolyrics/21-Zombie.mp4"
        raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", src, "-vf", "fps=4,scale=128:72", "-f", "rawvideo",
                              "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
        self.lum = np.frombuffer(raw, np.uint8).reshape(-1, 72, 128).astype(np.float32) / 255

    def _shot(self, t):
        return next((i for i, s in enumerate(self.shots) if s["start"] <= t < s["end"]), None)

    def _narrow(self, si):
        a = self.shots[si].get("aspect", "16:9")
        return {"4:3": 1920, "9:16": 810}.get(a)

    def _free(self, t0, t1, w, h, prefer):
        """Top-left of a w x h box over [t0, t1] clear of heads and whole people and of bright parts, or None."""
        C = 20; GW, GH = W // C, H // C
        boxes = [[q[0] - 50, q[1] - 50, q[2] + 50, q[3] + 40] for q in self.pm.heads(t0, t1)]
        boxes += [[q[0] - 10, q[1], q[2] + 10, q[3]] for q in self.pm.people(t0, t1)]
        si = self._shot((t0 + t1) / 2)
        fr = self.shots[si].get("framing", "") if si is not None else ""
        if "panels" in fr:
            n = int(fr.split()[0]); boxes += [[W * k / n - 40, 0, W * k / n + 40, H] for k in range(1, n)]
        blk = np.zeros((GH, GW), np.float32)
        for q in boxes:
            blk[max(0, int(q[1] // C)):min(GH, int(math.ceil(q[3] / C))), max(0, int(q[0] // C)):min(GW, int(math.ceil(q[2] / C)))] = 1
        i0, i1 = int(max(0, t0 * 4)), int(min(len(self.lum), t1 * 4 + 1))
        bright = (self.lum[i0:max(i1, i0 + 1)] > 0.60).any(0).astype(np.float32)
        ww, hh = int(math.ceil(w / C)), int(math.ceil(h / C))
        def box_sum(m):
            I = np.zeros((GH + 1, GW + 1), np.float32); I[1:, 1:] = m.cumsum(0).cumsum(1)
            return I[hh:, ww:] - I[:-hh, ww:] - I[hh:, :-ww] + I[:-hh, :-ww]
        for tol in (0.0, 0.04, 0.12):
            ok = (box_sum(blk) == 0) & (box_sum(bright) / (ww * hh) <= max(tol, 0.02))
            ys, xs = np.mgrid[0:ok.shape[0], 0:ok.shape[1]]
            ok &= (ys >= 3) & ((ys + hh) * C <= H - M - 20) & (xs >= 3) & ((xs + ww) * C <= W - M - 20)
            if ok.any():
                d = (xs * C + w / 2 - prefer[0]) ** 2 + 2 * (ys * C + h / 2 - prefer[1]) ** 2
                d[~ok] = np.inf; y, x = np.unravel_index(np.argmin(d), d.shape)
                return (int(x * C), int(y * C))
        return None

    def _where(self, L, si):
        """One place for the whole line when every shot it spans is wide (a line that crosses a cut stays put);
        narrow shots put it in the side band."""
        s = self.shots[si]; nw = self._narrow(si)
        if nw:                                                          # the side band (black or blurred fill)
            key = (L["row"], si)
            if key not in self.place:
                words, bw, bh = L["narrow"]; band = (W - nw) // 2
                left = (L["row"] % 2 == 0)
                sc = min(1.0, (band - 60) / max(bw, 1))
                x0 = int((band - bw * sc) / 2) if left else int(W - band + (band - bw * sc) / 2)
                self.place[key] = ("n", x0, int(H * 0.5 - bh * sc / 2), sc)
            return self.place[key]
        whole = all(not self._narrow(j) for j in L["span"])
        key = (L["row"], "w", "all" if whole else si)
        if key in self.place:
            return self.place[key]
        words, bw, bh = L["wide"]
        if whole:
            a, b = L["on"], L["off"]
        else:
            a, b = max(L["on"], s["start"]), min(L["off"], s["end"])
        q = None
        for sc in (1.0, 0.85, 0.72):
            q = self._free(a, b, bw * sc + 40, bh * sc + 40, (W / 2, 260))
            if q:
                break
        p = ("w", q[0] + 20, q[1] + 20, sc) if q else ("w", W // 2 - bw // 2, 120, 0.72)
        self.place[key] = p
        return p

    # ---- per frame ------------------------------------------------------------------------------------------------
    def numb(self, t):
        """0..1: how drained of colour the picture is (under the hollow words; warmth back at the turn)."""
        v = 0.0
        for L in self.lines:
            n = L["sp"].get("numb", 0.0)
            for i in L["sp"].get("hollow", []):
                a = L["wt"][i]
                v = max(v, n * ss(a, a + 1.2, t) * (1 - ss(L["off"] - 0.8, L["off"] + 0.4, t)))
        return v

    def warmth(self, t):
        """the turn (row 31): a faint tungsten lift of the picture, no red (dark gold)."""
        v = 0.0
        for L in self.lines:
            n = L["sp"].get("glow", 0.0)
            if n and L["on"] <= t < L["off"] + 1.5:
                i = min(L["sp"].get("warm", [0]) or [0]); a = L["wt"].get(i, L["on"])
                v = max(v, n * ss(a, a + 1.5, t) * (1 - ss(L["off"] - 0.5, L["off"] + 1.5, t)))
        return v

    def apply(self, x, t):
        si = self._shot(t)
        if si is None:
            return x
        nb, wm = self.numb(t), self.warmth(t)
        if nb > 0.003:                                                  # numb: the room loses its colour
            g = (0.3 * x[0] + 0.59 * x[1] + 0.11 * x[2])[None]
            x = x + (g - x) * nb
        if wm > 0.003:                                                  # warmth back (a soft amber lift)
            x = (x * (1 + wm * torch.tensor([0.06, 0.04, -0.06], device=dev).view(3, 1, 1))).clamp(0, 1)
        for L in self.lines:
            if L["on"] <= t < L["off"]:
                self._draw(x, L, si, t)
        return x

    def _draw(self, x, L, si, t):
        p = self._where(L, si); mode, X0, Y0, sc = p
        words = (L["narrow"] if mode == "n" else L["wide"])[0]
        op = ss(L["on"], L["on"] + 0.9, t) * (1 - ss(L["off"] - L["fd"], L["off"], t))   # in once; never again at a cut
        sp = L["sp"]; v = self.voice(t) if t < L["end"] + 0.6 else 0.0
        drift = -8 * ss(L["on"], L["off"], t)
        for n_, q in enumerate(words):
            i = q["i"]; S = q["s"]; a_t = L["wt"][i]; e_t = L["we"][i]
            singing = a_t - 0.06 <= t <= e_t + 0.12
            sung = ss(a_t - 0.06, a_t + 0.08, t)                        # 0 before its time, 1 once it has been sung
            if singing:
                b = 0.62 + 0.38 * v                                     # lit by the voice, blinking with it
            else:
                b = 0.34 + (0.16 + 0.22 * v) * sung                     # not yet: dark steel; sung: an ember that breathes
            rate = 0.012 + 0.07 * (1 - v) * sung                        # the struggle: dropouts when the voice falls away
            b *= self.stutter(t, n_ % 4, rate)
            fill, oa, ocol = 1.0, 0.0, HOLLOW
            warm = i in sp.get("warm", [])
            if i in sp.get("hollow", []):                               # sung lit, then the light inside dies -> an outline
                d = ss(a_t + 0.3, max(e_t, a_t + 1.0) + 0.6, t)
                if 0.05 < d < 0.95:
                    b *= self.stutter(t + 0.37, (n_ + 1) % 4, 0.30)       # it gutters while it goes
                fill = 1 - d; oa = d * (0.75 + 0.25 * self.stutter(t + 0.11, (n_ + 2) % 4, 0.05))
                col = light(b)
            elif warm:                                                  # an empty outline that fills with amber as he asks
                u = ss(a_t - 0.1, e_t + 0.5, t)
                if sp.get("unanswered") and i in sp["unanswered"]:      # the last plea: no answer, the filament goes out
                    g = ss(sp["unanswered"][i], sp["unanswered"][i] + 2.5, t)
                    u *= 1 - g
                    if 0.02 < g < 0.98:
                        b *= self.stutter(t + 0.53, (n_ + 3) % 4, 0.25)
                fill = u; oa = 1.0; ocol = mix(STEEL, HOLLOW, 0.8)
                col = mix(AMBER_LO, AMBER, 0.25 + 0.85 * b)
            else:
                col = light(b)
            glow = max(0.0, (b - 0.70) / 0.30) * fill if singing else 0.0
            self._paste(x, S, X0 + q["x"] * sc, Y0 + q["y"] * sc + drift, sc, fill * op, oa * op, col, ocol, op,
                        glow * op, AMBER if warm else BLOOM)

    def _paste(self, x, S, X, Y, sc, fa, oa, col, ocol, bed, glow, gcol):
        if fa <= 0.003 and oa <= 0.003 and bed <= 0.003:
            return
        if sc != 1.0:
            key = ("_sc", round(sc, 3))
            if key not in S:
                hh, ww = max(1, int(S["h"] * sc)), max(1, int(S["w"] * sc))
                rs = lambda v: F.interpolate(v[None, None], (hh, ww), mode="area")[0, 0]
                S[key] = dict(a=rs(S["a"]), o=rs(S["o"]), halo=rs(S["halo"]), bed=rs(S["bed"]), w=ww, h=hh)
            S = S[key]
        X, Y = int(round(X)), int(round(Y)); h, w = S["h"], S["w"]
        x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X + w, W), min(Y + h, H)
        if x1 <= x0 or y1 <= y0:
            return
        sl = (slice(y0 - Y, y1 - Y), slice(x0 - X, x1 - X))
        reg = x[:, y0:y1, x0:x1]
        reg.mul_(1 - S["bed"][sl] * 0.92 * bed)                         # the deep dark bed: strong dark contrast
        if glow > 0.003:                                                # the bloom of a lit tube on the sung peaks
            g = torch.tensor(gcol, device=dev).view(3, 1, 1)
            reg.add_(g * (S["halo"][sl] * 0.55 * glow)).clamp_(0, 1)
        c = torch.tensor(col, device=dev).view(3, 1, 1); oc = torch.tensor(ocol, device=dev).view(3, 1, 1)
        reg += (oc - reg) * (S["o"][sl] * oa).clamp(0, 1)
        reg += (c - reg) * (S["a"][sl] * fa).clamp(0, 1)


def mix(a, b, u):
    u = min(max(u, 0.0), 1.0)
    return tuple(p + (q - p) * u for p, q in zip(a, b))


def light(b):
    """brightness 0..1 -> the tube's colour: dark steel, cold white, then white on the peak."""
    return mix(STEEL, COLD, b / 0.85) if b < 0.85 else mix(COLD, WHITE, (b - 0.85) / 0.15)
