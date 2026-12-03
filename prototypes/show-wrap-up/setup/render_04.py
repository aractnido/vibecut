"""04 When I Come Around: rendered straight from the 4K sources from the director's shot plan, with what the band director
liked on 03 (no grade, 30 fps, one continuous held-camera sway scaled by the music, rare dust, GoPro2 lens-corrected at 4K,
fade out before any talk) plus the devices for a one-camera song:
  aspect "16:9" | "4:3" (pillarbox) | "9:16" (a vertical single-player slice, 810x1440 centred, "fill": "blur" | "black");
  "panels": [{camera, rect}, ...] = split screen of N vertical panels side by side (2 px dark gaps);
  "freeze": true = the shot's first frame held for its whole length (the stop);
  GoPro1 in two files (the camera split at ~121.8 s).
Usage: python render_04.py [--plan p.json] [--out f.mp4] [--t0 S --t1 S]"""
import argparse, glob, json, math, os, subprocess, sys, time
import numpy as np, torch, torch.nn.functional as F
sys.path[:0] = [r"$VIBECUT_REPO\scripts"]
import stage_text as STX
import ref_look as LK
import ref_look_render as RL
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"; ROOT = r"$VIBECUT_SHOW_ROOT"
ap = argparse.ArgumentParser()
ap.add_argument("--plan", default=ROOT + r"\_derived\check\director\04-plan.json")
ap.add_argument("--out", default=ROOT + r"\_derived\ReviewCine-nolyrics\04-When I Come Around.cut1.mp4")
ap.add_argument("--t0", type=float, default=0.0); ap.add_argument("--t1", type=float, default=None)
a = ap.parse_args()
FPS, OW, OH = 30, 2560, 1440
RL.FPS = FPS
M = ROOT + r"\_derived\media"
CAMS = {"GoPro1": [(M + r"\GoPro1\04-When I Come Around.mp4", -0.268, 0.0, 121.8),          # (file, offset, song from, to)
                   (M + r"\GoPro1\04-When I Come Around-2.mp4", 121.849, 121.8, 1e9)],      # file time = song time - offset
        "GoPro2": [(M + r"\GoPro2\04-When I Come Around.mp4", 0.0, 0.0, 1e9)]}
AUDIO = glob.glob(r"$VIBECUT_ARCHIVE\Audio\04-*.flac")[0]
TITLE, YEAR = "When I Come Around", "1994"
plan = json.load(open(a.plan, encoding="utf-8")); shots = plan["shots"]
FADE_OUT = plan.get("fade_out") or [shots[-1]["end"] - 2.5, shots[-1]["end"]]; FADE_IN = float(plan.get("fade_in_s", 1.2))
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


def title_sprite():
    im = Image.new("L", (OW, OH), 0); d = ImageDraw.Draw(im)
    d.text((110, OH - 330), TITLE, font=ImageFont.truetype(r"C:\Windows\Fonts\segoeprb.ttf", 96), fill=255)
    d.text((118, OH - 190), YEAR, font=ImageFont.truetype(r"C:\Windows\Fonts\segoeprb.ttf", 52), fill=255)
    g = lambda q: torch.from_numpy(np.asarray(q, dtype=np.float32) / 255).to(dev)[None]
    return g(im), g(im.filter(ImageFilter.GaussianBlur(10)))


TTL, TTL_S = title_sprite()
# ONE operator for the whole song (a calm shot never cuts into a shaking one); size follows the bar intensity, smoothed.
rng = np.random.default_rng(404)
ph = rng.uniform(0, 6.28, 6); fr_ = np.array([0.31, 0.47, 0.27, 0.41, 0.19, 0.0])
_D = json.load(open(ROOT + "/metadata/dynamics/04.json", encoding="utf-8"))
_bt = np.array(_D["bars"], float); _bi = np.array(_D["bar_intensity"], float)
_bi = np.convolve(np.pad(_bi, 4, mode="edge"), np.ones(9) / 9, mode="valid")


def sway(t, w):
    amp = 0.0025 + 0.0035 * float(np.interp(t, _bt, _bi))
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


def framed(cam, img, r0, r1, u, t, PW, PH, sr=None):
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
    dx, dy, br = sway(t, w)
    if sr is not None and w * PH / PW < PH / 1.8:                                 # tight shots only (>= 1.8x); wider ones are sharp enough
                                                                                  # and a 4x pass on a big crop is very slow
        M = 1.12; wm = min(w * M, W, H * PW / PH); hm = wm * PH / PW
        bx0 = min(max(cx - wm / 2, 0), W - wm); by0 = min(max(cy - hm / 2, 0), H - hm)
        if "size" not in sr:
            sr["size"] = (max(8, round(wm)), max(8, round(hm)))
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
        return RL.crop(big, xa, ya, ww, hh, PW, PH), (cx, cy, w * PH / PW)
    cx += dx; cy += dy; w *= br
    w = min(w, W, H * PW / PH); h = w * PH / PW
    x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    return crop_any(cam, img, x0, y0, w, h, PW, PH), (cx, cy, h)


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
        self.rd = iter(RL.Reader(self.p, t0 - self.off, n, self.W, self.H))

    def next(self):
        try:
            nv = next(self.rd)
        except StopIteration:
            return None
        return STX.nv12_to_rgb(nv, self.W, self.H, self.full)


tmp = a.out + ".video.mkv"; os.makedirs(os.path.dirname(a.out), exist_ok=True)
wr = STX.NV12Writer(tmp, OW, OH, FPS, codec="av1_nvenc", cq="26")
t_start = time.time(); done = 0
f_lo = int(round(a.t0 * FPS)); f_hi = int(round(t_end * FPS))
for s in shots:
    fa, fb = max(int(round(s["start"] * FPS)), f_lo), min(int(round(s["end"] * FPS)), f_hi)
    if fb <= fa:
        continue
    n = fb - fa; dur = max(1e-6, s["end"] - s["start"]); t_first = fa / FPS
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
                x, _ = framed(pnl["camera"], img, r, r, u, t + 0.37 * j, pw, OH, sr=pst[j])
                frame[:, :, j * (pw + 2):j * (pw + 2) + pw] = x
        else:
            img = src.next()
            if img is None:
                wr.write(last); continue
            _, H, W = img.shape
            r0 = corrected(s["camera"], s["rect_start_px"], W, H, s.get("rect_space"))
            r1 = corrected(s["camera"], s["rect_end_px"], W, H, s.get("rect_space"))
            if k == 0:
                srst = {} if (s["camera"] == "GoPro2" or s.get("sr")) else None
            x, (cx, cy, h) = framed(s["camera"], img, r0, r1, u, t, PW, PH, sr=srst)
            if aspect == "9:16" and s.get("fill", "blur") == "blur":
                frame = blur_fill(s["camera"], img, cx, cy, h)
            frame[:, :, (OW - PW) // 2:(OW + PW) // 2] = x
        if t < 5.4:
            al = min(max((t - 0.7) / 0.6, 0.0), 1.0) * min(max((5.2 - t) / 0.8, 0.0), 1.0)
            if al > 0:
                frame = frame * (1 - 0.7 * al * TTL_S); frame = frame + al * TTL * (torch.tensor([0.96, 0.93, 0.88], device=dev).view(3, 1, 1) - frame)
        frame = dust(frame.clamp(0, 1), f)
        if t < FADE_IN:
            frame = frame * (t / FADE_IN) ** 1.6
        if t >= FADE_OUT[0]:
            frame = frame * (1 - min(1.0, (t - FADE_OUT[0]) / (FADE_OUT[1] - FADE_OUT[0]))) ** 1.6
        last = STX.rgb_to_nv12(frame.clamp(0, 1)); wr.write(last)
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
