"""12 Rock You Like A Hurricane (the venue, 2026-10-10): own lyric layer, "Landfall".

Idea: the storm arrives on the stage. Every HERE I AM (the keys/vocal's arrival line, the crowd's cue) is a set of 80s
airbrushed-chrome letters standing ON the stage, in front of the keys player, on the band leader's own calibrated
stage plane (metadata/planes/12.json "here_i_am_final": yaw/pitch/roll/focal of the Nikon, his x): a real object in the
room, so it holds its place on the stage while the shot pushes in or pulls out and the audience's heads pass in front
of it. It lands on the line's first word with a slam and a cold lightning flash on the room; the flash grows chorus by
chorus (the storm makes landfall harder each time), and a light glint runs across the chrome. HURRICANE is the answer:
red-hot metal in the shot's free space, hotter each chorus, with the scorpion's sting growing on its E (the album's
"first sting", the band's brand, evoked, never the wordmark). Verse lines stay few and small, in steel: the road
("time for a show"), the cage, the hunt. The solo, the innuendo lines and everything unconfirmed stay off screen.

How the plane is drawn: the finished no-lyrics video is the published cut (cine-3 renderer, sidecar
_derived/ReviewCine-nolyrics/12-Rock you like a Hurricane.mp4.json). Each of its Nikon shots is a crop (x, y, w) of the
4K Nikon frame, keyframed and eased exactly as render_cinematic._keyval / cinematic_test.expr (smootherstep, width in
log space), 8-frame dissolves centred on the cuts. Per output frame: H(f) = S(crop(t)) . Hs (vibecut stage_text.py),
Hs = the sprite onto the plane quad on the full Nikon frame. A line sung into a cut lands when the 8-frame dissolve
is over; in a dissolve only the incoming shot carries the letters (two mappings at once read as a doubled word). Occlusion: the YOLO11x-seg person masks of
the Nikon (_derived/people_seg/Nikon/12-...npz, 30 fps) of the AUDIENCE (boxes reaching the bottom of the frame) are
cut out of the letters, so the heads in front pass in front of the words. If the video is ever a render of
_derived/check/director/12-plan.json instead (render_song.py, no sway), the crops come from that plan (framed()).

Timing: metadata/timing/12.json, confirmed rows only (swap the file for taps and this layer follows it). While the
timing is "machine", the eleven HERE I AM lines come from assets_12/here_i_am_onsets.json (measured on the vocal stem;
one of them is the confirmed row 18).
API (setup/overlay_lyrics.py): L = Layer("12"); x = L.apply(x, t), x float RGB [3, 1440, 2560] on CUDA, 0..1."""
import json, math, os, re, subprocess, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import stage_text as STX

dev = "cuda"
R = r"$VIBECUT_SHOW_ROOT"
OW, OH, FPS = 2560, 1440, 30
SIDECAR = R + r"\_derived\ReviewCine-nolyrics\12-Rock you like a Hurricane.mp4.json"
PLAN = R + r"\_derived\check\director\12-plan.json"
TIMING = R + r"\metadata\timing\12.json"
PLANES = R + r"\metadata\planes\12.json"
SEG = R + r"\_derived\people_seg\Nikon\12-Rock you like a Hurricane.npz"
PEOPLE = R + r"\_derived\overnight\people_12.json"
DYN = R + r"\metadata\dynamics\12.json"
STEM = R + r"\_derived\scratch\stems\12\vocals_roformer.flac"
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets_12")
NIKON_OFF = 37.439                                   # Nikon file t = song t - 37.439 (cams_12.json)
NIKON_WH = (3840, 2160)
F_HEAVY = r"C:\Windows\Fonts\FRAHVIT.TTF"            # Franklin Gothic Heavy Italic: the typography approved 2026-11-27
F_DEMI = r"C:\Windows\Fonts\FRADMIT.TTF"

# ---- the stage plane: his calibration (here_i_am_final: yaw, pitch, roll, focal, x); the height is lifted from his
# 1717 to 1560 and the width cut from 1593 to 1040 so the whole line fits inside every crop of the published cut (its
# Nikon crops end at y 1644-1950 of the 4K frame; at 1717 the letters were cut by the frame edge in most shots)
PLANE_NAME, PLANE_X, PLANE_Y, PLANE_W = "here_i_am_final", 2440.0, 1560.0, 1040.0
# Where each landfall stands on that plane (centre on the 4K Nikon frame; same yaw/pitch/roll/focal, same size). One spot
# per chorus, so the line strikes the same place on the stage every four bars; chosen by
# _derived/check/own/12/verify/place_search.py as the least hidden by the audience's heads and least over the band
# (chorus 1 and 2: the room stands in front of the stage front, so the letters stand higher/right of the keys player).
SPOTS = [(0, 100, 2700.0, 1290.0), (100, 200, 2440.0, 1520.0), (200, 243.5, 2620.0, 1440.0), (243.5, 999, 2470.0, 1560.0)]
PLANE_ALPHA = 0.86                                   # his 11-27 note: slightly translucent, the stage shows through
SIGN_SRC = (1400, 450, 1660, 760)                    # the band's light-up sign on the Nikon 4K frame (text never on it)

# ---- palette (approved 11-27 typography)
CHROME = [(0, "#FFFFFF"), (0.42, "#B0BAC8"), (0.52, "#2E323E"), (0.62, "#788296"), (1.0, "#F0F4FF")]
STEEL = [(0, "#FFFFFF"), (0.48, "#C9D1DE"), (0.50, "#59616F"), (0.53, "#AEB7C6"), (1.0, "#EEF2F8")]
HOT1 = [(0, "#FF2E18"), (0.35, "#FF8C1E"), (0.55, "#FFECBE"), (0.75, "#FF8C1E"), (1.0, "#FF2E18")]
HOT3 = [(0, "#FF8C1E"), (0.25, "#FFECBE"), (0.5, "#FFFFFF"), (0.75, "#FFECBE"), (1.0, "#FF8C1E")]
INK, HOT_STROKE, RED, EMBER = "#14141A", "#460600", "#FF2E18", "#FF8C1E"
FLASH = torch.tensor([0.86, 0.92, 1.0]).view(3, 1, 1)          # the lightning: cold white

# ---- which confirmed rows are shown (matched by text, so a tapped timing file with other row numbers still works)
SHOW = {"its time for a show": ("steel", "show"), "lust is in cages": ("steel", "cages"),
        "on the hunt tonight": ("steel", "hunt")}


def hx(s):
    s = s.lstrip("#"); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def norm(s):
    return re.sub(r"[^a-z ]", "", s.lower().replace("(", " ").replace(")", " ")).strip()


def ss(a, b, x):
    u = min(max((x - a) / max(b - a, 1e-9), 0.0), 1.0); return u * u * (3 - 2 * u)


# =====================================================================  sprites (PIL / numpy, once)
def _grad(h, y0, y1, stops):
    u = np.clip((np.arange(h, dtype=np.float32) - y0) / max(1.0, y1 - y0), 0, 1)
    cols = [hx(c) for _, c in stops]; xs = [p for p, _ in stops]
    return np.stack([np.interp(u, xs, [c[i] for c in cols]) for i in range(3)], -1)[:, None, :] / 255.0


def _blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),
                      np.float32) / 255.0


def _dil(a, r):
    r = max(1, int(round(r)))
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * r + 1)), np.float32) / 255


def _over(P, A, col, a):
    a = np.clip(a, 0, 1)[..., None]; col = np.broadcast_to(np.asarray(col, np.float32), P.shape)
    return col * a + P * (1 - a), a[..., 0] + A * (1 - a[..., 0])


def sting(d, x0, y0, s, frac):
    """The sting spur on the E: a tapered curl up from the E's foot (frac 0..1 of its length)."""
    if frac <= 0.01:
        return
    p0, p1, p2 = (x0, y0), (x0 + 0.20 * s, y0 + 0.03 * s), (x0 + 0.27 * s, y0 - 0.24 * s)
    pts = [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
            (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in np.linspace(0, frac, 40)]
    L, Rr = [], []
    for i, (px, py) in enumerate(pts):
        j0, j1 = max(0, i - 1), min(len(pts) - 1, i + 1)
        dx, dy = pts[j1][0] - pts[j0][0], pts[j1][1] - pts[j0][1]; n = math.hypot(dx, dy) or 1
        w = 0.075 * s * (1 - i / (len(pts) - 1)) / 2
        L.append((px - dy / n * w, py + dx / n * w)); Rr.append((px + dy / n * w, py - dx / n * w))
    d.polygon(L + Rr[::-1], fill=255)


def sprite(text, kind, size, heat=0.0, spur=0.0):
    """-> dict(t: GPU tensor [5, h, w] = premultiplied RGB, alpha, letter-face fill; w, h, cap, base)."""
    font = ImageFont.truetype(F_HEAVY if kind != "small" else F_DEMI, size)
    cap = -font.getbbox("H", anchor="ls")[1]
    tw = font.getlength(text)
    pad = int(0.55 * size) if kind == "hot" else int(0.32 * size) + 8
    extra = int(0.36 * size) if spur > 0 else 0
    W, H = int(tw + 2 * pad + extra) + 2, int(cap + 0.35 * size + 2 * pad) + 2
    x0, base = pad, pad + cap
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    d.text((x0, base), text, font=font, fill=255, anchor="ls")
    if spur > 0 and text.endswith("E"):
        e = np.asarray(_one(font, text, W, H, x0, base))
        cols = np.nonzero(e[int(base) - max(2, int(0.06 * size)):int(base) + 1].max(0) > 128)[0]
        if len(cols):
            sting(d, float(cols.max()) - 0.02 * size, base - 0.02 * size, size, spur)
    a = np.asarray(m, np.float32) / 255
    P = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W), np.float32)
    s = size
    if kind == "chrome":
        st = _dil(a, 0.022 * s)
        P, A = _over(P, A, (0, 0, 0), _blur(st, 0.07 * s) * 0.75)
        P, A = _over(P, A, np.array(hx(INK)) / 255, st)
        P, A = _over(P, A, _grad(H, base - cap, base, CHROME), a)
    elif kind in ("steel", "small"):
        st = _dil(a, 0.02 * s)
        P, A = _over(P, A, (0, 0, 0), _blur(st, 0.06 * s) * 0.7)
        P, A = _over(P, A, np.array(hx(INK)) / 255, st)
        P, A = _over(P, A, _grad(H, base - cap, base, STEEL), a)
    else:                                                               # hot: red-hot metal, heat 0..1
        k = min(max((heat - 0.5) / 0.5, 0), 1)
        P, A = _over(P, A, np.array(hx(RED)) / 255, _blur(_dil(a, 0.08 * s), 0.2 * s) * (0.45 + 0.4 * heat))
        if heat > 0.7:
            P, A = _over(P, A, np.array(hx(EMBER)) / 255, _blur(a, 0.42 * s) * 0.35 * k)
        P, A = _over(P, A, np.array(hx(HOT_STROKE)) / 255, _dil(a, 0.02 * s))
        P, A = _over(P, A, _grad(H, base - cap, base, HOT1) * (1 - k) + _grad(H, base - cap, base, HOT3) * k, a)
    T = np.concatenate([P * A[..., None], A[..., None], a[..., None]], -1)
    t = torch.from_numpy(np.ascontiguousarray(T)).to(dev).permute(2, 0, 1).contiguous()
    return {"t": t, "w": W, "h": H, "cap": cap, "base": base, "x0": x0, "tw": tw, "cx": x0 + tw / 2, "cy": base - cap / 2}


def _one(font, text, W, H, x0, base):
    e = Image.new("L", (W, H), 0)
    ImageDraw.Draw(e).text((x0 + font.getlength(text[:-1]), base), "E", font=font, fill=255, anchor="ls")
    return e


# =====================================================================  the cut's framing
def _keyval(keys, u):
    """render_cinematic._keyval: (x, y, w) at shot time u (smootherstep, width in log space)."""
    if u <= keys[0][0]:
        return keys[0][1]
    for (u0, f0), (u1, f1) in zip(keys, keys[1:]):
        if u < u1:
            p = min(1.0, max(0.0, (u - u0) / max(1e-9, u1 - u0))); p = p * p * p * (p * (p * 6 - 15) + 10)
            return (f0[0] + (f1[0] - f0[0]) * p, f0[1] + (f1[1] - f0[1]) * p,
                    math.exp(math.log(f0[2]) + (math.log(f1[2]) - math.log(f0[2])) * p))
    return keys[-1][1]


class Cut:
    """Shots of the video the layer draws on: (t0, t1, camera, crop_fn or None). crop_fn(t) -> (x, y, w) on the
    camera's source frame, the output being that crop scaled to 2560 wide (16:9 landscape shots only)."""

    def __init__(self, src_dur):
        sc = json.load(open(SIDECAR, encoding="utf-8")); self.off = []     # per shot: song t - Nikon file t
        if abs(sc["shots"][-1]["render_time_end"] - src_dur) < 0.6:          # the published cut (cine-3)
            self.kind, self.xf = "cine-3", sc.get("dissolve_frames", 8)
            self.shots = []
            for s in sc["shots"]:
                fr = s.get("framing")
                cam = {"nikon": "Nikon", "gopro1": "GoPro1"}.get(s["source"], s["source"])
                fn = None
                if fr and s["mode"] == "land" and cam == "Nikon":
                    keys = [(k[0], tuple(k[1])) for k in fr["keys"]]; t0 = s["render_time_start"]
                    fn = (lambda t, keys=keys, t0=t0: _keyval(keys, t - t0))
                self.shots.append((s["render_time_start"], s["render_time_end"], cam, fn))
                self.off.append(s["render_time_start"] - s.get("clip_local_start", 0.0) if cam == "Nikon" else NIKON_OFF)
            # The last shot (override, the last HERE I AM) is not what its sidecar keys say: measured on the published
            # frames (ORB + RANSAC similarity vs the Nikon 4K frame, _derived/check/own/12/verify/fit_crop.py) it is
            # x 605, y 450.6, held at w 2452.5, then a push-in anchored at that corner to w 2251.5 (253.2 -> 255.7).
            if len(self.shots) == 16 and self.shots[15][2] == "Nikon":
                tt = np.arange(252.6, 256.01, 0.2)
                ww = np.array([2452.6, 2452.5, 2452.6, 2452.0, 2446.5, 2436.0, 2420.8, 2398.5, 2372.8, 2347.9, 2321.6,
                               2298.6, 2278.8, 2265.0, 2255.9, 2252.2, 2251.4, 2251.5])
                s15 = self.shots[15]
                self.shots[15] = (s15[0], s15[1], s15[2], lambda t: (605.0, 450.6, float(np.interp(t, tt, ww))))
        else:                                                                 # a render_song.py render of the plan
            pl = json.load(open(PLAN, encoding="utf-8")); self.kind, self.xf = "plan", 0
            self.shots = []
            for s in pl["shots"]:
                fn = None
                if s["camera"] == "Nikon" and s.get("aspect", "16:9") == "16:9" and not s.get("panels") and not s.get("freeze"):
                    r0, r1, a, b = np.float64(s["rect_start_px"]), np.float64(s["rect_end_px"]), s["start"], s["end"]
                    fn = (lambda t, r0=r0, r1=r1, a=a, b=b: self._framed(r0, r1, min(1, max(0, (t - a) / max(1e-6, b - a)))))
                self.shots.append((s["start"], s["end"], s["camera"], fn)); self.off.append(NIKON_OFF)
        self.starts = np.array([s[0] for s in self.shots])

    @staticmethod
    def _framed(r0, r1, u):
        W, H = NIKON_WH
        w0, w1 = r0[2] - r0[0], r1[2] - r1[0]
        w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u); e = u * u * (3 - 2 * u)
        cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e
        cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
        w = min(w, W, H * OW / OH); h = w * OH / OW
        return min(max(cx - w / 2, 0), W - w), min(max(cy - h / 2, 0), H - h), w

    def index(self, t):
        return int(max(0, np.searchsorted(self.starts, t, side="right") - 1))

    def views(self, t):
        """[(shot index, weight)] that make up the frame at t (two inside a dissolve)."""
        i = self.index(t)
        if self.xf <= 0:
            return [(i, 1.0)]
        f = int(round(t * FPS)); h = self.xf // 2
        for j in (i, i + 1):                                 # the cut that starts shot j
            if 0 < j < len(self.shots):
                fc = int(round(self.shots[j][0] * FPS))
                if fc - h <= f < fc + h:
                    wb = (f - (fc - h) + 0.5) / self.xf
                    return [(j - 1, 1 - wb), (j, wb)]
        return [(i, 1.0)]

    def S(self, i, t):
        """3x3 Nikon 4K px -> output px for shot i at t, or None when the shot is not a Nikon landscape crop."""
        fn = self.shots[i][3]
        if fn is None:
            return None
        x, y, w = fn(t)
        return STX.crop_matrices([(x, y, w)], OW)[0]


# =====================================================================  the layer
class Layer:
    def __init__(self, song="12", src=None):
        src = src or R + r"\_derived\ReviewCine-nolyrics\12-Rock You Like A Hurricane.mp4"
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                                   capture_output=True, text=True).stdout.strip() or 0)
        self.cut = Cut(dur)
        D = json.load(open(DYN, encoding="utf-8")); self.bars = np.array(D["bars"], float)
        self._timing()
        self._plane()
        self._audience()
        self._people = json.load(open(PEOPLE, encoding="utf-8"))["frames"]
        self._flat()

    # ---------------------------------------------------------------- timing
    def _timing(self):
        T = json.load(open(TIMING, encoding="utf-8")); rows = T["lines"]; taps = T.get("source") == "taps"
        conf = [r for r in rows if r["status"] == "confirmed"]
        here = [(r["start"], r["end"]) for r in conf if norm(r["text"]).startswith("here i am")]
        if not taps:                                          # machine timing: the measured lines (see assets_12)
            meas = json.load(open(os.path.join(ASSETS, "here_i_am_onsets.json"), encoding="utf-8"))["measured_2026_12_01"]
            here = sorted(here + [tuple(m) for m in meas if all(abs(m[0] - h[0]) > 0.6 for h in here)])
        self.here = []
        for k, (h0, h1) in enumerate(here):
            ch = 0 if h0 < 100 else (1 if h0 < 200 else 2)                   # chorus 1 / 2 / final
            last = k == len(here) - 1
            self.here.append({"t0": h0, "t1": max(h1, h0 + 1.1) + 0.25, "chorus": ch, "last": last})
        self.lines = []                                       # flat lines: (kind, words [(w, t0)], key, t0, t1)
        for r in conf:
            n = norm(r["text"])
            if "hurricane" in n:
                w = next(x for x in r["words"] if "hurricane" in x["w"].lower())
                ch = 0 if w["start"] < 100 else (1 if w["start"] < 200 else 2)
                end = max(r["end"] if "ready" not in n else w["end"], w["end"])
                end = min(end + 1.0, self._vocal_end(w["start"]) + 0.2, self._next_bar(end + 0.3))
                end = max(end, w["start"] + 1.2)
                self.lines.append({"kind": "hot", "words": [("HURRICANE", w["start"])], "key": "HURRICANE",
                                   "t0": w["start"], "t1": end, "chorus": ch, "held": end - w["start"] > 2.2})
            elif n in SHOW:
                kind, key = SHOW[n]
                words = [(x["w"].upper().strip(",.?!()"), x["start"]) for x in r["words"]]
                self.lines.append({"kind": kind, "words": words, "key": key.upper(), "t0": r["start"],
                                   "t1": min(r["end"] + 1.1, self._next_bar(r["end"] + 0.4)), "chorus": -1})
        # a flat line never crosses into a HERE I AM
        for l in self.lines:
            for h in self.here:
                if l["t0"] < h["t0"] < l["t1"]:
                    l["t1"] = h["t0"] - 0.1

    def _next_bar(self, t):
        b = self.bars[self.bars >= t]
        return float(b[0]) if len(b) else t + 2

    def _vocal_end(self, t):
        if not hasattr(self, "_env"):
            import soundfile as sf
            x, sr = sf.read(STEM); x = x.mean(1) if x.ndim > 1 else x
            h = sr // 50; n = len(x) // h
            e = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9)
            self._env = e - np.percentile(e, 99)
        i = int(t * 50) + 10
        while i < len(self._env) and self._env[i:i + 8].max() > -24:
            i += 1
        return i / 50

    # ---------------------------------------------------------------- the plane HERE I AM
    def _plane(self):
        P = json.load(open(PLANES, encoding="utf-8"))["planes"]
        pp = next(p for p in P if p["name"] == PLANE_NAME)["params"]
        self.cam = {"W": NIKON_WH[0], "H": NIKON_WH[1], "f": float(pp["focal"]), "yaw": float(pp["yaw"]),
                    "pitch": float(pp["pitch"]), "roll": float(pp["roll"])}
        self.hsp = sprite("HERE I AM", "chrome", 240)
        sw, sh = self.hsp["w"], self.hsp["h"]
        self.Hs_spot = {}
        for a, b, X, Y in SPOTS:
            self.Hs_spot[(a, b)] = STX.sprite_homography(STX.plane_quad(self.cam, X, Y, PLANE_W, sh / sw), sw, sh)
        self.Hs = self.Hs_spot[(SPOTS[0][0], SPOTS[0][1])]

    def hs_for(self, t0):
        return next(H for (a, b), H in self.Hs_spot.items() if a <= t0 < b)

    # ---------------------------------------------------------------- audience masks (occluders of the plane)
    def _audience(self):
        z = np.load(SEG)
        fi, box = z["frame_idx"], z["box"]
        need = set()
        for h in self.here:
            for t in np.arange(h["t0"] - 0.3, h["t1"] + 0.6, 1 / FPS):
                k = int(round((t - NIKON_OFF) * 30)); need.update((k - 1, k, k + 1))
        aud = (box[:, 3] > 1000) & np.isin(fi, list(need))                 # boxes reaching the frame bottom = audience
        idx = np.nonzero(aud)[0]
        masks = np.unpackbits(z["mask"][idx], axis=1)[:, :480 * 270].reshape(-1, 270, 480)
        self.occ = {}
        import cv2
        for k in sorted(set(fi[idx].tolist())):
            m = masks[fi[idx] == k].max(0).astype(np.float32)
            m = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)), (0, 0), 0.8)
            self.occ[k] = torch.from_numpy(np.clip(m, 0, 1)).to(dev)[None, None]
        del z

    def _occ_at(self, t):
        k = int(round((t - self.cut.off[self.cut.index(t)]) * 30))
        return self.occ.get(k)

    # ---------------------------------------------------------------- flat lines: sprites and places
    def _flat(self):
        for l in self.lines:
            if l["kind"] == "hot":
                heat = (0.6, 0.85, 1.0)[l["chorus"]] + (0.1 if l["held"] else 0)
                spur = (0.0, 0.55, 1.0)[l["chorus"]] if l["held"] or l["chorus"] == 2 else (0.0, 0.3, 1.0)[l["chorus"]]
                l["spr"] = [sprite("HURRICANE", "hot", 150, heat=min(heat, 1.0), spur=spur)]
                l["heat"] = heat
            else:                                                          # steel: small words + one key word
                l["spr"] = [sprite(w, "steel" if w.lower() == l["key"].lower() else "small",
                                   118 if w.lower() == l["key"].lower() else 70) for w, _ in l["words"]]
            self._place(l)

    def _obstacles(self, t):
        """People boxes (people map, 4 fps) and the sign (mapped through the shot) at t, output px."""
        fr = min(self._people, key=lambda f: abs(f["t"] - t))
        ob = [tuple(b) for b in fr["people"]] + [tuple(b) for b in fr["heads"]]
        i = self.cut.index(t); S = self.cut.S(i, t)
        if S is not None:
            c = S @ np.float64([[SIGN_SRC[0], SIGN_SRC[2]], [SIGN_SRC[1], SIGN_SRC[3]], [1, 1]])
            ob += [(c[0, 0] - 80, c[1, 0] - 80, c[0, 1] + 80, c[1, 1] + 80)] * 3      # the sign weighs like 3 people
        return ob

    def _layout(self, l):
        """Word boxes relative to the line's anchor (0, 0) = top-left; one row; returns (w, h, [(dx, dy) per word])."""
        sp = l["spr"]; gap = 26; x = 0; out = []
        caps = [s["cap"] for s in sp]; base = max(s["base"] for s in sp)
        for s in sp:
            out.append((x - s["x0"], base - s["base"])); x += s["tw"] + gap
        return x - gap, max(s["h"] for s in sp) + 0, out

    def _place(self, l):
        w, h, offs = self._layout(l); l["offs"] = offs
        cands = [(1560, 240), (1700, 300), (2100, 230), (1450, 380), (380, 260), (1900, 1180), (560, 1200)]
        ts = np.arange(l["t0"], l["t1"], 0.25)
        best = None
        for cx, cy in cands:
            x0, y0 = cx - w / 2, cy - l["spr"][0]["cy"]
            if x0 < 60 or x0 + w > OW - 60 or y0 < 40 or y0 + h > OH - 40:
                continue
            cost = 0.0
            for t in ts:
                for b in self._obstacles(t):
                    ix = max(0, min(x0 + w - 40, b[2]) - max(x0 + 40, b[0])); iy = max(0, min(y0 + h - 40, b[3]) - max(y0 + 40, b[1]))
                    cost += ix * iy
            if best is None or cost < best[0] - 1:
                best = (cost, x0, y0)
        l["xy"] = best[1:]

    # ---------------------------------------------------------------- warp + composite
    def _draw(self, x, spr, Hf, alpha, flash=0.0, glint=None, occ=None, Sinv=None, shimmer=None):
        sw, sh = spr["w"], spr["h"]
        c = Hf @ np.float64([[0, sw, sw, 0], [0, 0, sh, sh], [1, 1, 1, 1]])
        if np.any(c[2] <= 0):
            return x
        xs, ys = c[0] / c[2], c[1] / c[2]
        bx0, bx1 = max(int(math.floor(xs.min())) - 1, 0), min(int(math.ceil(xs.max())) + 2, OW)
        by0, by1 = max(int(math.floor(ys.min())) - 1, 0), min(int(math.ceil(ys.max())) + 2, OH)
        if bx1 <= bx0 or by1 <= by0:
            return x
        Hi = torch.from_numpy(np.linalg.inv(Hf)).to(dev)
        yy, xx = torch.meshgrid(torch.arange(by0, by1, device=dev, dtype=torch.float64) + 0.5,
                                torch.arange(bx0, bx1, device=dev, dtype=torch.float64) + 0.5, indexing="ij")
        q = torch.stack([xx, yy, torch.ones_like(xx)], -1) @ Hi.T
        u, v = q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]
        if shimmer is not None:                                            # heat shimmer: columns ride a slow wave
            amp, ph = shimmer
            v = v + amp * torch.sin(u * 0.045 + ph) * torch.sin(u * 0.011 - ph * 0.7)
        g = torch.stack([u / sw * 2 - 1, v / sh * 2 - 1], -1)[None].float()
        fg = F.grid_sample(spr["t"][None], g, mode="bilinear", padding_mode="zeros", align_corners=False)[0]
        rgb, a, fill = fg[:3], fg[3:4], fg[4:5]
        if flash > 0:
            rgb = rgb + (a * fill - rgb * fill) * flash                    # letter faces go white
        if glint is not None:                                              # a light band across the chrome
            pos, wid, k = glint
            band = torch.exp(-(((u + 0.45 * v) / sw - pos) / wid) ** 2).float()[None]
            rgb = rgb + (fill * a - rgb) * (band * fill) * k
        m = alpha
        if occ is not None and Sinv is not None:                           # the audience in front of the letters
            Si = torch.from_numpy(Sinv).to(dev)
            p = torch.stack([xx, yy, torch.ones_like(xx)], -1) @ Si.T
            gg = torch.stack([p[..., 0] / NIKON_WH[0] * 2 - 1, p[..., 1] / NIKON_WH[1] * 2 - 1], -1)[None].float()
            o = F.grid_sample(occ, gg, mode="bilinear", padding_mode="zeros", align_corners=False)[0]
            m = alpha * (1 - o)
        roi = x[:, by0:by1, bx0:bx1]
        x[:, by0:by1, bx0:bx1] = roi * (1 - a * m) + rgb * m
        return x

    def _slam(self, dt):
        """Scale, flash for a word landing dt s ago (approved SLAM: 1.25 -> 0.94 -> 1.0, flash 60/40/20 %)."""
        f = int(math.floor(dt * FPS + 1e-6))
        if f < 0:
            return None
        if f >= 3:
            return 1.0, 0.0
        return (1.25, 0.94, 1.0)[f], (0.6, 0.4, 0.2)[f]

    def overlapping(self, a, b):
        return [h["t0"] for h in self.here if h["t0"] < b and h["t1"] > a] + [l["t0"] for l in self.lines if l["t0"] < b and l["t1"] > a]

    def apply(self, x, t):
        x = self._apply_here(x, t)
        for l in self.lines:
            if l["t0"] - 0.05 <= t < l["t1"] + 0.2:
                x = self._apply_flat(x, t, l)
        return x

    def _apply_here(self, x, t):
        for h in self.here:
            if not (h["t0"] - 0.02 <= t < h["t1"] + 0.15):
                continue
            land = h["t0"]                                   # a line sung into a cut lands when the new shot is clear
            for c in self.cut.starts[1:]:
                if c - 0.3 < land < c + self.cut.xf / FPS / 2:
                    land = c + self.cut.xf / FPS / 2
            st = self._slam(t - land)
            if st is None:
                continue
            sc, fl = st
            env = 1.0 - ss(h["t1"], h["t1"] + 0.12, t)                    # words slam in and cut out
            cx, cy = self.hsp["cx"], self.hsp["cy"]
            Hsc = self.hs_for(h["t0"]) @ np.array([[sc, 0, cx * (1 - sc)], [0, sc, cy * (1 - sc)], [0, 0, 1]], np.float64)
            dt = t - land
            gl = (-0.25 + dt / 0.55 * 1.5, 0.07, 0.85) if dt < 0.6 else None
            occ = self._occ_at(t)
            # the lightning: cold flash on the room on the landing frame, harder each chorus
            k = (0.10, 0.15, 0.22)[h["chorus"]] * (1.25 if h["last"] else 1.0)
            lf = int(math.floor(dt * FPS + 1e-6))
            if 0 <= lf < 4:
                x = x + (FLASH.to(x.device) - x) * k * (1.0, 0.55, 0.25, 0.08)[lf]
            for i, w in self.cut.views(t)[-1:]:              # in a dissolve only the incoming shot carries the letters
                S = self.cut.S(i, t)
                if S is None:
                    continue
                Hf = S @ Hsc
                x = self._draw(x, self.hsp, Hf, PLANE_ALPHA * w * env, flash=fl, glint=gl, occ=occ, Sinv=np.linalg.inv(S))
        return x

    def _apply_flat(self, x, t, l):
        x0, y0 = l["xy"]
        env = 1.0 - ss(l["t1"], l["t1"] + 0.15, t)
        cut_i = self.cut.index(t)
        for j, ((wd, wt), spr, (dx, dy)) in enumerate(zip(l["words"], l["spr"], l["offs"])):
            st = self._slam(t - wt)
            if st is None:
                continue
            sc, fl = st
            cx, cy = spr["cx"], spr["cy"]
            tx, ty = x0 + dx + cx, y0 + dy + cy
            Hf = np.array([[sc, 0, tx - sc * cx], [0, sc, ty - sc * cy], [0, 0, 1]], np.float64)
            shim = None
            a = env
            if l["kind"] == "hot":
                heat = l["heat"]
                shim = (2.0 + 3.0 * heat, t * 7.0)
                beat = 0.5 + 0.5 * math.cos(2 * math.pi * (t - l["t0"]) / 0.485)
                fl = max(fl, 0.10 * heat * beat * (t - wt > 0.1))
            x = self._draw(x, spr, Hf, a, flash=fl, shimmer=shim)
        return x
