"""13 Separate Ways (the venue, 2026-10-10): own layer, "The lights" (band leader 2026-12-02; the song is the one of
Stranger Things season 4, so: the Christmas lights that spell words, and the other side).

The lights are the steady line under a normal band edit ("like a love story in a movie", band leader 12-02 night):
  normal       the bulbs are ON; the sung words show as painted letters under each half of the string, lit by the bulbs above them
  the build-up before the other side the bulbs start to blink; the blink TRAVELS along the string ("as if someone was passing by") and
               grows; then they switch off (they never blow or burn out)
  the other side (the solo)  string dark; the full cold tone of setup/design_13/tone_13.json with the magenta taken out; ash that lives in
               the camera's picture (it follows the push and the handheld move); one bulb sparks back just before the last chorus
  back         all on again for the last chorus
  the end      a few bulbs blink again, travelling, and the picture fades out with them blinking

What is drawn
  the string   19 ray-traced bulbs on a cable in two halves, left and right of the band sign (setup/string_layout2.py, setup/render_string.py
               -> assets_13/string2: the unlit string under three white lights, one light pass per bulb, one pass per bulb of its light on
               the surface behind). Mixed per frame in linear light; glow added in screen space after the warp.
  the planes   metadata/planes/13.json string13_<cam>_bulbs / _letters / _base (setup/curtain_planes_13/string_planes.py): the string hangs
               on the band leader's plane tilted forward 5 degrees, the letters and the curtain's glow on it tilted back 15, in every camera.
               Per output frame the window comes from the renderer's geometry file (_derived/check/director/13-geo.json).
  the words    whole words (V, CHORUS below: row, word index, the word asserted against metadata/timing/13.json). The left word is centred
               under the left half; the right word starts just right of the lead microphone as the Nikon sees it. Letters bend with the
               curtain's pleats (assets_13/fold_letters_<cam>.npy, setup/fold_profiles_13.py) and take the cloth's own shading.
  in front     players and audience (YOLO11x-seg per frame), the fixed things per camera (OCC), and on the Nikon the hanging speaker
               (depth votes) and the lead microphone with its stand (SAM), assets_13/occluder_nikon_*.png.
API (setup/overlay_lyrics.py): L = Layer("13"); x = L.apply(x, t), x float RGB [3, 1440, 2560] on CUDA, 0..1, t = song time.
Debug: env L13_DEBUG=all_on = every bulb on and WORLDS / APART always (geometry checks). The 7-bulb version: layer_13.old7slot.py."""
import json, math, os, random, zlib
import numpy as np, cv2, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H, FPS = 2560, 1440, 30
MAGENTA_OUT = float(os.environ.get("L13_MAGENTA_OUT", "1"))      # 0 = the tone as first measured (magenta lights stay purple)
GEO = os.environ.get("L13_GEO", R + "/_derived/check/director/13-geo.json")
PLANES = R + "/metadata/planes/13.json"; TIMING = R + "/metadata/timing/13.json"; TONE = R + "/setup/design_13/tone_13.json"
DYN = R + "/metadata/dynamics/13.json"; SEGW = R + "/yolo11x-seg.pt"; FONT = R + "/fonts/04/PermanentMarker-Regular.ttf"
A13 = R + "/setup/layers/assets_13"; S13 = A13 + "/string2"
PXL, PADX, PADY, SH = 702.5012, 300, 220, 480            # canvas px per light, padding, letter-rectangle height (the approved sheet)
CW, CH = int(PADX * 2 + 7 * PXL), SH + 2 * PADY
CAM_OFF = {"GoPro2": (1075.0, 540.0)}                    # GoPro2's plane is in the old corrected copy's pixels; + this = the renderer's corrected 4K space
OCC = {"GoPro1": [[(3198, 250), (3342, 250), (3342, 1150), (3280, 1150)]],                                   # the black side curtain
       "GoPro2": [[(230, 150), (478, 150), (470, 200), (452, 290), (440, 331), (428, 337), (240, 320)],      # the hanging speaker
                  [(0, 240), (245, 255), (251, 300), (251, 390), (236, 420), (200, 446), (0, 450)]],          # the camera on the tripod
       "Nikon": [[(120, 0), (965, 0), (962, 90), (842, 268), (750, 274), (135, 207)]]}                        # the hanging speaker
REFPT = {"GoPro1": (2692.0, 605.0), "GoPro2": (738.0 + 1075.0, 325.0 + 540.0), "Nikon": (1563.0, 327.0)}   # the lens of light 4 in each camera (renderer pixels)
# the approved look (setup/string_frame_test2.py, Nikon frame pitch/8.jpg)
K_TOP, K_ROOM, K_BACK, G_E, G_W, CURTAIN, SWAG, FLOOR, AX, AY, SIZE = 0.9, 0.25, 0.12, 0.32, 8.0, 0.5, 0.25, 0.24, 9.0, 6.0, 360
# so the string does not "float" when the picture is pushed in (band leader 12-03, on the side camera at 0:22; outside review the same day):
#   CAM_SIGMA  the drawn string is blurred like the camera's own picture AT THIS ZOOM (a pushed-in picture is a magnified, softer picture);
#              the Nikon's wide view keeps the approved 0.8 px
#   LENS_KEY   on the side camera the real moving heads swing right behind the cable: where their lenses and their bloom are bright, the
#              cable band gives way, so the lights pass in front of the string (a soft key on brightness, no hard shape)
#   GRAIN      a little noise on the drawn string, growing with the zoom, so clean ray-traced glass does not stand apart from sensor noise
FLOATFIX = os.environ.get("L13_FLOATFIX", "0") == "1"      # OFF by default: a trial, not approved yet (12-03)
CAM_SIGMA = {"Nikon": 1.0, "GoPro1": 1.25, "GoPro2": 1.3}; LENS_KEY = {"GoPro1": 1.0}; GRAIN = {"GoPro1": 0.035, "GoPro2": 0.035}
ON = 0.78                                                # a bulb's steady level; the bulbs over a sung word go to 1
# the words: (row, word index, the word, side 0 = left half / 1 = right half, kind). Rows of metadata/timing/13.json; lyric text is not written
# out here beyond single words. Chorus rows repeat by pattern (CH_ROWS); chorus 3 has no rows for the 4th and 8th line (not sung).
V = [(0, 0, "HERE", 0, "verse"), (0, 2, "STAND", 1, "verse"), (1, 0, "WORLDS", 0, "verse"), (1, 1, "APART", 1, "verse"), (1, 3, "BROKEN", 0, "verse"), (1, 5, "TWO", 1, "verse"),
     (2, 0, "TWO", 1, "echo"), (3, 0, "TWO", 1, "echo"), (4, 0, "SLEEPLESS", 0, "verse"), (4, 1, "NIGHTS", 1, "verse"),
     (5, 0, "LOSING", 0, "verse"), (5, 1, "GROUND", 1, "verse"), (5, 3, "REACHING", 0, "verse"), (5, 5, "YOU", 1, "verse"), (6, 0, "YOU", 1, "echo"), (7, 0, "YOU", 1, "echo"),
     (8, 0, "FEELING", 0, "verse"), (8, 3, "GONE", 1, "verse"), (9, 1, "CHANGE", 0, "verse"), (9, 3, "MIND", 1, "verse"), (10, 3, "GO", 0, "verse"), (10, 4, "ON", 1, "verse"),
     (11, 1, "SURVIVE", 0, "verse"), (11, 3, "TIDE", 1, "verse"), (12, 0, "LOVE", 0, "divide"),
     (21, 0, "TROUBLED", 0, "verse"), (21, 1, "TIMES", 1, "verse"), (22, 0, "CAUGHT", 0, "verse"), (22, 2, "CONFUSION", 0, "verse"), (22, 4, "PAIN", 1, "verse"),
     (23, 0, "PAIN", 1, "echo"), (24, 0, "PAIN", 1, "echo"), (25, 0, "DISTANT", 0, "verse"), (25, 1, "EYES", 1, "verse"), (26, 0, "PROMISES", 0, "verse"), (26, 5, "VAIN", 1, "verse"),
     (27, 1, "VAIN", 1, "echo"), (28, 1, "VAIN", 1, "echo"), (29, 2, "MUST", 0, "verse"), (29, 3, "GO", 1, "verse"), (30, 1, "WISH", 0, "verse"), (30, 3, "LOVE", 1, "verse"),
     (31, 1, "NEVER", 0, "verse"), (31, 3, "ALONE", 1, "verse"), (32, 0, "TAKE", 0, "verse"), (32, 1, "CARE", 1, "verse"), (33, 0, "MISS", 0, "verse"), (33, 1, "YOU", 1, "verse")]
CHORUS = {0: [(0, "SOMEDAY", 0), (1, "LOVE", 1), (3, "FIND", 0), (4, "YOU", 1)], 1: [(0, "BREAK", 0), (2, "CHAINS", 1), (4, "BIND", 0), (5, "YOU", 1)],
          2: [(1, "NIGHT", 0), (3, "REMIND", 1)], 3: [(2, "TOUCHED", 0), (6, "SEPARATE", 0), (7, "WAYS", 1)], 4: [(3, "HURTS", 0), (4, "YOU", 1)],
          5: [(0, "TRUE", 0), (1, "LOVE", 1), (3, "DESERT", 0), (4, "YOU", 1)], 6: [(3, "STILL", 0), (4, "LOVE", 1)], 7: [(2, "TOUCHED", 0), (6, "SEPARATE", 0), (7, "WAYS", 1)]}
CH_ROWS = {1: [13, 14, 15, 16, 17, 18, 19, 20], 2: [34, 35, 36, 37, 38, 39, 40, 41], 3: [43, 44, 45, None, 46, 47, 48, None]}
norm = lambda s: "".join(c for c in s.upper() if c.isalpha())
lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
unlin = lambda l: torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=1e-8) ** (1 / 2.4) - 0.055)
soft = lambda x: torch.where(x <= 0.8, x, 0.8 + 0.2 * (1 - torch.exp(-(x - 0.8).clamp(min=0) / 0.2)))


def gk1(sig):
    k = int(sig * 3) * 2 + 1; t = torch.arange(k, device=dev) - k // 2; g = torch.exp(-t ** 2 / (2 * sig * sig)); return g / g.sum()


def blur(x, sig):                                        # x [C, h, w]
    if sig <= 0.3:
        return x
    g = gk1(sig); k = len(g); C = x.shape[0]
    y = F.conv2d(F.pad(x[None], (k // 2, k // 2, 0, 0), mode="replicate"), g.view(1, 1, 1, k).repeat(C, 1, 1, 1), groups=C)
    return F.conv2d(F.pad(y, (0, 0, k // 2, k // 2), mode="replicate"), g.view(1, 1, k, 1).repeat(C, 1, 1, 1), groups=C)[0]


def bigblur(x, s):                                       # a wide blur on a reduced copy
    f = 1 if s < 8 else (4 if s < 50 else 8)
    if f == 1:
        return blur(x, s)
    return F.interpolate(blur(F.avg_pool2d(x[None], f)[0], s / f)[None], size=x.shape[1:], mode="bilinear", align_corners=False)[0]


class Layer:
    def __init__(self, song="13"):
        G = json.load(open(GEO, encoding="utf-8")); self.f0 = G["first_frame"]; self.frames = G["frames"]
        self.shot_t0 = {}; self.ash_ref = {}                 # per shot: its first time; for the ash, the widest view (camera px), the first frame's scale and screen corner
        for i, fr in enumerate(self.frames):
            c_, x0, y0, w, h, ox, oy, ow, oh, sh = fr[0][:10]; sc = ow / w; self.shot_t0.setdefault(sh, (self.f0 + i) / FPS)
            r = self.ash_ref.setdefault(sh, [0.0, 0.0, sc, x0 - ox / sc, y0 - oy / sc]); r[0] = max(r[0], W / sc); r[1] = max(r[1], H / sc)
        PL = {p["name"]: p for p in json.load(open(PLANES, encoding="utf-8"))["planes"]}
        Sp = np.array([[1 / PXL, 0, -PADX / PXL], [0, 1 / SH, -PADY / SH], [0, 0, 1.0]])                 # canvas px -> (light coordinate, rectangle height)
        self.Hb, self.Hl, self.H0 = {}, {}, {}               # canvas -> renderer pixels: the string, the letters, the upright plane
        for cam in ("GoPro1", "GoPro2", "Nikon"):
            ox, oy = CAM_OFF.get(cam, (0.0, 0.0)); To = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1.0]])
            for kind, d in (("bulbs", self.Hb), ("letters", self.Hl), ("base", self.H0)):
                d[cam] = To @ np.float64(PL[f"string13_{cam.lower()}_{kind}"]["H"]) @ Sp
        self.Hc = self.Hb                                    # (the name the test scripts use)
        self.occ = {c: [[(x + CAM_OFF.get(c, (0, 0))[0], y + CAM_OFF.get(c, (0, 0))[1]) for x, y in poly] for poly in v] for c, v in OCC.items()}
        pa = np.maximum(cv2.imread(A13 + "/occluder_nikon_pa.png", 0), cv2.imread(A13 + "/occluder_nikon_mic.png", 0))
        tm = lambda a_: torch.from_numpy(a_).to(dev).float()[None, None] / 255       # fixed things as masks in the camera's own pixels: Nikon speaker (depth) + lead mic and stand (SAM); GoPro1 the mic stand in front of the left word (SAM)
        self.png_occ = {"Nikon": tm(pa), "GoPro1": tm(cv2.imread(A13 + "/occluder_gopro1_mic.png", 0))}
        T = json.load(open(TONE, encoding="utf-8"))["tone"]
        self.t_lut = torch.tensor(T["curve"], device=dev, dtype=torch.float32); self.t_sat, self.t_pull = float(T["sat"]), float(T["pull"])
        self.t_cold = torch.tensor(T["cold"], device=dev, dtype=torch.float32).view(3, 1, 1); self.LW = torch.tensor([0.2126, 0.7152, 0.0722], device=dev).view(3, 1, 1)
        D = json.load(open(DYN, encoding="utf-8")); self.beats = np.array(D["beats"], float); self.bars = np.array(D["bars"], float)
        self.rows = {}
        for l in json.load(open(TIMING, encoding="utf-8"))["lines"]:
            if l["status"] == "confirmed" and l.get("words"):
                self.rows.setdefault(l["row"], l)
        self.debug = os.environ.get("L13_DEBUG", "")
        # ---- the string (ray traced once)
        LAY = json.load(open(A13 + "/string_layout2.json", encoding="utf-8")); self.ids = LAY["slots"]; self.strings = LAY["strings"]; self.pos = {int(k): v for k, v in LAY["pos"].items()}
        ld = lambda n: torch.from_numpy(np.load(f"{S13}/{n}.npy").astype(np.float32)).to(dev).permute(2, 0, 1)
        self.env = {k: ld("env_" + k) for k in ("top", "room", "back")}; self.alpha = self.env["top"][3:4].clamp(0, 1); nb = len(self.ids)
        self.EM = torch.stack([ld(f"emit_{s}").half() for s in self.ids], -1).reshape(3, CH * CW, nb).contiguous()             # [3, pixels, bulbs]
        self.WM = torch.stack([ld(f"wall_{s}").half() for s in self.ids], -1); self.wsz = self.WM.shape[1:3]; self.WM = self.WM.reshape(3, -1, nb).contiguous()
        self.bx = np.array([self.pos[s][0] for s in self.ids]); pitch = float(np.median(np.diff(np.sort(self.bx)))); self.bc = self.bx / pitch   # a bulb's place along the string, in bulb spacings
        yy = torch.linspace(0, 1, CH, device=dev).view(1, CH, 1); xx = torch.linspace(0, 1, CW, device=dev).view(1, 1, CW)
        self.edge = ((yy / 0.10).clamp(0, 1) * ((1 - yy) / 0.14).clamp(0, 1) * (xx / 0.03).clamp(0, 1) * ((1 - xx) / 0.03).clamp(0, 1)) ** 1.5   # the curtain's glow dies before the canvas' edge
        self.xg = torch.arange(CW, device=dev, dtype=torch.float32).view(1, 1, CW)
        bm = np.ones((CH, CW), np.float32)                     # the CABLE only: every bulb (socket and glass) is left out, so a bulb in front of a lit curtain column is never eaten
        for s_ in self.ids:
            bx_, by_ = self.pos[s_]; cv2.rectangle(bm, (int(bx_ - 75), int(by_ - 100)), (int(bx_ + 75), int(by_ + 190)), 0.0, -1)
        self.band = torch.from_numpy(cv2.GaussianBlur(bm, (0, 0), 6)).to(dev)[None]
        # the real fixtures (their colour falls on the string): light numbers 0..7 in the corrected coordinate, and their height on the canvas
        Ti = np.linalg.inv(np.float64(PL["truss_lights_nikon"]["H"])) @ np.float64(PL["truss_lights_nikon_computed"]["H"])
        fu = [(Ti @ np.array([i, 0.0, 1.0])) for i in range(8)]; self.fix_x = [PADX + PXL * float(p[0] / p[2]) for p in fu]; self.light_y = {}
        for cam, pt in REFPT.items():
            ys = np.arange(-900.0, PADY + 60, 2.0); q = self.H0[cam] @ np.stack([np.full_like(ys, self.fix_x[4]), ys, np.ones_like(ys)]); q = q[:2] / q[2:]
            self.light_y[cam] = float(ys[np.argmin(np.hypot(q[0] - pt[0], q[1] - pt[1]))])
        # the pleats per camera, as a sampling grid that bends a letter mask
        gy_, gx_ = torch.meshgrid(torch.linspace(-1, 1, CH, device=dev), torch.linspace(-1, 1, CW, device=dev), indexing="ij"); self.bend = {}
        for cam in ("GoPro1", "GoPro2", "Nikon"):
            FP = torch.from_numpy(np.load(A13 + f"/fold_letters_{cam.lower()}.npy")).to(dev)
            self.bend[cam] = torch.stack([gx_ - 2 * AX * FP[1][None, :] / CW, gy_ - 2 * AY * FP[0][None, :] / CH], -1)[None]
        q = np.linalg.inv(self.Hl["Nikon"]) @ np.array([1812.0, 600.0, 1.0]); self.xmic = float(q[0] / q[2])      # just right of the lead microphone, as the Nikon sees it
        self._wm = {}; self._wb = {}; self._noise = np.random.RandomState(13).rand(nb, int(345 * 6) + 4); self._fl = np.random.RandomState(31).rand(nb, 4096)
        # the camera's own shake (band leader 12-03: the side camera hangs and the PA moves it): per frame, how far the scene sits from where it was on
        # the plane's calibration frame (setup/cam_shake_13.py); the string moves with it. Env L13_SHAKE = that json; without it nothing changes.
        self.shake = {}; sp_ = os.environ.get("L13_SHAKE", R + "/_derived/check/director/13-shake.json")       # approved 12-03 ("yes, do that"); L13_SHAKE="" switches it off
        if sp_ and os.path.exists(sp_):
            SJ = json.load(open(sp_, encoding="utf-8")); self.shake = {(SJ["camera"], int(k)): v for k, v in SJ["frames"].items()}
        self._events(); self._seg = None

    # ---- the words: one event per lit word
    def _events(self):
        r = self.rows; ev = []

        def add(row, wi, text, side, kind, rel=None):
            if row is None or row not in r:
                return
            ws = r[row]["words"]; w = dict(ws[wi]); assert norm(w["w"]) == text, (row, wi, w["w"], text)
            if rel is not None:                                  # chorus: the word's place in its line, agreed over the three choruses
                w["start"], w["end"] = ws[0]["start"] + rel[0], ws[0]["start"] + rel[1]
            elif wi > 0 and abs(float(ws[wi]["start"]) - float(ws[wi - 1]["start"])) < 0.05:     # two words on one time: the second sits half-way to the next
                nx = float(ws[wi + 1]["start"]) if wi + 1 < len(ws) else float(w["end"]); w["start"] = (float(ws[wi - 1]["start"]) + nx) / 2
            t0 = float(w["start"]); te = max(float(w["end"]), t0 + 0.45); n = len(text); d = min(0.06, max(0.03, (float(w["end"]) - t0) / max(n, 1)))
            ev.append(dict(side=side, text=text, t0=t0, on=[t0 + d * j for j in range(n)], te=te, kind=kind, row=row))

        for row, wi, text, side, kind in V:
            add(row, wi, text, side, kind)
        # The three choruses are the same melody: a word's offset inside its line is the median over the choruses (aligned rows first; rows whose
        # words were only spread evenly vote when fewer than two aligned ones exist). One chorus alone was up to 0.6 s off (row 17, 2026-12-02).
        self.rel = {}
        for off, lst in CHORUS.items():
            for wi, text, side in lst:
                vals = [(r[rows[off]]["words"][wi]["start"] - r[rows[off]]["words"][0]["start"], r[rows[off]]["words"][wi]["end"] - r[rows[off]]["words"][0]["start"],
                         bool(r[rows[off]].get("words_spread"))) for rows in CH_ROWS.values() if rows[off] is not None and rows[off] in r]
                good = [v for v in vals if not v[2]]; use = good if len(good) >= 2 else vals
                self.rel[(off, wi)] = (float(np.median([v[0] for v in use])), float(np.median([v[1] for v in use])))
        for c, rows in CH_ROWS.items():
            for off, row in enumerate(rows):
                for wi, text, side in CHORUS.get(off, []):
                    add(row, wi, text, side, "chorus", self.rel[(off, wi)])
        ev.sort(key=lambda e: e["t0"])
        ch = lambda rows: (min(r[x]["start"] for x in rows if x in r), max(r[x]["end"] for x in rows if x in r))
        self.chor = [ch([x for x in v if x is not None]) for v in CH_ROWS.values()]; self.v1 = r[0]["start"]
        self.blow = float(self.bars[self.bars >= self.chor[1][1] + 0.4][0])                                # they switch off on the first downbeat after chorus 2
        self.os0, self.os1 = self.blow + 0.05, self.chor[2][0] - 0.12                                      # the other side (the solo)
        for i, e in enumerate(ev):                           # a word stays until the voice ends + reading time, or until the next word needs its half of the string
            linger = {"echo": 0.5, "chorus": 0.9, "divide": 3.2}.get(e["kind"], 1.1)
            nxt = next((f["t0"] for f in ev[i + 1:] if f["side"] == e["side"]), 1e9); e["off"] = min(e["te"] + linger, nxt - 0.14)
            if e["t0"] < self.blow:
                e["off"] = min(e["off"], self.blow - 0.03)   # no word outlives the lights
            assert e["off"] > e["on"][-1] + 0.25, ("a word has no time to be read", e["row"], e["text"], round(e["t0"], 2), round(e["off"], 2))
        self.ev = ev
        nb = len(self.ids); rnd = random.Random(13); order = rnd.sample(range(nb), nb)                     # the riff: the bulbs wake one at a time, on beats
        tw = np.linspace(float(self.bars[1]), self.v1 - 3.0, nb); self.wake = np.zeros(nb)
        for j, b in enumerate(order):
            self.wake[b] = float(self.beats[np.argmin(np.abs(self.beats - tw[j]))])
        self.spark = self.ids.index(self.strings[0][5])      # the bulb that sparks back
        b0 = self.blow - 9.5; e0 = 318.0; c0, c1 = float(self.bc.min()) - 2.0, float(self.bc.max()) + 2.0   # the blink travels: (from, to, start place, end place, width in bulbs, depth)
        self.passes = [(b0, b0 + 3.2, c0, c1, 0.7, 0.85), (b0 + 3.2, b0 + 5.4, c1, c0, 1.2, 0.9), (b0 + 5.4, b0 + 7.0, c0, c1, 1.8, 0.95), (b0 + 7.0, b0 + 8.2, c1, c0, 2.6, 1.0),
                       (e0, e0 + 4.5, c0, c1, 0.8, 0.8), (e0 + 6.0, e0 + 10.0, c1, c0, 1.0, 0.85), (e0 + 11.5, e0 + 15.0, c0, c1, 1.3, 0.9), (e0 + 16.0, e0 + 21.5, c1, c0, 1.5, 0.9)]
        self.b0, self.rage = b0, b0 + 8.2

    def _word(self, text, side):
        """A word's mask on the canvas, the right edge of each letter, and the bulbs that hang over it."""
        if (text, side) not in self._wm:
            ids = self.strings[side]; xs = [self.pos[i][0] for i in ids]; ys = [self.pos[i][1] for i in ids]; size = SIZE
            avail = (xs[-1] - xs[0] + 300) if side == 0 else (PADX + 6.95 * PXL - self.xmic)
            while True:
                font = ImageFont.truetype(FONT, size); adv = [font.getlength(c) + 0.09 * size for c in text]
                if sum(adv) <= avail or size <= 200:
                    break
                size -= 10
            x = ((xs[0] + xs[-1]) / 2 - sum(adv) / 2) if side == 0 else self.xmic; x0 = x
            im = Image.new("L", (CW, CH), 0); dl = ImageDraw.Draw(im); rnd = np.random.RandomState(zlib.crc32(text.encode()) % (2 ** 31)); edges = []
            for c, a in zip(text, adv):
                line = ys[0] + (ys[-1] - ys[0]) * (x + a / 2 - xs[0]) / (xs[-1] - xs[0]); sw = float(np.interp(x + a / 2, xs, ys))    # a straight baseline along the string with a little of its swag
                dl.text((x + a / 2, line + SWAG * (sw - line) + 185 + 0.52 * size + rnd.uniform(-6, 6)), c, font=font, fill=255, anchor="mm"); x += a; edges.append(x + 14)
            over = np.array([(x0 - 130 <= self.pos[i][0] <= x + 130) and i in ids for i in self.ids])
            self._wm[(text, side)] = (torch.from_numpy(np.asarray(im, np.float32) / 255).to(dev)[None], edges, over)
        return self._wm[(text, side)]

    def _bent(self, text, side, cam):
        if (text, side, cam) not in self._wb:
            if len(self._wb) > 60:
                self._wb.clear()
            self._wb[(text, side, cam)] = F.grid_sample(self._word(text, side)[0][None], self.bend[cam], mode="bilinear", padding_mode="zeros", align_corners=True)[0]
        return self._wb[(text, side, cam)]

    # ---- what every bulb does at time t (0 = off, ON = steady, 1 = over a sung word, more = surge), and the words showing
    def state(self, t):
        nb = len(self.ids); k6 = t * 6; i6 = int(k6); nz = 0.92 + 0.08 * (self._noise[:, i6] * (1 - (k6 - i6)) + self._noise[:, i6 + 1] * (k6 - i6))
        if self.debug == "all_on":
            return np.ones(nb), [dict(side=0, text="WORLDS", k=6, a=1.0), dict(side=1, text="APART", k=5, a=1.0)]
        I = ON * nz; u = t - self.wake
        I = np.where(u < 0, 0.0, np.where(u < 0.6, np.where((u * 14).astype(int) % 2 == 0, 0.9, 0.0), I))          # the riff: each wakes with a stutter
        words = []
        if not self.os0 - 0.02 <= t < self.os1:
            for e in self.ev:
                if e["t0"] - 0.02 <= t < e["off"] + 0.3:
                    k = sum(1 for ton in e["on"] if t >= ton); a = 1.0
                    if k == 0:
                        continue
                    if t - e["on"][k - 1] < 0.10 and int((t - e["on"][k - 1]) * 40) % 2:
                        a = 0.45                                 # the newest letter stutters on
                    if t > e["off"]:
                        a *= max(0.0, 1 - (t - e["off"]) / 0.25) * (1.0 if int(t * 22) % 3 else 0.3)   # and the word dies with a flicker
                    if a > 0.02:
                        words.append(dict(side=e["side"], text=e["text"], k=k, a=a)); over = self._word(e["text"], e["side"])[2]
                        I = np.where(over, np.maximum(I, (1.0 if e["kind"] != "echo" else 0.9) * a * nz / 0.92), I)
        fq = 18 if t < self.rage or t > 300 else 24; fv = self._fl[:, int(t * fq) % 4096]; fv = np.where(fv < 0.5, 0.06, np.where(fv < 0.88, 0.8, 1.3))   # a failing bulb: mostly dark, some flare
        for ta, tb, ca, cb, sig, dep in self.passes:             # someone passes by: the blink travels along the string
            if ta <= t < tb:
                p = ca + (cb - ca) * (t - ta) / (tb - ta); w_ = np.exp(-((self.bc - p) ** 2) / (2 * sig * sig)) * dep; I = I * (1 - w_) + w_ * fv * ON
        if self.rage <= t < self.blow:                           # the last second: every bulb, harder, a surge, then off
            I = fv * ON * (1 + 0.5 * (t - self.rage) / (self.blow - self.rage)) * np.where(I > 0.9, 1.25, 1.0)
            if t > self.blow - 0.12:
                I = np.full(nb, 1.5)
        if self.os0 - 0.05 <= t < self.os1:                      # the other side: off; one bulb sparks back
            I = np.zeros(nb); u_ = self.os1 - t
            I[self.spark] = 0.9 if any(a_ >= u_ > a_ - b_ for a_, b_ in ((3.4, 0.09), (2.6, 0.12), (1.9, 0.10))) else (0.75 * nz[self.spark] * (0.4 + 0.6 * (int(t * 17) % 3 > 0)) if u_ < 1.2 else 0.0)
        elif self.os1 <= t < self.os1 + 0.9:                     # and the light runs back along the string from it
            tb_ = self.os1 + 0.022 * np.abs(np.arange(nb) - self.spark); I = np.where(t < tb_, 0.0, I * (1 + 0.35 * np.exp(-(t - tb_).clip(min=0) / 0.15)))
        return I, words

    def lights(self, x, e):
        """The colour of the room, and of the real fixtures along the string as a field over the canvas' width, read from this frame (linear)."""
        room = lin(F.avg_pool2d(x[None], 80)[0]).mean((1, 2)); room = (room * 2.2).clamp(0.02, 0.6).view(3, 1, 1); dflt = (room / float(room.max()) * 0.6).flatten().cpu().numpy()
        cam, x0, y0, w, h, ox, oy, ow, oh = e[:9]; M = np.array([[ow / w, 0, ox - x0 * ow / w], [0, oh / h, oy - y0 * oh / h], [0, 0, 1.0]]) @ self.H0[cam]; cols = []
        for i in range(8):
            q = M @ np.array([self.fix_x[i], self.light_y[cam], 1.0]); q2 = M @ np.array([self.fix_x[i] + PXL, self.light_y[cam], 1.0]); c_ = dflt
            if q[2] > 1e-9 and q2[2] > 1e-9:
                px_, py_ = q[0] / q[2], q[1] / q[2]; r = int(max(5, 0.07 * abs(q2[0] / q2[2] - px_)))
                if ox + r <= px_ < ox + ow - r and oy + r <= py_ < oy + oh - r:
                    c = lin(x[:, int(py_) - r:int(py_) + r + 1, int(px_) - r:int(px_) + r + 1]).mean((1, 2)); mx = float(c.max())
                    if mx > 0.05:
                        c_ = (c / mx * (0.35 + 0.65 * min(1.0, mx / 0.5))).cpu().numpy()
            cols.append(c_)
        cols = np.array(cols); field = torch.tensor(np.stack([np.interp(np.arange(CW), self.fix_x, cols[:, c]) for c in range(3)]), device=dev, dtype=torch.float32).view(3, 1, CW)
        return room, field

    # ---- the room: who and what stands in front
    def people(self, x):
        if self._seg is None:
            from ultralytics import YOLO
            self._seg = YOLO(SEGW)
        sm = F.interpolate(x[None], size=(720, 1280), mode="area")[0]
        r = self._seg((sm.clamp(0, 1) * 255).byte().permute(1, 2, 0).flip(2).cpu().numpy(), classes=[0], imgsz=1280, device=0, verbose=False, retina_masks=True)[0]
        if r.masks is None:
            return torch.zeros(1, H, W, device=dev)
        m = r.masks.data.float().max(0, keepdim=True)[0]
        return blur(F.interpolate(m[None], size=(H, W), mode="bilinear", align_corners=False)[0], 2.0).clamp(0, 1)

    def fixed(self, e):
        cam, x0, y0, w, h, ox, oy, ow, oh = e[:9]; polys = self.occ.get(cam); out = None
        if polys:
            m = np.zeros((H // 2, W // 2), np.uint8); sx, sy = ow / w, oh / h
            for poly in polys:
                cv2.fillPoly(m, [np.int32([[(ox + (px - x0) * sx) / 2, (oy + (py - y0) * sy) / 2] for px, py in poly])], 255)
            if m.any():
                out = blur(F.interpolate(torch.from_numpy(m).to(dev).float()[None, None] / 255, size=(H, W), mode="bilinear", align_corners=False)[0], 1.5)
        if cam in self.png_occ:                              # the masks in the camera's own pixels
            PM = self.png_occ[cam]; a0, a1, b0, b1 = max(0, int(y0)), min(PM.shape[2], int(y0 + h)), max(0, int(x0)), min(PM.shape[3], int(x0 + w))
            if a1 - a0 > 2 and b1 - b0 > 2:
                pm = torch.zeros(1, H, W, device=dev); sx, sy = ow / w, oh / h; u0, u1, v0, v1 = int(round(oy + (a0 - y0) * sy)), int(round(oy + (a1 - y0) * sy)), int(round(ox + (b0 - x0) * sx)), int(round(ox + (b1 - x0) * sx))
                u0, u1, v0, v1 = max(0, u0), min(H, u1), max(0, v0), min(W, v1)
                if u1 - u0 > 1 and v1 - v0 > 1:
                    pm[:, u0:u1, v0:v1] = F.interpolate(PM[:, :, a0:a1, b0:b1], size=(u1 - u0, v1 - v0), mode="bilinear", align_corners=False)[0]
                    out = pm if out is None else torch.maximum(out, pm)
        return out

    # ---- the string through one camera window
    def draw(self, x, t, e, occ, I, words):
        cam, x0, y0, w, h, ox, oy, ow, oh = e[:9]
        if cam not in self.Hb:
            return x
        A = np.array([[ow / w, 0, ox - x0 * ow / w], [0, oh / h, oy - y0 * oh / h], [0, 0, 1.0]]); sk = self.shake.get((cam, int(round(t * FPS))))
        if sk:
            A = A @ np.array([[1, 0, sk[0]], [0, 1, sk[1]], [0, 0, 1.0]])       # the scene has moved in the camera's picture: the string goes with it
        M = A @ self.Hb[cam]; ML = A @ self.Hl[cam]
        cs = np.array([[0, 0, 1.0], [CW, 0, 1], [CW, CH, 1], [0, CH, 1]]).T; cn = np.concatenate([(M @ cs).T, (ML @ cs).T])
        if (cn[:, 2] <= 1e-9).any():
            return x
        cn = cn[:, :2] / cn[:, 2:]; bx0, by0 = max(int(ox), int(math.floor(cn[:, 0].min()))), max(int(oy), int(math.floor(cn[:, 1].min())))
        bx1, by1 = min(int(ox + ow), int(math.ceil(cn[:, 0].max()))), min(int(oy + oh), int(math.ceil(cn[:, 1].max())))
        if bx1 - bx0 < 4 or by1 - by0 < 4:
            return x
        room, field = self.lights(x, e); lit = float(I.max()) > 0.01
        string = self.env["top"][:3] * field * K_TOP + self.env["room"][:3] * room * K_ROOM + self.env["back"][:3] * field * K_BACK
        if lit:                                              # every bulb's ray-traced light, by its level of this instant (a dim incandescent bulb goes amber)
            Iv = torch.tensor(I, device=dev, dtype=torch.float32); u = Iv.clamp(max=1.0); gain = G_E * (u + 0.6 * (Iv - 1).clamp(min=0))
            coef = (torch.stack([torch.ones_like(u), 0.62 + 0.38 * u, 0.32 + 0.68 * u]) * gain).half().unsqueeze(-1)            # [3, bulbs, 1]
            emit = (self.EM @ coef).view(3, CH, CW).float(); wlh = (self.WM @ coef).view(3, *self.wsz).float()
            wl = F.interpolate(wlh[None], size=(CH, CW), mode="bilinear", align_corners=False)[0]
            # the bulbs' light on the curtain behind: the ray-traced light on the surface behind, spread wider (the curtain hangs further back)
            cl = F.interpolate(blur(F.avg_pool2d(wlh[None], 2)[0], 14.0)[None], size=(CH, CW), mode="bilinear", align_corners=False)[0] * self.edge
            string = string + emit
        else:
            emit = wl = cl = torch.zeros(3, CH, CW, device=dev)
        LA = torch.zeros(1, CH, CW, device=dev); LB = torch.zeros(1, CH, CW, device=dev)
        for wd in words:                                     # the painted words, bent with this camera's pleats; their base level follows the bulbs over them
            m_, edges, over = self._word(wd["text"], wd["side"]); mb = self._bent(wd["text"], wd["side"], cam)
            if wd["k"] < len(edges):
                mb = mb * (self.xg < edges[wd["k"] - 1]).float()
            lev = float(np.clip(I[over].mean() if over.any() else 0.0, 0, 1.2)); LA = LA + mb * wd["a"]; LB = LB + mb * wd["a"] * (0.2 + 0.8 * lev)
        tint = cl / (cl.amax(0, keepdim=True) + 1e-3)
        lrgb = 0.86 * ((room * 0.4 + FLOOR) * LB + (tint * 0.16 + wl * (G_W * 1.5)) * LA)                 # the paint: the bulbs' light and colour, a little room light
        c0 = np.array([CW / 2, CH / 2, 1.0]); p0 = M @ c0; p1 = M @ (c0 + [1, 0, 0]); p2 = M @ (c0 + [0, 1, 0])
        sc = math.sqrt(abs(np.linalg.det(np.stack([p1[:2] / p1[2] - p0[:2] / p0[2], p2[:2] / p2[2] - p0[:2] / p0[2]])))); k = int(max(1, min(8, math.floor(0.85 / max(sc, 1e-3)))))
        gy, gx = torch.meshgrid(torch.arange(by0, by1, device=dev, dtype=torch.float64) + 0.5, torch.arange(bx0, bx1, device=dev, dtype=torch.float64) + 0.5, indexing="ij")
        pts = torch.stack([gx.flatten(), gy.flatten(), torch.ones_like(gx).flatten()])

        def warp(src, Mx):
            src = F.avg_pool2d(src[None], k)[0] if k > 1 else src; Mi = torch.tensor(np.linalg.inv(Mx @ np.diag([k, k, 1.0])), device=dev, dtype=torch.float64)
            q = Mi @ pts; q = q[:2] / q[2:].clamp(min=1e-9); hh, ww = src.shape[1:]
            return F.grid_sample(src[None], torch.stack([q[0] / ww * 2 - 1, q[1] / hh * 2 - 1], -1).view(1, by1 - by0, bx1 - bx0, 2).float(), mode="bilinear", padding_mode="zeros", align_corners=False)[0]

        sb = warp(torch.cat([string, self.alpha, emit, self.band]), M); sl = warp(torch.cat([cl, lrgb, LA]), ML)
        keep = (1 - occ) if occ is not None else torch.ones(1, H, W, device=dev); kb = keep[:, by0:by1, bx0:bx1]; fl = lin(x); out = fl.clone()
        lum = (fl * self.LW).sum(0, keepdim=True); fold = (lum / (bigblur(lum, 40.0) + 4e-3)).clamp(0.35, 2.4); fb = fold[:, by0:by1, bx0:bx1]   # the cloth's own folds
        zz = ow / w; sg = max(0.8, CAM_SIGMA.get(cam, 1.0) * zz) if FLOATFIX else 0.8; kbs = kb; gr = 1.0
        if FLOATFIX and LENS_KEY.get(cam):                    # the real lights in front of the cable
            key = blur(((lum[:, by0:by1, bx0:bx1] - 0.30) / 0.30).clamp(0, 1), 2.0 * max(zz, 1.0)); kbs = kb * (1 - LENS_KEY[cam] * key * sb[7:8]).clamp(0, 1)
        if FLOATFIX and GRAIN.get(cam):                       # sensor-like noise on the drawn string, the same for a given frame every time
            gen = torch.Generator(device=dev); gen.manual_seed(int(round(t * FPS)) * 7919 + 13); nh, nw = max(2, (by1 - by0) // 2), max(2, (bx1 - bx0) // 2)
            gr = 1 + GRAIN[cam] * max(zz, 1.0) * F.interpolate(blur(torch.randn(1, nh, nw, device=dev, generator=gen), 0.6 * max(zz, 1.0))[None], size=(by1 - by0, bx1 - bx0), mode="bilinear", align_corners=False)[0]
        reg = out[:, by0:by1, bx0:bx1] + sl[0:3] * CURTAIN * fb * kb
        la_ = blur(sl[6:7], sg) * kb; reg = reg * (1 - la_) + blur(sl[3:6], sg) * gr * fb.clamp(0.65, 1.35) * kb          # paint on the cloth: darker in the troughs, brighter on the ridges
        rgba = blur(sb[:4], sg); reg = reg * (1 - rgba[3:4] * kbs) + rgba[:3] * gr * kbs; out[:, by0:by1, bx0:bx1] = reg
        if lit:      # a small bulb under stage fixtures: a tight halo, very little haze glow, leaning to warm white; kept inside the picture
            B = torch.zeros(3, H, W, device=dev); B[:, by0:by1, bx0:bx1] = sb[4:7] * kbs; z = max(ow / w, 0.6)
            B = 0.8 * B + 0.2 * (B * self.LW).sum(0, keepdim=True) * torch.tensor([1.0, 0.85, 0.65], device=dev).view(3, 1, 1)
            g = (0.50 * bigblur(B, 3 * z) + 0.15 * bigblur(B, 12 * z)) * keep + (0.03 * bigblur(B, 36 * z) + 0.012 * bigblur(B, 96 * z)) * (keep + 0.12 * (1 - keep))
            pic = torch.zeros(1, H, W, device=dev); pic[:, int(oy):int(oy + oh), int(ox):int(ox + ow)] = 1.0; out = out + g * pic
        wgt = ((out - fl).amax(0, keepdim=True) / 0.02).clamp(0, 1); out = soft(out) * wgt + out * (1 - wgt)          # a soft shoulder only where light was added
        return unlin(out.clamp(0, 1)).clamp(0, 1)

    # ---- the other side
    def other(self, t):
        return max(0.0, min(1.0, (t - self.os0) / 0.25, (self.os1 - t) / 0.15))

    def tone(self, x, a):
        Y = (x * self.LW).sum(0, keepdim=True); q = Y.clamp(0, 1) * (len(self.t_lut) - 1); i0 = q.floor().long().clamp(max=len(self.t_lut) - 2)
        Yn = Y + a * (self.t_lut[i0] + (self.t_lut[i0 + 1] - self.t_lut[i0]) * (q - i0) - Y); c = (x - Y) * (Yn / Y.clamp(min=1e-4)); k = self.t_pull * a
        # no magenta on the other side (band leader 12-02 night, on a still of the series: cold teal-blue only). A red or magenta stage light
        # pulled only part of the way to the cold colour lands on purple, so strongly coloured reds / magentas / violets go ALL the way and
        # lose a third of their strength; skin and the blues keep the measured pull.
        c0 = x - Y; n0 = c0.norm(dim=0, keepdim=True); wm = ((c0[0:1] / (n0 + 1e-4)) / 0.25).clamp(0, 1) * ((n0 / (Y + 0.1) - 0.45) / 0.45).clamp(0, 1) * MAGENTA_OUT
        k = k + (a - k) * wm; c = ((1 - k) * c + k * c.norm(dim=0, keepdim=True) * self.t_cold) * (1 - 0.35 * a * wm)
        return (Yn + c * self.t_sat ** a).clamp(0, 1)

    def ash(self, x, t, a, ppl, e):
        """Flakes drifting in the room's own light: brighter where the stage light is, most of them behind the players. A new field per shot.
        The flakes live in the CAMERA's picture, not on the screen (band leader 12-02: "it needs to move along the handheld camera"): each
        frame they go through that frame's own window (the push and the held-camera sway of the geometry file), so they travel and grow with
        the picture. The field repeats over a tile as large as the shot's widest view; the near flakes shift a little more than the stage."""
        cam, x0, y0, w, h, ox, oy, ow, oh, shot = e[:10]; sc = ow / w; Tw, Th, s0, xr, yr = self.ash_ref[shot]
        rs = np.random.RandomState(1300 + int(shot)); n = 240; u = t - self.shot_t0.get(shot, t) + 40.0; hw, hh = W // 2, H // 2; k = 2.0 / s0      # half-size screen px -> camera px
        cx = rs.rand(n) * Tw + ((rs.rand(n) * 16 - 8) * u + 9 * np.sin(u * (0.3 + rs.rand(n) * 0.5) + rs.rand(n) * 6.28)) * k
        cy = rs.rand(n) * Th + (rs.rand(n) * 15 - 4) * u * k; near = rs.rand(n) < 0.28; wgt = 0.5 + rs.rand(n) * 0.9; par = np.where(near, 1.3, 1.0)
        vx0, vy0 = x0 - ox / sc, y0 - oy / sc                                    # the camera pixel under the screen's top-left corner
        px = ((cx - xr - par * (vx0 - xr)) % Tw) * sc / 2; py = ((cy - yr - par * (vy0 - yr)) % Th) * sc / 2; on = (px < hw) & (py < hh); zs = float(np.clip(sc / s0, 0.8, 1.6))
        L = F.interpolate(blur(F.avg_pool2d((x * self.LW).sum(0, keepdim=True)[None], 8)[0], 2.5)[None], size=(hh, hw), mode="bilinear", align_corners=False)[0]
        out = torch.zeros(1, hh, hw, device=dev)
        for sel, sig, gain, behind in ((~near & on, 1.15 * zs, 1.0, True), (near & on, 2.5 * zs, 2.2, False)):
            m = torch.zeros(hh * hw, device=dev); idx = torch.from_numpy((py[sel].astype(np.int64) * hw + px[sel].astype(np.int64))).to(dev)
            m.index_put_((idx,), torch.from_numpy(wgt[sel]).float().to(dev), accumulate=True); m = blur(m.view(1, hh, hw), sig) * gain * (2 * math.pi * sig * sig)
            if behind and ppl is not None:
                m = m * (1 - F.interpolate(ppl[None], size=(hh, hw), mode="bilinear", align_corners=False)[0])
            out = out + m * (0.55 if behind else 0.30)
        out = out * (0.10 + 2.4 * L).clamp(0, 1.4)
        return (x + a * F.interpolate(out[None], size=(H, W), mode="bilinear", align_corners=False)[0] * torch.tensor([0.80, 0.87, 1.0], device=dev).view(3, 1, 1)).clamp(0, 1)

    def apply(self, x, t):
        n = int(round(t * FPS)) - self.f0
        if not 0 <= n < len(self.frames):
            return x
        ents = self.frames[n]; a = self.other(t); band = all(e[0] in ("Nikon", "GoPro1") for e in ents)
        if a > 0:
            x = self.tone(x, a)
        ppl = self.people(x)
        if a > 0 and band:
            x = self.ash(x, t, a * min(1.0, (t - self.os0) / 1.5, (self.os1 - t) / 0.6 + 0.0), ppl, ents[0])
        I, words = self.state(t)
        for e in ents:
            f = self.fixed(e); occ = ppl if f is None else torch.maximum(ppl, f)
            x = self.draw(x, t, e, occ, I, words)
        return x
