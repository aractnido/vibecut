"""03 Just Like Heaven: the "dusk lavender" pass on top of the no-lyrics cut (the director 2026-11-29: the official video's
dusk look kept on the real stage light, ~20 new frames/s, a little film noise in random places, not exaggerated).
GPU: NVDEC -> RGB on CUDA -> per frame:
  1. GoPro1 colour toward GoPro2 per stage light (calib_03.json gains normalised to luma = colour only, applied at 50 %,
     exposure untouched), blended across the 20-frame dissolves;
  2. magenta pulled toward violet (-18 deg, -25 % sat inside the magenta band);
  3. saturation x0.80 (the video's median 0.24);
  4. split tone: warm shadows, lavender mids, neutral-warm highlights;
  5. soft highlight knee (no pure whites), black lift 0.06 (the video's p5 ~0.07);
  6. a gentle night turn over the instrumental (150.5-171.3): -0.25 stop, a bit cooler, less saturated;
  7. film grain (light, ~60 % of Creep's close-shot grain; GoPro2 x0.6) + rare dust specks / a hair;
  8. cadence: 2 new frames of every 3 (20 new frames/s), held frames repeat grain and dust like a printed frame.
-> AV1 NVENC, audio copied.
Usage: python look_03.py in.mp4 out.mp4 [--t0 S --t1 S]"""
import argparse, json, math, os, subprocess, sys
import numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import ref_look as LK
dev = "cuda"
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--t0", type=float, default=0.0); ap.add_argument("--t1", type=float, default=None)
ap.add_argument("--cadence-only", action="store_true", help="the director 2026-11-29: no colouring (it removes contrast), only 24 new frames/s")
a = ap.parse_args()
R = r"$VIBECUT_SHOW_ROOT"
W, H, FPS = 2560, 1440, 30.0
SH = json.load(open(R + r"\metadata\shot_overrides\03.json"))["shots"]
CAL = json.load(open(R + r"\metadata\cameras\calib_03.json"))
LS = {int(s["t"]): s["dominant"] for s in json.load(open(R + r"\_derived\check\heaven_ref\light_states_03_GoPro2.json"))["per_second"]}
wl = np.array([0.2126, 0.7152, 0.0722])


def gains(light):
    c = CAL.get(light) or CAL["all"]
    g = np.array(c["GoPro1"]["gains"]); g = g / (wl @ g)
    return torch.tensor(g ** 0.5, device=dev, dtype=torch.float32).view(3, 1, 1)


GAIN = {k: gains(k) for k in CAL if isinstance(CAL[k], dict) and "samples" in CAL[k]}
ONE = torch.ones(3, 1, 1, device=dev)
cuts = [s["start"] for s in SH[1:]]


def g1_weight(t):
    """1 = GoPro1 on screen, 0 = GoPro2, linear across the 20-frame dissolve centred on each cut."""
    def cam(tt):
        for s in SH:
            if s["start"] <= tt < s["end"]:
                return 1.0 if s["source"] == "gopro1" else 0.0
        return 1.0
    for c in cuts:
        if abs(t - c) < 12 / FPS:
            u = (t - c + 12 / FPS) / (24 / FPS)
            return (1 - u) * cam(c - 0.01) + u * cam(c + 0.01)
    return cam(t)


def lin(x): return torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def enc(l): return torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)


def night(t):
    up = LK.ss(150.5, 153.0, torch.tensor(t)).item(); dn = 1 - LK.ss(169.0, 171.3, torch.tensor(t)).item()
    return min(up, dn)


def look(x, t, w1):
    light = LS.get(int(t), "blue")
    g = GAIN.get(light, GAIN["all"])
    if w1 > 0:
        x = enc(lin(x) * (ONE + w1 * (g - ONE)))
    h, s, v = LK.rgb2hsv(x)
    m = LK.band(h, 295, 335, 12) if hasattr(LK, "band") else ((h > 290) & (h < 345)).float()
    m = m[0] if m.dim() == 3 else m
    h = h - 18.0 * m; s = s * (1 - 0.25 * m)
    k = night(t)
    s = (s * 0.88 * (1 - 0.15 * k)).clamp(0, 1)
    x = LK.hsv2rgb(h, s, v)
    Y = LK.luma(x)
    sh = 1 - LK.ss(0.08, 0.30, Y); mid = LK.ss(0.15, 0.40, Y) * (1 - LK.ss(0.55, 0.80, Y)); hi = LK.ss(0.55, 0.85, Y)
    x = x + sh * torch.tensor([0.010, 0.004, -0.006], device=dev).view(3, 1, 1) \
          + mid * torch.tensor([0.006, -0.008, 0.016], device=dev).view(3, 1, 1) \
          + hi * torch.tensor([0.008, 0.004, -0.004], device=dev).view(3, 1, 1)
    x = torch.where(x > 0.75, 0.75 + 0.18 * (1 - torch.exp(-(x - 0.75) / 0.18)), x)
    if k > 0:
        x = x * (1 - 0.16 * k) + k * torch.tensor([-0.004, 0.0, 0.012], device=dev).view(3, 1, 1)
    x = 0.045 + 0.955 * x.clamp(0, 1)
    return x


rng = np.random.default_rng(303)
yy, xx = torch.meshgrid(torch.arange(H, device=dev, dtype=torch.float32), torch.arange(W, device=dev, dtype=torch.float32), indexing="ij")


def dust(x, seed):
    """Rare film dirt: ~1.5 % of new frames get one speck (dark 70 %, bright 30 %), 1 in 8 of those is a thin hair."""
    r = np.random.default_rng(seed)
    if r.random() > 0.015:
        return x
    cx, cy = r.uniform(0.05, 0.95) * W, r.uniform(0.05, 0.95) * H
    dark = r.random() < 0.7; op = r.uniform(0.35, 0.6)
    if r.random() < 0.125:                                   # a hair: a short curved line
        L, ang, bend = r.uniform(40, 110), r.uniform(0, math.pi), r.uniform(-0.02, 0.02)
        tt = torch.linspace(-0.5, 0.5, 64, device=dev) * L
        px = cx + tt * math.cos(ang) - bend * tt ** 2 * math.sin(ang); py = cy + tt * math.sin(ang) + bend * tt ** 2 * math.cos(ang)
        x0, x1, y0, y1 = int(max(cx - L, 0)), int(min(cx + L, W)), int(max(cy - L, 0)), int(min(cy + L, H))
        d = ((xx[y0:y1, x0:x1, None] - px) ** 2 + (yy[y0:y1, x0:x1, None] - py) ** 2).min(-1).values.sqrt()
        m = torch.exp(-(d / 1.1) ** 2) * op; sl = (slice(None), slice(y0, y1), slice(x0, x1))
    else:
        rad = r.uniform(1.5, 5.0); e = r.uniform(0.6, 1.0)
        x0, x1, y0, y1 = int(max(cx - 12, 0)), int(min(cx + 12, W)), int(max(cy - 12, 0)), int(min(cy + 12, H))
        d = (((xx[y0:y1, x0:x1] - cx) / rad) ** 2 + ((yy[y0:y1, x0:x1] - cy) / (rad * e)) ** 2).sqrt()
        m = torch.exp(-d ** 3) * op; sl = (slice(None), slice(y0, y1), slice(x0, x1))
    x = x.clone()
    x[sl] = x[sl] * (1 - m) + (0.04 if dark else 0.9) * m
    return x


import torch.nn.functional as TF
OVS = 1.035                                                  # overscan that hides the frame edge while swaying


def _shot_index(t):
    for i, sh in enumerate(SH):
        if sh["start"] <= t < sh["end"]:
            return i, t - sh["start"]
    return len(SH), 0.0


def handheld(x, t):
    """A held camera: per shot a seeded path of slow sway (0.15-0.6 Hz sines) + small jitter (1.5-3 Hz), x +-0.8 %,
    y +-0.55 %, roll +-0.22 deg; a breath in scale +-0.4 %. Continuous inside a shot, new path after each cut."""
    i, u = _shot_index(t)
    r = np.random.default_rng(7919 * (i + 1))
    def path(amp, n_slow=3, n_fast=2):
        v = sum(amp * r.uniform(0.25, 0.5) * math.sin(2 * math.pi * r.uniform(0.15, 0.6) * u + r.uniform(0, 6.28)) for _ in range(n_slow))
        return v + sum(amp * r.uniform(0.04, 0.09) * math.sin(2 * math.pi * r.uniform(1.5, 3.0) * u + r.uniform(0, 6.28)) for _ in range(n_fast))
    dx, dy = path(0.008), path(0.0055); rot = math.radians(path(0.22)); sc = 1 / (OVS * (1 + path(0.004)))
    c, s_ = math.cos(rot) * sc, math.sin(rot) * sc
    th = torch.tensor([[c, -s_ * H / W, dx * 2], [s_ * W / H, c, dy * 2]], device=dev, dtype=torch.float32)[None]
    g = TF.affine_grid(th, (1, 3, H, W), align_corners=False)
    return TF.grid_sample(x[None], g, mode="bicubic", padding_mode="reflection", align_corners=False)[0]


ss_args = ["-ss", f"{a.t0:.3f}"] + (["-t", f"{a.t1 - a.t0:.3f}"] if a.t1 else [])
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", *ss_args, "-i", a.inp, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
encp = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                         *ss_args, "-i", a.inp, "-map", "0:v", "-map", "1:a", "-c:v", "av1_nvenc", "-preset", "p5", "-cq", "26",
                         "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", a.out], stdin=subprocess.PIPE)
ASP = json.load(open(R + r"\metadata\shot_overrides\03.json")).get("aspect", {})


def pillarbox(x, t):
    """4:3 window (1920x1440, full height, no scaling) placed per framing so no player is cut; black bars outside.
    Drifts move the window with the shot's own ease. Segments switch only on hard cuts (see shot_overrides/03.json)."""
    seg = next((s for s in ASP.get("segments", []) if s[0] <= t < s[1]), None)
    if not seg or seg[2] != "4:3":
        return x
    WX = ASP["window_x"]
    if ins_at(t) is not None:
        ox = WX["insert"]
    else:
        sh = next((s for s in SH if s["start"] <= t < s["end"]), SH[-1])
        a_, b_ = (sh["name"].split(">") + [sh["name"]])[:2]
        u0, u1 = sh["move"].get("ease", [0, 1]); u = (t - sh["start"]) / max(sh["end"] - sh["start"], 1e-3)
        k = min(max((u - u0) / max(u1 - u0, 1e-3), 0.0), 1.0); k = k * k * k * (k * (6 * k - 15) + 10)
        ox = WX.get(a_, 320) + (WX.get(b_, 320) - WX.get(a_, 320)) * k
    ox = int(round(ox)); out = torch.zeros_like(x)
    out[:, :, 320:2240] = x[:, :, ox:ox + 1920]
    return out


n, last, fs = 0, None, W * H * 3
HR = R + "\_derived\check\heaven_ref\\"
INSERTS = [{"t0": 0.0, "t1": 7.81, "path": HR + "insert_drums_bass_g1.mp4", "dec": None},     # the player(s) entering, in focus
           {"t0": 7.81, "t1": 15.60, "path": HR + "insert_guitar_g2.mp4", "dec": None},
           {"t0": 21.92, "t1": 28.12, "path": HR + "insert_keys_g2.mp4", "dec": None}]


def ins_at(t):
    return next((i for i in INSERTS if i["t0"] <= t < i["t1"]), None)


from PIL import Image, ImageDraw, ImageFont, ImageFilter
def _title():
    """Opening title inside the 4:3 window (the pipeline's banner was cut by it): hand scrawl, no box, soft shadow."""
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(r"C:\Windows\Fonts\segoescb.ttf", 92); f2 = ImageFont.truetype(r"C:\Windows\Fonts\segoesc.ttf", 50)
    d.text((320 + 90, H - 300), "Just Like Heaven", font=f1, fill=255); d.text((320 + 96, H - 175), "1987", font=f2, fill=255)
    sh = im.filter(ImageFilter.GaussianBlur(9))
    g = lambda q: torch.from_numpy(np.asarray(q, dtype=np.float32) / 255).to(dev)[None]
    return g(im), g(sh)


TITLE_A, TITLE_S = _title()


def title(x, t):
    k = min(max((t - 0.6) / 0.6, 0.0), 1.0) * min(max((5.2 - t) / 0.8, 0.0), 1.0)
    if k <= 0:
        return x
    x = x * (1 - 0.75 * k * TITLE_S)
    return x + k * TITLE_A * (torch.tensor([0.96, 0.93, 0.88], device=dev).view(3, 1, 1) - x)

while True:
    buf = dec.stdout.read(fs)
    if len(buf) < fs:
        break
    t = a.t0 + n / FPS
    I = ins_at(t)                                           # director: the entering player(s) in focus (4K crop inserts)
    if I is not None:
        if I["dec"] is None:
            I["dec"] = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t - I['t0']:.3f}", "-i", I["path"], "-f", "rawvideo",
                                         "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=fs * 4)
        b2 = I["dec"].stdout.read(fs)
        if len(b2) == fs:
            buf = b2
    hold = (n % 5 == 4) if a.cadence_only else (n % 3 == 2)   # 24 new frames/s (4 of 5) or 20 (2 of 3)
    if a.cadence_only and (not hold or last is None):       # no grade; grain + rare dust only (director: keep them)
        x = torch.frombuffer(bytearray(buf), dtype=torch.uint8).to(dev).view(H, W, 3).permute(2, 0, 1).float() / 255
        w1 = g1_weight(t)
        if any(">" in sh.get("name", "") and sh["start"] <= t < sh["end"] for sh in SH):   # director: option 4 (grain)
            x = LK.grain(x, n, amt=0.010 * (w1 + 0.6 * (1 - w1)))                       # only on the moving shots
        x = dust(x, 1000003 * 3 + n)                         # director: option 3 = dust everywhere
        x = handheld(x, t)                                   # director: "a camera being held" (what made Creep special)
        x = pillarbox(x, t)                                  # director: 4:3 for the 'you' call, 16:9 on the release
        x = title(x, t)
        last = (x.clamp(0, 1) * 255 + 0.5).byte().permute(1, 2, 0).contiguous().cpu().numpy().tobytes()
    elif not hold or last is None:
        x = torch.frombuffer(bytearray(buf), dtype=torch.uint8).to(dev).view(H, W, 3).permute(2, 0, 1).float() / 255
        w1 = g1_weight(t)
        x = look(x, t, w1)
        x = LK.grain(x, n, amt=0.010 * (w1 + 0.6 * (1 - w1)))
        x = dust(x, 1000003 * 3 + n)
        last = (x.clamp(0, 1) * 255 + 0.5).byte().permute(1, 2, 0).contiguous().cpu().numpy().tobytes()
    encp.stdin.write(last)
    n += 1
    if n % 900 == 0:
        print(f"{n} frames ({t:.0f} s)", flush=True)
encp.stdin.close(); encp.wait(); dec.wait()
print("ok", a.out, n, "frames")
