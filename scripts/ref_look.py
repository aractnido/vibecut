"""The analog look recipe for a song rendered in a reference video's style (used by ref_look_render.py), as a GPU module.

grade(x, cam, pal, sec): x float RGB [3, H, W] 0..1 on CUDA -> graded frame WITHOUT grain (grain() is applied last by the
renderer, after flashes, fades and titles, so everything sits under the same film grain).
Steps: per-camera normalise (black floor, white-balance gains, optional contrast gamma) -> diffusion + negative mid detail
-> section exposure -> crush/toe/shoulder -> skin key -> ONE continuous hue remap -> luminance-preserving split tone ->
saturation -> warm halation.

Numbers come from the per-song look.json ("look" block, see examples/look.example.json); configure(cfg) loads them.
  cameras:  {look_id: [black_floor, diffusion_sigma_at_1440, [gain_r, gain_g, gain_b], halation_k, saturation]}
            MEASURE these against the main camera on the same subject at the same moments (match_cameras.py).
  gamma:    {look_id: g}  contrast gamma in linear light that keeps 0.08 in place (cameras with ~3x the main camera's
            contrast); leave a camera out when it washes the picture (a flat source).
  knee:     {look_id: k}  where the highlight shoulder starts (default 0.85; lower = gentler clipping on bright kits).
  sections: {name: {ev, crush, pull, k, sat, delta, [taupe]}}  the song's arc lives here, not in the stage light.
"""
import torch, torch.nn.functional as F
dev = "cuda"
CAM = {"main": (0.02, 2.3, (1, 1, 1), 0.35, 1.0)}
GAMMA = {}
KNEE = {}
SEC = {"intro": dict(ev=0.0, crush=0.025, pull=0.8, k=0.35, sat=0.8, delta=30),
       "verse": dict(ev=0.3, crush=0.03, pull=1.0, k=0.40, sat=0.85, delta=30),
       "chorus": dict(ev=0.5, crush=0.02, pull=1.0, k=0.55, sat=1.0, delta=40),
       "bridge": dict(ev=0.6, crush=0.02, pull=1.0, k=0.70, sat=1.15, delta=20),
       "peak": dict(ev=0.7, crush=0.02, pull=1.0, k=0.75, sat=1.15, delta=15),
       "outro": dict(ev=0.3, crush=0.03, pull=1.0, k=0.45, sat=0.85, delta=30),
       "ending": dict(ev=0.1, crush=0.04, pull=1.0, k=1.0, sat=0.45, delta=0, taupe=True)}


def configure(look):
    """Load the look.json "look" block (cameras / gamma / knee / sections)."""
    for k, v in (look.get("cameras") or {}).items():
        CAM[k] = (float(v[0]), float(v[1]), tuple(float(g) for g in v[2]), float(v[3]), float(v[4]))
    GAMMA.update(look.get("gamma") or {}); KNEE.update(look.get("knee") or {})
    for k, v in (look.get("sections") or {}).items():
        SEC[k] = dict(v)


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
    """Soft membership of hue h in [a, b] (degrees, may wrap), feather f."""
    d_in = ((h - a) % 360); width = (b - a) % 360
    inside = (d_in <= width).float()
    dist = torch.minimum(((a - h) % 360), ((h - b) % 360))
    return torch.maximum(inside, (1 - dist / f).clamp(0, 1))


def grade(x, cam, pal, sec):
    return grade_steps(x, cam, pal, sec, keep=False)[-1][1]


def grade_steps(x, cam, pal, sec, keep=True):
    """The same grade, recording the picture after each step (look_ladder.py): [(step name, image), ...]."""
    out = []
    snap = (lambda name, img: out.append((name, img))) if keep else (lambda name, img: None)
    floor, soft, gains, kh, presat = CAM[cam]
    floor = sec.get("floor", floor)                               # per-shot black level when the renderer measured one
    x = ((x - floor) / (1 - floor)).clamp(0, 1)
    lin = torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) * torch.tensor(gains, device=dev).view(3, 1, 1)
    lin = lin * sec.get("gain", 1.0)                              # per-shot exposure match
    if cam in GAMMA:
        g_ = GAMMA[cam]; lin = (0.08 ** (1 - g_)) * lin.clamp(min=0) ** g_
    x = torch.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)
    if presat != 1.0:
        Y0 = luma(x); x = (Y0 + (x - Y0) * presat).clamp(0, 1)
    snap("1 normalize (floor, gains, gamma, presat)", x)
    # 1 softness + negative mid detail
    x = torch.lerp(x, gblur(x, soft), 0.85)
    Y = luma(x); x = (x - 0.25 * (Y - gblur(Y, 12)) * 4 * Y * (1 - Y)).clamp(0, 1)
    snap("2 diffusion + mid detail", x)
    # exposure (section)
    x = (x * 2 ** sec['ev']).clamp(0, 1)
    snap("3 section exposure", x)
    # 2 tone
    Y = luma(x); xx = ((Y - sec['crush']) / (1 - sec['crush'])).clamp(0, 1)
    toe = xx ** 1.15; yy = torch.lerp(toe, xx, ss(0.5, 0.6, xx))
    kn = KNEE.get(cam, 0.85)
    yy = torch.where(yy > kn, kn + (1 - kn) * torch.tanh((yy - kn) / (1 - kn)), yy)
    x = (x * (yy / Y.clamp(min=1e-4))).clamp(0, 1)
    snap("4 tone curve", x)
    # skin key
    h, s, v = rgb2hsv(x); Y = luma(x)[0]
    skin = band(h, 5, 45, 10) * ss(0.08, 0.12, s) * (1 - ss(0.65, 0.75, s)) * ss(0.12, 0.18, Y)
    prot = 1 - 0.65 * skin
    # 3 hue remap: ONE continuous curve (per-band remaps tear colours into patches)
    wl = ss(0.04, 0.12, Y) * prot * sec['pull']
    hin = torch.tensor(pal['h_in'], device=dev); dd = torch.tensor(pal['h_d'], device=dev); cmul = torch.tensor(pal['c_mul'], device=dev)
    idx = torch.bucketize(h.contiguous(), hin).clamp(1, len(pal['h_in']) - 1)
    x0, x1 = hin[idx - 1], hin[idx]; fr = ((h - x0) / (x1 - x0).clamp(min=1e-6)).clamp(0, 1)
    d = dd[idx - 1] + (dd[idx] - dd[idx - 1]) * fr; cm = cmul[idx - 1] + (cmul[idx] - cmul[idx - 1]) * fr
    h = h + d * wl; s = s * (1 + (cm - 1) * wl)
    x = hsv2rgb(h, s.clamp(0, 1), v)
    snap("5 hue remap", x)
    # 3b light only one camera sees (e.g. a side camera's magenta spots under blue light): desaturate that hue
    if sec.get("mag_tame"):
        h2, _, _ = rgb2hsv(x); Y = luma(x); x = (Y + (x - Y) * (1 - sec["mag_tame"] * band(h2, 290, 345, 15))[None]).clamp(0, 1)
    # 3c purple tamer: k = how dominant purple-violet is in THIS frame (the renderer measures and smooths it); purple-violet
    # hues (255-330 deg) rotate toward blue and lose saturation, scaled by k (15 deg / 38 %; 25 deg / 60 % went grey)
    if sec.get("purple_k"):
        h3, s3, v3 = rgb2hsv(x); m3 = band(h3, 255, 330, 20) * sec["purple_k"]
        x = hsv2rgb(h3 - sec.get("purple_deg", 15.0) * m3, (s3 * (1 - sec.get("purple_sat", 0.38) * m3)).clamp(0, 1), v3)
    snap("5b camera spots + purple tamer", x)
    # 4 split tone (luminance-preserving)
    Y = luma(x); wh = ss(0.25, 0.55, Y)
    t = tint(pal['lo_h'], pal['lo_s']) * (1 - wh) + tint(pal['hi_h'], pal['hi_s']) * wh
    k = sec['k'] * prot[None] if prot.dim() == 2 else sec['k'] * prot
    x = torch.lerp(x, (Y * t).clamp(0, 1), k)
    Y = luma(x); x = (Y + (x - Y) * sec['sat']).clamp(0, 1)
    if sec.get("lift"):                                           # milky transfer black (a capture's floor, e.g. 0.065)
        x = sec["lift"] + (1 - sec["lift"]) * x
    snap("6 split tone + saturation + lift", x)
    # 5 halation
    Y = luma(x); hi = ((Y - 0.8) / 0.2).clamp(0, 1) * x
    glow = 0.6 * gblur(hi, 10) + 0.4 * gblur(hi, 28)
    x = (x + kh * glow * torch.tensor([1.0, 0.70, 0.35], device=dev).view(3, 1, 1)).clamp(0, 1)
    snap("7 halation", x)
    return out if keep else [("final", x)]


def grain(x, seed, amt=0.024):
    """Film grain, mono, strongest in the mids, clean in crushed black, a new pattern every frame (seed = frame)."""
    g = torch.Generator(device=dev).manual_seed(int(seed))
    _, H, W = x.shape
    n = F.interpolate(torch.randn(1, 1, int(H / 2.2), int(W / 2.2), generator=g, device=dev), size=(H, W), mode="bicubic", align_corners=False)[0]
    n = gblur(n, 0.6); n = n / n.std()
    Y = luma(x); w = ss(0.0, 0.12, Y) * (1 - 0.3 * ss(0.6, 0.9, Y))
    return (x + amt * w * n).clamp(0, 1)


def palettes(delta):
    """Two sister palettes ("rose" for the room, "gold" for the close views) around a shared centre. delta = separation of
    the backdrop/low-tint hue (deg). The hue remap is ONE continuous curve (input hue -> output hue) with a low-chroma
    seam at 190-205 deg, so neighbouring hues never tear apart (a per-band version made posterised islands)."""
    def mk(sgn):
        R = (352 + sgn * delta / 2) % 360          # where blue/violet light lands
        M = (345 + sgn * delta / 4) % 360          # where magenta lands
        pts = [(0, 0), (15, 20), (35, 42), (60, 50), (100, 90), (140, 158), (165, 165), (190, 168), (205, R), (215, R - 4),
               (250, R), (285, R + 3), (315, (M + 315) / 2 if M > 200 else M), (340, M), (360, 360)]
        h_in = [a for a, _ in pts]
        h_d = [(((b - a + 180) % 360) - 180) if i not in (8, 9, 10, 11) else ((b - a) % 360) for i, (a, b) in enumerate(pts)]
        c_mul = [1, 1, 1, 0.5, 0.35, 0.35, 0.45, 0.45, 0.10, 0.55, 0.55, 0.55, 0.8, 0.9, 1]
        return dict(lo_h=(5.0 + sgn * delta / 2) % 360, lo_s=0.45, hi_h=36.0 + sgn * delta / 8, hi_s=0.70,
                    h_in=h_in, h_d=h_d, c_mul=c_mul, R=R, M=M)
    return mk(-1), mk(+1)


_PAL = {}
def palette(role, sec):
    """role 'rose' or 'gold'; sec = a SEC entry (possibly with per-camera multipliers applied)."""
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
