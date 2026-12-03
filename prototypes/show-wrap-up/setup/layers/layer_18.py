"""18 Smells Like Teen Spirit: "Pep rally from hell" (own layer, third concept, 2026-12-01).
The band leader rejected the bar TV ("this is not nirvana at all"). This layer draws no object. It turns the room
into the song's own picture: a dim, smoky gym where the crowd is bored in the quiet and riots in the loud.
  haze     smoke that is only seen where the venue's real lights fall into it (the stage rig, the beams): measured from
           every frame, so it lives in the room's own light and colour, drifting. It hangs still and lazy in the quiet
           verses and is shoved around on the beat when the band is loud (the gym smoke of the video, the "spirit" in
           the air of the deodorant joke the title comes from).
  loud / quiet   Nirvana's form, in the picture, switched hard on the downbeat like the band switches: quiet = the
           bleachers (drained colour, dimmer, warm and flat, apathy); loud = the riot (full colour, harder contrast).
  the solo the wordless loudest stretch is a Seattle 1991 live photograph: grainy, hard black and white, with a
           photographer's flash popping every few bars (the Sub Pop-era pit photos, as a technique, nothing copied).
  flashes  a pit photographer's flash on each quiet-to-loud snap, the solo's entrance and the outro's yells.
  grain    16 mm grain over everything, words included (one film).
Words are deadpan and secondary: the chorus is a shout but its words are printed small and flat, in toner-white flyer
type with photocopy grit, cut on at the sung time with no animation, breathing only a little with the voice. The irony
is the point: the picture rages, the words shrug. Only chorus phrases are shown (the verses are mumbled on purpose).
Words come from metadata/timing/18.json, read generically by phrase (see SHOW): confirmed lines only (all lines when
the file is tapped), the crude and gun lines never, overlapping or repeated rows dropped. A re-tapped file needs no
code change. A line that names the lights going out darkens the room's light while it is sung (fires only if that
line is confirmed).
Placement: per shot, in space free of heads (setup/people_map.py; its times are VIDEO times = song time - plan
"start_at", converted here), away from the bright parts of the shot (luma measured from the no-lyrics video, cached).
API: L = Layer("18"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1; t = song time)."""
import json, math, os, re, subprocess, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"
sys.path.insert(0, R + "/setup")
import people_map as PM

dev = "cuda"
W, H, FPS = 2560, 1440, 30
FONT = R + "/fonts/18/SpecialGothicCondensedOne-Regular.ttf"       # cap height = 0.71 x size
SMALL, KEY = 50, 64            # font sizes: small words about 36 px tall, key words about 45 px ("lyrics small, not the protagonist")
PAPER = (238, 234, 222)        # toner-on-paper white
HOLD = 0.9                     # a line stays this long after its last word (unless the next line or a cut comes first)
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets_18")

# 2026-12-02 (band leader: "we need more lyrics ... we miss classic things about this song"): EVERY tapped line shows,
# the crude list word and the gun line included (he wants them now). SHOW gives a key word (regex on a word) and an act
# for known phrases; any other line takes its key word from the lyricist (metadata/lyricist/18.json "key", by row).
SHOW = [(r"^here we are now", None, None),
        (r"^entertain us", r"^entertain", None),
        (r"feel stupid", r"^stupid", None),
        (r"contagious", r"^contagious", None),
        (r"less dangerous", r"^dangerous", None),
        (r"lights out", r"^(lights|out)$", "lightsout"),
        (r"^hello", r"^(hello|low)$", None),
        (r"denial", r"^denial", None),
        (r"^(a|an|my) (mulatto|albino|mosquito|libido)$", r"^(mulatto|albino|mosquito|libido)$", None)]
NEVER = re.compile(r"$^")                        # nothing is excluded any more
# Groups stack line under line in one block (the classic moments read as lists): the chorus list and the outro.
GROUPS = [r"^(a|an|my) (mulatto|albino|mosquito|libido)$", r"^a denial$"]
MAXG = 5                                         # at most this many lines in one stack (the outro's nine repeats: 5, then the last 4)
GAP = 2.5                                        # a word sung more than this after the one before it is an aligner stray: dropped
JIT_N = 4                                        # the last N repeats of the outro line get the handheld jitter


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def norm(s):
    return re.sub(r"[^a-z ]", "", s.lower().replace("’", "").replace("'", "").replace(",", " ")).strip()


def clean(w):
    return w.replace("’", "'").strip("…,.!?()\"").upper()


# ---------------------------------------------------------------- lettering (CPU, once per word)
def word_sprite(text, size, seed):
    """Photocopied flyer lettering: toner white, slightly ragged edges, a few toner drop-outs, a soft dark halo."""
    k = 2; f = ImageFont.truetype(FONT, size * k); bb = f.getbbox(text); pad = int(size * 0.5) * k
    w, h = bb[2] - bb[0] + 2 * pad, int(size * 1.05 * k) + 2 * pad
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text((pad - bb[0], pad + int(size * 0.93 * k) - f.getmetrics()[0]), text, font=f, fill=255)
    rng = np.random.default_rng(seed)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(1.6 * k)), np.float32) / 255
    rough = np.asarray(Image.fromarray((rng.random((h // 6 + 1, w // 6 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), np.float32) / 255
    a = np.clip((a + (rough - 0.5) * 0.30 - 0.5) * 6 + 0.5, 0, 1)                 # ragged toner edge
    holes = np.asarray(Image.fromarray((rng.random((h // 3 + 1, w // 3 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.NEAREST), np.float32) / 255
    a = a * np.where(holes > 0.955, 0.25, 1.0)                                        # toner drop-outs
    tone = 1 - 0.10 * rough                                                            # uneven toner
    face = np.dstack([np.full((h, w), c / 255, np.float32) * tone for c in PAPER])
    halo = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(size * 0.14 * k)), np.float32) / 255
    halo = np.clip(halo * 0.62, 0, 1)
    A = a + halo * (1 - a); rgb = face * (a / np.maximum(A, 1e-4))[..., None]       # face over a black halo
    im = Image.fromarray((np.dstack([np.clip(rgb, 0, 1), A]) * 255).astype(np.uint8), "RGBA").resize((w // k, h // k), Image.LANCZOS)
    arr = np.asarray(im, np.float32) / 255
    return arr, (bb[2] - bb[0]) / k, pad / k            # straight RGBA, ink width, pad


def periodic_noise(n, beta, seed):
    rng = np.random.default_rng(seed); fx = np.fft.fftfreq(n)[None]; fy = np.fft.fftfreq(n)[:, None]
    r = np.sqrt(fx * fx + fy * fy); r[0, 0] = 1
    spec = (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) / r ** beta; spec[0, 0] = 0
    a = np.real(np.fft.ifft2(spec)); a = (a - a.mean()) / (a.std() + 1e-6)
    return np.clip(0.5 + a * 0.22, 0, 1).astype(np.float32)


def gauss1d(s):
    k = int(s * 3) * 2 + 1; t = torch.arange(k, device=dev, dtype=torch.float32) - k // 2
    g = torch.exp(-t ** 2 / (2 * s * s)); return g / g.sum()


def gblur(x, s):
    """x [C, h, w], separable gaussian, reflect padding."""
    g = gauss1d(s); k = g.numel(); C = x.shape[0]
    y = F.conv2d(F.pad(x[None], (k // 2, k // 2, 0, 0), mode="reflect"), g.view(1, 1, 1, k).repeat(C, 1, 1, 1), groups=C)
    return F.conv2d(F.pad(y, (0, 0, k // 2, k // 2), mode="reflect"), g.view(1, 1, k, 1).repeat(C, 1, 1, 1), groups=C)[0]


def luma(x):
    return (0.2126 * x[0] + 0.7152 * x[1] + 0.0722 * x[2])[None]


class Layer:
    def __init__(self, song="18"):
        self.song = song
        T = json.load(open(R + f"/metadata/timing/{song}.json", encoding="utf-8"))
        self.tapped = T.get("source") == "taps"
        D = json.load(open(R + f"/metadata/dynamics/{song}.json", encoding="utf-8"))
        self.beats = np.array(D["beats"]); self.bars = np.array(D["bars"])
        self.vox = np.array(D["beat_db"]["vocals"], np.float32)
        self.sections = D["sections"]
        plan = json.load(open(R + f"/_derived/check/director/{song}-plan.json", encoding="utf-8"))
        self.S0 = float(plan.get("start_at", 0.0))       # the video and the people map made from it start at this song time
        self.shots = [(round(s["start"] * FPS) / FPS - 0.002, round(s["end"] * FPS) / FPS - 0.002) for s in plan["shots"]]
        self.narrow = {i: s.get("aspect") for i, s in enumerate(plan["shots"]) if s.get("aspect") in ("9:16",)}   # vertical slices: words go in the side bands
        self.pm = PM.load(song)
        self.drums = np.array(D["drum_onsets_bar"], np.float32)
        self.states = self.build_states(np.array(D["bar_intensity"], np.float32))
        self.solo = [(s["t0"], s["t1"]) for s in self.sections if s["mix_db"] > -1.5]
        self.flashes = self.build_flashes()
        self.luma = self.shot_luma(title=plan["title"])
        self.lines = self.pick_lines(T["lines"])
        self.blocks = []; self.place_all()
        self.dark = [(ln["words"][-1]["start"], self.next_bar(ln["words"][-1]["end"] + 0.3)) for ln in self.lines if ln["act"] == "lightsout"]
        den = [ln for ln in self.lines if ln["grp"] == 1][-JIT_N:]     # handheld jitter on the last outro repeats, on their tapped words
        self.jit = [(float(w["start"]), (k + 1) / max(1, len(den)), w["key"]) for k, ln in enumerate(den) for w in ln["words"]]
        self.jit_end = den[-1]["end"] + 2.6 if den else -1.0
        self.gpu = None

    # ---------------------------------------------------------------- the music
    def build_states(self, inten):
        """Per bar: 'quiet' (the bleachers) or 'loud' (the riot), with hysteresis so a verse does not flicker; the solo
        sections get 'solo'. Returns [(t0, state)] change points, on the downbeats."""
        out = [(0.0, "loud")]; st = "loud"
        s0 = self.sections[0]                            # the riff alone before the band crashes in (few drum hits): quiet, then the snap
        nb = [i for i, b in enumerate(self.bars) if s0["t0"] <= b < s0["t1"] - 0.05]
        if nb and float(self.drums[nb].mean()) < 5:
            out = [(0.0, "quiet")]; st = "quiet"
        for i, b in enumerate(self.bars[:len(inten)]):
            v = inten[i]
            if st == "quiet" and b < s0["t1"] - 0.05:
                continue
            if st == "quiet" and abs(b - s0["t1"]) < 0.05 and out[0][1] == "quiet" and len(out) == 1:
                st = "loud"; out.append((float(b), st)); continue
            if st == "loud" and v < 0.48:
                st = "quiet"; out.append((float(b), st))
            elif st == "quiet" and v >= 0.66:
                st = "loud"; out.append((float(b), st))
        return out

    def state_at(self, t):
        for a, b in self.solo:
            if a <= t < b:
                return "solo", t - a
        st, since = "loud", t
        for a, s in self.states:
            if a <= t:
                st, since = s, t - a
        if st == "loud":                                 # just after the solo ends the state restarts
            for a, b in self.solo:
                if b <= t:
                    since = min(since, t - b)
        return st, since

    def build_flashes(self):
        fl = [a for a, s in self.states[1:] if s == "loud"]                       # quiet -> loud: the bleachers empty
        for a, b in self.solo:
            fl += [float(x) for x in self.bars if a - 0.02 <= x < b - 1.0][::2]   # the solo: a flash every other bar
        last = float(self.sections[-1]["t0"])                                     # the outro yells: the 4 bars before the last section, and its downbeat (the held yell)
        fl += [float(x) for x in self.bars if last - 8.5 <= x < last + 0.1]
        return sorted(set(round(x, 3) for x in fl))

    def next_bar(self, t):
        i = int(np.searchsorted(self.bars, t)); return float(self.bars[min(i, len(self.bars) - 1)])

    def vox_at(self, t):
        i = int(np.searchsorted(self.beats, t + 1e-4)) - 1
        return float(self.vox[i]) if 0 <= i < len(self.vox) else -60.0

    # ---------------------------------------------------------------- the words
    def pick_lines(self, rows):
        cand = []
        for idx, l in enumerate(rows):
            if not (self.tapped or l.get("status") == "confirmed"):
                continue
            ws = [w for w in l["words"] if w.get("w", "").strip()]
            if not ws:
                continue
            for j in range(1, len(ws)):
                if float(ws[j]["start"]) - float(ws[j - 1]["start"]) > GAP:
                    ws = ws[:j]; break
            text = norm(" ".join(w["w"] for w in ws))
            if NEVER.search(text):
                continue
            rule = next((r for r in SHOW if re.search(r[0], text)), None)
            if rule is None or rule[1] is None:
                rw = l.get("row", idx)
                lk = [norm(k) for k in (LYR[rw].get("key") or [])] if rw < len(LYR) else []
                kre = ("^(" + "|".join(re.escape(k) for k in lk if k) + ")$") if any(lk) else None
                rule = (None, kre, rule[2] if rule else None)
            t0 = float(ws[0]["start"])
            if not self.tapped and any(a <= t0 < b for a, b in self.solo):     # machine timing: words inside the wordless solo are misplaced
                continue
            spread = bool(l.get("words_spread")) or len({round(float(w["start"]), 2) for w in ws}) < max(1, len(ws) - 1)
            words = []
            for j, w in enumerate(ws):
                k = bool(rule[1] and re.search(rule[1], norm(w["w"])))
                words.append(dict(text=clean(w["w"]), start=t0 if spread else float(w["start"]), end=float(w["end"]), key=k, j=j))
            grp = next((g for g, rx in enumerate(GROUPS) if re.search(rx, text)), None)
            cand.append(dict(idx=idx, row=l.get("row", idx), text=text, start=t0, end=max(float(ws[-1]["end"]), t0 + 0.3), words=words, act=rule[2], grp=grp))
        cand.sort(key=lambda c: c["start"]); out = []
        for c in cand:                                    # overlapping rows: the first one wins; a tapped row is its own line, so the
            if out and c["start"] < out[-1]["end"] - 0.05:  # one before is only cut short (aligner tails run into the next tap)
                p = out[-1]
                if not (self.tapped and c["row"] != p["row"] and p["words"][-1]["start"] < c["start"] - 0.1):
                    continue
                p["end"] = c["start"] - 0.02
                for w in p["words"]:
                    w["end"] = min(w["end"], p["end"])
            out.append(c)
        return out

    def shot_luma(self, title):
        """Per shot, a 36 x 64 grid of how bright the picture gets (keeps words off the wall sign and the lamps).
        Measured from the no-lyrics video with GPU decode; cached against the video's size and time."""
        vid = R + f"/_derived/ReviewCine-nolyrics/{self.song}-{title}.mp4"
        st = os.stat(vid); key = f"{st.st_size}_{int(st.st_mtime)}"
        cache = os.path.join(ASSETS, "luma_frames.npz")
        if os.path.exists(cache):
            z = np.load(cache)
            fr = z["frames"] if str(z["key"]) == key else None
        else:
            fr = None
        if fr is None:
            p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", vid, "-vf", "fps=4,scale=64:36", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True)
            fr = np.frombuffer(p.stdout, np.uint8).reshape(-1, 36, 64)
            os.makedirs(ASSETS, exist_ok=True); np.savez_compressed(cache, frames=fr, key=key)
        fr = (fr.astype(np.float32) / 255) ** 2; out = []
        for a, b in self.shots:
            i0 = max(0, int((a - self.S0) * 4) + 1); i1 = max(i0 + 1, int((b - self.S0) * 4))
            seg = fr[i0:i1] if i0 < len(fr) else fr[-1:]
            out.append(0.5 * seg.mean(0) + 0.5 * seg.max(0))
        return out

    def shot_of(self, t):
        for i, (a, b) in enumerate(self.shots):
            if a <= t < b:
                return i
        return len(self.shots) - 1

    def free(self, t0, t1, w, h, prefer, shot, pad=50, mg=64):
        heads = np.array(self.pm.heads(t0 + 0.05 - self.S0, t1 - 0.05 - self.S0) or [[0, 0, 0, 0]], np.float32) + np.array([-pad, -pad, pad, pad], np.float32)
        ppl = np.array(self.pm.people(t0 + 0.05 - self.S0, t1 - 0.05 - self.S0) or [[0, 0, 0, 0]], np.float32); nfr = max(1, int((t1 - t0) * 4))
        xs = np.arange(mg, W - mg - w + 1, 16, dtype=np.float32); ys = np.arange(mg, H - mg - h + 1, 16, dtype=np.float32)
        if not len(xs) or not len(ys):
            return None
        X, Y = np.meshgrid(xs, ys); hit = np.zeros(X.shape, bool)
        for b in heads:
            hit |= (X < b[2]) & (X + w > b[0]) & (Y < b[3]) & (Y + h > b[1])
        ov = np.zeros(X.shape, np.float32)
        for b in ppl:
            ov += np.clip(np.minimum(X + w, b[2]) - np.maximum(X, b[0]), 0, None) * np.clip(np.minimum(Y + h, b[3]) - np.maximum(Y, b[1]), 0, None)
        cost = ((X + w / 2 - prefer[0]) / W) ** 2 + ((Y + h / 2 - prefer[1]) / H) ** 2 + 6.0 * ov / (w * h * nfr)
        L = self.luma[shot]; c = np.cumsum(np.cumsum(np.pad(L, ((1, 0), (1, 0))), 0), 1)
        x0 = np.clip((X / 40).astype(int), 0, 63); x1 = np.clip(np.ceil((X + w) / 40).astype(int), 1, 64)
        y0 = np.clip((Y / 40).astype(int), 0, 35); y1 = np.clip(np.ceil((Y + h) / 40).astype(int), 1, 36)
        cost += 1.6 * (c[y1, x1] - c[y0, x1] - c[y1, x0] + c[y0, x0]) / np.maximum(1, (x1 - x0) * (y1 - y0))
        if shot in self.narrow:                          # standing note: on a vertical slice the words sit in the side bands, never on it
            sw = H * 9 / 16; sx0 = (W - sw) / 2 - 40; sx1 = (W + sw) / 2 + 40
            hit |= (X < sx1) & (X + w > sx0)
        cost[hit] = 1e9; j = int(np.argmin(cost))
        if cost.flat[j] > 1e8:
            return None
        return int(X.flat[j]), int(Y.flat[j])

    def units(self):
        """Single lines, or a run of consecutive lines of the same group stacked under each other in one block."""
        out = []
        for ln in self.lines:
            if ln["grp"] is not None and out and out[-1][-1]["grp"] == ln["grp"] and ln["start"] - out[-1][-1]["end"] < 4.0 and len(out[-1]) < MAXG:
                out[-1].append(ln)
            else:
                out.append([ln])
        return out

    def place_all(self):
        """Each unit (a line, or a stacked group): on from its first word until min(next unit, last word + HOLD); split at
        cuts. A piece shorter than 0.3 s right before a cut is dropped and the unit starts in the next shot (words already
        sung on). In a group every line stays until the group ends."""
        U = self.units(); LH = KEY * 1.02
        for n, un in enumerate(U):
            a = un[0]["start"]; b = un[-1]["end"] + HOLD + (0.6 if len(un) > 1 else 0.0)
            if n + 1 < len(U):
                b = min(b, U[n + 1][0]["start"] - 1 / FPS)
            pieces = []
            for i, (sa, sb) in enumerate(self.shots):
                pa, pb = max(a, sa), min(b, sb)
                if pb - pa > 0.05:
                    pieces.append([i, pa, pb])
            if len(pieces) > 1 and pieces[0][2] - pieces[0][1] < 0.3:
                pieces = pieces[1:]
            if len(pieces) > 1 and pieces[-1][2] - pieces[-1][1] < 0.25 and pieces[-1][1] > un[-1]["end"]:
                pieces = pieces[:-1]                       # only the hold would spill into the next shot: end at the cut
            fixed = FIX.get((un[0]["text"], round(un[0]["start"], 1)), {})
            toks0 = []; bw = 0.0
            for r, ln in enumerate(un):
                x = 0.0; row = []
                for wd in ln["words"]:
                    size = KEY if wd["key"] else SMALL
                    row.append(dict(wd, size=size, dx=x, dy=r * LH, wpx=ImageFont.truetype(FONT, size).getlength(wd["text"])))
                    x += row[-1]["wpx"] + size * 0.26
                bw = max(bw, x - row[-1]["size"] * 0.26); toks0 += row
            bh = KEY * 0.95 + (len(un) - 1) * LH
            for i, pa, pb in pieces:
                pos = fixed.get(i) or self.free(pa, pb, bw + 30, bh + 30, PREFER, i)
                if pos is None:
                    print(f"layer_18: no room for row {un[0]['row']} in shot {i}"); continue
                bx, by = pos[0] + 15, pos[1] + 15; toks = []
                for tk in toks0:
                    tk = dict(tk); tk["x"] = bx + tk["dx"]; tk["base"] = by + KEY * 0.80 + tk["dy"]     # common baseline per line
                    tk["on"] = pa if tk["start"] <= pa + 0.03 else tk["start"]
                    toks.append(tk)
                self.blocks.append(dict(row=un[0]["row"], rows=[ln["row"] for ln in un], shot=i, a=pa, b=pb, toks=toks, box=[bx, by, bx + bw, by + bh]))
                if os.environ.get("L18_DEBUG"):
                    print(f"rows {un[0]['row']:3d}-{un[-1]['row']:3d} shot {i:3d} {pa:7.2f}-{pb:7.2f} box {[int(v) for v in (bx, by, bw, bh)]} '{un[0]['text'][:14]}...'")

    # ---------------------------------------------------------------- GPU state, built on first use
    def init_gpu(self):
        g = {}
        tex = [periodic_noise(256, 1.15, s) for s in (11, 12, 13)]
        g["tex"] = [torch.from_numpy(np.tile(t, (2, 2))).to(dev)[None, None] for t in tex]
        hy, hx = 180, 320
        yy, xx = torch.meshgrid(torch.linspace(0, 1, hy, device=dev), torch.linspace(0, 1, hx, device=dev), indexing="ij")
        g["yy"], g["xx"] = yy, xx
        g["gen"] = torch.Generator(device=dev)
        g["spr"] = {}
        self.gpu = g

    def sample(self, tex, u, v):
        grid = torch.stack([(torch.remainder(u, 1.0) * 0.5 + 0.25) * 2 - 1, (torch.remainder(v, 1.0) * 0.5 + 0.25) * 2 - 1], -1)[None]
        return F.grid_sample(tex, grid, mode="bilinear", padding_mode="border", align_corners=False)[0, 0]

    def density(self, t, st, since):
        """The smoke: three drifting layers of periodic noise, the third one warping the others (it curls)."""
        g = self.gpu; xx, yy = g["xx"], g["yy"]
        lazy = st == "quiet"
        sp = 0.006 if lazy else 0.016
        bp = 0.0 if lazy else self.beat_push(t)
        w = self.sample(g["tex"][2], xx * 0.55 + t * 0.004, yy * 0.40 - t * 0.003)
        n1 = self.sample(g["tex"][0], xx * 0.85 + t * sp + (w - 0.5) * (0.35 + 0.25 * bp), yy * 0.60 - t * sp * 0.7)
        n2 = self.sample(g["tex"][1], xx * 1.7 - t * sp * 1.3 + (w - 0.5) * 0.5, yy * 1.2 - t * sp * 1.6 + bp * 0.03)
        d = (0.65 * n1 + 0.35 * n2 - 0.38) * 2.6
        return d.clamp(0, 1) ** 1.3

    def beat_push(self, t):
        i = int(np.searchsorted(self.beats, t + 1e-4)) - 1
        return math.exp(-(t - self.beats[i]) / 0.22) if i >= 0 else 0.0

    def flash_at(self, t):
        v = 0.0
        for f in self.flashes:
            d = t - f
            if 0 <= d < 0.25:
                v = max(v, math.exp(-d / 0.055))
        return v

    def dark_at(self, t):
        v = 0.0
        for a, b in self.dark:
            if a - 0.2 <= t < b + 0.3:
                v = max(v, ss(a - 0.2, a + 0.25, t) * (1 - ss(b, b + 0.3, t)))
        return v

    # ---------------------------------------------------------------- picture
    def look(self, x, t):
        st, since = self.state_at(t)
        # snap on the downbeat (2 frames), like the band switches
        k = ss(0, 0.07, since)
        prev = self.state_at(t - since - 0.01)[0] if since < 0.07 else st
        P = {"quiet": dict(sat=0.68, exp=0.88, warm=(1.03, 1.0, 0.92), lift=0.006, con=0.0, haze=0.55, veil=0.025, grain=0.042),
             "loud": dict(sat=1.0, exp=1.0, warm=(1.0, 1.0, 1.0), lift=0.0, con=0.16, haze=0.42, veil=0.035, grain=0.028),
             "solo": dict(sat=0.0, exp=1.02, warm=(1.0, 1.0, 1.0), lift=0.0, con=0.42, haze=0.50, veil=0.04, grain=0.080)}
        a, b = P[prev], P[st]
        mix = lambda key: a[key] + (b[key] - a[key]) * k if not isinstance(a[key], tuple) else tuple(p + (q - p) * k for p, q in zip(a[key], b[key]))
        q = {key: mix(key) for key in a}
        dark = self.dark_at(t)

        # --- haze in the room's own light (computed at 320 x 180)
        s = F.avg_pool2d(x[None], 8)[0]
        L = luma(s)
        src = ((L - 0.45) / 0.55).clamp(0, 1) ** 1.6
        hue = s / (s.max(0, keepdim=True)[0] + 1e-3)
        S = hue * src
        near = gblur(S, 7); far = gblur(F.avg_pool2d(S[None], 4)[0], 9)
        far = F.interpolate(far[None], size=S.shape[1:], mode="bilinear", align_corners=False)[0]
        amb = F.interpolate(F.avg_pool2d(s[None], 20), size=S.shape[1:], mode="bilinear", align_corners=False)[0]
        d = self.density(t, st, since)
        beat = 0.0 if st == "quiet" else 0.35 * self.beat_push(t)
        hz = (near * 0.9 + far * 1.8) * d * q["haze"] * (1 + beat) + amb * d * q["veil"] * 2.5
        hz = hz * (1 - 0.85 * dark)
        if st == "solo" or q["sat"] < 0.02:
            hz = luma(hz).repeat(3, 1, 1)
        hz = F.interpolate(hz[None], size=(H, W), mode="bilinear", align_corners=False)[0].clamp(0, 0.45)

        # --- grade
        y = luma(x)
        x = y + (x - y) * q["sat"]
        x = x * torch.tensor(q["warm"], device=dev).view(3, 1, 1) * q["exp"] * (1 - 0.35 * dark)
        if q["con"] > 0:
            x = x.clamp(0, 1); x = x + q["con"] * (x - x * x) * (2 * x - 1) * 2.0     # an S-curve about 0.5
        x = x * (1 - q["lift"]) + q["lift"] * torch.tensor([1.0, 0.92, 0.72], device=dev).view(3, 1, 1)
        x = 1 - (1 - x.clamp(0, 1)) * (1 - hz)                                         # screen the haze in
        f = self.flash_at(t)
        if f > 0.004:
            x = x + f * (0.38 * x + 0.05)
        return x, q["grain"]

    def grain(self, x, amt, t):
        g = self.gpu["gen"]; g.manual_seed(int(round(t * FPS)) * 7919 + 18)
        n = torch.randn((1, 1, H // 2, W // 2), device=dev, generator=g)
        n = F.interpolate(n, size=(H, W), mode="bilinear", align_corners=False)[0]
        y = luma(x).clamp(0, 1)
        return x + n * amt * (0.35 + 2.6 * y * (1 - y))

    # ---------------------------------------------------------------- words
    def word_t(self, tk):
        key = (tk["text"], tk["size"])
        sp = self.gpu["spr"]
        if key not in sp:
            arr, ink, pad = word_sprite(tk["text"], tk["size"], hash(key) % 100000)
            a = torch.from_numpy(arr).to(dev).permute(2, 0, 1)
            sp[key] = (a[:3].contiguous(), a[3:4].contiguous(), pad)
        return sp[key]

    def draw_words(self, x, t):
        for bl in self.blocks:
            if not (bl["a"] <= t < bl["b"]):
                continue
            br = 0.84 + 0.16 * min(1.0, max(0.0, (self.vox_at(t) + 32) / 22))        # breathes a little with the voice
            for tk in bl["toks"]:
                if t < tk["on"]:
                    continue
                rgb, a, pad = self.word_t(tk)
                x0 = int(round(tk["x"] - pad)); y0 = int(round(tk["base"] - pad - tk["size"] * 0.93))
                h, w = a.shape[1:]
                X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
                if X1 <= X0 or Y1 <= Y0:
                    continue
                aa = a[:, Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; reg = x[:, Y0:Y1, X0:X1]
                x[:, Y0:Y1, X0:X1] = reg * (1 - aa) + rgb[:, Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * aa * br
        return x

    def jitter_at(self, t):
        """Handheld camera on the last outro repeats: a slow hand wander that grows with each repeat, plus a short shake on
        each tapped word (harder on the key word). Returns (dx px, dy px, rotation rad, scale) or None. Dies out before
        the video's end fade (a fade between a shaken and a still picture would ghost)."""
        if not self.jit or t < self.jit[0][0] - 0.05 or t > self.jit_end:
            return None
        lvl = 0.0; kick = 0.0
        for t0, g, key in self.jit:
            if t >= t0 - 0.02:
                lvl = g; d = t - t0
                kick = max(kick, (1.0 if key else 0.55) * g * math.exp(-max(d, 0) / 0.32))
        out = 1 - ss(self.jit[-1][0] + 1.0, self.jit_end, t)
        lvl *= out; kick *= out
        if lvl < 1e-3 and kick < 1e-3:
            return None

        def wob(f, ph):
            return sum(math.sin(2 * math.pi * fq * t + p) / (1 + j) for j, (fq, p) in enumerate(zip(f, ph)))
        dx = 11 * lvl * wob((0.7, 1.9, 3.3), (0.3, 1.7, 4.1)) + 16 * kick * wob((9.0, 13.7), (0.9, 2.2))
        dy = 8 * lvl * wob((0.9, 2.3, 3.9), (2.1, 0.4, 5.0)) + 12 * kick * wob((11.1, 7.3), (1.3, 3.9))
        rot = math.radians(0.35 * lvl * wob((0.5, 1.6), (1.1, 2.8)) + 0.35 * kick * wob((8.1,), (0.2,)))
        env = ss(self.jit[0][0] - 0.3, self.jit[0][0] + 0.3, t) * out          # a steady slight zoom hides the edges (no zoom pops)
        return dx * env ** 0.5, dy * env ** 0.5, rot, 1.0 + 0.028 * env

    def shake(self, x, j):
        dx, dy, rot, sc = j; c, s = math.cos(rot) / sc, math.sin(rot) / sc
        th = torch.tensor([[c, -s * H / W, -2 * dx / W], [s * W / H, c, -2 * dy / H]], device=dev, dtype=torch.float32)[None]
        g = F.affine_grid(th, (1, 3, H, W), align_corners=False)
        return F.grid_sample(x[None], g, mode="bilinear", padding_mode="reflection", align_corners=False)[0]

    def apply(self, x, t):
        if self.gpu is None:
            self.init_gpu()
        j = self.jitter_at(t)
        if j is not None:                                # the picture is handheld; the words stay put (they are printed on top)
            x = self.shake(x, j)
        x, gr = self.look(x, t)
        x = self.draw_words(x, t)
        x = self.grain(x, gr, t)
        return x.clamp(0, 1)


# ---- where the words go: preferred centre (free space is searched around it) and placements fixed by eye:
# FIX[(normalised line text, start rounded to 0.1 s)] = {shot index: (x, y)}  (top-left of the block's search box)
PREFER = (W * 0.5, 300)
FIX = {}                                         # 12-02: the by-eye fix for shot 58 is gone: vertical slices now use the side bands
LYR = json.load(open(R + "/metadata/lyricist/18.json", encoding="utf-8"))     # its "key" words, by row          # shot 58 is a portrait slice: keep the line inside the picture, not across its edge
