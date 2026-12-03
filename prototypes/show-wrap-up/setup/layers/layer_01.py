"""01 Summer Of 69: the published "Chalkboard at the venue" (lyric_fx/lyric_fx_01.py, the band leader likes it), ported to the
new cut (setup/plan_01_redo.py, render_song.py) on 2026-12-02. Note from the band leader's wife: the board went over the
guitarist's head at times and was boring sitting in the same corner all song; "summer concept is good, just make it less
boring by zooming ... lyrics on the sides ... avoid the guitarist's head hitting the board".
The board itself (lettering, doodles, ledger, sponge, tallies, finale) is the published one, frame for frame
(setup/board_01_frames.py pre-renders it, cropped). What is new is WHERE and HOW BIG it is, decided per shot:
  9:16 slices   the board is zoomed up (x1.35) into the side band beside the slice, alternating sides: lyrics on the sides.
  16:9 shots    the board sits in the shot's free space, clear of every head and body the people map saw during the
                whole shot (60 px extra around heads), preferring the upper corners; it slowly grows with the camera's
                push (and shrinks on a pull-out), so the board moves with the picture instead of standing still.
                No room -> a smaller board; still no room -> no board in that shot.
  4:3 shots     the tight, upscaled solo/instrumental shots: no board (the side bands are too narrow to read it; the plan
                puts them only where no lyric line is on the board).
Every cut: the board lands in its new place with a short 0.18 s zoom-in from 92 %.
API: L = Layer("01"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1; t = song time)."""
import glob, json, math, os, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440
sys.path.insert(0, R + "/setup")
FR = R + "/_derived/cache/board01"
BW, BH = 584, 368                     # board crop size (setup/board_01_frames.py BOX)
SIDE = 875                            # side band width of a 9:16 slice (2560 - 810) / 2
HEAD_PAD = 60


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def _chalk(path):
    """Chalk on a board frame: share of bright pixels in the writing area (an erased board keeps only faint smudges)."""
    a = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255
    h, w = a.shape[:2]; c = a[int(h * .2):int(h * .92), int(w * .04):int(w * .78)]
    return float((((0.3 * c[..., 0] + 0.59 * c[..., 1] + 0.11 * c[..., 2]) * c[..., 3]) > 0.5).mean() * 1000)


def chalk_track():
    """Per board frame: does the board hold writing? Cached; computed once in a 61-process pool (the Windows maximum) (CPU, tiny images).
    Band leader 12-02: at 2:19 a vertical shot showed the empty, just-erased board: a blank board is hidden, faded."""
    cp = R + "/_derived/cache/board01_chalk.npy"
    fs = sorted(glob.glob(FR + "/*.png"))
    if os.path.exists(cp) and len(np.load(cp)) == len(fs):
        return np.load(cp)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(61) as ex:
        v = np.array(list(ex.map(_chalk, fs, chunksize=64)), np.float32)
    np.save(cp, v); return v


class Layer:
    def __init__(self, song="01"):
        import people_map as PM
        self.plan = json.load(open(R + "/_derived/check/director/01-plan.json", encoding="utf-8"))
        self.shots = self.plan["shots"]; self.pm = PM.load("01"); self.place = {}
        self.k0 = int(os.path.basename(sorted(glob.glob(FR + "/*.png"))[0])[:5])  # first board frame (189 = 6.30 s)
        ch = chalk_track() > 1.0                                             # frames with writing on the board
        k = np.ones(9) / 9; self.vis = np.clip(np.convolve(ch.astype(np.float32), k, "same") * 1.6, 0, 1)   # ~0.3 s fade in / out
        for k, s in enumerate(self.shots):
            self.place[k] = self.find(k, s)
        json.dump({str(self.shots[k]["start"]): v for k, v in self.place.items()}, open(R + "/_derived/check/own/01/board_places.json", "w"), indent=0)

    def find(self, k, s):
        a, b = s["start"], s["end"]; asp = s.get("aspect", "16:9")
        if asp == "4:3":
            return None
        if asp == "9:16":
            sc = 1.35; w, h = BW * sc, BH * sc; left = sum(q.get("aspect") == "9:16" for q in self.shots[:k]) % 2 == 0   # alternate sides
            cx = SIDE / 2 if left else W - SIDE / 2
            return dict(cx=cx, cy=150 + h / 2, s0=sc, s1=sc)
        # 16:9: zoom of the camera over the shot (rect width ratio) -> the board grows / shrinks with it, inside a box
        r0, r1 = s["rect_start_px"], s["rect_end_px"]; z = (r0[2] - r0[0]) / max(1.0, (r1[2] - r1[0]))
        z = min(1.12, max(0.9, z))
        heads = [[x0 - HEAD_PAD, y0 - HEAD_PAD, x1 + HEAD_PAD, y1 + HEAD_PAD] for x0, y0, x1, y1 in self.pm.heads(a, b)]
        # 12-02b: when no room is clear of every head AND body for the whole shot (a dancer's raised arm, a late
        # detection), the board still never touches a head: second pass clear of the heads only
        for boxes in (heads + self.pm.people(a, b), heads):
            r = self._room(boxes, z)
            if r:
                return r
        return None

    def _room(self, boxes, z):
        g = 10; occ = np.zeros((H // g, W // g), np.int32)                # occupancy at 10 px, then a summed-area table
        for q in boxes:
            occ[max(0, int(q[1]) // g):max(0, int(math.ceil(q[3] / g))), max(0, int(q[0]) // g):max(0, int(math.ceil(q[2] / g)))] = 1
        I = np.pad(occ.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        for sc in (1.0, 0.85, 0.72):
            w, h = BW * sc * max(1.0, z), BH * sc * max(1.0, z)          # room for the biggest size of the shot
            wc, hc = int(math.ceil(w / g)), int(math.ceil(h / g)); m = 4
            ys = np.arange(m, int(H * 0.62 / g) - hc + 1); xs = np.arange(m, W // g - m - wc + 1)
            if len(ys) == 0 or len(xs) == 0:
                continue
            Y, X = np.meshgrid(ys, xs, indexing="ij")
            sm = I[Y + hc, X + wc] - I[Y, X + wc] - I[Y + hc, X] + I[Y, X]
            ok = sm == 0
            if not ok.any():
                continue
            cx = (X + wc / 2) * g; cy = (Y + hc / 2) * g
            d = np.minimum((cx - (60 + w / 2)) ** 2, (cx - (W - 60 - w / 2)) ** 2) + (cy - (60 + h / 2)) ** 2
            d[~ok] = np.inf; k_ = np.unravel_index(np.argmin(d), d.shape)
            return dict(cx=float(cx[k_]), cy=float(cy[k_]), s0=sc, s1=sc * z)
        return None

    def frame(self, t):
        k = int(round(t * 30)); p = f"{FR}/{k:05d}.png"
        if not os.path.exists(p):
            return None
        a = torch.from_numpy(np.asarray(Image.open(p).convert("RGBA"), np.float32) / 255).to(dev).permute(2, 0, 1)
        a[:3] *= a[3:4]                                                      # premultiplied for resampling
        return a

    def apply(self, x, t):
        k = next((i for i, s in enumerate(self.shots) if s["start"] - 1e-3 <= t < s["end"]), None)
        if k is None or self.place.get(k) is None:
            return x
        P = self.place[k]; s = self.shots[k]
        b = self.frame(t)
        if b is None or float(b[3].max()) <= 0:
            return x
        u = (t - s["start"]) / max(1e-3, s["end"] - s["start"]); e = u * u * (3 - 2 * u)
        sc = P["s0"] + (P["s1"] - P["s0"]) * e
        land = ss(s["start"], s["start"] + 0.18, t); sc *= 0.92 + 0.08 * land; op = land
        fi = int(round(t * 30)) - self.k0; op *= float(self.vis[fi]) if 0 <= fi < len(self.vis) else 0.0     # a blank board is not shown (12-02b: vis[0] is board frame k0, not frame 0)
        if op <= 0.002:
            return x
        w, h = max(8, int(round(BW * sc))), max(8, int(round(BH * sc)))
        b = F.interpolate(b[None], size=(h, w), mode="bilinear", align_corners=False, antialias=True)[0]
        x0, y0 = int(round(P["cx"] - w / 2)), int(round(P["cy"] - h / 2))
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xb <= xa or yb <= ya:
            return x
        bb = b[:, ya - y0:yb - y0, xa - x0:xb - x0]
        al = bb[3:4] * op
        x[:, ya:yb, xa:xb] = x[:, ya:yb, xa:xb] * (1 - al) + bb[:3] * op
        return x
