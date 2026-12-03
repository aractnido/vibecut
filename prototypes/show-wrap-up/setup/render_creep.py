"""Creep (song 15) renderer: the director's shot plan in the 1992 analog look, all on the GPU.

Input: _derived/check/director/15-plan.json (per shot: camera, 4:3 crop in source px at start/end, flash frames,
specials), head tracks (_derived/head), Nikon person masks (_derived/people_seg, audience silhouettes), the look module
(setup/creep_look.py), the final mix (archive Audio/15-Creep.flac; song time = its time).
Per output frame (30 fps): NVDEC decode of the shot's camera -> RGB on CUDA -> the shot's 4:3 crop (constant log zoom,
cut mid-move; the band leader shots follow his smoothed head track; a little handheld drift on the tripod cameras) -> audience
silhouette (Nikon room shots: the WHOLE audience's masks, never one person) -> grade by camera role (rose = the room,
gold = her view and him) and section -> flash / white-out / haze as film overexposure -> fades -> title (film-title
look) -> grain (same on every camera, last) -> 4:3 picture pillarboxed in 2560x1440 -> NVENC.
Analog only (the band leader): nothing clean or digital on top of the grain.
Usage: python setup/render_creep.py [--t0 S --t1 S] [--out file.mp4] [--plain]   (--plain = no look, for comparison)"""
import argparse, json, math, os, subprocess, sys, time, queue, threading
import numpy as np, torch, torch.nn.functional as F
sys.path[:0] = [r"$VIBECUT_REPO\scripts", os.path.dirname(os.path.abspath(__file__))]
import stage_text as STX
import creep_look as LK
if os.environ.get("CREEP_OVR"):                          # test-only: override a camera's look numbers for one run (option sheets)
    _o = json.loads(os.environ["CREEP_OVR"])
    for _k, _v in _o.get("CAM", {}).items(): LK.CAM[_k] = tuple(tuple(x) if isinstance(x, list) else x for x in _v)
    LK.GAMMA.update(_o.get("GAMMA", {})); LK.KNEE.update(_o.get("KNEE", {}))
    [LK.GAMMA.pop(_k, None) for _k in _o.get("NO_GAMMA", [])]

ROOT = r"$VIBECUT_SHOW_ROOT"
D = os.path.join(ROOT, "_derived")
FPS = 30
PW, PH = 1920, 1440                      # the 4:3 picture
OW, OH = 2560, 1440                      # the frame (black pillars 320 px each side)
dev = "cuda"
CAMS = {  # plan camera -> (file, song->file offset s, look camera, role, display rotation, head track)
    "Nikon": (D + r"\media\Nikon\15-Creep.mp4", 1.106, "nikon", "rose", 0, D + r"\head\Nikon\15-Creep.json"),
    "GoPro1": (D + r"\corrected\GoPro1\15-Creep.mp4", 0.0, "gopro1", "gold", 0, D + r"\head\GoPro1\15-Creep.json"),
    "GoPro2": (D + r"\corrected\GoPro2\15-Creep.mp4", 1.12, "gopro2", "rose", 0, D + r"\head\GoPro2\15-Creep.json"),
    "Phone1-02": (D + r"\stabilized\Phone1\15-Creep-02.MOV", 48.942, "phone1", "gold", 0, D + r"\head\Phone1\15-Creep-02.json"),
    "Phone1-01": (D + r"\stabilized\Phone1\15-Creep-01 (the band leader).MOV", 1.656, "phone1", "gold", -90, None),
    "GoPro1src-left": (D + r"\media\GoPro1src\15-Creep.mp4", 0.0, "crowd", "rose", 0, None),
}
TRIPOD = {"Nikon", "GoPro1", "GoPro2", "GoPro1src-left"}
SECTION_LOOK = [(0.0, "intro"), (22.8, "verse"), (62.2, "chorus"), (84.96, "verse"), (126.81, "chorus"), (149.85, "bridge"),
                (159.5, "peak"), (163.5, "bridge"), (168.05, "loud_outro"), (186.66, "outro"), (199.6, "final"), (228.18, "ending")]
# GoPro1 = option K (the band leader 2026-11-28, frame 0:44.37: the source light is hard magenta; the full palette forced it to a
# washed yellow-brown): 60 % split tone, 70 % hue pull, 85 % saturation, 2x shadow crush
SEC_CAM = {"gopro1": {"k": 0.6, "pull": 0.7, "sat": 0.85, "crush": 2.0}}
if os.environ.get("CREEP_OVR"):
    SEC_CAM = json.loads(os.environ["CREEP_OVR"]).get("SEC_CAM", SEC_CAM)   # {cam: {k/pull/sat/crush: multiplier}}
# LOOK 13 (calibration rounds 1-3, 2026-11-28; CREEP_LOOK=12 renders cut 12's look): every camera matched to the Nikon
# PER STAGE LIGHT on the source (metadata/cameras/calib_15.json: floor, linear gains, contrast gamma + saturation factor),
# then ONE look for all: black crush x0.3, hue pull x0.18 (blue stays blue-ish, no rose/cyan islands), split tone x0.35,
# saturation x0.9, blacks lifted to 0.065 (the reference's milky floor); GoPro1's magenta side spots x0.5 under blue light;
# step 8 without the blue/violet cast rule, greens -40 %. The cuts are untouched (plan v4 is set in stone).
LOOK13 = os.environ.get("CREEP_LOOK", "13") == "13"
CALIB = json.load(open(os.path.join(ROOT, "metadata", "cameras", "calib_15.json"))) if LOOK13 else {}
LIGHT = {s_["t"]: s_["dominant"] for s_ in json.load(open(os.path.join(D, "check", "calib", "light_states.json")))["per_second"]} if LOOK13 else {}
MATCH = {"GoPro1": "GoPro1", "GoPro1src-left": "GoPro1", "GoPro2": "GoPro2", "Phone1-02": "Phone1-02", "Phone1-01": "Phone1-02"}
if LOOK13:
    SEC_CAM = {}
    for _lc in ("gopro1", "gopro2", "phone1", "crowd"):           # after the match: normalize like the Nikon, keep own softness
        _c = LK.CAM[_lc]; LK.CAM["m_" + _lc] = (LK.CAM["nikon"][0], _c[1], (1.0, 1.0, 1.0), _c[3], 1.0)
        if _lc in LK.KNEE: LK.KNEE["m_" + _lc] = LK.KNEE[_lc]


def match13(x, key, light):
    p = (CALIB[light] if light in CALIB and key in CALIB[light] else CALIB["all"])[key]
    l = torch.where(((x - p["floor"]) / (1 - p["floor"])).clamp(0, 1) <= 0.04045, ((x - p["floor"]) / (1 - p["floor"])).clamp(0, 1) / 12.92,
                    ((((x - p["floor"]) / (1 - p["floor"])).clamp(0, 1) + 0.055) / 1.055) ** 2.4) * torch.tensor(p["gains"], device=dev).view(3, 1, 1)
    l = (0.08 ** (1 - p["gamma"])) * l.clamp(min=0) ** p["gamma"]
    y = torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)
    Y = LK.luma(y); return (Y + (y - Y) * CALIB["sat"][key]).clamp(0, 1)


GRAIN_CAM = {"gopro2": 0.6}                            # per-camera scale on the added grain (GoPro2: measured, see FEEDBACK_ROUND item 4)
NEW_FPS = 16                            # new frames per second (the 1992 file's cadence); the rest are held frames
TITLE = "Creep (1992)"
TITLE_HOLD, TITLE_FADE = 4.0, 0.5


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,color_range",
                        "-of", "default=nw=1", p], capture_output=True, text=True).stdout
    d = dict(l.split("=", 1) for l in r.strip().splitlines() if "=" in l)
    return int(d["width"]), int(d["height"]), d.get("color_range") in ("pc", "full")


class Reader(STX.NV12Reader):
    """n frames from file time t at exactly 30 fps (fps filter on the GPU frames), NV12 in pinned memory."""

    def __init__(self, path, t, n, W, H):
        self.W, self.H, self.n, self.size = W, H, n, W * H * 3 // 2
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-noautorotate",
                                   "-ss", f"{max(0.0, t):.4f}", "-i", path, "-frames:v", str(n),
                                   "-vf", f"fps={FPS},scale_cuda=format=nv12,hwdownload,format=nv12", "-f", "rawvideo", "-"],
                                  stdout=subprocess.PIPE, bufsize=0)
        self.free, self.full = queue.Queue(), queue.Queue(4)
        for _ in range(5):
            self.free.put(torch.empty(self.size, dtype=torch.uint8).pin_memory())
        self.th = threading.Thread(target=self._run, daemon=True); self.th.start()


def sec_at(t):
    name = SECTION_LOOK[0][1]
    for t0, nm in SECTION_LOOK:
        if t >= t0:
            name = nm
    return name


_HEAD = {}
def head_xy(cam, t_file):
    """the band leader's head centre (heavily smoothed) at file time, or None."""
    hp = CAMS[cam][5]
    if not hp or not os.path.exists(hp):
        return None
    if cam not in _HEAD:
        d = json.load(open(hp)); fr = sorted(int(k) for k in d["smooth"])
        fa = np.array(fr); P = np.array([d["smooth"][str(k)][:2] for k in fr], float)
        full = np.arange(fa[0], fa[-1] + 1)
        P = np.stack([np.interp(full, fa, P[:, 0]), np.interp(full, fa, P[:, 1])], 1)
        k = int(d["fps"] * 0.9) | 1; g = np.exp(-0.5 * ((np.arange(k) - k // 2) / (k / 5)) ** 2); g /= g.sum()
        P = np.stack([np.convolve(np.pad(P[:, i], k // 2, mode="edge"), g, mode="valid") for i in (0, 1)], 1)
        _HEAD[cam] = (d["fps"], full[0], P)
    fps, f0, P = _HEAD[cam]
    i = t_file * fps - f0
    if i < 0 or i > len(P) - 1:
        return None
    a = int(i); b = min(a + 1, len(P) - 1); w = i - a
    return P[a] * (1 - w) + P[b] * w


SEG = {"Nikon": D + "/people_seg/Nikon/15-Creep.npz", "Phone1-01": D + "/people_seg/Phone1/15-Creep-01 (the band leader).npz"}
_SEG = {}
PERFORMER = {  # per camera: is this instance (box in mask-source px) someone on stage?
    "Nikon": lambda x0, y0, x1, y1, fh: y1 < 0.93 * fh and y0 < 0.47 * fh and (y1 - y0) > 0.22 * fh,
    "Phone1-01": lambda x0, y0, x1, y1, fh: y0 < 0.53 * fh and y1 < 0.75 * fh,     # measured: the band's boxes start at 0.45-0.51, the audience's at 0.55+
}
JOIN_Y = {"Nikon": 0.80, "Phone1-01": 0.70}      # a loose detection whose box ends below this line is audience


def _frame_mask(c, f):
    """One frame's (audience, performers) masks (bool [mh, mw] on the GPU), cached.
    Audience = instances reaching the bottom of the frame + limbs/small detections touching them.
    Performers = people standing on stage, plus ANY instance that contains the band leader's tracked head (the detector
    sometimes merges him with an arm in front of him): they are subtracted last, so they can never go black."""
    if f in c["cache"]:
        return c["cache"][f]
    mh, mw, fh, fw = c["mh"], c["mw"], c["fh"], c["fw"]
    aud = torch.zeros(mh, mw, dtype=torch.bool, device=dev); perf = torch.zeros_like(aud); rest = []
    hp = head_xy(c["cam"], f / c["fps"]) if CAMS[c["cam"]][5] else None
    hpm = None
    if hp is not None:                                            # head point in mask px (the head track is in source px)
        W_, H_ = c["src_wh"]
        hpm = (int(min(max(hp[0] / W_ * mw, 0), mw - 1)), int(min(max(hp[1] / H_ * mh, 0), mh - 1)))
    if 0 <= f < len(c["st"]) - 1:
        for j in range(c["st"][f], c["st"][f + 1]):
            m = torch.from_numpy(np.unpackbits(c["mask"][j])[: mh * mw].astype(bool).reshape(mh, mw)).to(dev)
            x0, y0, x1, y1 = c["box"][j]
            if (hpm is not None and bool(m[hpm[1], hpm[0]])) or c["is_perf"](x0, y0, x1, y1, fh):
                perf |= m
            elif y1 >= 0.93 * fh:
                aud |= m
            else:
                rest.append((m, y1))
        near = F.max_pool2d(aud[None, None].float(), 9, 1, 4)[0, 0] > 0
        for m, y1 in rest:
            n = int(m.sum())
            if n and (int((m & near).sum()) >= 0.05 * n or y1 > JOIN_Y[c["cam"]] * fh):
                aud |= m
    if len(c["cache"]) > 40:
        c["cache"].pop(next(iter(c["cache"])))
    c["cache"][f] = (aud, perf)
    return aud, perf


def audience_mask(cam, t_file):
    """The WHOLE audience's silhouette at a file time (float [mh, mw]), or None: never one person, never a performer."""
    if cam not in SEG:
        return None
    if cam not in _SEG:
        z = np.load(SEG[cam])
        fi = z["frame_idx"]; o = np.argsort(fi, kind="stable")
        W_, H_, _ = probe(CAMS[cam][0])
        if CAMS[cam][4] in (-90, 90):
            W_, H_ = H_, W_
        c = dict(cam=cam, fps=float(z["fps"]), fi=fi[o], box=z["box"][o], mask=z["mask"][o], mw=int(z["mask_w"]), mh=int(z["mask_h"]),
                 fh=int(z["frame_h"]), fw=int(z["frame_w"]), src_wh=(W_, H_), cache={}, is_perf=PERFORMER[cam])
        c["st"] = np.searchsorted(c["fi"], np.arange(c["fi"].max() + 2))
        _SEG[cam] = c
    c = _SEG[cam]; f = int(round(t_file * c["fps"]))
    aud, perf = _frame_mask(c, f)
    for d in (-1, 1):                                             # +-1 frame: no flicker, without smearing a waving arm
        a2, p2 = _frame_mask(c, f + d)
        aud = aud | a2; perf = perf | p2
    aud = F.max_pool2d(aud[None, None].float(), 3, 1, 1)[0, 0]
    return aud * (1 - F.max_pool2d(perf[None, None].float(), 5, 1, 2)[0, 0])     # performers subtracted last


_VIG = {}
def vignette():
    """Lens vignette for the 4:3 picture: 1 in the middle, falling toward the corners and a little more at the bottom."""
    if "v" not in _VIG:
        ys, xs = torch.meshgrid(torch.linspace(-1, 1, PH, device=dev), torch.linspace(-1, 1, PW, device=dev), indexing="ij")
        r = torch.sqrt(xs ** 2 + (ys * 0.92 + 0.06) ** 2)
        _VIG["v"] = (1 - 0.45 * ((r - 0.55) / 0.85).clamp(0, 1) ** 1.7)[None]
    return _VIG["v"]


_EDGE = {}
EDGE_W = 64                                 # px of the 4:3 picture the left-edge line touches
def edge_line(x, f, t):
    """The hot vertical line down the LEFT edge of the official video (the band leader 2026-11-28; measured over all 3849 new frames,
    _derived/check/ref15/vline/): mostly ADDED light (+0.115 of white at col 4 of 1380, +0.06 at 8, +0.024 at 16, gone by
    28), the outer 2 columns smeared (picture x0.4-0.8 under a flat grey), a magenta push peaking near col 5, the same
    from top to bottom, ~0.5 px row-to-row wobble, strength drifting slowly (p10-p90 x1.1-1.8 of the picture). Not on the
    right edge. Fixed in the signal chain, so it sits on every shot and stays lit on black."""
    # (x1.5 on the band: NV12 4:2:0 halves the colour of so narrow a line)
    # v2 (single frames, not the all-frame average that smeared it): on black it is a RED-MAGENTA band ~6 px of 1380
    # wide (R +0.40 at col 0 -> +0.18 at col 5, G/B about half), a hard inner edge at col 6, gone by col 9; on bright
    # pictures the outer 2-3 columns go dark (x0.3, 0.5, 0.78, 0.93) and the band hides in the picture; a mild glow to col ~24.
    if "g" not in _EDGE:
        sc = PW / 1380; q = np.arange(EDGE_W * 4) / 4.0
        c1 = np.array([0, 1, 2, 3, 4, 5, 5.6, 6.4, 7, 8, 9, 60.]) * sc
        fr = np.interp(q, c1, [0.40, 0.33, 0.28, 0.24, 0.20, 0.18, 0.15, 0.08, 0.05, 0.02, 0.0, 0.0])
        fg = np.interp(q, c1, [0.18, 0.12, 0.09, 0.06, 0.05, 0.03, 0.03, 0.03, 0.02, 0.01, 0.0, 0.0])
        fb = np.interp(q, c1, [0.19, 0.13, 0.10, 0.07, 0.06, 0.04, 0.04, 0.03, 0.02, 0.01, 0.0, 0.0])
        c2 = np.array([0, 1, 2, 3, 4, 60.]) * sc
        g = np.interp(q, c2, [0.30, 0.50, 0.78, 0.93, 1.0, 1.0])
        c3 = np.array([0, 4, 8, 12, 16, 20, 24, 28, 60.]) * sc
        o = np.interp(q, c3, [0.0, 0.05, 0.04, 0.03, 0.02, 0.012, 0.006, 0.0, 0.0])
        T = lambda v: torch.tensor(v, device=dev, dtype=torch.float32)
        _EDGE.update(fr=T(np.stack([fr, fg, fb])), g=T(g), o=T(o),
                     y=torch.arange(PH, device=dev, dtype=torch.float32)[:, None],
                     xs=torch.arange(EDGE_W, device=dev, dtype=torch.float32)[None])
    # v3 (the band leader: "too straight (fake) ... should look like a spectrogram vertically"): driven PER SCAN LINE. Each tape line
    # (~486 active lines = 3 of our rows) rings by what it carries at its start (bright / coloured -> strong, flat black ->
    # faint), and the tape's colour noise smears over 2-4 lines: per-line strength and width (4-9 px of 1380), new per frame.
    E = _EDGE
    NL = 486
    gen = torch.Generator(device=dev); gen.manual_seed(int(f) * 7919 + 13)
    def line_noise(sm):
        n = torch.rand(NL, generator=gen, device=dev)[None, None]
        n = F.avg_pool1d(n, sm, 1, sm // 2, count_include_pad=False)
        return F.interpolate(n, size=PH, mode="nearest")[0, 0][:, None]             # [PH, 1], blocky per tape line
    blot = F.interpolate(torch.rand(NL // 24 + 2, generator=gen, device=dev)[None, None], size=PH, mode="linear", align_corners=False)[0, 0][:, None]
    n_k = (0.55 * line_noise(3) + 0.45 * blot) ** 1.6                              # streaks + slower blotches
    w = 4 + 5 * line_noise(5)                                                      # band width per line, px of 1380
    jx = 0.5 * math.sin(f * 12.9898) * math.sin(f * 4.1414)
    idx = ((E["xs"] - jx) * (6 / w) * 4).round().clamp(0, EDGE_W * 4 - 1).long()   # [PH, EDGE_W]
    s = x[:, :, :EDGE_W]
    lead = s[:, :, 2:40]                                                           # what each line carries at its start
    Yr = LK.luma(lead).mean(-1)[0]; Cr = (lead.max(0).values - lead.min(0).values).mean(-1)
    Yr = F.avg_pool1d(Yr[None, None], 5, 1, 2, count_include_pad=False)[0, 0][:, None]
    Cr = F.avg_pool1d(Cr[None, None], 5, 1, 2, count_include_pad=False)[0, 0][:, None]
    k = ((0.30 + 1.4 * Yr + 2.5 * Cr) * (0.25 + 1.5 * n_k)).clamp(0, 1.8)
    hide = 1 - 0.7 * LK.ss(0.15, 0.6, Yr)                                          # bright line: the band hides in it
    g = 1 - (1 - E["g"][idx]) * LK.ss(0.08, 0.35, Yr)                              # bright line: outer columns go dark
    s = s * g + 1.3 * E["fr"][:, idx] * (k * hide) + E["o"][idx] * (0.5 + 0.8 * n_k)
    x = x.clone(); x[:, :, :EDGE_W] = s.clamp(0, 1.2)
    return x


def crop(img, x0, y0, w, h, out_w=PW, out_h=PH):
    _, H, W = img.shape
    gy = torch.linspace(y0, y0 + h, out_h, device=dev) / (H - 1) * 2 - 1
    gx = torch.linspace(x0, x0 + w, out_w, device=dev) / (W - 1) * 2 - 1
    if w > out_w * 1.15 and img.shape[0] == 3:                    # minifying: sample at 2x, then average
        gy = torch.linspace(y0, y0 + h, out_h * 2, device=dev) / (H - 1) * 2 - 1
        gx = torch.linspace(x0, x0 + w, out_w * 2, device=dev) / (W - 1) * 2 - 1
        g = torch.stack(torch.meshgrid(gy, gx, indexing="ij")[::-1], -1)[None]
        return F.avg_pool2d(F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True), 2)[0]
    g = torch.stack(torch.meshgrid(gy, gx, indexing="ij")[::-1], -1)[None]
    return F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True)[0]


def title_sprite():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    font = ImageFont.truetype(r"C:\Windows\Fonts\georgiai.ttf", 58)        # a film-title serif italic, soft, no box
    im = Image.new("L", (PW, PH), 0); d = ImageDraw.Draw(im)
    w = d.textlength(TITLE, font=font)
    d.text((70, PH - 130), TITLE, font=font, fill=255)
    im = im.filter(ImageFilter.GaussianBlur(1.3))
    return torch.from_numpy(np.asarray(im)).to(dev).float() / 255


def load_lyrics():
    """Lines to show from the lyricist's picks (metadata/lyricist/15.json) with the aligned word times
    (metadata/lyrics_fix/15.json where a line was re-aligned, else metadata/lyrics/15.json).
    -> [{"t0", "t1", "words": [(text, start, is_key)]}] ; a word pops on at its sung time, the line clears at the next."""
    import re, unicodedata
    def nrm(x):
        x = unicodedata.normalize("NFKD", x.lower()); return re.sub(r"[^a-z0-9]", "", x)
    M = os.path.join(ROOT, "metadata")
    picks = json.load(open(os.path.join(M, "lyricist", "15.json"), encoding="utf-8"))
    src = [l for b in json.load(open(os.path.join(M, "lyrics", "15.json"), encoding="utf-8"))["blocks"] for l in b["lines"]]
    fx = os.path.join(M, "lyrics_fix", "15.json")
    fix = json.load(open(fx, encoding="utf-8"))["lines"] if os.path.exists(fx) else []
    out = []
    for pk in picks:
        if pk.get("show", "none") == "none":
            continue
        cand = [l for l in fix if abs(l["start"] - pk["t"]) < 1.5 and nrm(l["text"])[:8] == nrm(pk["text"])[:8]] or \
               [l for l in src if abs(l["start"] - pk["t"]) < 1.5]
        if not cand:
            print("  lyrics: no source line for", pk["t"]); continue
        ln = min(cand, key=lambda l: abs(l["start"] - pk["t"]))
        want = None if pk["show"] == "line" else [nrm(w) for w in pk.get("words", [])]
        keys = {nrm(w) for w in str(pk.get("key", "")).split()}
        ws, j = [], 0
        for w in ln["words"]:
            if want is None or (j < len(want) and nrm(w["w"]) == want[j]):
                ws.append((pk.get("display", {}).get(w["w"], w["w"]), float(w["start"]), nrm(w["w"]) in keys))
                j += 1
        if ws and pk.get("times"):                               # times checked by hand on the vocal stem
            assert len(pk["times"]) == len(ws), pk["t"]
            ws = [(w, float(tt), k) for (w, _, k), tt in zip(ws, pk["times"])]
        if ws:
            out.append({"t0": ws[0][1], "t1": float(pk["end"]) if pk.get("end") else float(ln["end"]) + 0.8, "words": ws,
                        "small": bool(pk.get("small"))})
    out.sort(key=lambda l: l["t0"])
    for a_, b_ in zip(out, out[1:]):
        a_["t1"] = min(a_["t1"], b_["t0"] - 0.03)
    return out


_TXT = {}
def lyric_alpha(line, t):
    """Alpha sprite [PH, PW] of the line's words sung so far (layout fixed from the whole line, bottom centre)."""
    n = sum(1 for _, st, _ in line["words"] if st <= t)
    if n == 0:
        return None
    key = (line["t0"], n)
    if key not in _TXT:
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
        sz = 50 if line["small"] else 66
        f_n = ImageFont.truetype(r"C:\Windows\Fonts\georgiai.ttf", sz)
        f_k = ImageFont.truetype(r"C:\Windows\Fonts\georgiaz.ttf", int(sz * 1.28))
        im = Image.new("L", (PW, PH), 0); d = ImageDraw.Draw(im)
        gap = sz * 0.30
        widths = [d.textlength(w, font=f_k if k else f_n) for w, _, k in line["words"]]
        x = (PW - (sum(widths) + gap * (len(widths) - 1))) / 2
        base = PH - 150
        for i, ((w, st, k), wd) in enumerate(zip(line["words"], widths)):
            if i < n:
                d.text((x, base), w, font=f_k if k else f_n, fill=255, anchor="ls")
            x += wd + gap
        im = im.filter(ImageFilter.GaussianBlur(1.2))
        if len(_TXT) > 64:
            _TXT.pop(next(iter(_TXT)))
        _TXT[key] = torch.from_numpy(np.asarray(im)).to(dev).float() / 255
    return _TXT[key]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t0", type=float, default=0.0); ap.add_argument("--t1", type=float, default=None)
    ap.add_argument("--out", default=os.path.join(D, "ReviewCine-nolyrics", "15-Creep.mp4"))
    ap.add_argument("--plain", action="store_true")
    ap.add_argument("--lyrics", action="store_true", help="burn the lyric layer in (film-subtitle look)")
    ap.add_argument("--smooth", action="store_true", help="30 new frames/s instead of the old video's ~16")
    ap.add_argument("--cq", default="24")
    ap.add_argument("--plan", default=os.path.join(D, "check", "director", "15-plan.v3.json"))
    a = ap.parse_args()
    if a.lyrics and a.out == os.path.join(D, "ReviewCine-nolyrics", "15-Creep.mp4"):
        a.out = os.path.join(D, "ReviewCine", "15-Creep.mp4")           # the with-lyrics review folder
    plan = json.load(open(a.plan, encoding="utf-8"))
    if os.environ.get("CREEP_GOPRO1_ROLE"):                      # test switch: GoPro1 on the other palette
        c = list(CAMS["GoPro1"]); c[3] = os.environ["CREEP_GOPRO1_ROLE"]; CAMS["GoPro1"] = tuple(c)
    shots = plan["shots"]
    t_end = a.t1 if a.t1 is not None else shots[-1]["end"]
    f_lo, f_hi = int(round(a.t0 * FPS)), int(round(t_end * FPS))
    tmp = a.out + ".video.mp4"
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    wr = STX.NV12Writer(tmp, OW, OH, FPS, codec="av1_nvenc", cq=a.cq)
    ttl = title_sprite()
    LYR = load_lyrics() if a.lyrics else []
    warm = torch.tensor([1.0, 0.93, 0.80], device=dev).view(3, 1, 1)
    rng = np.random.default_rng(15)
    t_start = time.time(); done = 0
    # flashes spill over the cut: frame -> overexposure amount
    flash = {}
    for s in shots:
        n = int(s.get("flash_frames") or 0)
        f0 = int(round(s["start"] * FPS))
        for k in range(n + 3 if n else 0):
            amt = 1.0 if k < n else (0.55, 0.28, 0.12)[k - n]
            flash[f0 + k] = max(flash.get(f0 + k, 0), amt)
    with torch.inference_mode():
        for s in shots:
            fa, fb = max(int(round(s["start"] * FPS)), f_lo), min(int(round(s["end"] * FPS)), f_hi)
            if fb <= fa:
                continue
            n = fb - fa
            cam = s["camera"]; path, off, lcam, role, rot, _ = CAMS[cam]
            sp = s.get("special") or []
            sec = LK.SEC[sec_at(s["start"])]
            # cut 9: no per-camera exposure offsets: the cameras are matched in creep_look.CAM (measured), so every camera
            # takes the section's look unchanged. The crowd camera films the dark room floor, not the lit stage: +0.3 EV.
            if lcam == "crowd":
                sec = dict(sec, ev=sec["ev"] + 0.3)
            role = "gold"                                      # ONE palette for every camera (the band leader 2026-11-28)
            for _k, _m in SEC_CAM.get(lcam, {}).items():       # per-camera palette strength (2026-11-28 GoPro1 options)
                sec = dict(sec, **{_k: sec[_k] * _m})
            gcam, mkey, light = lcam, None, LIGHT.get(int(s["start"]), "all")
            if LOOK13:
                sec = dict(sec, crush=sec["crush"] * 0.3, pull=sec["pull"] * 0.18, k=sec["k"] * 0.35, sat=sec["sat"] * 0.9, lift=0.065)
                if cam in MATCH:
                    mkey, gcam = MATCH[cam], "m_" + lcam
                if MATCH.get(cam) == "GoPro1" and light in ("blue", "violet", "cyan"):
                    sec["mag_tame"] = 0.5
            pal = LK.palette(role, sec)
            if "black" in sp:
                blk = torch.zeros((OH * 3 // 2, OW), dtype=torch.uint8, device=dev); blk[:OH] = 16; blk[OH:] = 128
                for _ in range(n):
                    wr.write(blk)
                done += n
                continue
            W, H, full = probe(path)
            r0, r1 = np.array(s["rect_start_px"], float), np.array(s["rect_end_px"], float)
            dur = max(1e-6, s["end"] - s["start"])
            follow = cam in ("Nikon", "GoPro1", "GoPro2", "Phone1-02") and str(s.get("framing", "")).startswith("BASS")
            h0 = head_xy(cam, s["start"] - off) if follow else None
            h1 = head_xy(cam, s["end"] - off) if follow else None
            # handheld drift for tripod cameras: two slow sines per axis, amplitude with the intensity
            amp = (0.0015 + 0.004 * float(s.get("intensity") or 0.3)) if cam in TRIPOD else 0.0
            ph = rng.uniform(0, 6.28, 4); fr_ = rng.uniform(0.35, 1.3, 4)
            rd = Reader(path, s["start"] + (fa - round(s["start"] * FPS)) / FPS - off, n, W, H)
            k = -1
            last_out = None
            shot_fix = None
            pk_s = None
            for k, nv in enumerate(rd):
                f = fa + k; t = f / FPS
                held = k != math.ceil(math.floor(k * NEW_FPS / FPS) * FPS / NEW_FPS)
                if not a.smooth and last_out is not None and held and not flash.get(f) and not flash.get(f - 1):
                    wr.write(last_out)                               # held frame (grain held too, like a printed frame)
                    continue
                img = STX.nv12_to_rgb(nv, W, H, full)
                if rot == -90:
                    img = torch.rot90(img, -1, dims=(1, 2))
                _, SH, SW = img.shape
                u = min(1.0, max(0.0, (t - s["start"]) / dur))
                w0, w1 = r0[2] - r0[0], r1[2] - r1[0]
                w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u)           # constant log zoom
                e = (math.log(w) - math.log(w0)) / (math.log(w1) - math.log(w0)) if abs(w1 - w0) > 1e-6 else u
                cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e
                cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
                if follow and h0 is not None and h1 is not None:
                    hh = head_xy(cam, t - off)
                    if hh is not None:
                        cx += hh[0] - (h0[0] + (h1[0] - h0[0]) * u); cy += hh[1] - (h0[1] + (h1[1] - h0[1]) * u)
                if amp:
                    cx += w * amp * (math.sin(ph[0] + 6.28 * fr_[0] * t) + 0.6 * math.sin(ph[1] + 6.28 * fr_[1] * 2.1 * t))
                    cy += w * amp * (math.sin(ph[2] + 6.28 * fr_[2] * t) + 0.6 * math.sin(ph[3] + 6.28 * fr_[3] * 1.7 * t))
                h = w * 3 / 4
                x0 = min(max(cx - w / 2, 0), SW - w); y0 = min(max(cy - h / 2, 0), SH - h)
                x = crop(img, x0, y0, w, h)
                if mkey and not a.plain:
                    x = match13(x, mkey, light)                      # look 13: the camera matched to the Nikon for this light
                if not a.plain and shot_fix is None:
                    Ys = LK.luma(x)[0].flatten()[::7]
                    cf = LK.CAM[gcam][0]
                    fl_s = float(min(max(torch.quantile(Ys, 0.005) - 0.004, cf * 0.5), cf + 0.12))
                    lit = ((Ys - fl_s) / (1 - fl_s)).clamp(0, 1); lit = lit[lit > 0.10]
                    med = float(lit.median()) if lit.numel() > 2000 else 0.30
                    g_s = min(max((0.30 / max(med, 0.05)) ** 0.7, 0.60), 1.9)       # 70 % of the way to a common level
                    if "haze" in sp:
                        g_s = min(g_s, 0.8)
                    g_s = min(g_s, float(s.get("gain_cap", 9)))                # per-shot cap (plan v4: the drummer face blew out)
                    if lcam == "gopro2" or s.get("meter") == "highlights":     # (also plan v4 the drummer: a spotlight hits his face)
                        # GoPro2 (the band leader 2026-11-28: "not fair to apply the same numbers"): meter on the HIGHLIGHTS, not the
                        # median: a dark crowd shot was pushed x1.9 and the stage lights + haze went to cream blobs. The
                        # brightest 3 % of the picture may reach ~0.80 after the section's EV; the crowd stays dark.
                        v97 = float(torch.quantile(((Ys - fl_s) / (1 - fl_s)).clamp(0, 1), 0.97))
                        g_s = min(g_s, max(0.5, (0.80 / max(v97 * 2 ** sec["ev"], 1e-3)) ** 2.2))
                    shot_fix = dict(floor=fl_s, gain=g_s)
                    sec = dict(sec, **shot_fix)
                if not a.plain:
                    # the band leader 2026-11-28: "one kind of vignette effect but silhouette aware": the audience sinks to black and
                    # that black bleeds into a lens vignette, so there is no cut-out edge. Whole audience, never one person.
                    v = vignette()
                    m = audience_mask(cam, t - off)
                    if m is not None:
                        mh_, mw_ = m.shape
                        mm = crop(LK.gblur(m[None], 1.3), x0 / SW * mw_, y0 / SH * mh_, w / SW * mw_, h / SH * mh_)
                        e = ((mm - 0.30) / 0.40).clamp(0, 1); core = e * e * (3 - 2 * e)   # smooth edge from the low-res mask
                        core = LK.gblur(core, 6.0)                            # the silhouettes themselves, film-soft
                        halo = LK.gblur(mm, 60)                               # their darkness bleeding outward
                        k_s = 0.95 if ("silhouette" in sp or cam == "Phone1-01") else 0.80
                        v = v * (1 - k_s * core) * (1 - 0.30 * halo)
                    x = x * v
                    for ln in LYR:                                    # lyrics BEFORE the look (the band leader 2026-11-29): they go through the grade, analog chroma, flashes, edge line, grain
                        if ln["t0"] <= t < ln["t1"]:
                            al = lyric_alpha(ln, t)
                            if al is not None:
                                jx, jy = int(round(math.sin(f * 1.7) * 1.2)), int(round(math.cos(f * 2.3) * 1.0))
                                al = torch.roll(al, (jy, jx), (0, 1))
                                x = x * (1 - 0.85 * (LK.gblur(al[None], 7.0) * 1.6).clamp(0, 1))   # soft dark edge of a burned-in subtitle (a flash now blooms it)
                                x = x + al[None] * (0.80 + 0.04 * math.sin(f * 0.9)) * warm * (1 - x)
                    sec_f = sec
                    if LOOK13:                                        # look 13b: purple tamer, follows the purple within the shot
                        xs_ = F.interpolate(x[None], size=(240, 320), mode="area")[0]   # measured on a small copy (cheap)
                        ps = LK.purple_share(LK.grade(xs_, gcam, pal, dict(sec, purple_k=0)))
                        pk_s = ps if pk_s is None else 0.7 * pk_s + 0.3 * ps            # smoothed over ~0.2 s: no flicker
                        sec_f = dict(sec, purple_k=min(max((pk_s - 0.15) / 0.40, 0.0), 1.0))
                    x = LK.grade(x, gcam, pal, sec_f)
                    # analog colour: chroma is soft (no hard-edged hue patches) and fades in the highlights
                    Y = LK.luma(x); Cc = LK.gblur(x - Y, 8.0 if lcam == "phone1" else 5.0)
                    Cc = Cc * LK.ss(0.06, 0.30 if lcam in ("gopro1", "phone1") else 0.18, Y)   # no colour in the deep shadows (lifted noise)
                    x = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
                    # one cast rule for every camera (QA round 5): green/yellow-green goes almost neutral everywhere; blue-violet
                    # only in the darker half (the bright rose/gold remap of the stage light stays)
                    hh, ss_, vv = LK.rgb2hsv(x)
                    if LOOK13:                                        # look 13: no blue/violet cast rule; greens -40 %
                        kk = 1 - 0.40 * LK.band(hh, 80, 160, 20)
                    else:
                        Yg = LK.luma(x)[0]
                        kk = 1 - 0.85 * torch.maximum(LK.band(hh, 80, 200, 25), LK.band(hh, 200, 290, 20) * (1 - LK.ss(0.30, 0.45, Yg)))
                    Y = LK.luma(x); x = (Y + (x - Y) * kk[None]).clamp(0, 1)
                    fl = flash.get(f, 0.0)
                    if "whiteout" in sp:
                        fl = max(fl, 0.75 + 0.25 * u)
                    if "haze" in sp:                                  # white haze: a warm bloom from the lights, no flat lift
                        veil = LK.gblur(LK.luma(x), 60)
                        x = (0.6 * x + 0.4 * LK.gblur(x, 5)) * 1.1 + (0.36 - 0.13 * u) * veil * 1.6 * warm
                    if fl:      # film overexposure: the light gains, loses colour, and BLOOMS into the dark around it (halation),
                        Y = LK.luma(x); x = Y + (x - Y) * (1 - 0.8 * fl)       # so blacks near light lift and far blacks stay black
                        g = (x * (1 + 3.5 * fl)).clamp(0, 3)
                        b1 = LK.gblur(g, 22); b2 = LK.gblur(F.avg_pool2d(g[None], 4)[0], 20)
                        b2 = F.interpolate(b2[None], size=g.shape[1:], mode="bilinear", align_corners=False)[0]
                        x = g + fl * (0.8 * b1 + 1.1 * b2) * warm
                        x = (1 - torch.exp(-x * 1.3)) / (1 - math.exp(-1.3 * 2.2))
                    x = edge_line(x, f, t)                            # the 1992 tape's hot left edge (before the fades)
                    if "fade_in" in sp:
                        x = x * min(1.0, t / 2.62) ** 1.6
                    if "fade_out" in sp:
                        x = x * (1 - min(1.0, max(0.0, (t - 236.03) / (239.10 - 236.03)))) ** 1.6
                    if t < TITLE_HOLD + TITLE_FADE:
                        al = (1.0 if t < TITLE_HOLD else 1 - (t - TITLE_HOLD) / TITLE_FADE) * min(1.0, t / 1.2)
                        x = x + ttl[None] * al * 0.78 * warm * (1 - x)
                    # grain per shot, as in the official video (measured, setup/ref_grain_shots.py): most shots carry a light,
                    # even grain; the stage seen from the back of the room (a long lens far away) is 2-4x grainier; the
                    # white-outs have almost none (clipped)
                    g_amt = 0.055 if s.get("subject") in ("WIDE_FROM_CROWD", "CROWD") else 0.016
                    if fl > 0.5 or "whiteout" in sp:
                        g_amt *= 0.4
                    g_amt *= GRAIN_CAM.get(lcam, 1.0) * float(os.environ.get("CREEP_GRAIN", "1"))   # CREEP_GRAIN=0: measure native noise
                    x = LK.grain(x.clamp(0, 1), f, amt=g_amt)
                frame = torch.zeros(3, OH, OW, device=dev)
                frame[:, :, (OW - PW) // 2:(OW + PW) // 2] = x.clamp(0, 1)
                last_out = STX.rgb_to_nv12(frame)
                wr.write(last_out)
            got = k + 1
            if got < n:                                               # source ran out: hold the last frame
                for _ in range(n - got):
                    wr.write(STX.rgb_to_nv12(frame))
                print(f"  shot {s['i']} {cam}: {n - got} frames held (source ended)", flush=True)
            done += n
            if s["i"] % 10 == 0:
                print(f"  shot {s['i']}/{len(shots)}  {done} frames  {done / (time.time() - t_start):.1f} fps", flush=True)
    wr.close()
    flac = r"$VIBECUT_ARCHIVE\Audio\15-Creep.flac"
    vdur = done / FPS
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", f"{f_lo / FPS:.4f}", "-t", f"{vdur:.4f}", "-i", flac,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"afade=t=out:st={max(0, vdur - 3.0):.3f}:d=3.0:curve=qsin" if a.t1 is None else "anull",
                    "-c:a", "aac", "-b:a", "320k", "-aspect", "16:9", "-shortest", a.out], check=True)
    os.remove(tmp)
    json.dump({"song_num": "15", "title": "Creep", "look": "creep 4:3 analog", "fps": FPS, "frames": done,
               "shots": [{"index": s["i"], "render_time_start": s["start"], "render_time_end": s["end"], "source": s["camera"],
                          "subject": s.get("subject"), "framing": s.get("framing"), "special": s.get("special")} for s in shots]},
              open(a.out + ".json", "w", encoding="utf-8"), indent=1)
    print(f"{done} frames in {time.time() - t_start:.0f} s ({done / (time.time() - t_start):.1f} fps) -> {a.out}")


if __name__ == "__main__":
    main()
