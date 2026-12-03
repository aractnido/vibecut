"""Creep look (song 15): the colorist's recipe ($VIBECUT_SHOW_ROOT\_derived\check\creep_light\REPORT.md) as a GPU module.
grade(x, cam, pal, sec, seed): x float RGB [3, 1440, 1920] 0..1 on CUDA -> graded frame WITHOUT grain (grain() is applied
last by the renderer, after flashes, fades and titles, so everything sits under the same film grain).
Steps: per-camera normalise (black floor, white-balance gains) -> diffusion + negative mid detail -> section exposure ->
crush/toe/shoulder -> skin key -> ONE continuous hue remap (blue/violet -> rose, cyan -> mint) -> luminance-preserving
split tone -> saturation -> warm halation. Functions copied from _derived/check/creep_light/scripts/palettes.py."""
import math, numpy as np, torch, torch.nn.functional as F
dev = "cuda"
# camera: (black floor, diffusion sigma @1440, linear RGB gains, halation k, saturation pre-gain)
# camera: (black floor, diffusion sigma @1440, linear RGB gains, halation k, saturation gain): MEASURED against the
# Nikon on the same subject at the same moments (metadata/cameras/match_15.json). The crowd camera is GoPro1's original.
CAM = {"nikon": (0.0187, 2.3, (1, 1, 1), 0.35, 1.0),
       "gopro1": (0.0657, 2.0, (0.70, 1.0, 1.20), 0.30, 1.0),       # 2026-11-28 the band leader picked option K (cooler balance)
       # was: "gopro1": (0.0657, 2.0, (0.758, 1.058, 1.058), 0.30, 1.0),
       "gopro2": (0.1436, 1.0, (0.997, 1.531, 1.65), 0.30, 0.55),     # 2026-11-28 GoPro2 only: less softening (its crops are already soft), less colour (green stage light went muddy)
       # was: "gopro2": (0.1436, 1.6, (0.997, 1.531, 1.65), 0.30, 0.78),      # blue gain 2.19 -> 1.65: it turned the verses violet
       "phone1": (0.016, 1.6, (1.11, 1.58, 1.56), 0.30, 0.88),        # colour balance kept, exposure now set per shot
       "crowd": (0.0657, 2.5, (0.80, 1.058, 0.98), 0.30, 0.70)}        # a little toward gold, less saturated
# tone match: the GoPros render the same subject with ~3x the contrast of the Nikon (p90/p10 90 and 76 vs 28): a gamma
# in linear light that keeps 0.08 in place brings them to the Nikon's scale.
GAMMA = {"gopro2": 0.80, "crowd": 0.78}          # gopro1 0.78 dropped 2026-11-28 (option K: it washed GoPro1 out)


def luma(x): return (0.2126 * x[0] + 0.7152 * x[1] + 0.0722 * x[2])[None]
def ss(a, b, x): t = ((x - a) / (b - a)).clamp(0, 1); return t * t * (3 - 2 * t)


def gblur(x, s):
    if s <= 0: return x
    k = int(s * 3) * 2 + 1; t = torch.arange(k, device=dev) - k // 2; g = torch.exp(-t ** 2 / (2 * s * s)); g /= g.sum()
    C = x.shape[0]
    y = F.conv2d(F.pad(x[None], (k // 2, k // 2, 0, 0), mode='reflect'), g.view(1, 1, 1, k).repeat(C, 1, 1, 1), groups=C)
    return F.conv2d(F.pad(y, (0, 0, k // 2, k // 2), mode='reflect'), g.view(1, 1, k, 1).repeat(C, 1, 1, 1), groups=C)[0]


def rgb2hsv(x):
    r, g, b = x; mx, _ = x.max(0); mn, _ = x.min(0); c = mx - mn; cc = c.clamp(min=1e-6)
    h = torch.where(mx == r, ((g - b) / cc) % 6, torch.where(mx == g, (b - r) / cc + 2, (r - g) / cc + 4)) * 60
    h = torch.where(c < 1e-6, torch.zeros_like(h), h)
    return h, c / mx.clamp(min=1e-6), mx


def hsv2rgb(h, s, v):
    h = (h % 360) / 60; c = v * s; xx = c * (1 - (h % 2 - 1).abs()); m = v - c
    z = torch.zeros_like(h); i = h.floor().long() % 6
    rs = [c, xx, z, z, xx, c]; gs = [xx, c, c, xx, z, z]; bs = [z, z, xx, c, c, xx]
    out = []
    for arr in (rs, gs, bs):
        o = torch.zeros_like(h)
        for k in range(6): o = torch.where(i == k, arr[k], o)
        out.append(o + m)
    return torch.stack(out)


def tint(h, s):
    c = hsv2rgb(torch.tensor([float(h)], device=dev), torch.tensor([s], device=dev), torch.tensor([1.0], device=dev)).view(3, 1, 1)
    return c / luma(c).clamp(min=1e-3)


def band(h, a, b, f=20):
    # soft membership of hue h in [a,b] (deg, may wrap), feather f
    d_in = ((h - a) % 360); width = (b - a) % 360
    inside = (d_in <= width).float()
    dist = torch.minimum(((a - h) % 360), ((h - b) % 360))
    return torch.maximum(inside, (1 - dist / f).clamp(0, 1))


def lerp_hue(h, target, w):
    d = ((target - h + 180) % 360) - 180
    return h + d * w


def oklab(x):
    l = torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    M1 = torch.tensor([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]], device=dev)
    M2 = torch.tensor([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]], device=dev)
    lms = torch.einsum('ij,jhw->ihw', M1, l).clamp(min=0) ** (1 / 3)
    return torch.einsum('ij,jhw->ihw', M2, lms)


def grade(x, cam, pal, sec):
    floor, soft, gains, kh, presat = CAM[cam]
    # 0 normalise
    floor = sec.get("floor", floor)                               # per-shot black level when the renderer measured one
    x = ((x - floor) / (1 - floor)).clamp(0, 1)
    lin = torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) * torch.tensor(gains, device=dev).view(3, 1, 1)
    lin = lin * sec.get("gain", 1.0)                              # per-shot exposure match
    if cam in GAMMA:
        g_ = GAMMA[cam]; lin = (0.08 ** (1 - g_)) * lin.clamp(min=0) ** g_
    x = torch.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)
    if presat != 1.0:
        Y0 = luma(x); x = (Y0 + (x - Y0) * presat).clamp(0, 1)
    # 1 softness + negative mid detail
    x = torch.lerp(x, gblur(x, soft), 0.85)
    Y = luma(x); x = (x - 0.25 * (Y - gblur(Y, 12)) * 4 * Y * (1 - Y)).clamp(0, 1)
    # exposure (section)
    x = (x * 2 ** sec['ev']).clamp(0, 1)
    # 2 tone
    Y = luma(x); xx = ((Y - sec['crush']) / (1 - sec['crush'])).clamp(0, 1)
    toe = xx ** 1.15; yy = torch.lerp(toe, xx, ss(0.5, 0.6, xx))
    kn = KNEE.get(cam, 0.85)
    yy = torch.where(yy > kn, kn + (1 - kn) * torch.tanh((yy - kn) / (1 - kn)), yy)
    x = (x * (yy / Y.clamp(min=1e-4))).clamp(0, 1)
    # skin key
    h, s, v = rgb2hsv(x); Y = luma(x)[0]
    skin = band(h, 5, 45, 10) * ss(0.08, 0.12, s) * (1 - ss(0.65, 0.75, s)) * ss(0.12, 0.18, Y)
    prot = 1 - 0.65 * skin
    # 3 hue remap
    wl = ss(0.04, 0.12, Y) * prot * sec['pull']
    hin = torch.tensor(pal['h_in'], device=dev); dd = torch.tensor(pal['h_d'], device=dev); cmul = torch.tensor(pal['c_mul'], device=dev)
    idx = torch.bucketize(h.contiguous(), hin).clamp(1, len(pal['h_in']) - 1)
    x0, x1 = hin[idx - 1], hin[idx]; fr = ((h - x0) / (x1 - x0).clamp(min=1e-6)).clamp(0, 1)
    d = dd[idx - 1] + (dd[idx] - dd[idx - 1]) * fr; cm = cmul[idx - 1] + (cmul[idx] - cmul[idx - 1]) * fr
    h = h + d * wl; s = s * (1 + (cm - 1) * wl)
    x = hsv2rgb(h, s.clamp(0, 1), v)
    # 3b (look 13) light only one camera sees, e.g. GoPro1's magenta side spots under blue light: desaturate that hue
    if sec.get("mag_tame"):
        h2, _, _ = rgb2hsv(x); Y = luma(x); x = (Y + (x - Y) * (1 - sec["mag_tame"] * band(h2, 290, 345, 15))[None]).clamp(0, 1)
    # 3c (look 13b) purple tamer (the band leader 2026-11-28: "that purple-violet is way too aggressive ... variable tuning based
    # on purple"): k = how dominant purple-violet is in THIS shot (measured once per shot by the renderer); purple-violet
    # hues (255-330 deg) rotate back toward blue by up to 25 deg and lose up to 60 % of their saturation, scaled by k.
    if sec.get("purple_k"):
        h3, s3, v3 = rgb2hsv(x); m3 = band(h3, 255, 330, 20) * sec["purple_k"]
        x = hsv2rgb(h3 - 15.0 * m3, (s3 * (1 - 0.38 * m3)).clamp(0, 1), v3)     # gentler (the band leader: 25 deg / 60 % overcorrected to grey)
    # 4 split tone
    Y = luma(x); wh = ss(0.25, 0.55, Y)
    t = tint(pal['lo_h'], pal['lo_s']) * (1 - wh) + tint(pal['hi_h'], pal['hi_s']) * wh
    k = sec['k'] * prot[None] if prot.dim() == 2 else sec['k'] * prot
    x = torch.lerp(x, (Y * t).clamp(0, 1), k)
    Y = luma(x); x = (Y + (x - Y) * sec['sat']).clamp(0, 1)
    if sec.get("lift"):                                           # look 13: milky transfer black (reference p5 = 0.067)
        x = sec["lift"] + (1 - sec["lift"]) * x
    # 5 halation
    Y = luma(x); hi = ((Y - 0.8) / 0.2).clamp(0, 1) * x
    glow = 0.6 * gblur(hi, 10) + 0.4 * gblur(hi, 28)
    x = (x + kh * glow * torch.tensor([1.0, 0.70, 0.35], device=dev).view(3, 1, 1)).clamp(0, 1)
    return x


def grain(x, seed, amt=0.024):
    """Film grain, mono, strongest in the mids, clean in crushed black, a new pattern every frame (seed = frame)."""
    g = torch.Generator(device=dev).manual_seed(int(seed))
    _, H, W = x.shape
    n = F.interpolate(torch.randn(1, 1, int(H / 2.2), int(W / 2.2), generator=g, device=dev), size=(H, W), mode="bicubic", align_corners=False)[0]
    n = gblur(n, 0.6); n = n / n.std()
    Y = luma(x); w = ss(0.0, 0.12, Y) * (1 - 0.3 * ss(0.6, 0.9, Y))
    return (x + amt * w * n).clamp(0, 1)


# section look (REPORT.md table; the loud "whatever" part 168.7-186.7 is graded as loud, measured intensity 0.7-0.96)
SEC = {"intro": dict(ev=0.0, crush=0.025, pull=0.8, k=0.35, sat=0.8, delta=30),
       "verse": dict(ev=0.3, crush=0.03, pull=1.0, k=0.40, sat=0.85, delta=30),
       "chorus": dict(ev=0.5, crush=0.02, pull=1.0, k=0.55, sat=1.0, delta=40),
       "bridge": dict(ev=0.6, crush=0.02, pull=1.0, k=0.70, sat=1.15, delta=20),
       "peak": dict(ev=0.7, crush=0.02, pull=1.0, k=0.75, sat=1.15, delta=15),
       "loud_outro": dict(ev=0.7, crush=0.02, pull=1.0, k=0.65, sat=1.1, delta=25),
       "outro": dict(ev=0.3, crush=0.03, pull=1.0, k=0.45, sat=0.85, delta=30),
       "final": dict(ev=0.3, crush=0.03, pull=1.0, k=0.40, sat=0.6, delta=30),
       "ending": dict(ev=0.1, crush=0.04, pull=1.0, k=1.0, sat=0.45, delta=0, taupe=True)}
KNEE = {"gopro1": 0.80, "crowd": 0.80}        # highlight shoulder starts earlier on GoPro1 (QA: the drum kit clipped to flat shapes)


def palettes(delta):
    """Rose and Gold around a shared centre. delta = separation of the backdrop/low-tint hue (deg); highs separate by delta/4.
    Hue remap is ONE continuous curve (input hue -> output hue) with a low-chroma seam at 190-205 deg (mint | rose),
    so neighbouring hues never tear apart (the band version made posterised islands)."""
    def mk(sgn):
        R = (352 + sgn * delta / 2) % 360          # where blue/violet light lands
        M = (345 + sgn * delta / 4) % 360          # where magenta lands
        pts = [(0, 0), (15, 20), (35, 42), (60, 50), (100, 90), (140, 158), (165, 165), (190, 168), (205, R), (215, R - 4),
               (250, R), (285, R + 3), (315, (M + 315) / 2 if M > 200 else M), (340, M), (360, 360)]
        h_in = [a for a, _ in pts]
        h_d = [(((b - a + 180) % 360) - 180) if i != 8 and i != 9 and i != 10 and i != 11 else ((b - a) % 360) for i, (a, b) in enumerate(pts)]
        c_mul = [1, 1, 1, 0.5, 0.35, 0.35, 0.45, 0.45, 0.10, 0.55, 0.55, 0.55, 0.8, 0.9, 1]
        return dict(lo_h=(5.0 + sgn * delta / 2) % 360, lo_s=0.45, hi_h=36.0 + sgn * delta / 8 * 2 / 2, hi_s=0.70,
                    h_in=h_in, h_d=h_d, c_mul=c_mul, R=R, M=M)
    return mk(-1), mk(+1)


_PAL = {}
def palette(role, sec):
    """role 'rose' (the room) or 'gold' (her view and him); sec = a SEC entry."""
    key = (role, sec["delta"], bool(sec.get("taupe")))
    if key not in _PAL:
        rose, gold = palettes(sec["delta"])
        p = dict(rose if role == "rose" else gold)
        if sec.get("taupe"):                                   # ending: both collapse into a warm taupe near-mono
            p.update(lo_h=27.0, lo_s=0.23, hi_h=27.0, hi_s=0.23)
        _PAL[key] = p
    return _PAL[key]


def purple_share(x):
    """Share of the coloured, lit pixels whose hue is purple-violet (255-330 deg)."""
    h, s, v = rgb2hsv(x); m = (s > 0.25) & (v > 0.15)
    n = int(m.sum())
    return float(((h >= 255) & (h <= 330) & m).sum()) / n if n > 2000 else 0.0
