"""19 Home Sweet Home: "Written in the haze" (own layer, 2026-12-01, third concept; the sewn thread/house version is
setup/layers/layer_19.thread.py, rejected: "the home looks silly", then "don't draw a home").

Idea: nothing is drawn on top of the room; the room does it. the venue's stage is full of haze, lit blue, magenta and
green, and in this cut the keys player at the piano has a wall of lit smoke beside her in most shots. The few lines that
are shown condense out of that smoke on the sung word, take the colour of the light that is in it, light the haze around
them (the halo is multiplied by the real haze density, so it only blooms where there is smoke to catch it), and breathe
back into it when the line is done. The 1985 video's one borrowable image (music_video.md) is "a single piano light that
opens to a whole room of people": the only warm light of the song is in the haze. A faint warm glow in the smoke beside
the piano in the intro; then "home" is the one word with warmth in it, warmer each chorus; and from the long piano shot
of the last minute the haze itself warms, until at the build (231.02) and the peak (234.08) the whole room's air is warm.
No object, no icon, nothing drawn: words, smoke and light.
Acts (on the word that says it): HIGH rises and LOW sinks in the smoke; the first words of row 8 thin away and leave the
last one alone; WINDING rides a slow wave; LIGHTS flares the haze; FALLING drops through the smoke trailing it; SEAMS
splits along its middle and comes apart into haze; FREE is let go and rises away.
Words: metadata/timing/19.json rows (all confirmed after the band leader's review); word times used as they are (no
overrides here; 12-02 the "home" lines 16, 20, 36-38 were re-timed in that file and the blocks follow them). Rows
whose words have no duration (31-34, 39, 40, 43, 44) are not shown. Key words ~90 px caps, small ~63 px.
API: L = Layer("19"); x = L.apply(x, t)  (x: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, os, sys
import numpy as np, torch
import torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R = r"$VIBECUT_SHOW_ROOT"
sys.path.insert(0, os.path.join(R, "setup"))
import people_map as PM

dev = "cuda"; W, H = 2560, 1440
KEY, SMALL = 128, 90                       # Script MT Bold: caps about 90 px (key) and 63 px (small)
LS = 4                                     # haze map scale (640 x 360)
HZ = [0.20, 0.22, 0.010, 0.025]            # haze: brightness floor, span; texture floor, span
AMBER_CORE = (1.0, 0.86, 0.66); AMBER_HALO = (1.0, 0.62, 0.30); WARM_LIGHT = (1.0, 0.78, 0.50)

# ---- lines shown (2026-12-02, taps): metadata/timing/19.json is now the band leader's own taps (every line confirmed), so
# every line is shown, on its file times. Keys are LINE INDICES of that file (not rows: row 38 is sung twice, lines 38 and
# 39; rows >= 39 are lines + 1). key = word indices drawn big; fx = {word index: act}; warm = warmth of its "home" words;
# drop = word indices not drawn. A line with "words_spread" has no real word times: it condenses whole on its tap (line
# start); its act still runs on the file's time of the word.
SHOW = {
    0: dict(key=[4]),                                   # row 0
    1: dict(key=[4]),                                   # row 1 (spread)
    2: dict(key=[5], fx={5: "rise"}),                   # row 2 (spread): HIGH rises
    3: dict(key=[5], fx={5: "sink"}, warm=0.30),        # row 3 (spread): LOW sinks
    4: dict(key=[4]),
    5: dict(key=[6]),
    6: dict(key=[3]),
    7: dict(key=[2]),
    8: dict(key=[2], fx={0: "leave", 1: "leave"}),      # the first words thin away, the last is left alone
    9: dict(key=[4]),
    10: dict(key=[4]),
    11: dict(key=[3]),                                  # spread
    12: dict(key=[2]),
    13: dict(key=[2, 3], fx={2: "wind"}, drop=[1]),     # spread; WINDING rides a wave
    14: dict(key=[3]),
    15: dict(key=[3]),
    16: dict(key=[0, 2], warm=0.45),
    17: dict(key=[0]),                                  # spread
    18: dict(key=[3]),                                  # spread
    19: dict(key=[3]),
    20: dict(key=[0, 2], warm=0.55),
    21: dict(key=[4]),
    22: dict(key=[3]),
    23: dict(key=[2], fx={2: "flare"}),                 # LIGHTS flares the haze
    24: dict(key=[0, 4], fx={0: "fall"}),               # FALLING drops through the smoke
    25: dict(key=[4, 5]),
    26: dict(key=[3]),
    27: dict(key=[1]),                                  # spread
    28: dict(key=[2]),
    29: dict(key=[2], fx={2: "tear"}),                  # spread; SEAMS splits and comes apart
    30: dict(key=[3]),
    31: dict(key=[3]),
    32: dict(key=[0, 2], warm=0.62),
    33: dict(key=[0]),
    34: dict(key=[3]),
    35: dict(key=[3], fx={3: "release"}),               # FREE is let go and rises away
    36: dict(key=[0, 2], warm=0.70),
    37: dict(key=[0, 2], warm=0.75),
    38: dict(key=[0, 2], warm=0.80),                    # row 38, first time
    39: dict(key=[0, 2], warm=0.85),                    # row 38 again (keys sings one more)
    40: dict(key=[3]),                                  # row 39 (spread)
    41: dict(key=[3]),                                  # row 40
    42: dict(key=[0, 2], warm=0.90, drop=[3]),          # row 41 ("yeah" held long: not drawn)
    43: dict(key=[3]),                                  # row 42 (spread)
    44: dict(key=[3], fx={3: "release"}),               # row 43: FREE again
    45: dict(key=[0, 2], warm=0.95),                    # row 44
}
# groups: lines that share one block (a couplet) while they are on screen; a group is split into one block per shot it
# spans, so a word always sits in the shot it is sung in (a word sung after a cut is placed in the next shot's block;
# words sung before the block's cut are already there). A line stays HOLD s after its last word, until the next group.
GROUPS = [[0, 1], [2, 3], [4, 5], [6], [7, 8], [9], [10, 11], [12, 13], [14, 15], [16], [17], [18], [19, 20], [21, 22],
          [23, 24], [25, 26], [27, 28], [29, 30], [31], [32], [33], [34], [35], [36], [37], [38], [39], [40, 41], [42],
          [43, 44], [45]]
HOLD, EXIT, MIN_CARRY, OVERLAP, SNAP = 1.2, 0.6, 0.8, 0.45, 0.25   # SNAP: a word starting this close to a cut condenses in the next shot (no 1-frame flashes)     # OVERLAP: a line may still breathe out while the next condenses (elsewhere)
BAND = 300                                             # a 4:3 shot's picture is x 320..2240: the black side bands are 320 wide
HAZE_NPZ = os.path.join(R, "setup", "layers", "assets_19", "haze_shots.npz")     # mean haze per shot (setup/layers/assets_19/haze_shots.py)


# ---- the warm light in the haze: (t, strength) keyframes, eased between; 0 = none. Cuts in the list are the plan's.
WARM = [(0, 0), (6.0, 0), (9.0, 0.42), (12.3, 0.42), (12.95, 0.0),                      # the piano intro, keys alone
        (210.5, 0), (213.5, 0.12), (222.5, 0.32), (229.5, 0.40), (231.0, 0.42),         # the long piano shot -> the build
        (231.5, 0.75), (234.0, 0.80), (234.5, 1.0), (240.0, 1.0)]                      # the build, the peak: the room


# where the warm light sits in each shot of the warm passages: shot start -> (x, y, radius, radius at the peak)
GLOW = {0.0: (1700, 850, 560, 560),                     # 12-01: the song now opens on the 4:3 keys shot at 0 (was 4.97): smoke right of her
        4.97: (1760, 1000, 560, 560), 210.5: (1850, 950, 620, 800), 223.3: (700, 650, 560, 900),
        229.5: (1800, 820, 640, 900), 231.0: (1800, 820, 700, 1250), 232.6: (1100, 450, 900, 1300),
        234.1: (650, 650, 1100, 1500), 235.6: (1050, 600, 1300, 1600)}


# ---- sparks off the keys (band leader 12-01): at ~3:50 the keys player runs her right hand down the keyboard (a
# glissando from the top). Her hand, tracked frame by frame on the Nikon (shots 62/63, N_keys43 4:3, 229.5-232.6):
# it leaves its place at x 225 at 230.57 and slides along the keys to the left edge of the frame by 230.80, then lifts
# off (the keys stem's run is 230.57-230.85). Small warm-white sparks are struck from the keys' top edge exactly under
# the moving hand, in the room's light (the warm light the layer puts in the haze for the build), hop a little, fall
# with gravity in front of the keyboard and fade, cooling from white-hot to gold. Only during the run; nothing on her.
# HAND: (song time, Nikon source x of the hand on the keys); KEY_Y: Nikon source y of the keys' top edge under it.
HAND = [(230.567, 225), (230.600, 205), (230.634, 182), (230.667, 160), (230.701, 135), (230.734, 105), (230.767, 75), (230.801, 50)]
KEY_Y = 1219
SPARK_N = 240
# band leader 12-01: "beautiful but hard to notice... also when the hand returns? or more dusts": more sparks, a bit bigger,
# and a second run as the hand comes back up the keys (Nikon frames: x ~20 at 231.70 -> ~250 at 231.93), thrown right;
# those die before the cut to the next shot at 232.60.
HAND2 = [(231.70, 20), (231.78, 100), (231.85, 180), (231.93, 250)]
SPARK_N2 = 160
SPARK_T = (230.56, 232.58)                                  # first spark .. last one gone


def ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a))) if b > a else float(x >= b)
    return u * u * (3 - 2 * u)


def gk(sig):
    r = max(1, int(sig * 3)); k = torch.exp(-(torch.arange(-r, r + 1, device=dev, dtype=torch.float32) / sig) ** 2 / 2)
    return k / k.sum(), r


def gblur(m, sig):
    """separable gaussian blur of [C, h, w]"""
    if sig <= 0.3:
        return m
    k, r = gk(sig); C = m.shape[0]
    y = F.conv2d(F.pad(m[None], (r, r, 0, 0), mode="replicate"), k.view(1, 1, 1, -1).repeat(C, 1, 1, 1), groups=C)
    y = F.conv2d(F.pad(y, (0, 0, r, r), mode="replicate"), k.view(1, 1, -1, 1).repeat(C, 1, 1, 1), groups=C)
    return y[0]


def periodic_noise(n=512, beta=2.4, seed=0):
    rng = np.random.RandomState(seed); w = rng.randn(n, n)
    fx = np.fft.fftfreq(n)[None]; fy = np.fft.fftfreq(n)[:, None]; f = np.sqrt(fx ** 2 + fy ** 2); f[0, 0] = 1
    z = np.real(np.fft.ifft2(np.fft.fft2(w) / f ** (beta / 2))); z = (z - z.mean()) / z.std()
    return torch.from_numpy(z.astype(np.float32)).to(dev)


class Layer:
    def __init__(self, song="19"):
        tm = json.load(open(os.path.join(R, "metadata", "timing", f"{song}.json"), encoding="utf-8"))
        self.lines = tm["lines"]                           # by line index (row 38 is in it twice)
        fx = json.load(open(os.path.join(R, "metadata", "specs", f"{song}-fx.json"), encoding="utf-8"))
        self.font_path = fx["font"]; self.font = {}
        plan = json.load(open(os.path.join(R, "_derived", "check", "director", f"{song}-plan.json"), encoding="utf-8"))
        self.cuts = [s["start"] for s in plan["shots"]] + [plan["shots"][-1]["end"]]
        self.aspect = {s["start"]: s.get("aspect", "16:9") for s in plan["shots"]}
        self.pm = PM.load(song)
        self.S0 = float(plan.get("start_at", 0.0))         # the people map is in VIDEO time (the video starts at this song time)
        self.N = [periodic_noise(seed=s) for s in (1, 2, 3)]                 # x-, y-displacement, dissolve
        self.NS = torch.stack(self.N)[None]
        self.hz = None; self.hz_t = None; self.hz_shot = None; self.air = None
        self.plan_shots = plan["shots"]
        self.build()
        self.build_sparks()

    # ---------------------------------------------------------------- helpers
    def shot(self, t):
        i = int(np.searchsorted(self.cuts, t + 1e-3)) - 1; i = max(0, min(len(self.cuts) - 2, i))
        return self.cuts[i], self.cuts[i + 1]

    def word_sprite(self, text, size):
        """mask, small glow and wide glow of one word, as one [3, h, w] tensor; pad leaves room for motion."""
        pad = int(size * 0.75); s = 2
        f2 = ImageFont.truetype(self.font_path, size * s); bb = f2.getbbox(text, anchor="ls")
        w = int((bb[2] - bb[0]) / s + 2 * pad); h = int(size * 1.25 + 2 * pad)
        base = pad + int(size * 0.92)
        m = Image.new("L", (w * s, h * s), 0); ImageDraw.Draw(m).text((pad * s - bb[0], base * s), text, font=f2, fill=255, anchor="ls")
        m = m.resize((w, h), Image.LANCZOS)
        g1 = m.filter(ImageFilter.GaussianBlur(size * 0.09)); g2 = m.filter(ImageFilter.GaussianBlur(size * 0.42))
        a = np.stack([np.asarray(m, np.float32), np.asarray(g1, np.float32) * 1.6, np.asarray(g2, np.float32) * 3.2]) / 255
        return dict(t=torch.from_numpy(np.clip(a, 0, 1.0)).to(dev), w=w, h=h, pad=pad, base=base, tw=(bb[2] - bb[0]) / s)

    def fnt(self, size):
        if size not in self.font:
            self.font[size] = ImageFont.truetype(self.font_path, size)
        return self.font[size]

    def shot_i(self, t):
        return max(0, min(len(self.cuts) - 2, int(np.searchsorted(self.cuts, t + 1e-3)) - 1))

    def words_of(self, li):
        """[(word index, text, shown from, sung till, file start, file end)] of a shown line"""
        ln = self.lines[li]; spec = SHOW[li]; out = []
        for wi, wd in enumerate(ln["words"]):
            if wi in spec.get("drop", []):
                continue
            t0 = ln["words"][0]["start"] if ln.get("words_spread") else wd["start"]
            out.append((wi, wd["w"].strip().rstrip(","), t0, wd["end"], wd["start"], wd["end"]))
        return out

    def layout(self, lis, band, maxw=1150):
        """word boxes relative to the block's anchor (left edge, baseline). In the picture: a line's words side by side,
        the 2nd line indented. In a side band: one word per row, centred on the anchor, sized down to fit the band."""
        out = []; y = 0; spw = self.fnt(SMALL).getlength(" ") * 1.1
        for k, li in enumerate(lis):
            ws = self.words_of(li); keys = SHOW[li]["key"]
            if band:
                for w in ws:
                    size = KEY if w[0] in keys else SMALL
                    tw = self.fnt(size).getlength(w[1])
                    if tw > BAND - 40:
                        size = int(size * (BAND - 40) / tw); tw = self.fnt(size).getlength(w[1])
                    out.append((li, w[0], size, -tw / 2, y, tw)); y += int(size * 0.86) + 16
                y += 26
            else:
                x = 140 * k; big = any(w[0] in keys for w in ws)
                for w in ws:
                    size = KEY if w[0] in keys else SMALL; tw = self.fnt(size).getlength(w[1])
                    if x + tw > maxw and x > 140 * k + 1:                     # a long line breaks in two, the rest indented
                        y += int((KEY if big else SMALL) * 0.86) + 22; x = 140 * k + 110
                    out.append((li, w[0], size, x, y, tw)); x += tw + spw
                y += int((KEY if big else SMALL) * 0.86) + 22
        bx0 = min(o[3] for o in out); bx1 = max(o[3] + o[5] for o in out)
        by0 = min(o[4] - o[2] * 0.72 for o in out); by1 = max(o[4] + o[2] * 0.22 for o in out)
        return out, (bx0, by0, bx1, by1)

    def place(self, si, t0, t1, box, band, hz, avoid=(), hpad=70):
        """anchor of a block. In the picture: free of heads (padded 70 px) for the block's whole time, little or no
        person under it, in the lit haze, upper part preferred; on a narrow (4:3) shot only where nobody is at all and
        there is haze, else in a side band (the side with fewer people at that edge). -> (x, y, side or None, score)"""
        s0 = self.cuts[si]; asp = self.aspect.get(s0, "16:9")
        PW = {"16:9": W, "4:3": 1920, "9:16": 810}.get(asp, W); px0, px1 = (W - PW) // 2, (W + PW) // 2
        s1 = self.cuts[si + 1]                                             # the people map is in video time; stay inside the shot
        a0 = max(t0 - 0.2, s0 + 0.14) - self.S0; a1 = max(a0, min(t1 + 0.2, s1 - 0.14) - self.S0)
        heads = self.pm.heads(a0, a1) + [list(v) for v in avoid]; people = self.pm.people(a0, a1)
        bx0, by0, bx1, by1 = box; bw, bh = bx1 - bx0, by1 - by0
        hzm = hz.get(f"s{si}")
        if not band:
            best = None
            for Y0 in range(40, int(H - 40 - bh), 20):
                for X0 in range(px0 + 40, int(px1 - 40 - bw), 20):
                    X1, Y1 = X0 + bw, Y0 + bh
                    if any(X0 - hpad < h[2] and X1 + hpad > h[0] and Y0 - hpad < h[3] and Y1 + hpad > h[1] for h in heads):
                        continue
                    ov = sum(max(0, min(X1 + 20, p[2]) - max(X0 - 20, p[0])) * max(0, min(Y1 + 20, p[3]) - max(Y0 - 20, p[1])) for p in people) / (bw * bh)
                    if PW < W and ov > 0:
                        continue
                    hv = float(hzm[int(Y0 / 16):int(Y1 / 16) + 1, int(X0 / 16):int(X1 / 16) + 1].mean()) if hzm is not None else 0.3
                    sc = hv - 2.5 * ov - 0.3 * Y0 / H
                    if best is None or sc > best[0]:
                        best = (sc, X0, Y0, hv, ov)
            if best is None and PW == W and hpad > 20:                         # crowded: closer to the heads (never on one)
                return self.place(si, t0, t1, box, band, hz, avoid, hpad=20)
            if best is not None and (PW == W or best[3] >= 0.12):
                return best[1] - bx0, best[2] - by0, None, best
            if PW == W:
                return 600 - bx0, 200 - by0, None, None                       # nowhere free: the check reports it
            return None, None, "band", None

        def crowd(xa, xb):
            return sum(max(0, min(xb, p[2]) - max(xa, p[0])) * max(0, p[3] - p[1]) for p in people)
        side = "L" if crowd(px0, px0 + 420) <= crowd(px1 - 420, px1) else "R"
        cx = px0 / 2 if side == "L" else (px1 + W) / 2
        Y0 = max(110, int((H - bh) / 2 - 140))
        return cx, Y0 - by0, side, None

    def build(self):
        """GROUPS -> one block per shot they span (a word always sits in the shot it is sung in), laid out and placed"""
        hz = dict(np.load(HAZE_NPZ)) if os.path.exists(HAZE_NPZ) else {}
        self.blocks = []; self.report = []
        gs = [min(w[2] for li in g for w in self.words_of(li)) for g in GROUPS]
        for gi, g in enumerate(GROUPS):
            last = max(w[3] for li in g for w in self.words_of(li))
            ge = last + HOLD if gi + 1 == len(GROUPS) else min(last + HOLD, gs[gi + 1] + OVERLAP)
            if ge < last + 0.2:
                print(f"layer_19: lines {g} go {last + 0.2 - ge:.2f} s early (the next line starts)", file=sys.stderr)
            i0, i1 = self.shot_i(gs[gi]), self.shot_i(ge - 1e-3)
            for si in range(i0, i1 + 1):
                s0, s1 = self.cuts[si], self.cuts[si + 1]
                lis = [li for li in g if self.words_of(li)[0][2] < s1 and max(w[3] for w in self.words_of(li)) + HOLD > s0]
                if si > i0 and len(lis) > 1:                                   # after a cut, a line already sung does not follow
                    lis = [li for li in lis if max(w[3] for w in self.words_of(li)) > s0 - 0.1] or lis[-1:]
                last_shot = si == i1
                new = any(s0 - SNAP <= w[2] < (s1 if last_shot else s1 - SNAP) for li in lis for w in self.words_of(li))
                if not lis or (si > i0 and not new and min(ge, s1) - s0 < MIN_CARRY):
                    continue                                                   # all sung, just ending: it ends at the cut
                asp = self.aspect.get(s0, "16:9")
                t0 = max(s0, min(w[2] for li in lis for w in self.words_of(li)) - 0.1); t1 = min(ge, s1)
                lay, box = self.layout(lis, False, 1150 if asp == "16:9" else 950)
                avoid = [b_["box"] for b_ in self.blocks if b_["s0"] == s0 and b_["out"] > t0 and not b_["band"]]
                ax, ay, side, sc = self.place(si, t0, t1, box, False, hz, avoid)
                if side is not None:                                           # narrow shot: a narrower block in the haze?
                    lay, box = self.layout(lis, False, 560)
                    ax, ay, side, sc = self.place(si, t0, t1, box, False, hz, avoid)
                if side is not None:
                    lay, box = self.layout(lis, True)
                    ax, ay, side, sc = self.place(si, t0, t1, box, True, hz)
                    prev = [b_ for b_ in self.blocks if b_["s0"] == s0 and b_["out"] > t0 and b_["band"] == side]
                    if prev:                                                   # the band is taken by the line before: the other one
                        side = "R" if side == "L" else "L"; asp_w = {"4:3": 1920, "9:16": 810}[asp]
                        ax = (W - asp_w) / 4 if side == "L" else W - (W - asp_w) / 4
                words = []
                for (li, wi, size, dx, dy, tw) in lay:
                    w = next(v for v in self.words_of(li) if v[0] == wi)
                    if w[2] >= (s1 if last_shot else s1 - SNAP):              # sung after (or on) this cut: the next shot's block
                        continue
                    spr = self.word_sprite(w[1], size)
                    words.append(dict(sp=spr, x=ax + dx - spr["pad"], y=ay + dy - spr["base"], t0=w[2], t1=w[3], ft0=w[4], ft1=w[5],
                                      size=size, key=(li, wi), txt=w[1], fx=SHOW[li].get("fx", {}).get(wi), pre=w[2] < s0 - SNAP))
                if not words:
                    continue
                out = s1 if ge >= s1 - 0.04 else ge
                bx = (ax + box[0], ay + box[1], ax + box[2], ay + box[3])
                self.blocks.append(dict(shot=s0, s0=s0, s1=s1, out=out, cut=out >= s1 - 0.04, exit=EXIT, words=words, box=bx,
                                        col=None, warm=max(SHOW[li].get("warm", 0.0) for li in lis), band=side, lines=lis))
                self.report.append((round(s0, 2), asp, lis, side, None if sc is None else (round(sc[3], 2), round(sc[4], 3)),
                                    [int(v) for v in bx], round(out, 2)))
        for b in self.blocks:                                                  # sanity: every word shows inside its block
            for w in b["words"]:
                assert w["t0"] < b["s1"] and (w["pre"] or w["t0"] < b["out"]) and w["t0"] > b["s0"] - SNAP - 3, (b["s0"], w["txt"], w["t0"])

    # ---------------------------------------------------------------- the haze (per frame, low resolution)
    def haze(self, x, t):
        """haze density 0..1 at 640 x 360 (bright, soft, texture-free areas), and the blurred low-res picture"""
        s = F.avg_pool2d(x[None], LS)[0]
        V = s.mean(0, keepdim=True)
        Vb = gblur(V, 7.0); Vs = gblur(V, 1.2)
        det = gblur((V - Vs).abs(), 4.0) + 0.5 * gblur((Vs - Vb).abs(), 4.0)
        hz = ((Vb - HZ[0]) / HZ[1]).clamp(0, 1) * (1 - ((det - HZ[2]) / HZ[3]).clamp(0, 1))
        hz = gblur(hz, 3.0)
        self.air = gblur(1 - ((det - 0.006) / 0.02).clamp(0, 1), 4.0)           # smooth, untextured space, lit or not
        c0 = self.shot(t)[0]
        if self.hz is not None and self.hz_shot == c0:                      # calm the flicker inside a shot
            hz = self.hz * 0.6 + hz * 0.4
        self.hz, self.hz_shot = hz, c0
        return hz, gblur(s, 10.0)

    def people_mask(self, t, inset=0.0, soft=12.0):
        """1 = nobody there. inset shrinks the person boxes (their corners are mostly air); heads always padded."""
        m = torch.ones(1, H // LS, W // LS, device=dev)
        for b in self.pm.people(t - self.S0 - 0.13, t - self.S0 + 0.13):
            x0, y0, x1, y1 = b; dx, dy = (x1 - x0) * inset, (y1 - y0) * inset * 0.5
            x0, y0, x1, y1 = [int(v / LS) for v in (x0 + dx, y0 + dy, x1 - dx, y1 - dy)]
            m[:, max(0, y0 - 4):max(0, y1 + 4), max(0, x0 - 4):max(0, x1 + 4)] = 0
        for b in self.pm.heads(t - self.S0 - 0.13, t - self.S0 + 0.13):
            x0, y0, x1, y1 = [int(v / LS) for v in b]
            m[:, max(0, y0 - 8):max(0, y1 + 8), max(0, x0 - 8):max(0, x1 + 8)] = 0
        return gblur(m, soft)

    def noise(self, u, v, chans):
        """bilinear samples of the periodic noises at (u, v) noise-pixel coordinates (any shape)"""
        u, v = torch.broadcast_tensors(torch.remainder(u, 511.0), torch.remainder(v, 511.0))
        g = torch.stack([(u + 0.5) / 512 * 2 - 1, (v + 0.5) / 512 * 2 - 1], -1)[None]
        S = F.grid_sample(self.NS[:, list(chans)], g, mode="bilinear", padding_mode="border", align_corners=False)[0]
        return [S[i] for i in range(len(chans))]

    # ---------------------------------------------------------------- one word
    def draw_word(self, x, b, w, t, hz_full, col_core, col_halo, k_block, flare=1.0, seat=0.28):
        sp = w["sp"]; size = w["size"]
        if w["pre"]:
            p = 1.0
        else:
            p = ss(w["t0"] - 0.08, w["t0"] + 0.40, t)
        if p <= 0:
            return x
        q = 0.0; dy = 0.0; fxname = w["fx"]; tear = 0.0; wave = 0.0
        if not b["cut"]:
            q = ss(b["out"] - b.get("exit", 0.75), b["out"], t)
        if fxname == "rise":
            dy = -46 * ss(w["ft0"] + 0.1, w["ft1"] + 0.9, t)
        elif fxname == "sink":
            dy = 40 * ss(w["ft0"] + 0.1, w["ft1"] + 0.9, t)
        elif fxname == "leave":                                         # thins away and leaves the last word alone
            ta = next(v["ft0"] for v in b["words"] if v["key"] == (w["key"][0], 2))
            q = max(q, ss(ta + 0.35, ta + 1.25, t))
        elif fxname == "wind":
            wave = ss(w["ft0"], w["ft0"] + 0.6, t)
        elif fxname == "fall":
            u = max(0.0, t - (w["ft0"] + 0.5)); dy = min(300.0, 230 * u * u); q = max(q, ss(0.7, 1.35, u))
        elif fxname == "tear":
            tear = ss(w["ft0"] + 0.62, w["ft0"] + 1.12, t)
        elif fxname == "release":
            u = max(0.0, t - (w["ft1"] + 0.25)); dy = -70 * ss(0, 1.6, u); q = max(q, ss(0.3, 1.5, u))
        if q >= 1.0:
            return x
        x0, y0 = int(round(w["x"])), int(round(w["y"] + dy)); hh, ww = sp["h"], sp["w"]
        X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + ww), min(H, y0 + hh)
        if X1 <= X0 or Y1 <= Y0:
            return x
        gy = torch.arange(Y0, Y1, device=dev, dtype=torch.float32)[:, None]; gx = torch.arange(X0, X1, device=dev, dtype=torch.float32)[None, :]
        # smoke displacement: strong while it condenses or breathes out, a whisper while it holds
        A = 26 * (1 - p) ** 1.5 + 40 * q + 1.0 + 10 * tear
        # smooth noise, sampled bilinearly; it drifts up slowly like the smoke does
        sd = 17 * w["key"][0] + 5 * w["key"][1]
        dxn, dyn = self.noise((gx + sd * 13) / 6.0, (gy + 40 * t + sd * 7) / 6.0, (0, 1))
        nd = self.noise((gx + sd * 11) / 9.0, (gy + 60 * t) / 9.0, (2,))[0]
        u = gx - x0 + dxn * A; v = gy - y0 + dyn * A - 30 * q
        if wave:
            v = v + wave * 14 * torch.sin((gx - x0) / 95.0 * math.pi - t * 2.4)
        if tear:                                                        # the word splits along its middle and parts
            mid = sp["base"] - size * 0.26
            v = v + torch.where(v < mid, 1.0, -1.0) * 22 * tear
        g = torch.stack([u / ww * 2 - 1, v / hh * 2 - 1], -1)[None]
        S = F.grid_sample(sp["t"][None], g, mode="bilinear", padding_mode="zeros", align_corners=False)[0]
        M, G1, G2 = S[0:1], S[1:2], S[2:3]
        # condensing / dissolving: the letters fill in where the smoke noise lets them
        thr = min(1.0, p * 1.25) * 2.6 - 1.3 - q * 2.6
        vis = ((thr - nd * 0.5) / 0.6 + 0.5).clamp(0, 1)[None] if (p < 1 or q > 0) else torch.ones_like(M)
        if tear:
            mid = sp["base"] - size * 0.26 + y0
            vis = vis * (1 - tear * torch.exp(-((gy - mid) / (10 + 40 * tear)) ** 2)[None] * (0.6 + 0.4 * (nd[None] > 0).float()))
            vis = vis * (1 - ss(0.55, 1.0, tear))
        soft = (1 - p) * 0.8 + q * 0.7 + tear * 0.6
        core = (M * (1 - soft) + G1 * 0.55 * soft) * vis
        reg = x[:, Y0:Y1, X0:X1]
        hzr = hz_full[:, Y0:Y1, X0:X1]
        k = k_block * (1 - q)
        reg = reg * (1 - seat * G1 * vis * k)                            # a breath of shadow under the letters (deeper on bright smoke)
        halo = (0.20 * G1 + (0.10 + 0.55 * hzr) * G2 * flare) * vis * k   # light that the smoke catches
        reg = reg + col_halo.view(3, 1, 1) * halo * (1 - reg * 0.5)
        a = (core * 0.94 * k).clamp(0, 1)
        reg = reg * (1 - a) + col_core.view(3, 1, 1) * a
        x[:, Y0:Y1, X0:X1] = reg
        return x

    # ---------------------------------------------------------------- the warm light in the haze
    def warm_k(self, t):
        for (a, ka), (b, kb) in zip(WARM[:-1], WARM[1:]):
            if a <= t < b:
                return ka + (kb - ka) * ss(a, b, t)
        return 0.0

    def draw_warm(self, x, t, hz, k):
        """a warm light inside the smoke beside the piano: amber light added in proportion to how bright the smoke is
        there (its wisps catch it, the gaps do not), falling off from the source; it widens with k. Never on people."""
        c0 = self.shot(t)[0]; g = GLOW.get(round(c0, 2))
        if g is None:
            return x
        cx, cy, r0, r1 = g; Rr = r0 + (r1 - r0) * ss(0.45, 1.0, k)
        pm = F.interpolate((self.people_mask(t, inset=0.12, soft=7.0) * (0.4 + 0.6 * hz))[None], size=(H, W), mode="bilinear", align_corners=False)[0]
        gy = torch.arange(H, device=dev, dtype=torch.float32)[:, None]; gx = torch.arange(W, device=dev, dtype=torch.float32)[None, :]
        fall = torch.exp(-(((gx - cx) ** 2 + (gy - cy) ** 2) / (Rr * Rr)) * 1.6)[None]
        if self.aspect.get(c0, "16:9") == "4:3":                               # the black sides of a 4:3 shot stay black
            fall[:, :, :325] = 0; fall[:, :, 2235:] = 0
        val = x.max(0, keepdim=True)[0]
        amber = torch.tensor(WARM_LIGHT, device=dev).view(3, 1, 1)
        add = amber * (min(1.0, k) * 1.15) * fall * pm * (0.20 + 0.80 * val)
        return 1 - (1 - x) * (1 - add.clamp(0, 1))                              # screen: light, never paint

    # ---------------------------------------------------------------- sparks off the keys
    def to_out(self, t, sx, sy):
        """Nikon source px -> output px for the shot at t (the renderer's framing: log zoom, eased centre, no sway)."""
        s = next((s for s in self.plan_shots if s["start"] <= t < s["end"]), None)
        if s is None or s["camera"] != "Nikon" or s.get("panels"):
            return None
        PW = {"16:9": 2560, "4:3": 1920, "9:16": 810}.get(s.get("aspect", "16:9"), 2560)
        r0, r1 = s["rect_start_px"], s["rect_end_px"]; u = min(1.0, max(0.0, (t - s["start"]) / max(1e-6, s["end"] - s["start"])))
        w = math.exp(math.log(r0[2] - r0[0]) + (math.log(r1[2] - r1[0]) - math.log(r0[2] - r0[0])) * u); e = u * u * (3 - 2 * u)
        cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e
        cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
        w = min(w, 3840, 2160 * PW / H); h = w * H / PW
        x0 = min(max(cx - w / 2, 0), 3840 - w); y0 = min(max(cy - h / 2, 0), 2160 - h); k = PW / w
        return (W - PW) / 2 + (sx - x0) * k, (sy - y0) * k, k, (W - PW) / 2, (W + PW) / 2

    def build_sparks(self):
        rng = np.random.RandomState(1908)
        ht = np.array([p[0] for p in HAND]); hx = np.array([p[1] for p in HAND], float)
        n = SPARK_N; tb = np.sort(rng.uniform(ht[0] + 0.008, ht[-1], n))
        h2t = np.array([p[0] for p in HAND2]); h2x = np.array([p[1] for p in HAND2], float); n2 = SPARK_N2
        tb2 = np.sort(rng.uniform(h2t[0] + 0.008, h2t[-1], n2))
        self.sp = dict(tb=np.concatenate([tb, tb2]),
                       sx=np.concatenate([np.interp(tb, ht, hx) - 8 + rng.normal(0, 7, n), np.interp(tb2, h2t, h2x) + 8 + rng.normal(0, 7, n2)]),
                       sy=KEY_Y + rng.uniform(-4, 3, n + n2),
                       vx=np.concatenate([-rng.uniform(80, 460, n) + rng.normal(0, 110, n),     # thrown the way the hand goes (left)
                                          rng.uniform(80, 460, n2) + rng.normal(0, 110, n2)]),  # ... and right on the way back
                       vy=-rng.uniform(60, 330, n + n2),                          # a small hop: the peak stays near the keys
                       life=np.concatenate([rng.uniform(0.5, 1.15, n), np.minimum(rng.uniform(0.4, 0.7, n2), 232.55 - tb2)]),
                       size=rng.uniform(0.85, 1.4, n + n2), ph=rng.uniform(0, 6.28, n + n2))

    def draw_sparks(self, x, t):
        if not (SPARK_T[0] <= t <= SPARK_T[1]):
            return x
        m = self.to_out(t, 0.0, 0.0)
        if m is None:
            return x
        _, _, k, xl, xr = m
        P = self.sp; G, DR = 1500.0, 1.6                                    # gravity (output px/s^2), air drag (1/s)
        pts, wts, cols = [], [], []
        hot, gold = np.array([1.0, 0.97, 0.86]), np.array([1.0, 0.70, 0.30])
        for j in range(len(P["tb"])):
            for q in range(6):                                               # a short streak: 6 samples over 1/45 s
                tq = t - q / (6 * 45.0); tau = tq - P["tb"][j]
                if tau < 0 or tau > P["life"][j]:
                    continue
                o = self.to_out(P["tb"][j], P["sx"][j], P["sy"][j])
                if o is None:
                    continue
                f = (1 - math.exp(-DR * tau)) / DR
                px = o[0] + P["vx"][j] * f; py = o[1] + G * tau / DR + (P["vy"][j] - G / DR) * f     # v' = g - drag v
                a = tau / P["life"][j]
                b = (1 - a) ** 1.4 * (0.8 + 0.2 * math.sin(38 * tau + P["ph"][j])) * P["size"][j] * (1.0 - 0.45 * q / 6)
                if xl <= px < xr - 1 and 0 <= py < H - 1:
                    pts.append((px, py)); wts.append(b / 6 * (1.25 if q == 0 else 1.0)); cols.append(hot + (gold - hot) * min(1.0, a * 1.7))
        add = None
        if pts:
            X0, Y0 = int(max(0, min(p[0] for p in pts) - 40)), int(max(0, min(p[1] for p in pts) - 40))
            X1, Y1 = int(min(W, max(p[0] for p in pts) + 42)), int(min(H, max(p[1] for p in pts) + 42))
            cv = torch.zeros(3, Y1 - Y0, X1 - X0, device=dev)
            pp = torch.tensor(pts, device=dev, dtype=torch.float32); ww = torch.tensor(wts, device=dev, dtype=torch.float32)
            cc = torch.tensor(np.array(cols), device=dev, dtype=torch.float32)
            fx, fy = pp[:, 0] - X0, pp[:, 1] - Y0; ix, iy = fx.floor().long(), fy.floor().long(); ax, ay = fx - ix, fy - iy
            for dx_, dy_, wq in ((0, 0, (1 - ax) * (1 - ay)), (1, 0, ax * (1 - ay)), (0, 1, (1 - ax) * ay), (1, 1, ax * ay)):
                xi = (ix + dx_).clamp(0, X1 - X0 - 1); yi = (iy + dy_).clamp(0, Y1 - Y0 - 1)
                for c in range(3):
                    cv[c].index_put_((yi, xi), ww * wq * cc[:, c], accumulate=True)
            add = gblur(cv, 1.1) * 16.0 + gblur(cv, 5.0) * 70.0 + gblur(cv, 14.0) * 90.0   # hot core, glow, the haze it lights                  # the hot core and its glow
            reg = x[:, Y0:Y1, X0:X1]
            x[:, Y0:Y1, X0:X1] = 1 - (1 - reg) * (1 - add.clamp(0, 1))
        # the keys light up warm where the hand strikes them, only while it runs
        e = ss(HAND[0][0] - 0.02, HAND[0][0] + 0.06, t) * (1 - ss(HAND[-1][0] - 0.02, HAND[-1][0] + 0.18, t))
        if e > 0.01:
            hx = float(np.interp(min(t, HAND[-1][0]), [p[0] for p in HAND], [p[1] for p in HAND]))
            o = self.to_out(t, hx - 8, KEY_Y)
            if o is not None:
                cx, cy = o[0], o[1]; Rr = 70.0
                X0, X1, Y0, Y1 = int(max(xl, cx - 3 * Rr)), int(min(xr, cx + 3 * Rr)), int(max(0, cy - 3 * Rr)), int(min(H, cy + 3 * Rr))
                if X1 > X0 and Y1 > Y0:
                    gy = torch.arange(Y0, Y1, device=dev, dtype=torch.float32)[:, None]; gx = torch.arange(X0, X1, device=dev, dtype=torch.float32)[None, :]
                    g = torch.exp(-((gx - cx) ** 2 / (1.6 * Rr) ** 2 + (gy - cy) ** 2 / (0.6 * Rr) ** 2))[None]
                    lit = torch.tensor(WARM_LIGHT, device=dev).view(3, 1, 1) * g * 0.30 * e
                    reg = x[:, Y0:Y1, X0:X1]; x[:, Y0:Y1, X0:X1] = 1 - (1 - reg) * (1 - lit)
        return x

    # ---------------------------------------------------------------- one frame
    def apply(self, x, t):
        return self.draw_sparks(self.apply_words(x, t), t)

    def apply_words(self, x, t):
        act = [b for b in self.blocks if b["s0"] - 0.01 <= t < b["out"] and b["s0"] <= t < b["s1"]]
        k = self.warm_k(t)
        if not act and k <= 0.002:
            self.hz = None
            return x
        hz, blur = self.haze(x, t)
        if k > 0.002:
            x = self.draw_warm(x, t, hz, k)
        if act:
            hz_full = F.interpolate(hz[None], size=(H, W), mode="bilinear", align_corners=False)[0]
            for b in act:
                bx0, by0, bx1, by1 = b["box"]
                if b["band"]:                                                  # a side band is black: take the light of the picture beside it
                    asp = self.aspect.get(b["s0"], "16:9"); PW = {"4:3": 1920, "9:16": 810}.get(asp, W)
                    bx0, bx1 = ((W - PW) // 2, (W - PW) // 2 + 520) if b["band"] == "L" else ((W + PW) // 2 - 520, (W + PW) // 2)
                c = blur[:, int(max(0, by0 - 120) / LS):int(min(H, by1 + 120) / LS), int(max(0, bx0 - 120) / LS):int(min(W, bx1 + 120) / LS)].mean((1, 2))
                b["col"] = c if b["col"] is None or b.get("col_t", -9) < b["s0"] or abs(t - b.get("col_t", -9)) > 0.2 else b["col"] * 0.85 + c * 0.15
                b["col_t"] = t
                hue = (b["col"] / b["col"].max().clamp(min=1e-3)).clamp(0, 1)
                seat = 0.26 + 0.42 * ss(0.22, 0.6, float(b["col"].max()))
                col_core = 0.74 + 0.26 * hue
                col_halo = hue ** 1.4
                wm = b.get("warm", 0.0)
                env = 1.0 if b["cut"] else 1.0
                for w in b["words"]:
                    cc, ch = col_core, col_halo
                    if wm and w["txt"].lower().startswith("home"):
                        cc = col_core + (torch.tensor(AMBER_CORE, device=dev) - col_core) * wm
                        ch = col_halo + (torch.tensor(AMBER_HALO, device=dev) - col_halo) * wm
                    fl = 1.0
                    if w["fx"] == "flare":
                        fl = 1.0 + 2.2 * ss(w["ft0"] - 0.05, w["ft0"] + 0.25, t) * math.exp(-max(0.0, t - w["ft0"] - 0.25) / 0.6)
                    x = self.draw_word(x, b, w, t, hz_full, cc, ch, env, flare=fl, seat=seat)
        return x
