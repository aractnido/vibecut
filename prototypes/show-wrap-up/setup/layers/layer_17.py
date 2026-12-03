"""17 Cum On Feel The Noize: "Crowd Quake" (own layer, 2026-12-01).
The song was renamed from "hear" to "feel" after a crowd's roar pounded in the writer's chest, and this region once put a
stadium crowd on a seismometer. So the bar gets its own SEISMOGRAPH, drawn as flat 1970s poster stickers (soot paper, bone
ink, one dark outline, to sit with the Cooper Black lettering), and it records the real show:
  recorder  a strip of smoked paper that runs under a stylus; the trace is the real level of the drums + bass stems (the
            part of the noise you feel), so every kick is a burst. Flat while a charge is read out, wider every chorus.
            It visits: one short reading per section (RIG_SHOTS), then the last 13 seconds; it is not on screen all song.
  badge     the intensity reading as a roman numeral on the earthquake colour scale: I (not felt) in the intro and under
            the verse charge, then IV, V, VI, VII, IX, X chorus by chorus; it is stamped in when it changes and it
            splits on the last chord
  faults    every WILD of the shown rows is one hit: the word lands, a fault crack splits it and its two halves slip,
            a little more each time, and the picture jolts with it
  picture   the picture itself jolts or quakes on the intro guitar blasts, the band's entrance, the mix hits, the WILD
            hits, the start of the shout section and the last chord (the biggest)
Words: metadata/timing/17.json is now the band leader's own taps (every listed row confirmed). The song carries its
lyrics, but not all of them: SHOW below lists the rows that matter (each chorus's title line, the girls line once per
chorus, every WILD tag with real word times, each verse charge and its retort, one shrug per verse, the shout
section's calls); repeats, the long shrug rows and the four rows without real word times are left to the picture.
Every word comes in on its tapped time. A row that crosses a cut is split at the cut and each part is laid out in the
free space of its own shot (people map; SEG_AT holds the hand corrections made on frames). The first two words of
the title line always appear together. Lyric text is never written here: rows and word positions only.
API: L = Layer("17"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, os, random, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"
R = "$VIBECUT_SHOW_ROOT"
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = r"C:\Windows\Fonts\COOPBL.TTF"
W, H = 2560, 1440
INK, BONE, SOOT = (26, 20, 24), (255, 244, 214), (24, 22, 27)
CALM, GOLD, ORANGE, RED = (200, 212, 244), (255, 214, 0), (255, 150, 0), (255, 52, 20)
# intensity scale (the earthquake map colours; V is the venue lime #86BC4D): numeral -> (disc, numeral, stylus swing)
SCALE = {"I": ((191, 204, 255), INK, 0.0), "IV": ((128, 255, 255), INK, 0.50), "V": ((134, 188, 77), INK, 0.60),
         "VI": ((255, 255, 0), INK, 0.70), "VII": ((255, 200, 0), INK, 0.80), "IX": ((255, 30, 0), BONE, 0.92),
         "X": ((200, 0, 0), BONE, 1.0)}
# when the instrument is on screen, and its reading (section times from metadata/dynamics/17.json)
LEVELS = [(5.5, 7.57, "I"), (7.57, 21.07, "IV"), (34.43, 37.77, "I"), (47.73, 74.23, "V"), (107.1, 133.47, "VI"),
          (133.47, 172.77, "VII"), (198.93, 225.5, "IX"), (225.5, 292.0, "X")]
ROLL_T, CHORD_T = 282.74, 287.3
SPEED = 220.0                                   # paper speed, px per second
RW, RH = 1060, 270                              # the whole instrument (recorder + badge)
SW, SH, PENX = 720, 190, 660                    # the paper window and the stylus position inside it
# The instrument is a visitor, not a fixture: one short reading per section, only in shots where a clean space above
# or beside the band was checked on frames. Shots are named by their start time in the director plan (the cut was
# changed once already: indices move, times do not). Hand-placed: start time -> (x, y).
RIG_SHOTS = [5.5, 34.43, 51.07, 107.1, 140.2, 141.83, 198.93, 227.13, 245.03, 253.23, 277.77, 281.1,
             284.4, 286.07]
RIG_AT = {5.5: (1150, 330), 10.87: (280, 80), 34.43: (960, 470), 140.2: (900, 60), 198.93: (1180, 60)}
# Lettering: the band leader's reference of 2026-12-01 (song 03): key words about 95 to 105 px tall, small about 62 px.
KEY_SIZE, SMALL_SIZE = 92, 60                  # band leader 12-01 on 17: "the font is way too big" (was 140, 90)
VENUE = (134, 188, 77)
# The rows shown: row -> (kind, key word indices). kind sets colour and act:
#   title  the hook (its "feel" pumps with the kick in row 0, the last word takes the title spelling, gold)
#   girls  the crowd's second line (key word in the venue lime)        wild   every key word is a fault hit
#   charge what they say about the singer: pale, at the bottom of the scale     retort the answer: bone, key in gold
#   shrug  the "don't know why" line, once per verse, pale             call   the shout section (key in red)
SHOW = {0: ("title", [2, 4]), 1: ("girls", [1]), 2: ("wild", [2, 3, 4]), 3: ("wild", [0, 1, 2]),
        4: ("charge", [6, 7]), 5: ("retort", [3]), 7: ("charge", [5, 6, 7]), 8: ("retort", [3]), 10: ("shrug", [3]),
        12: ("title", [3, 5]), 13: ("girls", [1]), 14: ("wild", [2, 3, 4]),
        18: ("wild", [2, 3, 4]), 19: ("retort", [0]),
        20: ("charge", [6, 7]), 21: ("retort", [3]), 23: ("charge", [6]), 24: ("retort", [3]), 26: ("shrug", [3]),
        28: ("title", [2, 4]), 29: ("girls", [1]), 31: ("title", [2, 4]),
        34: ("charge", [6, 7]), 35: ("retort", [2, 3]), 37: ("charge", [6, 7]), 38: ("retort", [2, 3]),
        41: ("title", [2, 4]), 42: ("girls", [1]), 43: ("wild", [2, 3, 4]), 44: ("wild", [0, 1, 2]),
        47: ("wild", [2, 3, 4]),
        49: ("call", [4, 5]), 51: ("wild", [2, 3, 4]), 52: ("call", [3]), 55: ("wild", [2, 3, 4]), 56: ("call", [1])}
ONLY_WORDS = {52: [0, 1, 2, 3], 55: [3, 4]}     # row 52: its bracketed echo has no usable word times; row 55: no room for more
ACTS = {(7, 5): "late", (7, 6): "late", (7, 7): "late", (8, 3): "pop", (21, 3): "float", (49, 4): "pump", (49, 5): "pump"}
SEG_AT = {(1, 0): (300, 100), (4, 0): (1480, 140), (5, 0): (1040, 60), (7, 0): (1060, 90), (13, 0): (150, 90), (14, 0): (100, 150),
          (41, 0): (1150, 400), (42, 0): (160, 120), (43, 0): (160, 70), (44, 0): (860, 80), (55, 0): (760, 60)}                                     # hand corrections: (row, part) -> (x, y) of the block's top-left corner
SEG_SKIP = {(26, 0)}
NO_CARRY = {(49, 1)}                    # parts that show only their own words (no room for the row so far)
#                               # (row, part) not shown (no clean space in that shot)
# the picture's own motion: (time, seconds, kind, pixels)
PIC = [(4.52, 0.24, "jolt", 6), (5.49, 0.24, "jolt", 8), (7.57, 0.85, "quake", 9),
       (10.88, 0.24, "jolt", 6), (13.96, 0.24, "jolt", 6), (204.78, 0.24, "jolt", 7), (212.51, 0.24, "jolt", 7),
       (215.85, 0.24, "jolt", 8), (225.5, 0.9, "quake", 10), (CHORD_T, 1.5, "quake", 18)]
JOLT = [1, -0.62, 0.38, -0.20, 0.09, -0.03, 0]


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def to_t(img):
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3].contiguous(), a[3:4].contiguous()


def font(size):
    return ImageFont.truetype(FONT, int(size))


def sticker(mask, fill, out_w, sh_off, pad_ok=True):
    """A flat poster sticker from a mask: hard offset shadow, dark outline, flat fill."""
    w, h = mask.size; img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fat = mask.filter(ImageFilter.MaxFilter(int(out_w) * 2 + 1)) if out_w >= 1 else mask
    shd = Image.new("RGBA", (w, h), (0, 0, 0, 0)); shd.paste((0, 0, 0, 150), (int(sh_off), int(sh_off)), fat); img.alpha_composite(shd)
    img.paste(INK + (255,), (0, 0), fat); img.paste(tuple(fill) + (255,), (0, 0), mask)
    return img


def word_img(text, size, fill):
    f = font(size); ow = max(3, int(size * 0.055)); pad = int(size * 0.55)
    bb = f.getbbox(text); w, h = bb[2] - bb[0], bb[3] - bb[1]
    m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0); ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), text, font=f, fill=255)
    return sticker(m, fill, ow, size * 0.06), m, pad


def fault_parts(text, size, fill, seed):
    """The word cut in two along a jagged fault line, plus the crack itself (longer than the word)."""
    img, m, pad = word_img(text, size, fill); w, h = img.size; rnd = random.Random(seed)
    xc = w * (0.42 + 0.16 * rnd.random()); pts = []; y = pad * 0.25
    while y < h - pad * 0.25:
        pts.append((xc + rnd.uniform(-1, 1) * size * 0.10, y)); y += size * rnd.uniform(0.10, 0.2)
    pts.append((xc + rnd.uniform(-1, 1) * size * 0.06, h - pad * 0.25))
    left = Image.new("L", (w, h), 0); ImageDraw.Draw(left).polygon([(0, 0)] + [(p[0], p[1]) for p in pts] + [(0, h)], fill=255)
    a = np.asarray(img, np.float32); lm = np.asarray(left, np.float32)[..., None] / 255
    A = Image.fromarray((a * np.concatenate([np.ones_like(lm)] * 3 + [lm], 2)).astype(np.uint8), "RGBA")
    B = Image.fromarray((a * np.concatenate([np.ones_like(lm)] * 3 + [1 - lm], 2)).astype(np.uint8), "RGBA")
    cr = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(cr); lw = max(4, int(size * 0.035))
    d.line([(p[0] + lw * 0.6, p[1] + lw * 0.3) for p in pts], fill=BONE + (230,), width=max(2, lw // 2), joint="curve")
    d.line(pts, fill=INK + (255,), width=lw, joint="curve")
    for k in (2, len(pts) - 3):                                   # two side cracks
        if 0 < k < len(pts):
            p = pts[k]; q = (p[0] + size * 0.22 * (1 if k == 2 else -1), p[1] + size * 0.10)
            d.line([p, q], fill=INK + (255,), width=max(3, lw * 2 // 3))
    return A, B, cr


def poly_mask(size, pts, ssaa=3):
    m = Image.new("L", (size[0] * ssaa, size[1] * ssaa), 0)
    ImageDraw.Draw(m).polygon([(x * ssaa, y * ssaa) for x, y in pts], fill=255)
    return m.resize(size, Image.LANCZOS)


class Layer:
    def __init__(self, song="17"):
        self.cache = {}
        T = json.load(open(R + f"/metadata/timing/{song}.json", encoding="utf-8"))
        self.rows = {r["row"]: r for r in T["lines"]}
        plan = json.load(open(R + f"/_derived/check/director/{song}-plan.json", encoding="utf-8"))
        self.shots = [(s["start"], s["end"]) for s in plan["shots"]]
        env = np.load(os.path.join(HERE, "assets_17", "felt_env.npy")).astype(np.float64)       # 100 values a second
        self.env = env
        # the stylus signal for the whole song, 200 values a second: level x a seismograph-like oscillation
        n = len(env) * 2; tt = np.arange(n) / 200.0; e = np.interp(tt, np.arange(len(env)) / 100.0, env)
        g = np.zeros(n)
        for a, b, lv in LEVELS:
            g[(tt >= a) & (tt < b)] = SCALE[lv][2]
        g[tt >= ROLL_T] = 1.5
        k = np.ones(20) / 20; g = np.convolve(g, k, "same")
        rnd = np.random.RandomState(17); noise = np.convolve(rnd.randn(n), np.ones(7) / 7, "same")
        osc = np.sin(2 * np.pi * 8.3 * tt + 1.9 * np.sin(2 * np.pi * 2.1 * tt)) * (0.72 + 0.28 * np.sin(2 * np.pi * 21 * tt + 1))
        sig = g * np.clip(e, 0, 1.5) ** 1.1 * osc + 0.012 * noise
        self.sig_np = sig; self.sig = torch.from_numpy(sig.astype(np.float32)).to(dev)
        self.env_s = np.convolve(env, np.ones(25) / 25, "same")                                 # a slow level for the beer
        sys.path.insert(0, R + "/setup")
        import people_map as PM
        self.pm = PM.load(song)
        self.rig_pos = self.place_rigs(song)
        self.words = self.build_words()
        self.pic = list(PIC)
        for wd in self.words:                                      # every fault hit jolts the picture, harder each time
            if wd.get("carried"):
                continue
            if wd["act"] and wd["act"].startswith("fault"):
                k = int(wd["act"][-1]); self.pic.append((wd["on"], 0.24, "jolt", (3 + 2.5 * k) * (1.4 if wd["row"] >= 41 else 1.0)))
            if wd["act"] == "quake" and wd["row"] == 0:
                self.pic.append((wd["on"], 0.8, "quake", 7))
        self.build_rig()
        self.xs = torch.arange(SW, device=dev, dtype=torch.float32)
        self.yy = torch.arange(SH, device=dev, dtype=torch.float32)[:, None]

    # ---------------------------------------------------------------- words
    def shot_idx(self, t):
        for i, (a, b) in enumerate(self.shots):
            if a <= t < b:
                return i
        return len(self.shots) - 1

    def free_spot(self, t0, t1, w, h, extra):
        """Top-left of a w x h block that is clear of everybody for [t0, t1] (else clear of every head, in the top band
        only, so a fallback never lands on a body), nearest to the upper middle; None if there is none."""
        for avoid, ymax in (("people", H - 60 - h), ("heads", 330 - min(h, 280))):
            boxes = self.pm._sel(t0, t1, avoid) + extra; best = None
            for y in range(60, int(max(61, ymax)) + 1, 20):
                for x in range(60, int(W - 60 - w) + 1, 20):
                    if any(x < b[2] + 24 and x + w > b[0] - 24 and y < b[3] + 24 and y + h > b[1] - 24 for b in boxes):
                        continue
                    d = (x + w / 2 - 1280) ** 2 + 2.5 * (y + h / 2 - 300) ** 2
                    if best is None or d < best[0]:
                        best = (d, x, y)
            if best:
                return best[1], best[2]
        return None

    def build_words(self):
        """Tokens of the shown rows, split at the cuts, each part laid out in the free space of its own shot."""
        segs = []
        for row in sorted(SHOW):
            kind, keys = SHOW[row]; r = self.rows[row]; assert r["status"] == "confirmed", row
            toks = []; ws = r["words"]; j = 0; nw = 0
            while j < len(ws):
                raw = ws[j]["w"].upper().replace(chr(0xfffd), "'").replace(chr(0x2019), "'")
                raw = raw.strip("(),.!?\"")
                txt = "".join(ch if (ch.isalnum() or ch in "'-") else "'" for ch in raw).strip("'")   # a damaged apostrophe inside a word is still one
                if (ONLY_WORDS.get(row) and j not in ONLY_WORDS[row]) or txt in ("", "-"):
                    j += 1; continue
                key = j in keys; t = ws[j]["start"]; j0 = j
                if txt == "COME" and j + 1 < len(ws) and ws[j + 1]["w"].upper().strip("(),!") == "ON":   # never alone
                    txt = "COME ON"; j += 1
                if kind == "title" and key and j == len(ws) - 1:
                    txt = "NOIZE"                                   # the title's own spelling
                wild = kind == "wild" and key
                if wild:
                    nw += 1
                act = ACTS.get((row, j0)) or ("fault%d" % min(nw, 3) if wild else "pump" if (row == 0 and key and txt != "NOIZE") else "quake" if txt == "NOIZE" else "pop" if key else None)
                col = {"title": GOLD if txt == "NOIZE" else BONE, "girls": VENUE if key else BONE, "wild": (RED if row >= 41 else ORANGE) if key else BONE,
                       "charge": CALM, "retort": GOLD if key else BONE, "shrug": CALM, "call": RED if key else BONE}[kind]
                toks.append(dict(row=row, j=j0, text=txt, size=KEY_SIZE if key else SMALL_SIZE, col=col, on=t, act=act)); j += 1
            parts = []                                             # split at the cuts
            for tk in toks:
                si = self.shot_idx(tk["on"])
                if parts and parts[-1]["shot"] == si:
                    parts[-1]["toks"].append(tk)
                else:
                    parts.append(dict(shot=si, toks=[tk]))
            k = 0
            while k < len(parts) - 1:                              # a part with under 0.7 s left in its shot waits for the cut
                if self.shots[parts[k]["shot"]][1] - parts[k]["toks"][0]["on"] < 0.7:
                    nxt = parts[k + 1]; t0 = self.shots[nxt["shot"]][0] + 0.02
                    for tk in parts[k]["toks"]:
                        tk["on"] = t0
                    nxt["toks"] = parts[k]["toks"] + nxt["toks"]; parts.pop(k)
                else:
                    k += 1
            for pi in range(len(parts) - 1, 0, -1):                # after a cut the row so far is shown again, already sung
                if (row, pi) in NO_CARRY:
                    continue
                t0 = self.shots[parts[pi]["shot"]][0] + 0.02; prev = [dict(tk, vis=t0, carried=True) for q in parts[:pi] for tk in q["toks"]]
                parts[pi]["toks"] = prev + parts[pi]["toks"]
            for pi, pt in enumerate(parts):
                for tk in pt["toks"]:
                    tk.setdefault("vis", tk["on"])
                segs.append(dict(row=row, part=pi, shot=pt["shot"], toks=pt["toks"], on=pt["toks"][0]["vis"], end=max(r["end"], pt["toks"][-1]["on"])))
        segs.sort(key=lambda g: g["on"]); out = []; self.seg_log = []
        for gi, g in enumerate(segs):
            a, b = self.shots[g["shot"]]
            g["off"] = min(b - 0.04, max(g["toks"][-1]["on"] + 1.1, g["end"] + 0.7), segs[gi + 1]["on"] - 0.02 if gi + 1 < len(segs) else 1e9)
            if (g["row"], g["part"]) in SEG_SKIP or g["off"] - g["on"] < 0.3:
                self.seg_log.append((g["row"], g["part"], g["shot"], "skipped")); continue
            lines = [[]]; wsum = 0.0                               # greedy wrap, at most about 1000 px wide
            for tk in g["toks"]:
                tk["w"] = font(tk["size"]).getlength(tk["text"]); gap = 0.42 * SMALL_SIZE
                if lines[-1] and wsum + gap + tk["w"] > 1000:
                    lines.append([]); wsum = 0.0
                wsum += (gap if lines[-1] else 0) + tk["w"]; lines[-1].append(tk)
            bw = 0.0; y = 0.0; rel = []
            for ln in lines:
                mx = max(tk["size"] for tk in ln); lh = 0.70 * mx; lw = sum(tk["w"] for tk in ln) + 0.42 * SMALL_SIZE * (len(ln) - 1); bw = max(bw, lw)
                rel.append((ln, lw, y, lh)); y += lh + 36
            bh = y - 36
            rig = self.rig_pos.get(g["shot"]); extra = [[rig[0] - 30, rig[1] - 30, rig[0] + RW + 40, rig[1] + RH + 30]] if rig else []
            pos = SEG_AT.get((g["row"], g["part"])) or self.free_spot(g["on"], g["off"], bw, bh, extra)
            if not pos:
                self.seg_log.append((g["row"], g["part"], g["shot"], "no space")); continue
            self.seg_log.append((g["row"], g["part"], g["shot"], round(g["on"], 2), round(g["off"], 2), pos, (round(bw), round(bh))))
            for ln, lw, ly, lh in rel:
                x = pos[0] + (bw - lw) / 2
                for tk in ln:
                    tk["cx"] = x + tk["w"] / 2; tk["cy"] = pos[1] + ly + lh - 0.35 * tk["size"]; tk["off"] = g["off"]
                    x += tk["w"] + 0.42 * SMALL_SIZE; out.append(tk)
        return out

    # ---------------------------------------------------------------- where the instrument sits, shot by shot
    def place_rigs(self, song):
        pm = self.pm; pos = {}
        for i, (a, b) in enumerate(self.shots):
            key = next((k for k in RIG_SHOTS if abs(k - a) < 0.06), None)
            if key is None:
                continue
            if key in RIG_AT:
                pos[i] = RIG_AT[key]; continue
            for avoid in ("people", "heads"):
                q = pm.free_box(a + 0.03, b - 0.03, RW + 40, RH + 40, prefer=(1280, 200), avoid=avoid, margin=40)
                if q:
                    pos[i] = (q[0] + 20, q[1] + 20); break
        return pos

    # ---------------------------------------------------------------- sprites of the instrument
    def build_rig(self):
        # the paper strip: soot paper in a bone frame, hard shadow
        pad = 30; w, h = SW + 2 * pad, SH + 2 * pad
        m = Image.new("L", (w + 30, h + 30), 0); ImageDraw.Draw(m).rounded_rectangle([8, 8, w - 8, h - 8], 26, fill=255)
        img = sticker(m, BONE, 6, 12); d = ImageDraw.Draw(img)
        d.rounded_rectangle([pad - 6, pad - 6, pad + SW + 6, pad + SH + 6], 12, fill=INK + (255,))
        d.rounded_rectangle([pad, pad, pad + SW, pad + SH], 8, fill=SOOT + (255,))
        for sx_ in (16, w - 16):                                   # four screws
            for sy_ in (16, h - 16):
                d.ellipse([sx_ - 5, sy_ - 5, sx_ + 5, sy_ + 5], fill=INK + (255,))
        self.strip = to_t(img); self.strip_pad = pad
        # the stylus pivot
        s = 64; m = Image.new("L", (s + 20, s + 20), 0); ImageDraw.Draw(m).ellipse([8, 8, s - 8, s - 8], fill=255)
        kn = sticker(m, BONE, 5, 6); ImageDraw.Draw(kn).ellipse([s / 2 - 8, s / 2 - 8, s / 2 + 8, s / 2 + 8], fill=INK + (255,))
        self.knob = to_t(kn); self.knob_c = s / 2
        # the badges
        self.badge = {}
        for lv, (col, ncol, _) in SCALE.items():
            self.badge[lv] = self.badge_img(lv, col, ncol)

    def badge_img(self, lv, col, ncol, split=False):
        D = 230; s = D + 40; ssaa = 3
        m = Image.new("L", (s * ssaa, s * ssaa), 0); ImageDraw.Draw(m).ellipse([10 * ssaa, 10 * ssaa, (10 + D) * ssaa, (10 + D) * ssaa], fill=255)
        m = m.resize((s, s), Image.LANCZOS); img = sticker(m, col, 7, 10)
        big = Image.new("RGBA", (s * ssaa, s * ssaa), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
        d.ellipse([(10 + 16) * ssaa, (10 + 16) * ssaa, (10 + D - 16) * ssaa, (10 + D - 16) * ssaa], outline=tuple(ncol) + (255,), width=5 * ssaa)
        for k in range(24):                                        # tick ring, like a dial
            a = k * math.pi / 12; r0, r1 = D / 2 - 30, D / 2 - 22; c = 10 + D / 2
            d.line([(c + r0 * math.cos(a)) * ssaa, (c + r0 * math.sin(a)) * ssaa, (c + r1 * math.cos(a)) * ssaa, (c + r1 * math.sin(a)) * ssaa], fill=tuple(ncol) + (255,), width=3 * ssaa)
        size = 128 if len(lv) < 3 else 108
        f = font(size * ssaa); bb = f.getbbox(lv); c = (10 + D / 2) * ssaa
        d.text((c - (bb[0] + bb[2]) / 2, c - (bb[1] + bb[3]) / 2), lv, font=f, fill=tuple(ncol) + (255,))
        img.alpha_composite(big.resize((s, s), Image.LANCZOS))
        if not split:
            return to_t(img)
        rnd = random.Random(5); pts = []; y = 0
        while y < s:
            pts.append((s * 0.5 + rnd.uniform(-1, 1) * 16, y)); y += rnd.uniform(18, 34)
        pts.append((s * 0.5, s))
        left = Image.new("L", (s, s), 0); ImageDraw.Draw(left).polygon([(0, 0)] + pts + [(0, s)], fill=255)
        a = np.asarray(img, np.float32); lm = np.asarray(left, np.float32)[..., None] / 255
        A = Image.fromarray((a * np.concatenate([np.ones_like(lm)] * 3 + [lm], 2)).astype(np.uint8), "RGBA")
        B = Image.fromarray((a * np.concatenate([np.ones_like(lm)] * 3 + [1 - lm], 2)).astype(np.uint8), "RGBA")
        return to_t(A), to_t(B)

    # ---------------------------------------------------------------- drawing helpers
    def spr(self, key, fn):
        if key not in self.cache:
            self.cache[key] = fn()
        return self.cache[key]

    def paste(self, x, sp, cx, cy, alpha=1.0, scale=1.0, rot=0.0, sx=1.0, blur=0):
        if alpha <= 0.004:
            return x
        rgb, a = sp
        if scale != 1.0 or rot != 0.0 or sx != 1.0 or blur > 0:
            src = torch.cat([rgb, a], 0)[None]; _, _, h, w = src.shape
            if blur > 0:
                kk = int(blur) * 2 + 1; src = F.avg_pool2d(F.pad(src, [kk // 2] * 4, mode="replicate"), kk, 1)
            if scale != 1.0 or rot != 0.0 or sx != 1.0:
                grow = max(1.0, scale * max(sx, 1.0)) * (1.45 if rot else 1.0)
                nw, nh = int(w * grow) + 2, int(h * max(1.0, scale) * (1.45 if rot else 1.0)) + 2
                pw, ph = (nw - w) // 2, (nh - h) // 2
                src = F.pad(src, [pw, nw - w - pw, ph, nh - h - ph]); _, _, h2, w2 = src.shape
                c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
                th = torch.tensor([[c / (scale * sx), -s * h2 / w2 / (scale * sx), 0.0], [s * w2 / h2 / scale, c / scale, 0.0]], device=dev)
                g = F.affine_grid(th[None], src.shape, align_corners=False)
                src = F.grid_sample(src, g, mode="bilinear", padding_mode="zeros", align_corners=False)
            rgb, a = src[0, :3], src[0, 3:4]
        _, h, w = a.shape
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        sa = (a[:, ys - y0:ye - y0, xs - x0:xe - x0] * alpha).clamp(0, 1); sr = rgb[:, ys - y0:ye - y0, xs - x0:xe - x0]
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + sr * sa
        return x

    def paste_tl(self, x, sp, x0, y0, alpha=1.0):
        return self.paste(x, sp, x0 + sp[1].shape[2] / 2, y0 + sp[1].shape[1] / 2, alpha)

    def seg(self, x, p0, p1, rad, col, alpha=1.0):
        """A round-ended line from p0 to p1 (the stylus arm)."""
        x0, y0 = int(min(p0[0], p1[0]) - rad - 2), int(min(p0[1], p1[1]) - rad - 2)
        x1, y1 = int(max(p0[0], p1[0]) + rad + 3), int(max(p0[1], p1[1]) + rad + 3)
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 <= x0 or y1 <= y0:
            return x
        gx = torch.arange(x0, x1, device=dev, dtype=torch.float32)[None, :]; gy = torch.arange(y0, y1, device=dev, dtype=torch.float32)[:, None]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L2 = max(dx * dx + dy * dy, 1e-6)
        u = (((gx - p0[0]) * dx + (gy - p0[1]) * dy) / L2).clamp(0, 1)
        dist = torch.sqrt((gx - p0[0] - u * dx) ** 2 + (gy - p0[1] - u * dy) ** 2)
        a = ((rad + 0.5 - dist).clamp(0, 1) * alpha)[None]
        c = torch.tensor(col, device=dev, dtype=torch.float32).view(3, 1, 1) / 255
        x[:, y0:y1, x0:x1] = x[:, y0:y1, x0:x1] * (1 - a) + c * a
        return x

    def sig_at(self, tau):
        """The stylus signal at times tau (tensor, seconds), linear interpolation."""
        p = (tau * 200.0).clamp(0, self.sig.shape[0] - 2); i = p.floor().long(); f = p - i
        return self.sig[i] * (1 - f) + self.sig[i + 1] * f

    # ---------------------------------------------------------------- the picture's own motion
    def warp(self, x, t):
        dx = dy = 0.0
        for t0, dur, k, amp in self.pic:
            if not (t0 <= t < t0 + dur):
                continue
            u = (t - t0) / dur
            if k == "quake":
                env = math.sin(math.pi * min(1, u * 1.6)) if u < 0.625 else (1 - u) / 0.375
                dy += amp * math.sin(2 * math.pi * 7 * (t - t0)) * env; dx += 0.45 * amp * math.sin(2 * math.pi * 4.3 * (t - t0) + 1) * env
            else:
                f = min(6, int(round((t - t0) * 30))); dx += amp * JOLT[f]; dy += -0.4 * amp * JOLT[f]
        if dx == 0 and dy == 0:
            return x
        zoom = 1 + 2 * max(abs(dx) / W, abs(dy) / H) + 0.002
        th = torch.tensor([[1 / zoom, 0.0, -2 * dx / W], [0.0, 1 / zoom, -2 * dy / H]], device=dev)[None]
        g = F.affine_grid(th, (1, 3, H, W), align_corners=False)
        return F.grid_sample(x[None], g, mode="bilinear", padding_mode="border", align_corners=False)[0]

    # ---------------------------------------------------------------- per frame
    def level(self, t):
        for a, b, lv in LEVELS:
            if a <= t < b:
                return lv, a
        return None, 0.0

    def shot_of(self, t):
        for i, (a, b) in enumerate(self.shots):
            if a <= t < b:
                return i, a, b
        return len(self.shots) - 1, self.shots[-1][0], self.shots[-1][1]

    def apply(self, x, t):
        x = self.warp(x, t)
        i, a, b = self.shot_of(t)
        lv, lt = self.level(t)
        if lv and i in self.rig_pos:
            x = self.rig(x, t, lv, a if (i - 1) not in self.rig_pos else -9.0, self.rig_pos[i], a)
        for wd in self.words:
            if wd["vis"] - 0.01 <= t < wd["off"]:
                x = self.word(x, wd, t)
        return x

    def rig(self, x, t, lv, lt, pos, shot_t):
        rx, ry = pos
        e_fast = float(self.env[min(len(self.env) - 1, int(t * 100))]); g = SCALE[lv][2] if t < ROLL_T else 1.5
        hit = 1 - ss(0.0, 0.22, t - lt)                              # the reading has just changed: everything is stamped
        ry = ry + 5.0 * g * min(e_fast, 1.3) * math.sin(2 * math.pi * 12 * t)       # the whole instrument trembles with the level
        ox = rx + 30
        # the paper
        pad = self.strip_pad; sx0, sy0 = int(ox), int(ry + (RH - SH) / 2)
        x = self.paste_tl(x, self.strip, sx0 - pad, sy0 - pad)
        if 0 <= sx0 and sx0 + SW <= W and 0 <= sy0 and sy0 + SH <= H:
            tau = t - (PENX - self.xs) / SPEED
            ys = SH / 2 - self.sig_at(tau) * 88.0
            lo = torch.minimum(ys[:-1], ys[1:]) - 3.4; hi = torch.maximum(ys[:-1], ys[1:]) + 3.4
            al = (torch.minimum(self.yy - lo[None, :], hi[None, :] - self.yy) + 0.5).clamp(0, 1)          # [SH, SW-1]
            al = al * (self.xs[:-1] <= PENX)[None, :]
            tick = ((self.xs[:-1] + SPEED * t) % 55.0 < 4.0).float()[None, :] * ((self.yy < 14) | (self.yy >= SH - 14)).float() * 0.55
            mid = ((self.yy - SH / 2).abs() < 1.0).float() * 0.16 * torch.ones_like(al)
            aa = torch.maximum(torch.maximum(al, tick), mid)[None]
            c = torch.tensor(BONE, device=dev, dtype=torch.float32).view(3, 1, 1) / 255
            reg = x[:, sy0:sy0 + SH, sx0:sx0 + SW - 1]
            x[:, sy0:sy0 + SH, sx0:sx0 + SW - 1] = reg * (1 - aa) + c * aa
            # the stylus: arm from the pivot to the pen point
            py = sy0 + SH / 2 - float(self.sig_np[min(len(self.sig_np) - 1, int(t * 200))]) * 88.0
            limp = ss(CHORD_T + 0.5, CHORD_T + 1.1, t)                                  # after the last chord the arm drops
            py = py * (1 - limp) + (sy0 + SH + 26) * limp
            P = (sx0 + SW + 52, sy0 + SH / 2); tip = (sx0 + PENX, py)
            x = self.seg(x, P, tip, 9, INK); x = self.seg(x, P, tip, 5, BONE)
            x = self.seg(x, tip, tip, 12, INK); x = self.seg(x, tip, tip, 8, SCALE[lv][0])
            x = self.paste(x, self.knob, P[0] + 10 - self.knob_c + self.knob[1].shape[2] / 2 - 10, P[1] - self.knob_c + self.knob[1].shape[1] / 2)
        # the badge
        bx, by = ox + SW + 70 + 115 + 8, ry + RH / 2
        if t >= CHORD_T and lv == "X":                                                # the reading splits on the last chord
            A, B = self.spr(("split",), lambda: self.badge_img("X", SCALE["X"][0], SCALE["X"][1], True))
            d = 14 * ss(CHORD_T, CHORD_T + 0.1, t) * (1 + 0.6 * math.exp(-(t - CHORD_T) * 7) * math.cos(38 * (t - CHORD_T)))
            x = self.paste(x, A, bx - d * 0.4, by - d, 1.0, 1.0, -3 * ss(CHORD_T, CHORD_T + 0.2, t))
            x = self.paste(x, B, bx + d * 0.4, by + d, 1.0, 1.0, 3 * ss(CHORD_T, CHORD_T + 0.2, t))
        else:
            x = self.paste(x, self.badge[lv], bx, by, 1.0, 1.0 + 0.55 * hit, -7 * hit)
        return x

    def word(self, x, wd, t):
        d = t - wd["on"]; act = wd["act"]; size = wd["size"]
        a = (1.0 if t >= wd["vis"] else 0.0) * (1 - ss(wd["off"] - 0.08, wd["off"], t))
        if a <= 0:
            return x
        cx, cy, sc, rot, blur = wd["cx"], wd["cy"], 1.0 + (0.20 if act else 0.10) * (1 - ss(0, 0.13, d)), 0.0, 0
        key = (wd["row"], wd["j"], wd["size"])
        if act and act.startswith("fault"):
            k = int(act[-1]); A, B, cr = self.spr(key + ("f",), lambda: tuple(to_t(p) for p in fault_parts(wd["text"], size, wd["col"], wd["row"] * 10 + wd["j"])))
            slip = size * 0.03 * k * ss(0.03, 0.10, d) * (1 + 0.9 * math.exp(-d * 9) * math.cos(40 * d))
            ef = float(self.env[min(len(self.env) - 1, int(t * 100))])
            jx = 2.5 * k * min(ef, 1.3) * math.sin(2 * math.pi * 13 * t)                 # it keeps trembling with the kick
            x = self.paste(x, A, cx + jx - slip * 0.25, cy - slip, a, sc, -0.6 * k * ss(0.03, 0.1, d))
            x = self.paste(x, B, cx + jx + slip * 0.25, cy + slip, a, sc, 0.6 * k * ss(0.03, 0.1, d))
            return self.paste(x, cr, cx + jx, cy, a * ss(0.02, 0.09, d), sc)
        sp = self.spr(key, lambda: to_t(word_img(wd["text"], size, wd["col"])[0]))
        if act == "pump":                                                              # felt, not heard: it pumps with the kick
            ef = float(self.env[min(len(self.env) - 1, int(t * 100))]); sc *= 1 + 0.16 * min(ef, 1.3) ** 2
        elif act == "quake":                                                           # the word that names it rumbles with the picture
            env = max(0.25, 1 - d / 1.2)
            cx += 9 * math.sin(2 * math.pi * 11 * d) * env; cy += 12 * math.sin(2 * math.pi * 7 * d + 1) * env; sc *= 1 + 0.12 * (1 - ss(0, 0.3, d))
        elif act == "late":                                                            # out of time: an echo of each word arrives late
            lag = 0.22
            if d < lag + 0.25:
                gh = max(0.0, 1 - d / (lag + 0.25))
                x = self.paste(x, sp, cx + 70 * gh, cy + 10 * gh, a * 0.45 * gh, 1.0)
            rot = -4 * (1 - ss(0, 0.3, d)); cy += 18 * (1 - ss(0, 0.3, d))
        elif act == "float" and d > 0.9:                                               # the worries drift off like the smoke
            u = d - 0.9; cy -= 70 * u; a *= max(0.0, 1 - u / 1.4); blur = int(1 + 5 * min(1.0, u / 1.2)); rot = 3 * u
        elif act == "pop":
            sc *= 1 + 0.25 * (1 - ss(0, 0.3, d))
        return self.paste(x, sp, cx, cy, a, sc, rot, 1.0, blur)
