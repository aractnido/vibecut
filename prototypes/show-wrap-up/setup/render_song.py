"""Any Venue song (generalized from render_04.py, 04 When I Come Around): rendered straight from the 4K sources from the director's shot plan, with what the band director
liked on 03 (no grade, 30 fps, one continuous held-camera sway scaled by the music, rare dust, GoPro2 lens-corrected at 4K,
fade out before any talk) plus the devices for a one-camera song:
  aspect "16:9" | "4:3" (pillarbox) | "9:16" (a vertical single-player slice, 810x1440 centred, "fill": "blur" | "black");
  "panels": [{camera, rect}, ...] = split screen of N vertical panels side by side (2 px dark gaps);
  "freeze": true = the shot's first frame held for its whole length (the stop);
  "stab": "slow_sway_half" = phone window stabilisation (another show's pick); phone files with a display rotation are rotated;
  GoPro1 in two files (the camera split at ~121.8 s).
Usage: python render_04.py [--plan p.json] [--out f.mp4] [--t0 S --t1 S]"""
import argparse, glob, json, math, os, subprocess, sys, time
import numpy as np, torch, torch.nn.functional as F
sys.path[:0] = [r"$VIBECUT_REPO\scripts"]
import stage_text as STX
import ref_look as LK
import ref_look_render as RL
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"; ROOT = "$VIBECUT_SHOW_ROOT"
ap = argparse.ArgumentParser()
ap.add_argument("--song", required=True)
ap.add_argument("--plan", default=None)
ap.add_argument("--out", default=None)
ap.add_argument("--lyrics", default=None, help="lyric events json (napkin or style layer)")
ap.add_argument("--t0", type=float, default=0.0); ap.add_argument("--t1", type=float, default=None)
ap.add_argument("--no-cache", action="store_true")
ap.add_argument("--geo-only", action="store_true", help="write the per-frame geometry file and stop")
a = ap.parse_args()
N_ = a.song
FPS, OW, OH = 30, 2560, 1440
RL.FPS = FPS
CFG = json.load(open(ROOT + rf"\_derived\overnight\cams_{N_}.json", encoding="utf-8"))
CAMS = {k: [tuple(x) for x in v] for k, v in CFG["cams"].items()}           # (file, offset, song from, to)
AUDIO = CFG["audio"]
_SHOW = json.load(open(ROOT + r"\show.json", encoding="utf-8"))
TITLE = os.path.basename(AUDIO)[3:].rsplit(".", 1)[0]; YEAR = str((_SHOW.get("release_years") or {}).get(N_, ""))
a.plan = a.plan or ROOT + rf"\_derived\check\director\{N_}-plan.json"
a.out = a.out or ROOT + (rf"\_derived\ReviewCine\{N_}-{TITLE}.lyrics.mp4" if a.lyrics else rf"\_derived\ReviewCine-nolyrics\{N_}-{TITLE}.mp4")
plan = json.load(open(a.plan, encoding="utf-8")); shots = plan["shots"]
FADE_OUT = plan.get("fade_out") or [shots[-1]["end"] - 2.5, shots[-1]["end"]]; FADE_IN = float(plan.get("fade_in_s", 1.2)); TOF = bool(plan.get("title_over_fade"))   # title stays over a fade-in from black
t_end = min(a.t1 or 1e9, FADE_OUT[1] + 0.1, shots[-1]["end"])
SIZE = {"16:9": (2560, 1440), "4:3": (1920, 1440), "9:16": (810, 1440)}


def cam_file(cam, t):
    for p, off, t0, t1 in CAMS[cam]:
        if t0 <= t < t1:
            return p, off
    return CAMS[cam][-1][:2]


# ---- GoPro2 lens (calib/gopro2_calibrator.log; identical to render_03.py, verified against the approved tool)
LENS = {"GoPro2": dict(k1=-0.210, k2=0.140, rot=0.26)}


def _lens_fwd(L, W, H, qx, qy):
    cx, cy = W / 2.0, H / 2.0; th = math.radians(-L["rot"])
    dx, dy = qx - cx, qy - cy; c_, s_ = math.cos(th), math.sin(th)
    px, py_ = c_ * dx - s_ * dy + cx, s_ * dx + c_ * dy + cy
    nx, ny = (px - cx) / cx, (py_ - cy) / cy; r2 = nx * nx + ny * ny
    f = 1.0 + L["k1"] * r2 + L["k2"] * r2 * r2
    return nx * f * cx + cx, ny * f * cy + cy


def _lens_inv(L, W, H, sx, sy):
    qx, qy = sx, sy
    for _ in range(30):
        fx, fy = _lens_fwd(L, W, H, qx, qy); qx, qy = qx + (sx - fx), qy + (sy - fy)
    return qx, qy


def rect_to_corrected(L, W, H, r):
    cx_, cy_ = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    lx, _ = _lens_inv(L, W, H, r[0], cy_); rx, _ = _lens_inv(L, W, H, r[2], cy_); qcx, qcy = _lens_inv(L, W, H, cx_, cy_)
    w_ = rx - lx; h_ = w_ * (r[3] - r[1]) / (r[2] - r[0])
    return np.array([qcx - w_ / 2, qcy - h_ / 2, qcx + w_ / 2, qcy + h_ / 2])


def crop_any(cam, img, x0, y0, w, h, PW, PH):
    L = LENS.get(cam)
    if not L:
        return RL.crop(img, x0, y0, w, h, PW, PH)
    _, H, W = img.shape
    gy, gx = torch.meshgrid(torch.linspace(y0, y0 + h, PH, device=dev), torch.linspace(x0, x0 + w, PW, device=dev), indexing="ij")
    sx, sy = _lens_fwd(L, W, H, gx, gy)
    g = torch.stack([sx / (W - 1) * 2 - 1, sy / (H - 1) * 2 - 1], -1)[None]
    return F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True)[0]


def dust(x, f):
    r = np.random.default_rng(3000009 + int(f))
    if r.random() > 0.015:
        return x
    _, H, W = x.shape; cx, cy = r.uniform(0.05, 0.95) * W, r.uniform(0.05, 0.95) * H
    rad = r.uniform(1.5, 5.0); e = r.uniform(0.6, 1.0); op = r.uniform(0.35, 0.6); dark = r.random() < 0.7
    x0, x1, y0, y1 = int(max(cx - 12, 0)), int(min(cx + 12, W)), int(max(cy - 12, 0)), int(min(cy + 12, H))
    yy, xx = torch.meshgrid(torch.arange(y0, y1, device=dev).float(), torch.arange(x0, x1, device=dev).float(), indexing="ij")
    m = torch.exp(-(((xx - cx) / rad) ** 2 + ((yy - cy) / (rad * e)) ** 2).sqrt() ** 3) * op
    x[:, y0:y1, x0:x1] = x[:, y0:y1, x0:x1] * (1 - m) + (0.04 if dark else 0.9) * m
    return x


TITLE_STYLE = plan.get("title_style") or {}     # per song: {"font", "year_font", "size", "year_size", "color" [r,g,b] 0-1, "why"}; default = the old look


def title_sprite():
    im = Image.new("L", (OW, OH), 0); d = ImageDraw.Draw(im)
    f1 = TITLE_STYLE.get("font", r"C:\Windows\Fonts\segoeprb.ttf"); f2 = TITLE_STYLE.get("year_font", f1)
    s1, s2 = int(TITLE_STYLE.get("size", 96)), int(TITLE_STYLE.get("year_size", 52))
    px, py_ = TITLE_STYLE.get("pos", (110, OH - 330))
    txt = TITLE.upper() if TITLE_STYLE.get("upper") else TITLE; ol = int(TITLE_STYLE.get("outline", 0))
    kw = dict(fill=0, stroke_width=ol, stroke_fill=255) if ol else dict(fill=255)         # "outline": hollow letters (song 13's 80s title card)
    if TITLE_STYLE.get("center"):                                                        # a title card in the middle of the picture, year under it, optional rules
        F1, F2 = ImageFont.truetype(f1, s1), ImageFont.truetype(f2, s2); b1 = d.textbbox((0, 0), txt, font=F1, stroke_width=ol); b2 = d.textbbox((0, 0), YEAR, font=F2, stroke_width=ol)
        w1, h1, w2 = b1[2] - b1[0], b1[3] - b1[1], b2[2] - b2[0]; y1 = int(OH * 0.40) - h1 // 2; gap = int(s1 * 0.32)
        d.text(((OW - w1) // 2 - b1[0], y1 - b1[1]), txt, font=F1, **kw)
        yb = y1 + h1
        if not TITLE_STYLE.get("no_year"):
            d.text(((OW - w2) // 2 - b2[0], y1 + h1 + gap - b2[1]), YEAR, font=F2, **kw); yb = y1 + h1 + gap + (b2[3] - b2[1])
        if TITLE_STYLE.get("rules"):
            for yy in (y1 - gap, yb + gap):
                d.rectangle([(OW - w1) // 2 - 30, yy - 3, (OW + w1) // 2 + 30, yy + 3], fill=255)
    else:
        d.text((px, py_), txt, font=ImageFont.truetype(f1, s1), **kw)
        if not TITLE_STYLE.get("no_year"):
            d.text((px + 8, py_ + int(s1 * 1.46)), YEAR, font=ImageFont.truetype(f2, s2), **kw)
    g = lambda q: torch.from_numpy(np.asarray(q, dtype=np.float32) / 255).to(dev)[None]
    if TITLE_STYLE.get("box"):                       # (2026-12-02, song 01) the published cine title: text on a dark translucent box
        x0, y0, x1, y1 = im.getbbox(); bx = Image.new("L", (OW, OH), 0); pad = int(s1 * 0.33)
        ImageDraw.Draw(bx).rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], fill=255)
        return g(im), g(bx)
    return g(im), g(im.filter(ImageFilter.GaussianBlur(10)))


TTL_COL = torch.tensor(TITLE_STYLE.get("color", [0.96, 0.93, 0.88]), device=dev).view(3, 1, 1)
TTL, TTL_S = title_sprite()
LYR = None
if a.lyrics:
    sys.path.insert(0, ROOT + r"\setup")
    _ev = json.load(open(a.lyrics, encoding="utf-8"))
    if _ev.get("plane"):
        import plane_lyrics as PLY; LYR = PLY.PlaneLayer(_ev)
    elif _ev.get("style") == "napkin":
        import napkin_layer as NL; LYR = NL.NapkinLayer(_ev["events"])
    else:
        import lyric_styles as LS; LYR = LS.StyleLayer(_ev)
# ONE operator for the whole song (a calm shot never cuts into a shaking one); size follows the bar intensity, smoothed.
rng = np.random.default_rng(400 + int(N_))
ph = rng.uniform(0, 6.28, 6); fr_ = np.array([0.31, 0.47, 0.27, 0.41, 0.19, 0.0])
_D = json.load(open(ROOT + f"/metadata/dynamics/{N_}.json", encoding="utf-8"))
_bt = np.array(_D["bars"], float); _bi = np.array(_D["bar_intensity"], float)
_bi = np.convolve(np.pad(_bi, 4, mode="edge"), np.ones(9) / 9, mode="valid")


SWAY = float(plan.get("sway", 0))   # held-camera sway is a per-song choice (0 = locked off, the default); the plan says why in "sway_why"
SOFTEN = plan.get("soften") or {}   # per song: {camera: T}. A floor on crispness in output pixels (band leader 12-02, song 13: "make nikon a
                                    # little bit less crisp, to match a little bit gopro"): blur is added only where the shot is crisper than T, so
                                    # downscaled wide shots get the most and enlarged tight shots little or none. 0.55 = the camera's native blur (source px).


def sway(t, w, amt=None):
    amt = SWAY if amt is None else float(amt)          # a shot may carry its own "sway" (song 13: only the side camera moves)
    if amt <= 0:
        return 0.0, 0.0, 1.0
    amp = amt * (0.0025 + 0.0035 * float(np.interp(t, _bt, _bi)))
    dx = w * amp * (math.sin(ph[0] + 6.28 * fr_[0] * t) + 0.5 * math.sin(ph[1] + 6.28 * fr_[1] * 2.3 * t))
    dy = w * amp * 0.8 * (math.sin(ph[2] + 6.28 * fr_[2] * t) + 0.5 * math.sin(ph[3] + 6.28 * fr_[3] * 1.9 * t))
    return dx, dy, 1 + 0.004 * math.sin(ph[4] + 6.28 * fr_[4] * t)


def corrected(cam, r, W, H, space=None):
    r = np.array(r, float)
    return rect_to_corrected(LENS[cam], W, H, r) if cam in LENS and space != "corrected" else r


_SR = {}


def sr_up(x, PW, PH):
    """Real-ESRGAN x4plus (spandrel, fp16) on a native-resolution crop, then area-down to the output size (director
    2026-11-29: "real esrgan x4plus looks good" for the 1:08 face-on close-up)."""
    if "m" not in _SR:
        import spandrel
        _SR["m"] = spandrel.ModelLoader().load_from_file(ROOT + r"\_derived\models\RealESRGAN_x4plus.pth").model.to(dev).eval().half()
    with torch.no_grad():
        y = _SR["m"](x[None].half()).float()[0].clamp(0, 1)
    return F.interpolate(y[None], size=(PH, PW), mode="area")[0]


def framed(cam, img, r0, r1, u, t, PW, PH, sr=None, sw=None):
    """The shot's crop at progress u (constant log zoom, eased centre travel) plus the operator's sway.
    sr = a per-stream state dict -> the upscale path for tight shots (director: "those zooms for gopro2 are critical to
    improve, including phone3"): a crop 12 % larger than the window at a FIXED native size for the shot, temporal denoise
    (static camera: pixels that did not change are averaged with the running result, moving pixels stay current),
    Real-ESRGAN x4plus, then the swayed window is taken from the upscaled image (so the denoise sees no sway)."""
    _, H, W = img.shape
    w0, w1 = r0[2] - r0[0], r1[2] - r1[0]
    w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u); e = u * u * (3 - 2 * u)
    cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e
    cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
    dx, dy, br = sway(t, w, sw)
    if sr is not None and w * PH / PW < PH / 1.8:                                 # tight shots only (>= 1.8x); wider ones are sharp enough
                                                                                  # and a 4x pass on a big crop is very slow
        M = 1.12; wm = min(w * M, W, H * PW / PH); hm = wm * PH / PW
        bx0 = min(max(cx - wm / 2, 0), W - wm); by0 = min(max(cy - hm / 2, 0), H - hm)
        if "size" not in sr:                                                      # input capped so x4 ~ the output size:
            k_ = min(1.0, (PH * M / 4) / hm)                                      # a bigger crop is pre-shrunk (speed: the 4x
            sr["size"] = (max(8, round(wm * k_)), max(8, round(hm * k_)))         # pass on full 1.8x crops took 48 min/song)
        nat = crop_any(cam, img, bx0, by0, wm, hm, *sr["size"])
        if "prev" in sr:                                                          # motion-aware temporal denoise
            d = LK.gblur((nat - sr["prev"]).abs().mean(0, keepdim=True), 1.5)
            k = 0.7 * (1 - d / 0.05).clamp(0, 1)
            nat = nat + k * (sr["prev"] - nat)
        sr["prev"] = nat
        big = sr_up_raw(nat)                                                      # x4, not resized
        _, BH, BW = big.shape; sc = BW / wm
        ww, hh = w * br * sc, w * br * PH / PW * sc
        ccx = (cx + dx - bx0) * sc; ccy = (cy + dy - by0) * sc
        xa = min(max(ccx - ww / 2, 0), BW - ww); ya = min(max(ccy - hh / 2, 0), BH - hh)
        return RL.crop(big, xa, ya, ww, hh, PW, PH), (cx, cy, w * PH / PW, None, None, None)
    cx += dx; cy += dy; w *= br
    w = min(w, W, H * PW / PH); h = w * PH / PW
    x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    x = crop_any(cam, img, x0, y0, w, h, PW, PH); T_ = SOFTEN.get(cam)
    if T_:
        sg = math.sqrt(max(0.0, T_ * T_ - (0.55 * PW / w) ** 2))
        x = LK.gblur(x, sg) if sg >= 0.34 else x                                  # below 1/3 px the kernel is a single tap
    return x, (cx, cy, h, x0, y0, w)


def sr_up_raw(x):
    if "m" not in _SR:
        import spandrel
        _SR["m"] = spandrel.ModelLoader().load_from_file(ROOT + r"\_derived\models\RealESRGAN_x4plus.pth").model.to(dev).eval().half()
    with torch.no_grad():
        return _SR["m"](x[None].half()).float()[0].clamp(0, 1)


def blur_fill(cam, img, cx, cy, h):
    """A 16:9 view around the same centre, very soft and dark, behind a vertical slice."""
    _, H, W = img.shape
    h = min(h, H, W * 9 / 16); w = h * 16 / 9
    x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    small = crop_any(cam, img, x0, y0, w, h, 320, 180)
    small = LK.gblur(LK.gblur(small, 6), 6)
    return F.interpolate(small[None], size=(OH, OW), mode="bilinear", align_corners=False)[0] * 0.42


class Src:
    """Frames of one camera from song time t0 on, at the output rate (switches GoPro1's file at the split)."""
    def __init__(self, cam, t0, n):
        self.cam, self.t, self.left, self.rd = cam, t0, n, None
        self.p, self.off = cam_file(cam, t0); self.W, self.H, self.full = RL.probe(self.p)
        self.rot = rotation(self.p)                     # frames are read with -noautorotate: a phone's display rotation is applied here
        self.rd = iter(RL.Reader(self.p, t0 - self.off, n, self.W, self.H))

    def next(self):
        try:
            nv = next(self.rd)
        except StopIteration:
            return None
        img = STX.nv12_to_rgb(nv, self.W, self.H, self.full)
        if self.rot == -90:                              # as render_creep.py (Creep's portrait Phone1-01)
            img = torch.rot90(img, -1, dims=(1, 2))
        elif self.rot == 90:
            img = torch.rot90(img, 1, dims=(1, 2))
        return img


_ROT = {}


def rotation(p):
    """The stream's display rotation (side data), 0 if none (GoPros, Nikon, re-encoded phone clips)."""
    if p not in _ROT:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream_side_data=rotation",
                            "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip()
        try:
            _ROT[p] = int(float(r.splitlines()[0])) if r else 0
        except ValueError:
            _ROT[p] = 0
    return _ROT[p]


def stab_offsets(s, cam, n, t_first):
    """Shot field "stab": "slow_sway_half" = another show's phone stabilisation (vibecut window_stabilize.py, the band leader's
    pick): the crop window follows the picture's sway slower than 0.15 s at HALF strength (removing all of it warps the
    picture "like water"). Returns per-frame (dx, dy) in source px for the shot's n frames, or None."""
    if s.get("stab") != "slow_sway_half":
        return None
    os.environ.setdefault("VIBECUT_SHAKE_CACHE", ROOT + r"\_derived\cache\shake")
    import window_stabilize as WS
    p, off = cam_file(cam, t_first); a0 = t_first - off
    sk = WS.shake(p, a0, a0 + n / FPS)
    c = WS.correction(sk, slow_s=0.15, gain=0.5)
    dx = np.zeros(n); dy = np.zeros(n); m = min(n, len(c["dx"]))
    dx[:m], dy[:m] = c["dx"][:m], c["dy"][:m]
    return dx, dy



def window(W, H, r0, r1, u, t, PW, PH, amt=None, tight_ok=False):
    """The source window framed() shows, without touching pixels: the same numbers (checked against framed() while rendering).
    tight_ok = the shot may take the upscale path (GoPro2, or "sr")."""
    w0, w1 = r0[2] - r0[0], r1[2] - r1[0]
    w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u); e = u * u * (3 - 2 * u)
    cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e
    cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
    dx, dy, br = sway(t, w, amt)
    if tight_ok and w * PH / PW < PH / 1.8:
        wm = min(w * 1.12, W, H * PW / PH); hm = wm * PH / PW
        bx0 = min(max(cx - wm / 2, 0), W - wm); by0 = min(max(cy - hm / 2, 0), H - hm); ww = w * br; hh = ww * PH / PW
        return min(max(cx + dx - ww / 2, bx0), bx0 + wm - ww), min(max(cy + dy - hh / 2, by0), by0 + hm - hh), ww, hh
    cx += dx; cy += dy; w *= br
    w = min(w, W, H * PW / PH); h = w * PH / PW
    return min(max(cx - w / 2, 0), W - w), min(max(cy - h / 2, 0), H - h), w, h


_DIM = {}


def cam_wh(cam, t):
    p_, _ = cam_file(cam, t)
    if p_ not in _DIM:
        W_, H_, _f = RL.probe(p_); _DIM[p_] = (H_, W_) if abs(rotation(p_)) == 90 else (W_, H_)
    return _DIM[p_]


def geo_all(f_lo, f_hi):
    """For every output frame: [[camera, x0, y0, w, h, out_x, out_y, out_w, out_h, shot], ...] (one entry, or one per panel): the
    source window (camera pixels; GoPro2 = its lens-corrected 4K space) and where it sits in the picture. Layers that draw on
    the stage (song 13: the lights under the truss) read this instead of repeating the framing maths."""
    out = []
    for s in shots:
        fa, fb = max(int(round(s["start"] * FPS)), f_lo), min(int(round(s["end"] * FPS)), f_hi)
        if fb <= fa:
            continue
        n = fb - fa; dur = max(1e-6, s["end"] - s["start"]); t_first = fa / FPS; panels = s.get("panels") or []
        PW, PH = SIZE.get(s.get("aspect", "16:9"), SIZE["16:9"]); stab = None if panels else stab_offsets(s, s["camera"], n, t_first)
        for k in range(n):
            t = (fa + k) / FPS; u = min(1.0, max(0.0, (t - s["start"]) / dur))
            if s.get("freeze") and k:
                out.append(out[-1]); continue
            if panels:
                N = len(panels); pw = (OW - 2 * (N - 1)) // N; row = []
                for j, pnl in enumerate(panels):
                    W, H = cam_wh(pnl["camera"], t_first); r = corrected(pnl["camera"], pnl["rect"], W, H, pnl.get("rect_space"))
                    wn = window(W, H, r, r, u, t + 0.37 * j, pw, OH, pnl.get("sway", s.get("sway")), pnl["camera"] == "GoPro2")
                    row.append([pnl["camera"]] + [round(float(v), 2) for v in wn] + [j * (pw + 2), 0, pw, OH, s["i"]])
                out.append(row)
            else:
                W, H = cam_wh(s["camera"], t_first)
                r0 = corrected(s["camera"], s["rect_start_px"], W, H, s.get("rect_space")); r1 = corrected(s["camera"], s["rect_end_px"], W, H, s.get("rect_space"))
                if stab is not None:
                    o = np.array([stab[0][k], stab[1][k], stab[0][k], stab[1][k]]); r0, r1 = r0 + o, r1 + o
                wn = window(W, H, r0, r1, u, t, PW, PH, s.get("sway"), s["camera"] == "GoPro2" or bool(s.get("sr")))
                out.append([[s["camera"]] + [round(float(v), 2) for v in wn] + [(OW - PW) // 2, 0, PW, PH, s["i"]]])
    return out


# ---- cameras matched to the reference camera per stage light (song 13; band leader 12-02: "the lights of the place mess everything ...
# build an index to understand what the lights are showing so you can over or undercompensate"). plan "match": {"file": the numbers of
# tone_lights.py, "strength": 0..1, "outside": share of the colour gains outside the stage region}. The light of a second comes from
# _derived/check/calib/light_states_NN.json (setup/light_index.py); numbers are blended over the second around each second boundary.
MATCH = plan.get("match")
MATCH_CAMS = []
if MATCH:
    _MJ = json.load(open(MATCH["file"], encoding="utf-8")); _MST = float(MATCH.get("strength", 1.0)); _MOUT = float(MATCH.get("outside", 0.35))
    _LSEC = {int(q["t"]): q["dominant"] for q in json.load(open(ROOT + f"/_derived/check/calib/light_states_{N_}.json", encoding="utf-8"))["per_second"]}
    _MP = {}; _MMASK = {}
    for _k, _d in _MJ["match"].items():
        for _c, _q in _d.items():
            _MP[(_k, _c)] = (torch.tensor(_q["gains"], device=dev, dtype=torch.float32), torch.tensor(_q["curve"], device=dev, dtype=torch.float32), float(_q["sat"]))
    MATCH_CAMS = sorted({c for _, c in _MP})
    _LW = torch.tensor([0.2126, 0.7152, 0.0722], device=dev).view(3, 1, 1)


def _match_at(cam, t):
    tt = t - 0.5; i = math.floor(tt); f = tt - i; a_ = _MP.get((_LSEC.get(i), cam)) or _MP[("all", cam)]; b_ = _MP.get((_LSEC.get(i + 1), cam)) or _MP[("all", cam)]
    return a_[0] + f * (b_[0] - a_[0]), a_[1] + f * (b_[1] - a_[1]), a_[2] + f * (b_[2] - a_[2])


def _stage_weight(cam, W, H, win, PW, PH):
    """1 inside the stage region the numbers were measured on, MATCH["outside"] elsewhere (soft edge), over the shot's window."""
    if cam not in _MMASK:
        import cv2
        m = np.zeros((H // 8, W // 8), np.float32); cv2.fillPoly(m, [np.int32(np.array(_MJ["stage_poly"][cam]) / 8)], 1.0)
        _MMASK[cam] = torch.from_numpy(cv2.GaussianBlur(m, (0, 0), 6)).to(dev)[None, None]
    x0, y0, w, h = win; gy, gx = torch.meshgrid(torch.linspace(y0, y0 + h, max(2, PH // 8), device=dev), torch.linspace(x0, x0 + w, max(2, PW // 8), device=dev), indexing="ij")
    g = torch.stack([gx / W * 2 - 1, gy / H * 2 - 1], -1)[None].float()
    m = F.grid_sample(_MMASK[cam], g, mode="bilinear", padding_mode="zeros", align_corners=False)
    return _MOUT + (1 - _MOUT) * F.interpolate(m, size=(PH, PW), mode="bilinear", align_corners=False)[0]


def cam_match(cam, x, t, W, H, win):
    if not MATCH or cam not in MATCH_CAMS:
        return x
    g, lut, sat = _match_at(cam, t); PH, PW = x.shape[1:]
    gw = 1 + _stage_weight(cam, W, H, win, PW, PH) * _MST * (g.view(3, 1, 1) - 1)
    l = torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) * gw
    y = torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=1e-8) ** (1 / 2.4) - 0.055).clamp(0, 1)
    Y = (y * _LW).sum(0, keepdim=True); q = Y.clamp(0, 1) * (len(lut) - 1); i0 = q.floor().long().clamp(max=len(lut) - 2)
    Yn = Y + _MST * (lut[i0] + (lut[i0 + 1] - lut[i0]) * (q - i0) - Y)
    return (Yn + (y - Y) * (Yn / Y.clamp(min=1e-4)) * sat ** _MST).clamp(0, 1)


import hashlib
os.makedirs(os.path.dirname(a.out), exist_ok=True)
CACHE = ROOT + f"/_derived/cache/fragsong/{N_}"; os.makedirs(CACHE, exist_ok=True)
VERSION = "rs-2"   # rs-2: sway per song (rs-1 shots have the sway baked in)
frags = []; t_start = time.time(); done = 0; reused = 0
S0 = float(plan.get("start_at", 0.0))     # per song: the video starts here (e.g. skip talk before the count-in); title and fade-in follow it
f_lo = int(round(max(a.t0, S0) * FPS)); f_hi = int(round(t_end * FPS))
_geo = dict(fps=FPS, first_frame=f_lo, size=[OW, OH], note="frames[i] = output frame first_frame + i: [[camera, x0, y0, w, h, out_x, out_y, out_w, out_h, shot], ...]; source window in camera pixels (GoPro2: lens-corrected 4K space)", frames=geo_all(f_lo, f_hi))
for _gp in (a.out + ".geo.json", ROOT + f"/_derived/check/director/{N_}-geo.json"):
    json.dump(_geo, open(_gp, "w", encoding="utf-8"))
print("geometry:", len(_geo["frames"]), "frames ->", a.out + ".geo.json", flush=True)
if a.geo_only:
    sys.exit(0)
MATCH_SIG = [("match", hashlib.sha1(open(MATCH["file"], "rb").read()).hexdigest()[:12], MATCH.get("strength", 1.0), MATCH.get("outside", 0.35))] if MATCH else []
for s in shots:
    fa, fb = max(int(round(s["start"] * FPS)), f_lo), min(int(round(s["end"] * FPS)), f_hi)
    if fb <= fa:
        continue
    n = fb - fa; dur = max(1e-6, s["end"] - s["start"]); t_first = fa / FPS
    lev = LYR.overlapping(s["start"] - 0.5, s["end"] + 0.5) if LYR else []
    key = json.dumps([VERSION, {k: v for k, v in s.items() if k not in ("why", "i")}, fa, fb, FADE_IN, FADE_OUT, TITLE, YEAR, lev] + ([TITLE_STYLE] if TITLE_STYLE and s["start"] < S0 + 5.4 else []) + ([S0] if S0 and s["start"] < S0 + 5.4 else []) + (["tof"] if TOF and s["start"] < S0 + 5.4 else []) + ([("sway", SWAY)] if SWAY > 0 else []) + ([("soften", sorted(SOFTEN.items()))] if SOFTEN and (s.get("camera") in SOFTEN or any(p_["camera"] in SOFTEN for p_ in (s.get("panels") or []))) else []) + (MATCH_SIG if MATCH and (s.get("camera") in MATCH_CAMS or any(p_["camera"] in MATCH_CAMS for p_ in (s.get("panels") or []))) else []), sort_keys=True, default=str)   # the title only touches the first 5.4 s
    frag = os.path.join(CACHE, hashlib.sha1(key.encode()).hexdigest()[:20] + ".mkv")
    frags.append(frag); done += n
    if os.path.exists(frag) and not a.no_cache:
        reused += 1; continue
    wr = STX.NV12Writer(frag + ".tmp.mkv", OW, OH, FPS, codec="av1_nvenc", cq="26")
    panels = s.get("panels") or []
    if panels:
        N = len(panels); pw = (OW - 2 * (N - 1)) // N
        srcs = {}
        for pnl in panels:
            srcs.setdefault(pnl["camera"], None)
        for cam in srcs:
            srcs[cam] = Src(cam, t_first, n)
    else:
        src = Src(s["camera"], t_first, 1 if s.get("freeze") else n)      # a freeze needs only its first frame
        stab = stab_offsets(s, s["camera"], n, t_first)
    aspect = s.get("aspect", "16:9"); PW, PH = SIZE.get(aspect, SIZE["16:9"])
    last = None
    for k in range(n):
        f = fa + k; t = f / FPS; u = min(1.0, max(0.0, (t - s["start"]) / dur))
        if s.get("freeze") and last is not None:
            wr.write(last); continue
        frame = torch.zeros(3, OH, OW, device=dev)
        if panels:
            imgs = {cam: sr.next() for cam, sr in srcs.items()}
            if any(v is None for v in imgs.values()):
                wr.write(last); continue
            for j, pnl in enumerate(panels):
                img = imgs[pnl["camera"]]; _, H, W = img.shape
                r = corrected(pnl["camera"], pnl["rect"], W, H, pnl.get("rect_space"))
                if k == 0 and j == 0:
                    pst = [({} if pp["camera"] == "GoPro2" else None) for pp in panels]
                x, _ = framed(pnl["camera"], img, r, r, u, t + 0.37 * j, pw, OH, sr=pst[j], sw=pnl.get("sway", s.get("sway")))
                if MATCH:
                    x = cam_match(pnl["camera"], x, t, W, H, window(W, H, r, r, u, t + 0.37 * j, pw, OH, pnl.get("sway", s.get("sway")), pnl["camera"] == "GoPro2"))
                frame[:, :, j * (pw + 2):j * (pw + 2) + pw] = x
        else:
            img = src.next()
            if img is None:
                wr.write(last); continue
            _, H, W = img.shape
            r0 = corrected(s["camera"], s["rect_start_px"], W, H, s.get("rect_space"))
            r1 = corrected(s["camera"], s["rect_end_px"], W, H, s.get("rect_space"))
            if stab is not None:                                          # the window follows the slow sway (half strength)
                o = np.array([stab[0][k], stab[1][k], stab[0][k], stab[1][k]])
                r0, r1 = r0 + o, r1 + o
            if k == 0:
                srst = {} if (s["camera"] == "GoPro2" or s.get("sr")) else None
            x, geo = framed(s["camera"], img, r0, r1, u, t, PW, PH, sr=srst, sw=s.get("sway")); cx, cy, h = geo[:3]
            win_ = window(W, H, r0, r1, u, t, PW, PH, s.get("sway"), srst is not None)
            if geo[3] is not None:                                       # the geometry file must say exactly what was drawn
                assert max(abs(win_[0] - geo[3]), abs(win_[1] - geo[4]), abs(win_[2] - geo[5])) < 1e-3, ("window() differs from framed()", s["i"], k, win_, geo)
            x = cam_match(s["camera"], x, t, W, H, win_)
            if aspect == "9:16" and s.get("fill", "blur") == "blur":
                frame = blur_fill(s["camera"], img, cx, cy, h)
            frame[:, :, (OW - PW) // 2:(OW + PW) // 2] = x
        if TOF and t - S0 < FADE_IN:                                       # per song (band leader 12-01, song 19): the picture fades
            frame = frame * ((t - S0) / FADE_IN) ** 1.6                        # in under the title; the title is there from the start
        if t - S0 < 5.4:
            tt = t - S0; al = min(max((tt - (0.0 if TOF else 0.7)) / (0.25 if TOF else 0.6), 0.0), 1.0) * min(max((5.2 - tt) / 0.8, 0.0), 1.0)
            if al > 0:
                TTL_, TTL_S_ = TTL, TTL_S
                if TITLE_STYLE.get("drift"):                                   # the card drifts in (a little larger) and locks
                    z0, zt = TITLE_STYLE["drift"]; q_ = min(1.0, tt / zt); z_ = 1 + (z0 - 1) * (1 - q_ * q_ * (3 - 2 * q_))
                    if z_ > 1.0005:
                        hh_, ww_ = int(round(OH * z_)), int(round(OW * z_)); y0_, x0_ = (hh_ - OH) // 2, (ww_ - OW) // 2
                        TTL_ = F.interpolate(TTL[None], size=(hh_, ww_), mode="bilinear", align_corners=False)[0][:, y0_:y0_ + OH, x0_:x0_ + OW]
                        TTL_S_ = F.interpolate(TTL_S[None], size=(hh_, ww_), mode="bilinear", align_corners=False)[0][:, y0_:y0_ + OH, x0_:x0_ + OW]
                if TITLE_STYLE.get("box"):
                    bc = TITLE_STYLE["box"]; ba = float(bc[3]); bcol = torch.tensor(bc[:3], device=dev).view(3, 1, 1)
                    frame = frame + al * ba * TTL_S * (bcol - frame)
                else:
                    frame = frame * (1 - 0.7 * al * TTL_S_)
                frame = frame + al * TTL_ * (TTL_COL - frame)
        if LYR is not None:
            if (getattr(LYR, "plane_cams", None) and not panels and aspect != "9:16" and s["camera"] in LYR.plane_cams
                    and geo[3] is not None):                              # lyrics on the calibrated stage plane (yaw/tilt)
                frame = LYR.apply_plane(frame.clamp(0, 1), t, s["camera"], geo[3:], PW, (OW - PW) // 2)
            else:
                frame = LYR.apply(frame.clamp(0, 1), t)
        frame = dust(frame.clamp(0, 1), f)
        if not TOF and t - S0 < FADE_IN:
            frame = frame * ((t - S0) / FADE_IN) ** 1.6
        if t >= FADE_OUT[0]:
            frame = frame * (1 - min(1.0, (t - FADE_OUT[0]) / (FADE_OUT[1] - FADE_OUT[0]))) ** 1.6
        last = STX.rgb_to_nv12(frame.clamp(0, 1)); wr.write(last)
    wr.close(); os.replace(frag + ".tmp.mkv", frag)
    if s["i"] % 10 == 0:
        print(f"  shot {s['i']}/{len(shots)}  {done} frames  {done / (time.time() - t_start):.1f} fps", flush=True)
lst = os.path.join(CACHE, "_concat.txt")
open(lst, "w", encoding="utf-8").write("".join("file '" + p.replace(chr(92), "/") + "'" + chr(10) for p in frags))
tmp = a.out + ".video.mkv"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", tmp], check=True)
vdur = done / FPS; a0 = f_lo / FPS
af = f"afade=t=in:st=0:d={max(0.05, S0 + FADE_IN - a0):.2f}," if a0 < S0 + FADE_IN else ""
af += f"afade=t=out:st={max(0, FADE_OUT[0] - a0):.3f}:d={FADE_OUT[1] - FADE_OUT[0]:.3f}"
AUD_IN, AUD_SS = AUDIO, a0
TAIL = plan.get("tail_without_vocals_from")      # the last hit rings out with the vocal stem removed (someone talks over it)
if TAIL is not None:
    import soundfile as sf
    sd = ROOT + f"/_derived/scratch/stems/{N_}"; tw = a.out + ".tail.wav"; mixw = a.out + ".mix.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", sd + "/drums.flac", "-i", sd + "/bass.flac", "-i", sd + "/other.flac", "-filter_complex",
                    "amix=inputs=3:normalize=0", "-ss", f"{a0:.4f}", "-t", f"{vdur:.4f}", "-ar", "48000", "-ac", "2", tw], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a0:.4f}", "-t", f"{vdur:.4f}", "-i", AUDIO, "-ar", "48000", "-ac", "2", mixw], check=True)
    m, sr_ = sf.read(mixw); s_, _ = sf.read(tw); n_ = min(len(m), len(s_)); m, s_ = m[:n_], s_[:n_]
    tt = a0 + np.arange(n_) / sr_; w_ = np.clip((tt - float(TAIL)) / 0.12, 0, 1)[:, None]
    sf.write(mixw, m * (1 - w_) + s_ * w_, sr_, subtype="PCM_24"); os.remove(tw)
    AUD_IN, AUD_SS = mixw, 0.0
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", f"{AUD_SS:.4f}", "-t", f"{vdur:.4f}", "-i", AUD_IN, "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "256k", "-shortest", a.out], check=True)
os.remove(tmp)
if AUD_IN != AUDIO:
    os.remove(AUD_IN)
print(f"ok {a.out}  {done} frames ({vdur:.2f} s), {len(shots)} shots, {reused} cached shots reused, {time.time() - t_start:.0f} s")
