"""14 Come As You Are: "Through the water" (own layer, 2026-12-02; replaces "Small Clone", kept as layer_14.smallclone.py).
The riff's chorus pedal without drawing a pedal: the words are seen through moving water. Every line is small, rough
photocopy lettering that wobbles (a refraction ripple) and doubles (a pool-blue copy swinging beside it) at the chorus
rate, locked to the beat grid (one swing per two beats). What the song says against itself washes itself out; the
refrain word sinks; the denial stays flat; the one sung title line is a weathered town welcome sign on the stage.
  water lines   every confirmed row (by row and word index; no lyric text in this file), in the free space of its shot
                found on the people map (video time = song time - start_at) for its whole time on screen, or in the
                black side band of a 4:3 shot / the blur band of the 9:16 shot. Words surface on their sung times
                (spread rows: whole); a line stays until its voice ends (vocal stem) + reading time, never past a cut.
  pairs         rows 6/7, 3+4/5 and 8/9: one block, the first line above. When the second line's key word is sung,
                the first smears and runs like wet ink (per-column runs, precomputed stages). A block that crosses a
                cut is placed free in both shots and is carried over formed (same place, no re-build).
  the refrain   the refrain word (rows 12 and 21: their last word; rows 13-15, 22-24, 29-32, 39-40) sinks deeper each
                time: depth 0 crisp, then more blur, deeper colour, more ripple, slower and lower, the last almost gone.
  the denial    rows 25-28 and 33-38: flat, small, grey, no copy, no ripple, no imagery; a tremble that grows a little
                with every repeat. Row 32 shows only its refrain word.
  the sign      row 0 (the title, sung once): a weathered welcome sign standing on the stage at the left wall, on the
                GoPro1 frame (stage-text technique: sprite -> quad on the full source frame -> the shot's crop, per frame,
                so it holds its place through the push-in); its words are painted on as they are sung; it takes the
                room's light. Evokes a town welcome sign (arched board, rivets, rust runs), no town name.
  falling water intro riff (6.0-19.9) and solo: thin falling streaks lit only by the room's own light (a blur of the frame
                itself: blue where the rig is blue), masked off every person box of the people map (feathered), so the
                band shows between them. Nothing recolours the picture.
API: L = Layer("14"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1; t = song time)."""
import json, math, os, sys
import cv2, numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440
sys.path[:0] = [R + "/setup", r"$VIBECUT_REPO\scripts"]
import stage_text as STX
FONT = r"C:\Windows\Fonts\BOD_PSTC.TTF"
BONE, POOL, DEEP, GREY = (236, 231, 214), (92, 188, 222), (126, 168, 182), (196, 194, 188)
SZ_N, SZ_K, SZ_M, SZ_D = 84, 116, 110, 66            # font px: normal (caps ~62), key words (~86), refrain (~81), denial (~49)
CAP = 0.74
READ = 1.1                                           # reading time after the voice ends (s), +0.12 s per word over 3

# ---- what is shown and how (row -> kind); pairs: (first rows, second row, key word index of the second, key words)
PAIRS = [((6,), 7, 0, {6: (2,), 7: (0,)}), ((3, 4), 5, 3, {3: (2,), 4: (2,), 5: (3,)}), ((8,), 9, 0, {8: (0,), 9: (2,)})]
REFRAIN_LAST = {12, 21}                              # rows whose LAST word is the refrain word
REFRAIN = [12, 13, 14, 15, 21, 22, 23, 24, 29, 30, 31, 32, 39, 40]     # in order: depth 0..13
DENIAL = [25, 26, 27, 28, 33, 34, 35, 36, 37, 38]                    # in order: tremble 0..9
ONLY_WORDS = {32: [0]}                               # row 32: only its refrain word
SIGN_ROW = 0
STREAKS = [(6.0, 19.9), (111.2, 149.5)]              # intro riff, solo (song time)
PREFER = {}                                          # row -> preferred centre (set by eye on the frames)

# ---- the band's light-up sign on each static camera's source frame: text never goes on it (GoPro2 shots checked by eye)
BAND_SIGN = {"Nikon": ((3840, 2160), (1390, 440, 1670, 770)), "GoPro1": ((3342, 1880), (2580, 700, 2710, 900))}
SIZE = {"16:9": (2560, 1440), "4:3": (1920, 1440), "9:16": (810, 1440)}

# ---- the sign on the GoPro1 source frame (3342 x 1880, the corrected files the plan's rects refer to)
G1 = (3342, 1880)
SIGN_SHOT = 19.34                                    # the GoPro1 shot (plan) that holds row 0
SIGN_QUAD = [(1150, 1010), (1515, 1016), (1515, 1408), (1150, 1408)]     # sprite corners -> source px (tl, tr, br, bl)
SIGN_SPR = (1095, 1176)                              # sprite size (3x the quad, same aspect)


def ss(a, b, x):
    u = min(max((x - a) / max(b - a, 1e-9), 0.0), 1.0); return u * u * (3 - 2 * u)


def _blur(a, r):
    if np.isscalar(r) and r <= 0:
        return a
    sx, sy = (r, r) if np.isscalar(r) else r
    return cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), sigmaX=float(sx), sigmaY=float(sy), borderType=cv2.BORDER_CONSTANT)


def photocopy(m, seed):
    """rough photocopy lettering: edges eaten by toner noise, specks dropped out, a few stray toner dots"""
    rng = np.random.default_rng(seed); h, w = m.shape
    n = _blur(rng.random((h, w)).astype(np.float32), 1.1)
    n = (n - n.mean()) / (n.std() + 1e-6)
    e = _blur(m, 1.0) + 0.16 * n
    a = np.clip((e - 0.5) * 5 + 0.5, 0, 1)
    drop = np.kron(rng.random((h // 3 + 1, w // 3 + 1)), np.ones((3, 3)))[:h, :w] > 0.955
    a *= 1 - 0.75 * drop
    near = _blur(m, 6) > 0.04
    dots = (rng.random((h, w)) > 0.9985) & near & (m < 0.1)
    a = np.maximum(a, _blur(dots.astype(np.float32), 0.7) * 2.2)
    return np.clip(a, 0, 1).astype(np.float32)


def text_mask(txt, size, pad=30):
    f = ImageFont.truetype(FONT, size); tw = int(f.getlength(txt)) + 2; cap = int(size * CAP)
    m = Image.new("L", (tw + 2 * pad, cap + 2 * pad), 0); ImageDraw.Draw(m).text((pad, pad + cap), txt, font=f, fill=255, anchor="ls")
    return np.asarray(m, np.float32) / 255, tw, cap


def smear_stages(a, n=16, seed=0):
    """wet ink: per-column runs downward, growing with the stage; the letters bleed and pale. -> list of alphas (h+P, w)"""
    rng = np.random.default_rng(seed); h, w = a.shape; P = int(h * 1.3)
    base = np.zeros((h + P, w), np.float32); base[:h] = a
    r = np.convolve(rng.random(w + 40), np.ones(9) / 9, "same")[20:20 + w]; r = (r - r.min()) / (np.ptp(r) + 1e-6)
    drips = rng.random(w) > 0.985; r = 0.25 + 0.55 * r + 0.9 * np.convolve(drips.astype(float), np.ones(5), "same").clip(0, 1)
    out = []
    for k in range(n):
        s = k / (n - 1); L = np.maximum(1, (r * P * s)).astype(np.float32); cur = base.copy()
        for d in range(1, int(L.max()) + 1, 2):
            sh = np.zeros_like(base); sh[d:] = base[:-d]
            fall = np.clip(1 - d / L, 0, 1) ** 0.7 * 0.72
            cur = np.maximum(cur, sh * fall[None])
        cur = _blur(cur, 0.6 + 3.2 * s)
        cur[:h] = np.maximum(cur[:h], base[:h] * (1 - 0.55 * s))
        out.append(np.clip(cur * (1 - 0.62 * s ** 1.3), 0, 1))
    return out


# ---------------------------------------------------------------- the sign (PIL, once)
def sign_sprites(words, seed=14):
    """-> board RGBA (posts, arched board, paint, rivets, rust runs) and one RGBA per word of the title, same canvas"""
    sw, sh = SIGN_SPR; rng = np.random.default_rng(seed); S = 2
    bw, bh = sw * S, sh * S
    # shapes (canvas units = sprite px)
    bx0, bx1, by0, by1 = 30, sw - 30, 120, 560                    # board body; the crest arches above by0
    crest = 105
    m = Image.new("L", (bw, bh), 0); d = ImageDraw.Draw(m)
    d.rounded_rectangle([bx0 * S, by0 * S, bx1 * S, by1 * S], radius=18 * S, fill=255)
    d.ellipse([(sw / 2 - 330) * S, (by0 - crest) * S, (sw / 2 + 330) * S, (by0 + crest) * S], fill=255)
    board = np.asarray(m.resize((sw, sh), Image.LANCZOS), np.float32) / 255
    pm = Image.new("L", (bw, bh), 0); dp = ImageDraw.Draw(pm)
    for px in (230, sw - 230):
        dp.rectangle([(px - 34) * S, (by1 - 30) * S, (px + 34) * S, (sh - 6) * S], fill=255)
    posts = np.asarray(pm.resize((sw, sh), Image.LANCZOS), np.float32) / 255
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    # paint: faded pool green-blue, mottled, darker toward the edges; chips show grey wood
    mott = _blur(rng.random((sh, sw)).astype(np.float32), 14); mott = (mott - mott.mean()) / (mott.std() + 1e-6)
    fine = _blur(rng.random((sh, sw)).astype(np.float32), 1.2); fine = (fine - fine.mean()) / (fine.std() + 1e-6)
    paint = np.array([62, 128, 136], np.float32)[None, None] * (1 + 0.10 * mott[..., None] + 0.05 * fine[..., None])
    edge = _blur(board, 22); paint *= (0.70 + 0.30 * np.clip(edge * 1.6 - 0.3, 0, 1))[..., None]
    chips = (_blur(rng.random((sh, sw)).astype(np.float32), 5) > 0.535) & (board > 0.5)
    chips = _blur(chips.astype(np.float32), 0.8)
    wood = np.array([96, 88, 76], np.float32)[None, None] * (1 + 0.12 * fine[..., None])
    rgb = paint * (1 - chips[..., None]) + wood * chips[..., None]
    # cream border inset
    inner = Image.new("L", (bw, bh), 0); di = ImageDraw.Draw(inner)
    di.rounded_rectangle([(bx0 + 22) * S, (by0 + 18) * S, (bx1 - 22) * S, (by1 - 22) * S], radius=10 * S, outline=255, width=9 * S)
    di.arc([(sw / 2 - 300) * S, (by0 - crest + 22) * S, (sw / 2 + 300) * S, (by0 + crest - 22) * S], 180, 360, fill=255, width=9 * S)
    inner = np.asarray(inner.resize((sw, sh), Image.LANCZOS), np.float32) / 255
    inner = photocopy(inner, seed + 1) * (1 - 0.6 * chips)
    cream = np.array([226, 216, 186], np.float32)
    rgb = rgb * (1 - inner[..., None]) + cream * inner[..., None]
    # rivets
    rv = Image.new("L", (bw, bh), 0); dr = ImageDraw.Draw(rv)
    for (cx, cy) in ((bx0 + 48, by0 + 44), (bx1 - 48, by0 + 44), (bx0 + 48, by1 - 48), (bx1 - 48, by1 - 48)):
        dr.ellipse([(cx - 11) * S, (cy - 11) * S, (cx + 11) * S, (cy + 11) * S], fill=255)
    rv = np.asarray(rv.resize((sw, sh), Image.LANCZOS), np.float32) / 255
    rgb = rgb * (1 - rv[..., None]) + np.array([70, 64, 58], np.float32) * rv[..., None]
    # rust / rain runs down from the rivets and the top edge
    runs = np.zeros((sh, sw), np.float32)
    for cx in [bx0 + 48, bx1 - 48] + list(rng.uniform(bx0 + 60, bx1 - 60, 9)):
        top = by0 + 44 if cx in (bx0 + 48, bx1 - 48) else rng.uniform(by0 - 40, by0 + 30)
        L = rng.uniform(90, 300); wd = rng.uniform(3, 9); x = int(cx)
        seg = (yy >= top) & (yy < top + L) & (np.abs(xx - x - 2 * np.sin(yy / 23)) < wd / 2)
        runs = np.maximum(runs, seg * np.clip(1 - (yy - top) / L, 0, 1) * rng.uniform(0.35, 0.7))
    runs = _blur(runs, 2.0) * board
    rgb = rgb * (1 - runs[..., None] * 0.85) + np.array([118, 72, 40], np.float32) * runs[..., None] * 0.85
    # posts: weathered grey-brown wood with grain
    grain = _blur(rng.random((sh, sw)).astype(np.float32), (0.8, 10)); grain = (grain - grain.mean()) / (grain.std() + 1e-6)
    prgb = np.array([78, 68, 58], np.float32)[None, None] * (1 + 0.14 * grain[..., None])
    a_board = np.clip(board, 0, 1); a_posts = np.clip(posts * (1 - a_board), 0, 1)
    out = prgb * a_posts[..., None] + rgb * a_board[..., None]
    A = np.clip(a_board + a_posts, 0, 1)
    shade = (0.82 + 0.18 * np.clip(1 - yy / sh, 0, 1))[..., None]                     # a little darker at the foot
    out = np.where(A[..., None] > 0, out / np.maximum(A[..., None], 1e-6), 0) * shade
    board_rgba = np.concatenate([np.clip(out, 0, 255) / 255, A[..., None]], -1)
    # the words: one line across the board, cream, photocopy-worn, a little paint loss
    size = 190; f = ImageFont.truetype(FONT, size); gap = 34
    ws = [w.upper() for w in words]; wl = [f.getlength(w) for w in ws]; tot = sum(wl) + gap * (len(ws) - 1)
    if tot > (bx1 - bx0) - 120:
        size = int(size * ((bx1 - bx0) - 120) / tot); f = ImageFont.truetype(FONT, size); gap = int(gap * size / 190)
        wl = [f.getlength(w) for w in ws]; tot = sum(wl) + gap * (len(ws) - 1)
    x = sw / 2 - tot / 2; base = (by0 + by1) / 2 + size * CAP / 2 + 6; wrgba = []
    for k, (w, l) in enumerate(zip(ws, wl)):
        m = Image.new("L", (sw * S, sh * S), 0); ImageDraw.Draw(m).text((x * S, base * S), w, font=ImageFont.truetype(FONT, size * S), fill=255, anchor="ls")
        a = np.asarray(m.resize((sw, sh), Image.LANCZOS), np.float32) / 255
        a = photocopy(a, seed + 10 + k) * (1 - 0.7 * chips) * (1 - 0.5 * runs)
        wrgba.append(np.concatenate([np.broadcast_to(np.array([228, 220, 194], np.float32) / 255, (sh, sw, 3)), a[..., None]], -1))
        x += l + gap
    return board_rgba.astype(np.float32), [w.astype(np.float32) for w in wrgba]


# ---------------------------------------------------------------- falling water (numpy, once)
def streak_texture(w, h, n, seed, lmin, lmax, amax):
    rng = np.random.default_rng(seed); t = np.zeros((h, w), np.float32)
    for _ in range(n):
        x = rng.uniform(0, w); y0 = rng.uniform(0, h); L = rng.uniform(lmin, lmax); wd = rng.uniform(0.8, 2.4); a = rng.uniform(0.35, 1.0) * amax
        xs = np.arange(int(x - 3), int(x + 4)); ys = np.arange(int(y0), int(y0 + L))
        prof = (np.clip((ys - y0) / L, 0, 1) ** 1.6)[:, None]                         # falling: the head (bottom) brightest
        cov = np.clip(wd / 2 + 0.5 - np.abs(xs + 0.5 - x), 0, 1)[None]
        t[ys[:, None] % h, xs[None] % w] = np.maximum(t[ys[:, None] % h, xs[None] % w], prof * cov * a)
    return t


class Layer:
    def __init__(self, song="14"):
        import people_map as PM
        tm = json.load(open(R + "/metadata/timing/14.json", encoding="utf-8")); self.rows = {r["row"]: r for r in tm["lines"]}
        dy = json.load(open(R + "/metadata/dynamics/14.json", encoding="utf-8")); self.beats = np.array(dy["beats"], float)
        P = json.load(open(R + "/_derived/check/director/14-plan.json", encoding="utf-8")); self.S0 = float(P.get("start_at", 0.0))
        self.shots = [(s["start"], s["end"], s.get("aspect", "16:9"), s["camera"], s) for s in P["shots"]]
        self.pm = PM.load("14"); self.pmt = np.array([f["t"] for f in self.pm.d["frames"]])
        self.vend = self.voice_ends()
        self.items = []                    # placed things: dict(kind, on, off, box, ...)
        self.build()
        self.yy = torch.arange(H, device=dev, dtype=torch.float32)
        self.init_sign(); self.init_streaks()

    # ------------------------------------------------------------ timing helpers
    def voice_ends(self):
        """per row: where the held voice really stops after the last word (vocal stem energy, as setup/qa_cuts_vs_lines.py)"""
        import soundfile as sf
        a, sr = sf.read(R + "/_derived/scratch/stems/14/vocals_roformer.flac"); a = a.mean(1) if a.ndim > 1 else a; h = sr // 50
        env = np.sqrt(np.convolve(a[: len(a) // h * h] ** 2, np.ones(h) / h, "same")[::h]); fl = max(0.004, 0.08 * np.percentile(env, 98))
        L = sorted([r for r in self.rows.values() if r.get("words")], key=lambda r: r["words"][0]["start"]); out = {}
        for k, r in enumerate(L):
            e = r["words"][-1]["end"]; nxt = L[k + 1]["words"][0]["start"] if k + 1 < len(L) else e + 3; j = int(e * 50)
            while j < min(len(env), int(min(nxt, e + 2.5) * 50)) and env[j] > fl:
                j += 1
            out[r["row"]] = max(e, j / 50)
        return out

    def shot_at(self, t):
        return next((s for s in self.shots if s[0] - 1e-3 <= t < s[1]), self.shots[-1])

    def chorus(self, t):
        """the chorus LFO: one swing per two beats, locked to the beat grid -> phase (radians)"""
        b = float(np.interp(t, self.beats, np.arange(len(self.beats)), left=t / 0.477, right=len(self.beats) + (t - self.beats[-1]) / 0.477))
        return math.pi * b

    # ------------------------------------------------------------ the people map (video time)
    def boxes(self, t0, t1, key):
        a = self.shot_at(min(t0 + 0.13, t1))[0]; b = self.shot_at(max(t1 - 0.13, t0))[1]        # never samples of a shot it is not in
        i0 = int(np.searchsorted(self.pmt, max(t0 - 0.13, a + 0.01) - self.S0)); i1 = int(np.searchsorted(self.pmt, min(t1 + 0.13, b - 0.01) - self.S0))
        return [b for f in self.pm.d["frames"][i0:max(i1, i0 + 1)] for b in f[key]]

    def free(self, t0, t1, w, h, prefer, extra=(), region=None, margin=50, ignore=None):
        """a w x h box free of every person (+margin) and head (+margin+30) seen in [t0, t1] (song time) and of the extra
        boxes; inside region (x0, y0, x1, y1). -> (x0, y0) nearest to prefer, or None"""
        ppl = [b for b in self.boxes(t0, t1, "people") if not (ignore and ignore(b))]
        hds = [b for b in self.boxes(t0, t1, "heads") if not (ignore and ignore(b))]
        obs = [(b[0] - margin, b[1] - margin, b[2] + margin, b[3] + margin) for b in ppl] + \
              [(b[0] - margin - 30, b[1] - margin - 30, b[2] + margin + 30, b[3] + margin + 30) for b in hds] + list(extra)
        rx0, ry0, rx1, ry1 = region or (90, 70, W - 90, H - 70); G = 10
        occ = np.zeros((H // G + 1, W // G + 1), np.int32)
        for b in obs:                                                   # obstacles on a 10 px grid (rounded outward)
            occ[max(0, int(b[1] // G)):max(0, int(math.ceil(b[3] / G))), max(0, int(b[0] // G)):max(0, int(math.ceil(b[2] / G)))] = 1
        S = np.zeros((occ.shape[0] + 1, occ.shape[1] + 1), np.int64); S[1:, 1:] = occ.cumsum(0).cumsum(1)
        gw, gh = int(math.ceil(w / G)), int(math.ceil(h / G))
        ys = np.arange(int(math.ceil(ry0 / G)), int((ry1 - h) // G) + 1); xs = np.arange(int(math.ceil(rx0 / G)), int((rx1 - w) // G) + 1)
        if not len(ys) or not len(xs):
            return None
        Y, X = np.meshgrid(ys, xs, indexing="ij")
        Y1, X1 = np.minimum(Y + gh, occ.shape[0]), np.minimum(X + gw, occ.shape[1])
        hit = S[Y1, X1] - S[Y, X1] - S[Y1, X] + S[Y, X]
        d = (X * G + w / 2 - prefer[0]) ** 2 + 1.6 * (Y * G + h / 2 - prefer[1]) ** 2
        d = np.where(hit == 0, d, np.inf)
        k = np.unravel_index(np.argmin(d), d.shape)
        return (int(X[k] * G), int(Y[k] * G)) if np.isfinite(d[k]) else None

    # ------------------------------------------------------------ building the lines
    def words_of(self, row):
        ws = self.rows[row]["words"]; idx = ONLY_WORDS.get(row, list(range(len(ws)))); out = []
        for j in idx:
            st = ws[j]["start"]; c = next((a for a, *_ in self.shots if st < a <= st + 0.15), None)   # a word sung a hair
            out.append((j, ws[j]["w"].upper().strip(",.!?()"), c if c is not None else st, ws[j]["end"]))  # before a cut lands after it
        return out

    def word_sprite(self, txt, size, seed, blur=0.0):
        m, tw, cap = text_mask(txt, size, pad=34)
        a = photocopy(m, seed)
        if blur > 0:
            a = _blur(a, blur) * (1 + 0.15 * min(blur, 4))
        return a, tw, cap

    def line(self, row, kind, keys=(), depth=0, n=0):
        """-> dict with words [dict(txt, a (np alpha), w, h, on, end, dx (offset from line centre), dy)], width, height"""
        spread = self.rows[row].get("words_spread"); ws = self.words_of(row); out = []
        for j, txt, st, en in ws:
            ref = kind == "refrain" or (row in REFRAIN_LAST and j == len(self.rows[row]["words"]) - 1)
            size = SZ_D if kind == "denial" else SZ_M if ref else SZ_K if j in keys else SZ_N
            blur = 0.55 * depth if ref else 0.0
            a, tw, cap = self.word_sprite(txt, size, seed=row * 31 + j * 7 + 3, blur=blur)
            on = ws[0][2] if spread else st
            out.append(dict(j=j, txt=txt, a=a, tw=tw, cap=cap, on=on, end=en, ref=ref, size=size))
        gap = 22; widths = [w["tw"] for w in out]; caps = [w["cap"] for w in out]
        tot = sum(widths) + gap * (len(out) - 1); x = -tot / 2; capmax = max(caps)
        for w in out:
            w["dx"] = x + w["tw"] / 2; w["dy"] = -(w["cap"]) / 2 + capmax / 2 - capmax / 2   # all on one baseline (centre of the tallest caps = 0)
            w["dy"] = capmax / 2 - w["cap"] / 2; x += w["tw"] + gap
        return dict(row=row, kind=kind, words=out, wid=tot, hgt=capmax, depth=depth, n=n)

    def stack_band(self, L, maxw=270):
        """4:3 / 9:16: words stacked, scaled to fit the band width"""
        sc = min(1.0, maxw / max(w["tw"] for w in L["words"])); y = 0.0; lines = [[]]; cur = 0
        for w in L["words"]:
            if lines[-1] and cur + 18 + w["tw"] * sc > maxw:
                lines.append([]); cur = 0
            cur += (18 if lines[-1] else 0) + w["tw"] * sc; lines[-1].append(w)
        pitch = max(w["cap"] for w in L["words"]) * sc + 34
        for k, ln in enumerate(lines):
            tw = sum(w["tw"] * sc for w in ln) + 18 * (len(ln) - 1); x = -tw / 2
            for w in ln:
                w["dx"] = x + w["tw"] * sc / 2; w["dy"] = (k - (len(lines) - 1) / 2) * pitch; x += w["tw"] * sc + 18
        L["scale"] = sc; L["wid"] = maxw; L["hgt"] = pitch * len(lines)
        return L

    def window(self, rows):
        """on = first word; off = voice end of the last row + reading time, never past the cut after the voice"""
        on = min(self.words_of(r)[0][2] for r in rows); last = rows[-1]; ve = self.vend.get(last, self.words_of(last)[-1][3])
        if last in ONLY_WORDS:
            ve = self.words_of(last)[-1][3] + 0.4
        nw = len(self.words_of(last)); off = ve + READ + 0.12 * max(0, nw - 3)
        s = self.shot_at(ve)
        nxt = min((r["words"][0]["start"] for r in self.rows.values() if r.get("words") and r["words"][0]["start"] > self.words_of(last)[-1][2] + 0.05), default=1e9)
        if off > s[1] - 0.03 and s[1] >= min(ve + 0.55, nxt - 0.05):   # (the next line begins at the cut: the song moves on)              # the cut comes after the line was read: leave before it
            off = s[1] - 0.001; self._at_cut = True                       # it goes with the cut, whole (no fade)
        # else the cut falls inside the voice + reading time: the line is carried over it formed (same place, placed free in
        # both shots, no re-build) and leaves in the next shot
        at, self._at_cut = getattr(self, "_at_cut", False), False
        return on, off, at

    def crop_at(self, shot, t):
        """the plan's crop of a shot at song time t (as setup/render_song.py framed(), no sway) -> x0, y0, w, h, PW, PH"""
        a, b, asp, cam, sp = shot; (SW, SH), _ = BAND_SIGN[cam]; PW, PH = SIZE.get(asp, SIZE["16:9"])
        r0, r1 = sp["rect_start_px"], sp["rect_end_px"]; u = min(1.0, max(0.0, (t - a) / (b - a)))
        w0, w1 = r0[2] - r0[0], r1[2] - r1[0]; w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u); e = u * u * (3 - 2 * u)
        cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e; cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
        w = min(w, SW, SH * PW / PH); h = w * PH / PW
        return min(max(cx - w / 2, 0), SW - w), min(max(cy - h / 2, 0), SH - h), w, h, PW, PH

    def sign_obstacles(self, t0, t1):
        out = []
        for sh in self.shots:
            if sh[1] <= t0 or sh[0] >= t1 or sh[3] not in BAND_SIGN or sh[4].get("panels"):
                continue
            bx = BAND_SIGN[sh[3]][1]
            for t in np.linspace(max(t0, sh[0]), min(t1, sh[1]), 6):
                x0, y0, w, h, PW, PH = self.crop_at(sh, t); k = PW / w; ox = (W - PW) / 2
                out.append((ox + (bx[0] - x0) * k - 30, (bx[1] - y0) * k - 30, ox + (bx[2] - x0) * k + 30, (bx[3] - y0) * k + 30))
        return out

    def place_line(self, L, t0, t1, prefer, extra):
        """box for one line over [t0, t1] (song time): free space of its shot(s); in a 4:3 or 9:16 shot a side band"""
        s = self.shot_at(t0 + 0.12); s2 = self.shot_at(t1 - 0.12)
        bw, bh = L["wid"] + 90 + 2 * (6 + L["n"]), L["hgt"] + 70 + L.get("sink", 0); extra = list(extra) + self.sign_obstacles(t0, t1)
        if s[2] in ("4:3", "9:16") and s is s2:
            band = 320 if s[2] == "4:3" else 875; mw = 270 if s[2] == "4:3" else 600
            self.stack_band(L, mw); bw, bh = mw + 40, L["hgt"] + 60 + L.get("sink", 0); p = None
            for cx in (band / 2, W - band / 2):
                reg = (cx - bw / 2 - 12, 90, cx + bw / 2 + 12, H - 90)
                p = self.free(t0, t1, bw, bh, (cx, 520), extra, reg, margin=0,
                              ignore=(lambda b: s[2] == "4:3" or (b[2] <= band + 40 or b[0] >= W - band - 40)))
                if p:
                    break
            p = p or (int(band / 2 - bw / 2), int(H / 2 - bh / 2)); L["band"] = True
        else:
            p = None
            for m in (50, 30, 12):
                p = self.free(t0, t1, bw, bh, prefer, extra, margin=m)
                if p:
                    break
            if not p:
                print(f"14: no free box for row {L['row']} ({bw}x{bh}) {t0:.2f}-{t1:.2f}")
                p = (W // 2 - bw // 2, 80)
        L["box"] = (p[0], p[1], p[0] + bw, p[1] + bh); L["cx"] = p[0] + bw / 2; L["cy"] = p[1] + 35 + L["hgt"] / 2 if not L.get("band") else p[1] + 30 + L["hgt"] / 2
        return L["box"]

    def place(self, item):
        extra = [b for it in self.items if it["on"] < item["off"] + 0.1 and it["off"] > item["on"] - 0.1 for b in it["boxes"]]
        item["boxes"] = []
        for k, L in enumerate(item["lines"]):
            t0 = (L["words"][0]["on"] if k else item["on"]) - 0.1; t1 = item["off"] + 0.1
            pref = PREFER.get(L["row"], (1280, 320))
            if k:                                                      # the second line of a pair: under the first
                pb = item["boxes"][0]; pref = ((pb[0] + pb[2]) / 2, pb[3] + L["hgt"] / 2 + 50)
            item["boxes"].append(self.place_line(L, t0, t1, pref, extra + item["boxes"]))
        item["box"] = item["boxes"][0]

    def build(self):
        used = {SIGN_ROW}; plan = []
        for A, B, kw, keys in PAIRS:
            plan.append(("pair", list(A) + [B], dict(A=A, B=B, kw=kw, keys=keys))); used |= set(A) | {B}
        for k, r in enumerate(REFRAIN):
            if r in REFRAIN_LAST:
                plan.append(("water", [r], dict(depth=k)))
            else:
                plan.append(("refrain", [r], dict(depth=k)))
            used.add(r)
        for k, r in enumerate(DENIAL):
            plan.append(("denial", [r], dict(n=k))); used.add(r)
        for r in sorted(self.rows):
            if r not in used and self.rows[r]["status"] == "confirmed" and self.rows[r].get("words"):
                plan.append(("water", [r], {}))
        plan.sort(key=lambda p: self.words_of(p[1][0])[0][2])
        for kind, rows, o in plan:
            on, off, at_cut = self.window(rows)
            if kind == "pair":
                A, B = o["A"], o["B"]
                la = self.line(A[0], "water", o["keys"].get(A[0], ())); lb = self.line(B, "water", o["keys"].get(B, ()))
                item = dict(kind="pair", rows=rows, lines=[la, lb], on=on, off=off,
                            trig=self.words_of(B)[o["kw"]][2], repeat=[self.words_of(a)[0][2] for a in A[1:]])
                for w in la["words"]:
                    w["smear"] = smear_stages(w["a"], 16, seed=A[0] * 100 + w["j"])
            else:
                L = self.line(rows[0], "denial" if kind == "denial" else "refrain" if kind == "refrain" else "water",
                              depth=o.get("depth", 0), n=o.get("n", 0))
                sink = 0
                if kind == "refrain" or rows[0] in REFRAIN_LAST:
                    sink = int(10 + 4 * o.get("depth", 0))
                L["sink"] = sink
                item = dict(kind=kind, rows=rows, lines=[L], on=on, off=off, sink=sink, depth=o.get("depth", 0), n=o.get("n", 0))
            item["at_cut"] = at_cut
            self.place(item)
            self.items.append(item)
        for it in self.items:                                             # sprites to the GPU
            for L in it["lines"]:
                for w in L["words"]:
                    w["t"] = torch.from_numpy(w["a"]).to(dev)[None, None]
                    if "smear" in w:
                        w["ts"] = [torch.from_numpy(s).to(dev)[None, None] for s in w["smear"]]
        self.items.sort(key=lambda i: i["on"])

    # ------------------------------------------------------------ drawing words through water
    def warp(self, a, t, amp, ph, freq=1.0):
        """refraction ripple: rows slide sideways along a travelling sine, columns bob a little"""
        _, _, h, w = a.shape
        ys = torch.linspace(-1, 1, h, device=dev)[:, None].expand(h, w); xs = torch.linspace(-1, 1, w, device=dev)[None].expand(h, w)
        yp = torch.arange(h, device=dev, dtype=torch.float32)[:, None]; xp = torch.arange(w, device=dev, dtype=torch.float32)[None]
        dx = amp * torch.sin(2 * math.pi * yp / 64.0 + ph) + 0.25 * amp * torch.sin(2 * math.pi * yp / 29.0 - 1.7 * ph)
        dyy = 0.3 * amp * torch.sin(2 * math.pi * xp / 90.0 + 0.8 * ph)
        g = torch.stack([xs + dx.expand(h, w) * 2 / w, ys + dyy.expand(h, w) * 2 / h], -1)[None]
        return F.grid_sample(a, g, mode="bilinear", padding_mode="zeros", align_corners=True)

    def put(self, x, a, cx, cy, col, alpha, scale=1.0):
        """composite alpha mask a [1,1,h,w] with a colour at centre (cx, cy)"""
        if alpha <= 0.004:
            return x
        if scale != 1.0:
            a = F.interpolate(a, scale_factor=scale, mode="bilinear", align_corners=False)
        _, _, h, w = a.shape; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        m = (a[0, :, ys - y0:ye - y0, xs - x0:xe - x0] * alpha).clamp(0, 1)
        c = torch.tensor(col, device=dev, dtype=torch.float32).view(3, 1, 1) / 255
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - m) + c * m
        return x

    def seat(self, x, a, cx, cy, alpha, scale=1.0, k=0.38):
        """a soft dark seat under the letters so they read on the lit haze (darkens only under the word)"""
        if alpha <= 0.004:
            return x
        b = F.avg_pool2d(F.pad(a, [6] * 4), 13, 1)
        b = F.avg_pool2d(F.pad(b, [6] * 4), 13, 1)
        if scale != 1.0:
            b = F.interpolate(b, scale_factor=scale, mode="bilinear", align_corners=False)
        _, _, h, w = b.shape; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        m = (b[0, :, ys - y0:ye - y0, xs - x0:xe - x0] * alpha * k * 1.6).clamp(0, 0.6)
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - m)
        return x

    def draw_item(self, x, it, t):
        ph = self.chorus(t); fade_out = 1.0 if it["at_cut"] else 1 - ss(it["off"] - 0.4, it["off"], t); sinkout = 1 - fade_out
        for li, L in enumerate(it["lines"]):
            sc = L.get("scale", 1.0)
            smear = ss(it["trig"], it["trig"] + 1.7, t) if it["kind"] == "pair" and li == 0 else 0.0
            for w in L["words"]:
                d = t - w["on"]
                if d < 0:
                    continue
                cx = L["cx"] + w["dx"]; cy = L["cy"] + w["dy"]
                surf = ss(0, 0.22, d)                                          # surfaces on its sung time
                al = surf * fade_out
                if it["kind"] == "denial":                                     # flat: no ripple, no copy; it trembles
                    amp = 0.5 + 0.6 * it["n"]
                    jx = amp * (math.sin(2 * math.pi * 13.1 * t + w["j"]) + 0.6 * math.sin(2 * math.pi * 7.3 * t + 2.1 * w["j"]))
                    jy = 0.6 * amp * math.sin(2 * math.pi * 11.7 * t + 1.3 * w["j"])
                    x = self.seat(x, w["t"], cx + jx, cy + jy, al, sc, 0.3)
                    x = self.put(x, w["t"], cx + jx, cy + jy, GREY, al * 0.92, sc)
                    continue
                if w["ref"]:                                                   # the refrain word: deeper each time
                    k = it["depth"]; u = k / 13
                    amp = (0.9 + 0.4 * k) * (1 + 1.6 * (1 - ss(0, 0.6, d)) + 2.0 * sinkout)
                    col = tuple(int(BONE[i] + (POOL[i] - BONE[i]) * min(1, u * 1.6) + (DEEP[i] - POOL[i]) * max(0, u * 1.6 - 0.6) / 1.0 * 0.8) for i in range(3))
                    base_al = 1.0 - 0.042 * k if k < 13 else 0.32          # the last one: almost gone
                    cy += it.get("sink", 0) * ss(w["on"], max(it["off"], w["on"] + 1), t)
                    copy_al = 0.5 * (1 - 0.5 * u); off = 5 + 0.6 * k
                else:
                    amp = 1.1 * (1 + 1.8 * (1 - ss(0, 0.5, d)) + 2.5 * sinkout); col = BONE; base_al = 1.0; copy_al = 0.55; off = 5
                kick = 0.0
                for rt in it.get("repeat", []):                                # a row sung again: the copy kicks out and returns
                    if li == 0 and 0 <= t - rt < 0.9:
                        kick = 16 * math.sin(math.pi * (t - rt) / 0.9)
                a = w["t"]
                if smear > 0:
                    st = w["ts"][min(15, int(smear * 15.999))]; a = st; amp *= 1 + 0.5 * smear
                    cy += (st.shape[2] - w["t"].shape[2]) / 2 * sc
                aw = self.warp(a, t, amp, ph + 0.9 * w["j"])
                ac = self.warp(a, t, amp * 1.2, ph + 0.9 * w["j"] + 1.9)
                ox = off + 5 * math.sin(ph) + kick; oy = -0.3 * ox
                x = self.seat(x, aw, cx, cy, al * base_al, sc)
                x = self.put(x, ac, cx + ox * sc, cy + oy * sc, POOL, al * base_al * copy_al * (1 - 0.6 * smear), sc)
                x = self.put(x, aw, cx, cy, col, al * base_al, sc)
        return x

    # ------------------------------------------------------------ the sign
    def init_sign(self):
        r = self.rows[SIGN_ROW]; ws = r["words"]
        self.sign_words = [(w["start"], w["end"]) for w in ws]
        board, words = sign_sprites([w["w"].strip(",.!?") for w in ws])
        stack = np.concatenate([board[..., :3] * board[..., 3:4], board[..., 3:4]] + [np.concatenate([w[..., :3] * w[..., 3:4], w[..., 3:4]], -1) for w in words], -1)
        self.sign_t = torch.from_numpy(stack).to(dev).permute(2, 0, 1)[None].contiguous()          # premultiplied, 4 per layer
        self.sign_n = len(words)
        s = next(s for s in self.shots if abs(s[0] - SIGN_SHOT) < 1e-3)
        self.sign_shot = s; sw, sh = SIGN_SPR
        self.Hs = STX.sprite_homography(np.float64(SIGN_QUAD), sw, sh)
        self.sign_on = self.sign_words[0][0] - 0.45
        self.sign_off = s[1]                                             # it stands until the camera cuts away

    def sign_crop(self, t):
        a, b, _, _, s = self.sign_shot; r0, r1 = s["rect_start_px"], s["rect_end_px"]; u = min(1.0, max(0.0, (t - a) / (b - a)))
        w0, w1 = r0[2] - r0[0], r1[2] - r1[0]; w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u); e = u * u * (3 - 2 * u)
        cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e; cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
        w = min(w, G1[0], G1[1] * W / H); h = w * H / W
        return min(max(cx - w / 2, 0), G1[0] - w), min(max(cy - h / 2, 0), G1[1] - h), w

    def sign_H(self, t):
        return STX.crop_matrices([self.sign_crop(t)], W)[0] @ self.Hs

    def sign_bbox(self, t):
        Hf = self.sign_H(t); sw, sh = SIGN_SPR
        c = Hf @ np.float64([[0, sw, sw, 0], [0, 0, sh, sh], [1, 1, 1, 1]]); xs, ys = c[0] / c[2], c[1] / c[2]
        return xs.min(), ys.min(), xs.max(), ys.max()

    def draw_sign(self, x, t):
        Hf = self.sign_H(t); x0, y0, x1, y1 = [int(v) for v in self.sign_bbox(t)]
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1 + 1), min(H, y1 + 1)
        sw, sh = SIGN_SPR
        Hi = torch.from_numpy(np.linalg.inv(Hf)).to(dev)
        ys_, xs_ = torch.meshgrid(torch.arange(y0, y1, device=dev, dtype=torch.float64) + 0.5, torch.arange(x0, x1, device=dev, dtype=torch.float64) + 0.5, indexing="ij")
        q = torch.stack([xs_, ys_, torch.ones_like(xs_)], -1) @ Hi.T
        g = torch.stack([q[..., 0] / q[..., 2] / sw * 2 - 1, q[..., 1] / q[..., 2] / sh * 2 - 1], -1)[None].float()
        fg = F.grid_sample(self.sign_t, g, mode="bilinear", padding_mode="zeros", align_corners=False)[0]
        # the room's light on it: the frame around the sign, blurred, normalised (keeps the sign's own colours, lit by the rig)
        roi = x[:, y0:y1, x0:x1]
        lt = F.avg_pool2d(roi[None], kernel_size=(max(1, (y1 - y0) // 4), max(1, (x1 - x0) // 4)), ceil_mode=True)
        lt = F.interpolate(lt, size=(y1 - y0, x1 - x0), mode="bilinear", align_corners=False)[0]
        lum = lt.mean(0, keepdim=True).clamp(min=0.02); tint = (lt / lum).clamp(0.5, 1.8)
        light = (0.62 + 0.38 * tint) * (0.78 + 0.5 * lum.clamp(0, 0.6))
        appear = ss(self.sign_on, self.sign_on + 0.4, t)
        out = roi.clone()
        layers = [(fg[0:4], appear)]
        for k in range(self.sign_n):
            st, en = self.sign_words[k]; d = t - st
            if d >= 0:
                layers.append((fg[4 + 4 * k:8 + 4 * k], ss(0, 0.2, d) * appear))
        for L, al in layers:
            a = L[3:4] * al
            # a soft shadow on the wall behind (only for the board)
            out = out * (1 - a) + (L[:3] * al) * light
        # soft contact shadow under the board edge: a darkened halo
        x[:, y0:y1, x0:x1] = out
        return x

    # ------------------------------------------------------------ falling water
    def init_streaks(self):
        self.tex = [torch.from_numpy(streak_texture(W, 2 * H, 900, 141, 90, 320, 0.6)).to(dev),
                    torch.from_numpy(streak_texture(W, 2 * H, 420, 142, 180, 520, 0.85)).to(dev)]
        self.speed = [2300.0, 3400.0]

    def person_mask(self, t):
        """1 = free, 0 = a person (people-map boxes within 0.3 s in this shot, +40 px, feathered); 1/8 resolution"""
        s = self.shot_at(t); t0, t1 = max(s[0], t - 0.3), min(s[1], t + 0.3)
        m = torch.ones(1, 1, H // 8, W // 8, device=dev)
        for b in self.boxes(t0 + 0.13, t1 - 0.13, "people"):
            x0, y0, x1, y1 = [int(v / 8) for v in (b[0] - 40, b[1] - 50, b[2] + 40, b[3] + 40)]
            m[..., max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 0
        for _ in range(2):
            m = F.avg_pool2d(F.pad(m, [4] * 4, mode="replicate"), 9, 1)
        m = ((m - 0.5) * 2).clamp(0, 1)                                    # the feather stays outside the box
        return F.interpolate(m, size=(H, W), mode="bilinear", align_corners=False)[0]

    def draw_streaks(self, x, t, k):
        sheet = torch.zeros(H, W, device=dev)
        for tex, sp in zip(self.tex, self.speed):
            off = int(sp * t) % (2 * H)
            sheet = torch.maximum(sheet, torch.roll(tex, off, 0)[:H])
        sheet = sheet * self.person_mask(t)[0] * k
        lt = F.avg_pool2d(x[None], 16)
        lt = F.avg_pool2d(F.pad(lt, [3] * 4, mode="replicate"), 7, 1)
        lt = F.interpolate(lt, size=(H, W), mode="bilinear", align_corners=False)[0]
        ref = torch.roll(x, 3, 2)                                          # a sliver of refraction inside the water
        s = sheet[None]
        x = x * (1 - 0.45 * s) + ref * 0.45 * s
        return (x + s * (lt.clamp(0, 1) ** 0.85) * 1.9).clamp(0, 1)

    # ------------------------------------------------------------ per frame
    def apply(self, x, t):
        for a, b in STREAKS:
            if a <= t < b:
                x = self.draw_streaks(x, t, ss(a, a + 1.2, t) * (1 - ss(b - 1.0, b, t)))
        if self.sign_on <= t < self.sign_off:
            x = self.draw_sign(x, t)
        for it in self.items:
            if it["on"] <= t < it["off"]:
                x = self.draw_item(x, it, t)
        return x
