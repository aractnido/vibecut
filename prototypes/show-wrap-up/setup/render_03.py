"""03 Just Like Heaven: rendered straight from the 4K sources from the director's shot plan (the way song 15 was), as an
"old 80s video": no colour grade (it removed contrast), every shot framed on a player, hard cuts on the music,
~16 new frames/s, a held-camera drift, VHS texture, rare dust, 4:3 that opens to 16:9 on the release, fade out before
the talking. All on the GPU: NVDEC -> RGB on CUDA -> crop with constant log zoom + drift -> flash (film overexposure) ->
VHS (chroma bleed + shift, edge ringing, tape noise, head-switch band, rare dropout) -> dust -> title -> fades ->
pillarbox -> AV1 NVENC; audio = the published mix with the same fade.
Plan: _derived/check/director/03-plan.json (song-15 format + per-shot "aspect": "4:3" | "16:9").
Usage: python render_03.py [--plan p.json] [--out f.mp4] [--t0 S --t1 S] [--new-fps 16] [--vhs 1.0]"""
import argparse, glob, json, math, os, subprocess, sys, time
import numpy as np, torch, torch.nn.functional as F
sys.path[:0] = [r"$VIBECUT_REPO\scripts"]
import stage_text as STX
import ref_look as LK
import ref_look_render as RL
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"; ROOT = r"$VIBECUT_SHOW_ROOT"
ap = argparse.ArgumentParser()
ap.add_argument("--plan", default=ROOT + r"\_derived\check\director\03-plan.json")
ap.add_argument("--out", default=ROOT + r"\_derived\ReviewCine-nolyrics\03-Just Like Heaven.cut4.mp4")
ap.add_argument("--t0", type=float, default=0.0); ap.add_argument("--t1", type=float, default=None)
ap.add_argument("--new-fps", type=float, default=16.0); ap.add_argument("--vhs", type=float, default=1.0)
ap.add_argument("--no-lens", action="store_true", help="GoPro2 without the lens correction (comparison)")
ap.add_argument("--all-wide", action="store_true", help="every shot 16:9 (rects widened around their centre)")
ap.add_argument("--lyrics", action="store_true", help="burn the lyric layer ('Her Colour', metadata/specs/03.md) BEFORE the tape pass")
a = ap.parse_args()
FPS, OW, OH = 30, 2560, 1440
RL.FPS = FPS
CAMS = {"GoPro1": (ROOT + r"\_derived\media\GoPro1\03-Just Like Heaven.mp4", 0.0),
        "GoPro2": (ROOT + r"\_derived\media\GoPro2\03-Just Like Heaven.mp4", 0.3)}      # file time = song time - offset
AUDIO = glob.glob(r"$VIBECUT_ARCHIVE\Audio\03-*.flac")[0]
plan = json.load(open(a.plan, encoding="utf-8")); shots = plan["shots"]
FADE_OUT = plan.get("fade_out", [208.0, 210.3]); FADE_IN = float(plan.get("fade_in_s", 1.2))
t_end = min(a.t1 or 1e9, FADE_OUT[1] + 0.2, shots[-1]["end"])
warm = torch.tensor([1.0, 0.96, 0.90], device=dev).view(3, 1, 1)


def hblur(x, k):
    """Horizontal box blur x2 (~triangle), k odd."""
    c = x.shape[0]; w = torch.ones(c, 1, 1, k, device=dev) / k
    y = F.conv2d(F.pad(x[None], (k // 2, k // 2, 0, 0), mode="replicate"), w, groups=c)
    return F.conv2d(F.pad(y, (k // 2, k // 2, 0, 0), mode="replicate"), w, groups=c)[0]


def vhs(x, f, amt):
    """Tape, not grade: luma keeps its levels (contrast untouched). Chroma is low-bandwidth (bleeds sideways, sits a few
    px right), luma gets the deck's edge enhancement (a little ringing), a fine line-structured noise, the head-switch
    band at the bottom, and once in a while a short white dropout streak."""
    if amt <= 0:
        return x
    _, H, W = x.shape; g = torch.Generator(device=dev).manual_seed(77003 + int(f))
    Y = LK.luma(x); C = x - Y
    C = torch.roll(hblur(C, 21), int(round(4 * amt)), 2) * (1 + 0.06 * amt)          # chroma bleed + delay
    Ys = hblur(Y, 5); Y = Ys + 0.55 * amt * (Ys - hblur(Ys, 13))                      # soft luma + edge ringing
    n = torch.randn(1, H, W // 6, generator=g, device=dev)
    n = F.interpolate(n[None], size=(H, W), mode="bilinear", align_corners=False)[0]  # noise stretched along the line
    Y = Y + 0.011 * amt * n * (1 - 0.5 * LK.ss(0.6, 0.95, Y))
    cn = F.interpolate(torch.randn(1, 3, H // 2, W // 24, generator=g, device=dev), size=(H, W), mode="bilinear", align_corners=False)[0]
    x = (Y + C + 0.006 * amt * (cn - cn.mean(0, keepdim=True))).clamp(0, 1)
    hb = 14                                                                           # head-switch band
    sh = int(torch.randint(8, 40, (1,), generator=g, device=dev))
    x[:, H - hb:] = torch.roll(x[:, H - hb:], sh, 2) * 0.85 + 0.06 * torch.rand(1, hb, W, generator=g, device=dev)
    r = np.random.default_rng(9100 + int(f))
    if r.random() < 0.02 * amt:                                                       # dropout: a short bright streak
        y0 = int(r.uniform(0.05, 0.9) * H); x0 = int(r.uniform(0, 0.7) * W); L = int(r.uniform(80, 420))
        tail = torch.linspace(1, 0, L, device=dev) ** 0.5
        x[:, y0:y0 + 2, x0:x0 + L] = x[:, y0:y0 + 2, x0:x0 + L] * (1 - 0.8 * tail) + 0.9 * 0.8 * tail
    return x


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


def title_sprite():
    im = Image.new("L", (1920, OH), 0); d = ImageDraw.Draw(im)
    d.text((110, OH - 330), "Just Like Heaven", font=ImageFont.truetype(r"C:\Windows\Fonts\segoescb.ttf", 96), fill=255)
    d.text((118, OH - 195), "1987", font=ImageFont.truetype(r"C:\Windows\Fonts\segoesc.ttf", 52), fill=255)
    g = lambda q: torch.from_numpy(np.asarray(q, dtype=np.float32) / 255).to(dev)[None]
    return g(im), g(im.filter(ImageFilter.GaussianBlur(10)))


TTL, TTL_S = title_sprite()

# GoPro2 lens (the band leader 2026-11-29: "the tripod looks distorted"): the calibration approved in the lens calibrator
# (calib/gopro2_calibrator.log: k1 -0.210, k2 0.140, roll 0.26 deg; same model as vibecut lens_calibrator.build_remap +
# apply_lens_correction_gpu.rotation_grid) applied to the RAW 4K frames, without the old 2150-px crop. One grid_sample per
# output frame: corrected-frame coords -> inverse roll -> radial model -> raw pixel. Plan rects (raw pixels) are mapped
# into corrected coords first, so every shot keeps its subject.
LENS = {"GoPro2": dict(k1=-0.210, k2=0.140, rot=0.26)}


def _lens_fwd(L, W, H, qx, qy):
    """corrected-frame pixel (qx, qy) -> raw pixel (works on numbers or tensors)."""
    cx, cy = W / 2.0, H / 2.0; th = math.radians(-L["rot"])               # M = R(-angle) about the centre; p = M^-1 q
    dx, dy = qx - cx, qy - cy; c_, s_ = math.cos(th), math.sin(th)
    px, py_ = c_ * dx - s_ * dy + cx, s_ * dx + c_ * dy + cy               # inverse of a rotation by -th... (see check)
    nx, ny = (px - cx) / cx, (py_ - cy) / cy; r2 = nx * nx + ny * ny
    f = 1.0 + L["k1"] * r2 + L["k2"] * r2 * r2
    return nx * f * cx + cx, ny * f * cy + cy


def _lens_inv(L, W, H, sx, sy):
    """raw pixel -> corrected-frame pixel (fixed-point inverse of _lens_fwd)."""
    qx, qy = sx, sy
    for _ in range(30):
        fx, fy = _lens_fwd(L, W, H, qx, qy); qx, qy = qx + (sx - fx), qy + (sy - fy)
    return qx, qy


def rect_to_corrected(L, W, H, r):
    cx_, cy_ = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    lx, _ = _lens_inv(L, W, H, r[0], cy_); rx, _ = _lens_inv(L, W, H, r[2], cy_); qcx, qcy = _lens_inv(L, W, H, cx_, cy_)
    w_ = rx - lx; h_ = w_ * (r[3] - r[1]) / (r[2] - r[0])
    return np.array([qcx - w_ / 2, qcy - h_ / 2, qcx + w_ / 2, qcy + h_ / 2])


def crop_lens(L, img, x0, y0, w, h, PW, PH):
    _, H, W = img.shape
    gy, gx = torch.meshgrid(torch.linspace(y0, y0 + h, PH, device=dev), torch.linspace(x0, x0 + w, PW, device=dev), indexing="ij")
    sx, sy = _lens_fwd(L, W, H, gx, gy)
    g = torch.stack([sx / (W - 1) * 2 - 1, sy / (H - 1) * 2 - 1], -1)[None]
    return F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True)[0]


# ---------------- lyrics ("Her Colour", metadata/specs/03.md): her words = lipstick-red neon, his narration = warm
# filament; drawn BEFORE the VHS pass so the tape smears them like the picture (director 2026-11-29). Placed low in the
# picture window (the close-ups put faces in the upper half), her lines right, his left, shared lines centre.
# Times: the lyricist's picks, with verse 2 and the last chorus moved to the vocal stem (the lyric file runs early
# there) and the talk after the song dropped (no sung "just like heaven" at the end; the video fades 208.0-210.3).
FIX_T = {73.29: 75.65, 106.49: 107.49, 107.9: 110.6, 111.16: 114.2, 112.14: 117.6, 113.9: 123.7, 119.3: 127.2,
         131.25: 129.75, 200.88: 198.5, 201.52: 201.6, 203.44: 204.3, 204.98: 206.8, 211.83: 208.7}
DROP_T = {211.95}
TAP_FROM = 170.3
NEON = dict(fill=(232, 40, 60), core=(255, 208, 216), glow=(255, 45, 75), font=r"C:\Windows\Fonts\segoescb.ttf")
FILA = dict(fill=(243, 228, 196), core=(255, 246, 228), glow=(217, 160, 74), font=r"C:\Windows\Fonts\gabriola.ttf")


def load_lines():
    L = json.load(open(ROOT + r"\metadata\lyricist\03.json", encoding="utf-8"))
    # 2026-12-02: the band leader tapped the last 40 s (metadata/taps/03.json, video time = song time); from 170.3 s on the
    # tapped times replace the lyricist/FIX_T times (row = lyricist line). Everything before 170.3 s is unchanged.
    TAPS = {tp["lyricist_line"]: tp["t"] for tp in json.load(open(ROOT + "/metadata/taps/03.json", encoding="utf-8"))["taps"]
            if tp["t"] >= TAP_FROM}
    out = []
    for li, l in enumerate(L):
        if l["t"] in DROP_T and li not in TAPS:
            continue
        t = TAPS.get(li, FIX_T.get(l["t"], l["t"])); words = [w.strip('",.?') for w in l.get("words", [])]
        key = {k.strip('",.?').lower() for k in l.get("key", [])}
        panel = l.get("panel") or "C"
        neon = panel == "R" or "you" in key or panel == "C"
        out.append(dict(t=t, words=words, key=key, panel=panel, style=NEON if neon else FILA))
    out.sort(key=lambda d: d["t"])
    for i, d in enumerate(out):
        nxt = [e["t"] for e in out[i + 1:] if e["panel"] == d["panel"]]
        nxa = [e["t"] for e in out[i + 1:]]
        d["t1"] = min(d["t"] + 3.8, (nxt[0] - 0.05) if nxt else 1e9, (nxa[0] - 0.05) if nxa else 1e9, FADE_OUT[1])
    return out


LINES = load_lines() if a.lyrics else []
_SPR = {}


def sprite(i, PW, PH):
    """One line as (fill, glow, core, shadow) masks + colours, cropped, with its paste position in the window."""
    if (i, PW) in _SPR:
        return _SPR[(i, PW)]
    d = LINES[i]; st = d["style"]; big, small = int(PH * 0.11), int(PH * 0.068)
    if st is FILA:
        big, small = int(big * 1.12), int(small * 1.12)                  # Gabriola runs small
    for _ in range(6):                                                   # fit: a long line shrinks, never leaves the window
        fb, fs = ImageFont.truetype(st["font"], big), ImageFont.truetype(st["font"], small)
        parts = [(w, fb if w.lower() in d["key"] else fs) for w in d["words"]]
        bb = [f.getbbox(w) for w, f in parts]                             # ink boxes: script swashes reach past the origin
        gap = int(small * 0.45); wid = sum(b[2] - b[0] for b in bb) + gap * (len(parts) - 1)
        if wid <= 0.88 * PW:
            break
        big, small = int(big * 0.88), int(small * 0.88)
    pad = 60; Wd, Hd = wid + 2 * pad, int(big * 1.4) + 2 * pad
    m = Image.new("L", (Wd, Hd), 0); dr = ImageDraw.Draw(m); x = pad; base = pad + fb.getmetrics()[0]
    for (w, f), b in zip(parts, bb):                                      # shared baseline, ink-to-ink spacing
        dr.text((x - b[0], base - f.getmetrics()[0]), w, font=f, fill=255); x += (b[2] - b[0]) + gap
    T = lambda q: torch.from_numpy(np.asarray(q, dtype=np.float32) / 255).to(dev)[None]
    fill = T(m); glow = T(m.filter(ImageFilter.GaussianBlur(14))) * 1.6 + T(m.filter(ImageFilter.GaussianBlur(38))) * 0.9
    core = T(m.filter(ImageFilter.MinFilter(max(3, (big // 28) | 1))).filter(ImageFilter.GaussianBlur(1)))
    shadow = T(m.filter(ImageFilter.GaussianBlur(8)))
    cx = ({"L": 0.30, "R": 0.70, "C": 0.50}[d["panel"]] if wid < 0.40 * PW else 0.5) * PW   # a wide line sits centre
    X = int(min(max(cx - Wd / 2, 10 - pad), PW - Wd + pad - 10)); Y = int(PH * 0.86 - Hd + pad * 0.6)
    col = lambda c: torch.tensor(c, device=dev, dtype=torch.float32).view(3, 1, 1) / 255
    _SPR[(i, PW)] = (fill, glow.clamp(0, 1.4), core, shadow, X, Y, col(st["fill"]), col(st["glow"]), col(st["core"]), st is NEON)
    return _SPR[(i, PW)]


def lyrics(x, t, PW, PH):
    for i, d in enumerate(LINES):
        if not (d["t"] - 0.1 <= t < d["t1"]):
            continue
        al = min(1.0, (t - d["t"] + 0.1) / 0.3) * min(1.0, max(0.0, (d["t1"] - t) / 0.4))   # gone before the next line
        if al <= 0:
            continue
        fill, glow, core, shadow, X, Y, cf, cg, cc, neon = sprite(i, PW, PH)
        dy = int(round((1 - min(1.0, (t - d["t"] + 0.1) / 0.3)) * PH * 0.012))  # rises into place
        _, h, w = fill.shape; y0, x0 = Y + dy, X
        ys, xs = max(0, y0), max(0, x0); ye, xe = min(PH, y0 + h), min(PW, x0 + w)
        if ye <= ys or xe <= xs:
            continue
        sl = (slice(None), slice(ys - y0, ye - y0), slice(xs - x0, xe - x0)); R = x[:, ys:ye, xs:xe]
        flick = 1.0 if not neon else 0.92 + 0.08 * math.sin(t * 23.0 + i)    # a tube hums
        R = R * (1 - 0.78 * al * shadow[sl])
        R = R + al * flick * (1.0 if neon else 0.7) * glow[sl] * cg * (1 - R)
        R = R * (1 - al * fill[sl]) + al * fill[sl] * cf
        R = R * (1 - al * core[sl] * (0.9 if neon else 0.5)) + al * core[sl] * (0.9 if neon else 0.5) * cc
        x[:, ys:ye, xs:xe] = R.clamp(0, 1)
    return x
if a.lyrics and "nolyrics" in a.out:
    a.out = a.out.replace("ReviewCine-nolyrics", "ReviewCine").replace(".mp4", ".lyrics.mp4")
tmp = a.out + ".video.mkv"; os.makedirs(os.path.dirname(a.out), exist_ok=True)
wr = STX.NV12Writer(tmp, OW, OH, FPS, codec="av1_nvenc", cq="26")
rng = np.random.default_rng(303); t_start = time.time(); done = 0
# ONE operator for the whole song: the same slow sway runs through every cut (a calm shot never cuts into a shaking one),
# and its size follows the music (bar intensity of the dynamics map, smoothed over ~4 bars): 0.25 % .. 0.6 % of the frame.
ph = rng.uniform(0, 6.28, 6); fr_ = np.array([0.31, 0.47, 0.27, 0.41, 0.19, 0.0])
_D = json.load(open(ROOT + "/metadata/dynamics/03.json", encoding="utf-8"))
_bt = np.array(_D["bars"], float); _bi = np.array(_D["bar_intensity"], float)
_bi = np.convolve(np.pad(_bi, 4, mode="edge"), np.ones(9) / 9, mode="valid")
def amp_at(t): return 0.0025 + 0.0035 * float(np.interp(t, _bt, _bi))
f_lo = int(round(a.t0 * FPS)); f_hi = int(round(t_end * FPS))
for s in shots:
    fa, fb = max(int(round(s["start"] * FPS)), f_lo), min(int(round(s["end"] * FPS)), f_hi)
    if fb <= fa:
        continue
    n = fb - fa; path, off = CAMS[s["camera"]]; W, H, full = RL.probe(path)
    wide = a.all_wide or s.get("aspect", "4:3") == "16:9"; PW, PH = (OW, OH) if wide else (1920, 1440)
    r0, r1 = np.array(s["rect_start_px"], float), np.array(s["rect_end_px"], float)
    LZ = LENS.get(s["camera"]) if not a.no_lens else None
    if LZ and s.get("rect_space") != "corrected":                                  # zoom-picker picks are already corrected
        r0, r1 = rect_to_corrected(LZ, W, H, r0), rect_to_corrected(LZ, W, H, r1)
    if a.all_wide and s.get("aspect", "4:3") != "16:9":                              # 4:3 rect -> 16:9, same height
        def widen(r):
            cx, h_ = (r[0] + r[2]) / 2, r[3] - r[1]; w_ = min(h_ * 16 / 9, W); h_ = w_ * 9 / 16; cy = (r[1] + r[3]) / 2
            x0_ = min(max(cx - w_ / 2, 0), W - w_); y0_ = min(max(cy - h_ / 2, 0), H - h_)
            return np.array([x0_, y0_, x0_ + w_, y0_ + h_])
        r0, r1 = widen(r0), widen(r1)
    dur = max(1e-6, s["end"] - s["start"])
    flash = {int(round(s["start"] * FPS)) + i: v for i, v in enumerate([1.0, 0.6, 0.3][:int(s.get("flash_frames") or 0)])}
    sp = s.get("special") or []
    rd = RL.Reader(path, s["start"] + (fa - round(s["start"] * FPS)) / FPS - off, n, W, H)
    last_out, k, frame = None, -1, None
    k0 = fa - int(round(s["start"] * FPS))
    for k, nv in enumerate(rd):
        f = fa + k; t = f / FPS; kk = k + k0
        held = kk != math.ceil(math.floor(kk * a.new_fps / FPS) * FPS / a.new_fps)
        fading = t < FADE_IN or t >= FADE_OUT[0]
        if last_out is not None and held and not flash.get(f) and not flash.get(f - 1) and not fading:
            wr.write(last_out); continue
        img = STX.nv12_to_rgb(nv, W, H, full)
        u = min(1.0, max(0.0, (t - s["start"]) / dur))
        w0, w1 = r0[2] - r0[0], r1[2] - r1[0]
        w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u)
        e = u * u * (3 - 2 * u)                                                       # eased travel of the centre
        cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e
        cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
        amp = amp_at(t)
        cx += w * amp * (math.sin(ph[0] + 6.28 * fr_[0] * t) + 0.5 * math.sin(ph[1] + 6.28 * fr_[1] * 2.3 * t))
        cy += w * amp * 0.8 * (math.sin(ph[2] + 6.28 * fr_[2] * t) + 0.5 * math.sin(ph[3] + 6.28 * fr_[3] * 1.9 * t))
        w *= 1 + 0.004 * math.sin(ph[4] + 6.28 * fr_[4] * t)                          # breathing
        h = w * PH / PW
        x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
        x = crop_lens(LZ, img, x0, y0, w, h, PW, PH) if LZ else RL.crop(img, x0, y0, w, h, PW, PH)
        fl = flash.get(f, 0.0)
        if fl:                                                                        # film overexposure, as in song 15
            Y = LK.luma(x); x = Y + (x - Y) * (1 - 0.8 * fl)
            g = (x * (1 + 3.5 * fl)).clamp(0, 3); b1 = LK.gblur(g, 22)
            x = g + fl * 0.9 * b1 * warm; x = (1 - torch.exp(-x * 1.3)) / (1 - math.exp(-1.3 * 2.2))
        if t < 5.4:
            al = min(max((t - 0.7) / 0.6, 0.0), 1.0) * min(max((5.2 - t) / 0.8, 0.0), 1.0)
            if al > 0:
                xt = x[:, :, :1920]                                               # the title keeps its place at the left
                xt = xt * (1 - 0.7 * al * TTL_S); x[:, :, :1920] = xt + al * TTL * (torch.tensor([0.96, 0.93, 0.88], device=dev).view(3, 1, 1) - xt)
        if LINES:
            x = lyrics(x, t, PW, PH)
        x = vhs(x.clamp(0, 1), f, a.vhs)                                              # the title goes through the tape too
        x = dust(x, f)
        if t < FADE_IN:
            x = x * (t / FADE_IN) ** 1.6
        if t >= FADE_OUT[0]:
            x = x * (1 - min(1.0, (t - FADE_OUT[0]) / (FADE_OUT[1] - FADE_OUT[0]))) ** 1.6
        frame = torch.zeros(3, OH, OW, device=dev)
        frame[:, :, (OW - PW) // 2:(OW + PW) // 2] = x.clamp(0, 1)
        last_out = STX.rgb_to_nv12(frame); wr.write(last_out)
    for _ in range(n - (k + 1)):                                                      # source ran out: hold
        wr.write(last_out)
    done += n
    if s["i"] % 10 == 0:
        print(f"  shot {s['i']}/{len(shots)}  {done} frames  {done / (time.time() - t_start):.1f} fps", flush=True)
wr.close()
vdur = done / FPS; a0 = f_lo / FPS
af = f"afade=t=in:st=0:d={max(0.05, FADE_IN - a0):.2f}," if a0 < FADE_IN else ""
af += f"afade=t=out:st={max(0, FADE_OUT[0] - a0):.3f}:d={FADE_OUT[1] - FADE_OUT[0]:.3f}"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", f"{a0:.4f}", "-t", f"{vdur:.4f}", "-i", AUDIO, "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "256k", "-shortest", a.out], check=True)
os.remove(tmp)
print(f"ok {a.out}  {done} frames ({vdur:.2f} s), {len(shots)} shots")
