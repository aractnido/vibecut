"""16 Don't Cry, the guitar moment (prototype only; the full video is untouched).
The guitar goes up at ~146.4 (on screen: the Nikon cut 147.03) and comes down at ~153.1-153.6 (GoPro1 shot on screen).
Masks: seg.npz (SAM 2.1 video predictor on the rendered frames, guitar + guitar player).
Modes
  A   "the rose catches fire": a backlight burst behind the guitar, a hot rim on its outline, short flames licking up from
      its upper edges, rose petals shed from the edge that burn into embers. All of it sits BEHIND the player (his mask
      occludes it) and lives while the guitar is up; it dies down with the guitar's angle as he lowers it.
  B   guitar-cam: the picture is re-cut from the 4K source so the guitar stays upright and fixed in the frame while the
      room swings around it; eases in after the cut, eases out as he lowers it (zoom only as much as the source needs).
  AB  both.
Usage: render_proto.py A|B|AB"""
import json, math, os, subprocess, sys, time, importlib.util
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFilter
sys.path[:0] = [r"$VIBECUT_REPO\scripts"]
import stage_text as STX
import ref_look_render as RL
RL.FPS = 30
MODE = sys.argv[1]
R = "$VIBECUT_SHOW_ROOT"; D = R + "/_derived/check/own/16/"; G = D + "gproto/"; dev = "cuda"
W, H, FPS = 2560, 1440, 30; HW, HH = 1280, 720
T0, T1 = 140.0, 160.0; F0, F1 = int(round(T0 * FPS)), int(round(T1 * FPS))
NOLYR = os.environ.get("NOLYR") == "1"                                # the no-lyrics version (12-02: A+B goes into both)
OUT = D + {"A": "guitar_proto.mp4", "B": "guitar_proto_B.mp4", "AB": "guitar_proto_AB.mp4"}[MODE].replace(".mp4", "_nolyrics.mp4" if NOLYR else ".mp4")
BASE = R + "/_derived/ReviewCine-nolyrics/16-Don't Cry.mp4"
LYR_VIDEO = R + "/_derived/ReviewCine/16-Don't Cry.lyrics.mp4"
plan = {s["i"]: s for s in json.load(open(R + "/_derived/check/director/16-plan.json", encoding="utf-8"))["shots"]}
cams = json.load(open(R + "/_derived/overnight/cams_16.json", encoding="utf-8"))["cams"]
_sp = importlib.util.spec_from_file_location("layer_16", R + "/setup/layers/layer_16.py"); _m = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_m)
LYR = _m.Layer("16")


def ss(a, b, x):
    t = np.clip((x - a) / max(b - a, 1e-6), 0, 1); return t * t * (3 - 2 * t)


def gblur(x, s):                       # x [C,h,w]
    if s <= 0: return x
    k = int(s * 3) * 2 + 1; t = torch.arange(k, device=dev) - k // 2; g = torch.exp(-t ** 2 / (2 * s * s)); g /= g.sum(); C = x.shape[0]
    y = F.conv2d(F.pad(x[None], (k // 2, k // 2, 0, 0), mode="reflect"), g.view(1, 1, 1, k).repeat(C, 1, 1, 1), groups=C)
    return F.conv2d(F.pad(y, (0, 0, k // 2, k // 2), mode="reflect"), g.view(1, 1, k, 1).repeat(C, 1, 1, 1), groups=C)[0]


def gsmooth(v, s):
    k = int(s * 3); t = np.arange(-k, k + 1); g = np.exp(-t ** 2 / (2 * s * s)); g /= g.sum()
    return np.convolve(np.pad(v, k, mode="edge"), g, mode="valid")


# ------------------------------------------------------------------ masks and the guitar's pose per frame
Z = np.load(G + "seg.npz")
SH = {}                                  # shot i -> dict(f0, n, masks)
for k, i in (("38", 38), ("39", 39)):
    m = np.unpackbits(Z[f"m{k}"], axis=-1)[..., :HW].astype(bool); SH[i] = dict(f0=int(Z[f"f{k}"]), n=len(m), m=m)


def pose(mg):
    ys, xs = np.nonzero(mg)
    if len(xs) < 50:
        return None
    cx, cy = xs.mean(), ys.mean(); C = np.cov(np.stack([xs - cx, ys - cy])); ev, V = np.linalg.eigh(C); u = V[:, 1]
    if u[1] > 0: u = -u                   # pointing up the neck
    return cx, cy, math.degrees(math.atan2(u[0], -u[1])), math.sqrt(12 * ev[1])


for i, s in SH.items():
    P = [pose(x[0]) for x in s["m"]]
    last = next(p for p in P if p)
    for j in range(len(P)):
        P[j] = P[j] or last; last = P[j]
    P = np.array(P, float)
    s["cx"], s["cy"], s["ang"], s["L"] = (gsmooth(P[:, c], 3.0) for c in range(4))
    s["ang_raw"] = P[:, 2]
    t = (s["f0"] + np.arange(s["n"])) / FPS
    # the effect's life: while the guitar is up (angle from vertical), and from the cut on the Nikon
    up = 1 - ss(20, 36, np.abs(gsmooth(P[:, 2], 2.0)))
    ign = ss(147.03, 147.30, t) if i == 38 else np.ones_like(t)
    s["env"] = up * ign
    s["eB"] = (1 - ss(18, 42, np.abs(s["ang"]))) * (ss(147.03, 147.65, t) if i == 38 else 1.0)
    print(f"shot {i}: angle (deg) med {np.median(P[:, 2]):.1f}; env>0.5 from {t[np.argmax(s['env'] > 0.5)]:.2f} "
          f"to {t[len(t) - 1 - np.argmax(s['env'][::-1] > 0.5)]:.2f}; first t angle>40: "
          f"{(t[np.argmax(np.abs(P[:, 2]) > 40)] if (np.abs(P[:, 2]) > 40).any() else None)}")
json.dump({str(i): dict(t=((s["f0"] + np.arange(s["n"])) / FPS).round(3).tolist(), ang=s["ang_raw"].round(1).tolist(), env=s["env"].round(3).tolist())
           for i, s in SH.items()}, open(G + "pose.json", "w"))


def shot_of(f):
    for i, s in SH.items():
        if s["f0"] <= f < s["f0"] + s["n"]:
            return i, f - s["f0"]
    return None, None


# ------------------------------------------------------------------ B: the guitar-cam geometry (source px)
def src_geo(i):
    s = plan[i]; cam = s["camera"]; p, off = cams[cam][0][0], cams[cam][0][1]
    Wd, Hd, full = RL.probe(p); r = s["rect_start_px"]; w = r[2] - r[0]; h = w * H / W
    cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2; x0 = min(max(cx - w / 2, 0), Wd - w); y0 = min(max(cy - h / 2, 0), Hd - h)
    return dict(p=p, off=off, Wd=Wd, Hd=Hd, full=full, x0=x0, y0=y0, S=w / (W - 1))


GEO = {i: src_geo(i) for i in SH}


def b_affine(i, j):
    """per frame: (T, A) with src = T + A @ (p_out - c_out), and the normal mapping for comparison"""
    s, g = SH[i], GEO[i]; S = g["S"]; c_out = np.array([(W - 1) / 2, (H - 1) / 2])
    c_src = np.array([g["x0"], g["y0"]]) + S * c_out
    e = float(s["eB"][j]); phi = math.radians(float(s["ang"][j])) * e
    gout = np.array([s["cx"][j], s["cy"][j]]) * 2; a_out = np.array([s["cx"][0], s["cy"][0]]) * 2
    if i == 38:                           # anchor where the guitar is once it settles on the cut
        a_out = np.array([s["cx"][:12].mean(), s["cy"][:12].mean()]) * 2
    g_src = np.array([g["x0"], g["y0"]]) + S * gout
    Rm = np.array([[math.cos(phi), -math.sin(phi)], [math.sin(phi), math.cos(phi)]])
    corners = np.array([[-c_out[0], -c_out[1]], [c_out[0], -c_out[1]], [-c_out[0], c_out[1]], [c_out[0], c_out[1]]])

    def T_of(z):
        T1 = g_src + (S / z) * Rm @ (c_out - a_out); return c_src + (T1 - c_src) * e

    def ok(z):
        T = T_of(z); q = T + (S / z) * (corners @ Rm.T)
        return q[:, 0].min() >= 0 and q[:, 1].min() >= 0 and q[:, 0].max() <= g["Wd"] - 1 and q[:, 1].max() <= g["Hd"] - 1
    z = 1.0
    if not ok(z):
        lo, hi = 1.0, 3.0
        for _ in range(30):
            mid = (lo + hi) / 2; lo, hi = (lo, mid) if ok(mid) else (mid, hi)
        z = hi
    return z, e, phi, T_of, Rm, S


def b_tables(i):
    s = SH[i]; zs = np.array([b_affine(i, j)[0] for j in range(s["n"])])
    zsm = np.maximum(gsmooth(zs, 6.0), zs)                                   # never a black corner, a smooth zoom
    return np.maximum(gsmooth(zsm, 3.0), zs)


ZB = {i: b_tables(i) for i in SH} if "B" in MODE else {}
gy, gx = torch.meshgrid(torch.arange(H, device=dev).float(), torch.arange(W, device=dev).float(), indexing="ij")
hy, hx = torch.meshgrid(torch.arange(HH, device=dev).float(), torch.arange(HW, device=dev).float(), indexing="ij")


def b_grid(i, j, X, Y, scale):
    """source px for output px (X, Y) (given at output scale `scale` of 2560)"""
    z = ZB[i][j]; _, e, phi, T_of, Rm, S = b_affine(i, j); T = T_of(z)
    px, py = X * scale - (W - 1) / 2, Y * scale - (H - 1) / 2
    sx = T[0] + (S / z) * (Rm[0, 0] * px + Rm[0, 1] * py); sy = T[1] + (S / z) * (Rm[1, 0] * px + Rm[1, 1] * py)
    return sx, sy


# ------------------------------------------------------------------ A: the fire
torch.manual_seed(16); rng = np.random.default_rng(16)
def noise_tex(h, w, cells, oct=3):
    n = torch.zeros(1, 1, h, w, device=dev); a = 1.0; tot = 0
    for o in range(oct):
        c = cells * 2 ** o; b = torch.rand(1, 1, c, int(c * w / h) + 1, device=dev)
        n += a * F.interpolate(b, size=(h, w), mode="bicubic", align_corners=False); tot += a; a *= 0.5
    return (n / tot)[0, 0]


NZ1 = noise_tex(HH * 3, HW, 30); NZ2 = noise_tex(HH * 3, HW, 18)
ROSE = torch.tensor([0.95, 0.30, 0.38], device=dev).view(3, 1, 1); ORNG = torch.tensor([1.0, 0.48, 0.14], device=dev).view(3, 1, 1)
GOLD = torch.tensor([1.0, 0.86, 0.55], device=dev).view(3, 1, 1); WHT = torch.tensor([1.0, 0.97, 0.9], device=dev).view(3, 1, 1)


def ramp(v):                              # fire colour for 0..1
    v = v.clamp(0, 1)
    c = ROSE + (ORNG - ROSE) * (v / 0.45).clamp(0, 1)
    c = c + (GOLD - c) * ((v - 0.45) / 0.35).clamp(0, 1)
    return c + (WHT - c) * ((v - 0.8) / 0.2).clamp(0, 1)


def scroll(N, v, t):
    o = int(v * t) % (N.shape[0] - HH); return N[N.shape[0] - HH - o:N.shape[0] - o] if o else N[-HH:]


# loudness of the guitar (the "other" stem) drives the flames a little
import soundfile as sf
au, sr = sf.read(R + "/_derived/scratch/stems/16/other.flac", start=int(T0 * 44100) if False else 0, frames=-1)
if au.ndim > 1: au = au.mean(1)
hop = sr // FPS; rms = np.sqrt(np.convolve(au ** 2, np.ones(hop) / hop, mode="same")[::hop])
seg = rms[int(140 * FPS):int(160 * FPS)]; RMS = (rms - np.percentile(seg, 10)) / (np.percentile(seg, 95) - np.percentile(seg, 10) + 1e-9)
RMS = np.clip(gsmooth(np.clip(RMS, 0, 1.3), 1.5), 0, 1.3)


def sprite_petal(ang):
    s = 4; w = 34; im = Image.new("L", (w * s, w * s), 0); d = ImageDraw.Draw(im)
    d.ellipse([w * s / 2 - 9 * s, w * s / 2 - 5 * s, w * s / 2 + 9 * s, w * s / 2 + 5 * s], fill=255)
    d.ellipse([w * s / 2 + 3 * s, w * s / 2 - 6 * s, w * s / 2 + 12 * s, w * s / 2 + 6 * s], fill=0)   # a notch: a petal, not a dot
    im = im.rotate(ang, resample=Image.BICUBIC).resize((w, w), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    return torch.from_numpy(np.asarray(im, np.float32) / 255).to(dev)[None]


PETALS = [sprite_petal(a) for a in range(0, 360, 15)]
yy, xx = np.mgrid[0:25, 0:25]; d2 = (xx - 12) ** 2 + (yy - 12) ** 2
EMBER = torch.from_numpy((np.exp(-d2 / 2.2) + 0.35 * np.exp(-d2 / 18.0)).astype(np.float32)).to(dev)[None]


def add_sprite(acc, al, spr, cx, cy, col, a):
    h, w = spr.shape[1:]; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2)); X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if X1 <= X0 or Y1 <= Y0: return
    sp = spr[:, Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * a
    if al is None:
        acc[:, Y0:Y1, X0:X1] += col * sp
    else:
        acc[:, Y0:Y1, X0:X1] = acc[:, Y0:Y1, X0:X1] * (1 - sp) + col * sp; al[:, Y0:Y1, X0:X1] = al[:, Y0:Y1, X0:X1] * (1 - sp) + sp


class Fire:
    def __init__(self):
        self.parts = []; self.shot = None; self.prev_env = 0

    def frame(self, x, t, f, mg, mp, env):
        """x: picture [3,H,W]; mg, mp: guitar / player masks [1,HH,HW] float in THIS picture's coords; env 0..1"""
        if env <= 0.002 and not self.parts:
            return x
        lo = float(RMS[min(int(round(t * FPS)), len(RMS) - 1)])
        m = gblur(mg, 0.8).clamp(0, 1); mpd = gblur(mp, 1.0).clamp(0, 1)
        vis = (1 - torch.maximum(m, mpd)).clamp(0, 1)                    # what is behind the guitar and the player
        E = torch.zeros(3, HH, HW, device=dev)
        msum = float(mg.sum())
        if env > 0.002 and msum > 50:
            ys, xs = hy[mg[0] > 0.5], hx[mg[0] > 0.5]; cx, cy = float(xs.mean()), float(ys.mean())
            C = torch.cov(torch.stack([xs - cx, ys - cy])); ev, V = torch.linalg.eigh(C); u = V[:, 1]
            if u[1] > 0: u = -u
            L = math.sqrt(12 * float(ev[1])); ux, uy = float(u[0]), float(u[1])
            # 1. the backlight: a hot core behind the guitar's middle, rays fanned upward, slowly turning
            bx, by = cx + ux * L * 0.08, cy + uy * L * 0.08
            dx, dy = hx - bx, hy - by; r = torch.sqrt(dx * dx + dy * dy) + 1e-3; th = torch.atan2(dx, -dy)
            rays = 0.0
            for k_, (fq, sp, ph) in enumerate(((7, 0.21, 0.3), (11, -0.15, 1.9), (17, 0.33, 4.1), (5, 0.09, 2.2))):
                rays = rays + torch.cos(fq * th + sp * t * 6.28 + ph) ** 2 / 4
            up = (0.55 + 0.45 * torch.cos(th)).clamp(0, 1)                    # brighter upward, never a ring over the floor
            flash = 1 + 0.6 * float(np.exp(-max(t - 147.12, 0) / 0.18)) * float(t > 147.03 and t < 148.5)
            core = torch.exp(-(r / (0.34 * L)) ** 1.6)
            streak = torch.exp(-(r / (0.95 * L))) * (rays ** 2) * up
            bl = (0.42 * core + 0.38 * streak) * env * flash * (0.85 + 0.25 * lo)
            E += (GOLD + (ROSE - GOLD) * (r / (0.9 * L)).clamp(0, 1)) * bl
            # 2. the hot rim just outside the outline, and a rose glow around it
            b2 = gblur(mg, 2.2); b8 = gblur(mg, 9.0)
            rim = ((b2 - m) * 3.2).clamp(0, 1); glow = ((b8 - m) * 1.6).clamp(0, 1)
            E += WHT * rim * 0.9 * env + ROSE * glow * 0.55 * env
            # 3. flames lick up from the upper edges
            n1 = scroll(NZ1, 260, t)[None]; n2 = scroll(NZ2, 140, t)[None]
            K = 14; step = 3.2 * (0.85 + 0.35 * lo) * (0.5 + 0.5 * env)
            fl = torch.zeros(1, HH, HW, device=dev)
            for k in range(1, K + 1):
                sx = hx + (n2[0] - 0.5) * 22 * (k / K); sy = hy + k * step
                g = torch.stack([sx / (HW - 1) * 2 - 1, sy / (HH - 1) * 2 - 1], -1)[None]
                mk = F.grid_sample(mg[None], g, mode="bilinear", padding_mode="zeros", align_corners=True)[0]
                tongue = ((n1 * 1.7 - 0.25) - k / K).clamp(0, 0.35) / 0.35
                fl = torch.maximum(fl, mk * tongue * (1 - k / (K + 2)) ** 0.7)
            fl = gblur(fl, 1.0) * (1 - m)
            E += ramp(fl * 1.15) * fl * 1.35 * env
        E = E * vis                                                           # all of it behind the guitar and the player
        E = F.interpolate(E[None], size=(H, W), mode="bilinear", align_corners=False)[0]
        x = 1 - (1 - x) * (1 - E.clamp(0, 1.5) / 1.5 * 0.999).clamp(0, 1) ** 1.0 if False else 1 - (1 - x) * torch.exp(-E * 1.3)
        # 4. petals shed from the outline, burning into embers as they rise
        if env > 0.05 and msum > 50:
            edge = ((F.max_pool2d(mg[None], 5, 1, 2)[0] - mg) * vis)[0]
            idx = torch.nonzero(edge > 0.5)
            nsp = rng.poisson(1.0 * env * (0.7 + 0.6 * lo))
            if len(idx) and nsp:
                pick = idx[torch.randint(len(idx), (nsp,), device=dev)].cpu().numpy() * 2.0
                for (py, px) in pick:
                    side = 1 if px / 2 > cx else -1
                    self.parts.append(dict(x=px, y=py, vx=side * rng.uniform(60, 150), vy=-rng.uniform(90, 190), life=rng.uniform(1.3, 2.2),
                                           age=0.0, a0=rng.uniform(0, 360), w=rng.uniform(-200, 200), ph=rng.uniform(0, 6.28), sz=rng.uniform(1.3, 1.8)))
        if self.parts:
            pa = torch.zeros(3, H, W, device=dev); al = torch.zeros(1, H, W, device=dev); em = torch.zeros(3, H, W, device=dev)
            keep = []
            for p in self.parts:
                dt = 1 / FPS; p["age"] += dt
                if p["age"] > p["life"]: continue
                p["vx"] += math.sin(p["age"] * 5 + p["ph"]) * 90 * dt; p["vy"] -= 25 * dt
                p["x"] += p["vx"] * dt; p["y"] += p["vy"] * dt; keep.append(p)
                k = p["age"] / p["life"]; burn = float(ss(0.25, 0.6, k)); fade = float(1 - ss(0.7, 1.0, k))
                if burn < 1:                                                  # the petal, darkening and catching at its edge
                    spr = PETALS[int(((p["a0"] + p["w"] * p["age"]) % 360) // 15)]
                    if abs(p["sz"] - 1) > 0.05:
                        hh = max(4, int(34 * p["sz"])); spr = F.interpolate(spr[None], size=(hh, hh), mode="bilinear", align_corners=False)[0]
                    col = ROSE * (1 - 0.5 * burn) + ORNG * 0.5 * burn
                    add_sprite(pa, al, spr, p["x"], p["y"], col, (1 - burn) * 0.8 * fade)
                if burn > 0:                                                  # the ember it becomes
                    add_sprite(em, None, EMBER, p["x"], p["y"], ORNG * 0.6 + GOLD * 0.4, burn * fade * (0.8 + 0.4 * math.sin(p["age"] * 23 + p["ph"]) ** 2))
            self.parts = keep
            vb = F.interpolate(vis[None], size=(H, W), mode="bilinear", align_corners=False)[0]
            a2 = al * vb; x = x * (1 - a2) + pa * vb
            x = 1 - (1 - x) * torch.exp(-em * vb * 1.4)
        return x.clamp(0, 1)


# ------------------------------------------------------------------ the run
fire = Fire() if "A" in MODE else None
base = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{T0 - 0.01:.3f}", "-i", BASE, "-frames:v", str(F1 - F0),
                        "-f", "rawvideo", "-pix_fmt", "nv12", "-"], stdout=subprocess.PIPE, bufsize=W * H * 3 // 2 * 4)
srcs = {}
tmp = OUT + ".video.mkv"; wr = STX.NV12Writer(tmp, W, H, FPS, codec="av1_nvenc", cq=24)
fs = W * H * 3 // 2; t_start = time.time()
for f in range(F0, F1):
    t = f / FPS; buf = base.stdout.read(fs)
    x = STX.nv12_to_rgb(torch.frombuffer(bytearray(buf), dtype=torch.uint8).cuda().view(H * 3 // 2, W), W, H, False)
    i, j = shot_of(f)
    mg = mp = None
    if i is not None:
        mg = torch.from_numpy(SH[i]["m"][j, 0].astype(np.float32)).to(dev)[None]; mp = torch.from_numpy(SH[i]["m"][j, 1].astype(np.float32)).to(dev)[None]
        if "B" in MODE:
            g = GEO[i]
            if i not in srcs:
                srcs.clear(); n = SH[i]["n"]
                srcs[i] = iter(RL.Reader(g["p"], SH[i]["f0"] / FPS - g["off"], n, g["Wd"], g["Hd"]))
            img = STX.nv12_to_rgb(next(srcs[i]), g["Wd"], g["Hd"], g["full"])
            sx, sy = b_grid(i, j, gx, gy, 1.0)
            grid = torch.stack([sx / (g["Wd"] - 1) * 2 - 1, sy / (g["Hd"] - 1) * 2 - 1], -1)[None]
            x = F.grid_sample(img[None], grid, mode="bilinear", padding_mode="border", align_corners=True)[0]
            # masks into the new picture: B output px -> source px -> the normal picture's px (1280 scale)
            sx, sy = b_grid(i, j, hx, hy, 2.0)
            nx_, ny_ = (sx - g["x0"]) / g["S"] / 2.0, (sy - g["y0"]) / g["S"] / 2.0
            gm = torch.stack([nx_ / (HW - 1) * 2 - 1, ny_ / (HH - 1) * 2 - 1], -1)[None]
            mg = F.grid_sample(mg[None], gm, mode="bilinear", padding_mode="zeros", align_corners=True)[0]
            mp = F.grid_sample(mp[None], gm, mode="bilinear", padding_mode="zeros", align_corners=True)[0]
    if fire is not None:
        if i != fire.shot:
            fire.parts = []; fire.shot = i                                   # a cut: the embers belong to their picture
        if i is not None:
            x = fire.frame(x, t, f, mg, mp, float(SH[i]["env"][j]))
    if not NOLYR:
        x = LYR.apply(x.clamp(0, 1), t)
    wr.write(STX.rgb_to_nv12(x.clamp(0, 1)))
    if f % 60 == 0:
        print(f"  {t:.2f}  {(f - F0 + 1) / (time.time() - t_start):.1f} fps", flush=True)
wr.close(); base.wait()
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", f"{T0:.3f}", "-t", f"{T1 - T0:.3f}", "-i", LYR_VIDEO, "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", OUT], check=True)
os.remove(tmp)
# 6-frame sheet
TS = [147.25, 148.2, 149.6, 151.3, 152.7, 153.45]
ims = []
for tt in TS:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{tt - T0:.3f}", "-i", OUT, "-frames:v", "1", "-vf", "scale=1280:720", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(720, 1280, 3)); ImageDraw.Draw(im).text((10, 8), f"{tt:.2f}", fill=(255, 255, 0)); ims.append(im)
S = Image.new("RGB", (1280 * 3, 720 * 2))
for k, im in enumerate(ims):
    S.paste(im, ((k % 3) * 1280, (k // 3) * 720))
S.save(OUT[:-4] + ".jpg", quality=90)
print(f"ok {OUT}  {time.time() - t_start:.0f} s")
