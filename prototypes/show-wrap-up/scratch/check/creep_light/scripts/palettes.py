"""Two related Creep palettes (Rose / Gold) per camera: separation test + review sheet.
GPU: NVDEC + scale_cuda decode, torch CUDA grading. Writes creep_two_palettes.jpg and palette_separation.json."""
import subprocess, json, math, numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont
dev = 'cuda'
R = r'$VIBECUT_SHOW_ROOT\_derived'
O = R + r'\check\creep_light'
CAM = {'Nikon': (R + r'\media\Nikon\15-Creep.mp4', 1.106, 0.015, 2.3, (1, 1, 1), 0),
       'GoPro1': (R + r'\corrected\GoPro1\15-Creep.mp4', 0.0, 0.065, 2.0, (0.64, 1, 1.07), 0),
       'GoPro2': (R + r'\corrected\GoPro2\15-Creep.mp4', 1.12, 0.145, 1.6, (0.68, 1, 1.30), 0),
       'Phone102': (R + r'\stabilized\Phone1\15-Creep-02.MOV', 48.942, 0.035, 1.6, (0.79, 1, 1.11), 0)}


def grab(cam, t_song):
    p, off = CAM[cam][0], CAM[cam][1]
    W, H = 2560, 1440
    b = subprocess.run(['ffmpeg', '-v', 'error', '-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda', '-ss', str(t_song - off), '-i', p,
                        '-frames:v', '1', '-vf', f'scale_cuda={W}:{H}:format=nv12,hwdownload,format=nv12', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True).stdout
    a = np.frombuffer(b, np.uint8).reshape(H, W, 3)[:, 320:2240]
    return torch.from_numpy(a.copy()).to(dev).permute(2, 0, 1).float() / 255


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


def grade(x, cam, pal, sec, seed=0):
    _, _, floor, soft, gains, _ = CAM[cam]
    # 0 normalise
    x = ((x - floor) / (1 - floor)).clamp(0, 1)
    lin = torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) * torch.tensor(gains, device=dev).view(3, 1, 1)
    x = torch.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)
    # 1 softness + negative mid detail
    x = torch.lerp(x, gblur(x, soft), 0.85)
    Y = luma(x); x = (x - 0.25 * (Y - gblur(Y, 12)) * 4 * Y * (1 - Y)).clamp(0, 1)
    # exposure (section)
    x = (x * 2 ** sec['ev']).clamp(0, 1)
    # 2 tone
    Y = luma(x); xx = ((Y - sec['crush']) / (1 - sec['crush'])).clamp(0, 1)
    toe = xx ** 1.15; yy = torch.lerp(toe, xx, ss(0.5, 0.6, xx))
    yy = torch.where(yy > 0.85, 0.85 + 0.15 * torch.tanh((yy - 0.85) / 0.15), yy)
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
    # 4 split tone
    Y = luma(x); wh = ss(0.25, 0.55, Y)
    t = tint(pal['lo_h'], pal['lo_s']) * (1 - wh) + tint(pal['hi_h'], pal['hi_s']) * wh
    k = sec['k'] * prot[None] if prot.dim() == 2 else sec['k'] * prot
    x = torch.lerp(x, (Y * t).clamp(0, 1), k)
    Y = luma(x); x = (Y + (x - Y) * sec['sat']).clamp(0, 1)
    # 5 halation
    Y = luma(x); hi = ((Y - 0.8) / 0.2).clamp(0, 1) * x
    glow = 0.6 * gblur(hi, 10) + 0.4 * gblur(hi, 28)
    x = (x + (0.35 if cam == 'Nikon' else 0.30) * glow * torch.tensor([1.0, 0.70, 0.35], device=dev).view(3, 1, 1)).clamp(0, 1)
    pre_grain = x
    # 6 grain
    g = torch.Generator(device=dev).manual_seed(seed)
    n = F.interpolate(torch.randn(1, 1, int(1440 / 2.2), int(1920 / 2.2), generator=g, device=dev), size=(1440, 1920), mode='bicubic', align_corners=False)[0]
    n = gblur(n, 0.6); n = n / n.std()
    Y = luma(x); w = ss(0.0, 0.12, Y) * (1 - 0.3 * ss(0.6, 0.9, Y))
    x = (x + 0.024 * w * n).clamp(0, 1)
    return x, pre_grain, skin


SEC = {'verse': dict(ev=-0.3, crush=0.045, pull=1.0, k=0.40, sat=0.85), 'chorus': dict(ev=0, crush=0.035, pull=1.0, k=0.55, sat=1.0),
       'scream': dict(ev=0.15, crush=0.035, pull=1.0, k=0.70, sat=1.15)}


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
        c_mul = [1, 1, 1, 0.8, 0.6, 0.45, 0.45, 0.45, 0.10, 0.55, 0.55, 0.55, 0.8, 0.9, 1]
        return dict(lo_h=(5.0 + sgn * delta / 2) % 360, lo_s=0.45, hi_h=36.0 + sgn * delta / 8 * 2 / 2, hi_s=0.70,
                    h_in=h_in, h_d=h_d, c_mul=c_mul, R=R, M=M)
    return mk(-1), mk(+1)


def to_img(x): return Image.fromarray((x.permute(1, 2, 0).clamp(0, 1) * 255).byte().cpu().numpy())


if __name__ == '__main__':
    out = {}
    # separation metric: same Nikon frame graded Rose vs Gold
    frames = {t: grab('Nikon', t) for t in (40, 70, 161)}
    for delta in (20, 30, 40, 55):
        rose, gold = palettes(delta)
        de_all, de_mid, de_skin = [], [], []
        for t, fr in frames.items():
            sec = SEC['verse' if t < 64 else ('scream' if t > 150 else 'chorus')]
            a, ap, sk = grade(fr, 'Nikon', rose, sec); b, bp, _ = grade(fr, 'Nikon', gold, sec)
            La, Lb = oklab(ap), oklab(bp); d = (La - Lb).pow(2).sum(0).sqrt()
            Y = luma(ap)[0]
            de_all.append(float(d.mean())); de_mid.append(float(d[(Y > 0.15) & (Y < 0.6)].mean()))
            m = sk > 0.5
            de_skin.append(float(d[m].mean()) if m.sum() > 200 else float('nan'))
        out[delta] = dict(dE_ok_frame=round(float(np.mean(de_all)), 4), dE_ok_mids=round(float(np.mean(de_mid)), 4),
                          dE_ok_skin=round(float(np.nanmean(de_skin)), 4))
        print(delta, out[delta], flush=True)
    # reference: dE between Nikon and GoPro1 graded with the SAME palette at the same moment (inherent camera mismatch)
    rose, gold = palettes(30)
    a, ap, _ = grade(grab('Nikon', 70), 'Nikon', rose, SEC['chorus']); b, bp, _ = grade(grab('GoPro1', 70), 'GoPro1', rose, SEC['chorus'])
    ma, mb = oklab(ap).mean((1, 2)), oklab(bp).mean((1, 2))
    out['nikon_vs_gopro1_same_palette_mean_lab_diff'] = round(float((ma - mb).pow(2).sum().sqrt()), 4)
    json.dump(out, open(O + r'\palette_separation.json', 'w'), indent=1)
    # review sheet, 2x3, chorus moment ~70 s song
    t = 70.0
    nk, g1, g2, cl = grab('Nikon', t), grab('GoPro1', t), grab('GoPro2', t), grab('Phone102', 78.0 + 48.942 - 48.942)
    tiles = []
    r30, g30 = palettes(30)
    tiles.append(('1 Original Nikon', nk))
    tiles.append(('2 Nikon wide: Rose', grade(nk, 'Nikon', r30, SEC['chorus'])[0]))
    tiles.append(('3 GoPro2 wide: Rose', grade(g2, 'GoPro2', r30, SEC['chorus'])[0]))
    tiles.append(('4 Original GoPro1', g1))
    tiles.append(('5 GoPro1 side: Gold', grade(g1, 'GoPro1', g30, SEC['chorus'])[0]))
    tiles.append(('6 Phone1 (song 78 s): Gold', grade(cl, 'Phone102', g30, SEC['chorus'])[0]))
    TW, TH = 960, 720
    sheet = Image.new('RGB', (3 * TW, 2 * (TH + 40)), (16, 16, 18)); d = ImageDraw.Draw(sheet)
    try: font = ImageFont.truetype('arialbd.ttf', 28)
    except Exception: font = ImageFont.load_default()
    for i, (lab, x) in enumerate(tiles):
        im = to_img(x).resize((TW, TH), Image.LANCZOS)
        cx, cy = (i % 3) * TW, (i // 3) * (TH + 40)
        sheet.paste(im, (cx, cy + 40)); d.text((cx + 12, cy + 6), lab, fill=(235, 235, 235), font=font)
    sheet.save(O + r'\creep_two_palettes.jpg', quality=92)
    # 100% crop of grain (Nikon Rose chorus) for judging grain at output scale
    to_img(grade(nk, 'Nikon', r30, SEC['chorus'])[0]).crop((700, 300, 1340, 780)).save(O + r'\grain_crop_100pct_nikon.png')
    print(json.dumps(out, indent=1))
