"""Look ladder (the band leader 2026-11-28): start from how each camera sees the light (layer 0, untouched) and add the cut-12
pipeline ONE step at a time, with cut 12's exact parameters, so the band leader can say at which step it stops looking good.
Per sheet: one stage light (a moment where all four cameras run); rows = steps 0..9, columns = Nikon, GoPro1, GoPro2,
Phone1-02 (full scene, no crop, no cadence). Steps follow creep_look.grade + render_creep's post steps:
0 source | 1 camera normalize (per-shot floor + exposure, camera gains, gamma, presat) | 2 diffusion + mid detail |
3 section EV | 4 tone (crush/toe/knee) | 5 hue remap (palette pull) | 6 split tone + section saturation | 7 halation |
8 soft chroma + shadow-colour fade + cast rule | 9 vignette + edge line + grain (= cut 12's look).
GPU (torch). Out: _derived/check/calib/ladder_<light>.jpg"""
import json, math, os, subprocess, sys
import torch, torch.nn.functional as F
sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_creep as R            # cut-12 constants (SEC_CAM, GRAIN_CAM, sections, edge line); main() is not run
LK = R.LK
from PIL import Image, ImageDraw, ImageFont
D = r"$VIBECUT_SHOW_ROOT/_derived"; dev = "cuda"
cams = [("Nikon", "nikon"), ("GoPro1", "gopro1"), ("GoPro2", "gopro2"), ("Phone1-02", "phone1")]
moments = [("blue", 165.5), ("your 2:12 (blue+red spots)", 132.25), ("magenta", 196.5), ("violet", 141.5), ("green", 105.5), ("red", 72.5)]
W4, H4 = 1920, 1080                                        # analysis size (16:9 full scene)


def frame(cam, t):
    c = R.CAMS[cam]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-noautorotate", "-ss", "%.3f" % (t - c[1]), "-i", c[0], "-frames:v", "1",
                          "-vf", f"scale={W4}:{H4}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return torch.frombuffer(bytearray(raw[:W4 * H4 * 3]), dtype=torch.uint8).to(dev).view(H4, W4, 3).permute(2, 0, 1).float() / 255


def ladder(x, cam, lcam, t, f):
    out = [x.clamp(0, 1)]
    sec = dict(LK.SEC[R.sec_at(t)])
    for k_, m_ in R.SEC_CAM.get(lcam, {}).items():
        sec[k_] = sec[k_] * m_
    pal = LK.palette("gold", sec)
    # per-shot fix exactly as the renderer (on this frame)
    Ys = LK.luma(x)[0].flatten()[::7]; cf = LK.CAM[lcam][0]
    fl_s = float(min(max(torch.quantile(Ys, 0.005) - 0.004, cf * 0.5), cf + 0.12))
    lit = ((Ys - fl_s) / (1 - fl_s)).clamp(0, 1); lit = lit[lit > 0.10]
    med = float(lit.median()) if lit.numel() > 2000 else 0.30
    g_s = min(max((0.30 / max(med, 0.05)) ** 0.7, 0.60), 1.9)
    if lcam == "gopro2":
        v97 = float(torch.quantile(((Ys - fl_s) / (1 - fl_s)).clamp(0, 1), 0.97))
        g_s = min(g_s, max(0.5, (0.80 / max(v97 * 2 ** sec["ev"], 1e-3)) ** 2.2))
    floor, soft, gains, kh, presat = LK.CAM[lcam]
    # 1 normalize
    y = ((x - fl_s) / (1 - fl_s)).clamp(0, 1)
    lin = torch.where(y <= 0.04045, y / 12.92, ((y + 0.055) / 1.055) ** 2.4) * torch.tensor(gains, device=dev).view(3, 1, 1) * g_s
    if lcam in LK.GAMMA:
        g_ = LK.GAMMA[lcam]; lin = (0.08 ** (1 - g_)) * lin.clamp(min=0) ** g_
    y = torch.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)
    if presat != 1.0:
        Y0 = LK.luma(y); y = (Y0 + (y - Y0) * presat).clamp(0, 1)
    out.append(y)
    # 2 softness + negative mid detail
    y = torch.lerp(y, LK.gblur(y, soft * W4 / 1920 * 0.75), 0.85)
    Y = LK.luma(y); y = (y - 0.25 * (Y - LK.gblur(Y, 12 * 0.75)) * 4 * Y * (1 - Y)).clamp(0, 1); out.append(y)
    # 3 exposure
    y = (y * 2 ** sec['ev']).clamp(0, 1); out.append(y)
    # 4 tone
    Y = LK.luma(y); xx = ((Y - sec['crush']) / (1 - sec['crush'])).clamp(0, 1)
    toe = xx ** 1.15; yy = torch.lerp(toe, xx, LK.ss(0.5, 0.6, xx)); kn = LK.KNEE.get(lcam, 0.85)
    yy = torch.where(yy > kn, kn + (1 - kn) * torch.tanh((yy - kn) / (1 - kn)), yy)
    y = (y * (yy / Y.clamp(min=1e-4))).clamp(0, 1); out.append(y)
    # 5 hue remap
    h, s, v = LK.rgb2hsv(y); Y = LK.luma(y)[0]
    skin = LK.band(h, 5, 45, 10) * LK.ss(0.08, 0.12, s) * (1 - LK.ss(0.65, 0.75, s)) * LK.ss(0.12, 0.18, Y); prot = 1 - 0.65 * skin
    wl = LK.ss(0.04, 0.12, Y) * prot * sec['pull']
    hin = torch.tensor(pal['h_in'], device=dev); dd = torch.tensor(pal['h_d'], device=dev); cmul = torch.tensor(pal['c_mul'], device=dev)
    idx = torch.bucketize(h.contiguous(), hin).clamp(1, len(pal['h_in']) - 1)
    a0, a1 = hin[idx - 1], hin[idx]; fr = ((h - a0) / (a1 - a0).clamp(min=1e-6)).clamp(0, 1)
    d = dd[idx - 1] + (dd[idx] - dd[idx - 1]) * fr; cm = cmul[idx - 1] + (cmul[idx] - cmul[idx - 1]) * fr
    y = LK.hsv2rgb(h + d * wl, (s * (1 + (cm - 1) * wl)).clamp(0, 1), v); out.append(y)
    # 6 split tone + saturation
    Y = LK.luma(y); wh = LK.ss(0.25, 0.55, Y)
    tt = LK.tint(pal['lo_h'], pal['lo_s']) * (1 - wh) + LK.tint(pal['hi_h'], pal['hi_s']) * wh
    y = torch.lerp(y, (Y * tt).clamp(0, 1), sec['k'] * prot); Y = LK.luma(y); y = (Y + (y - Y) * sec['sat']).clamp(0, 1); out.append(y)
    # 7 halation
    Y = LK.luma(y); hi = ((Y - 0.8) / 0.2).clamp(0, 1) * y
    y = (y + kh * (0.6 * LK.gblur(hi, 7.5) + 0.4 * LK.gblur(hi, 21)) * torch.tensor([1.0, 0.70, 0.35], device=dev).view(3, 1, 1)).clamp(0, 1); out.append(y)
    # 8 renderer post: soft chroma, shadow colour fade, cast rule
    Y = LK.luma(y); Cc = LK.gblur(y - Y, (8.0 if lcam == "phone1" else 5.0) * 0.75)
    Cc = Cc * LK.ss(0.06, 0.30 if lcam in ("gopro1", "phone1") else 0.18, Y); y = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
    hh, _, _ = LK.rgb2hsv(y); Yg = LK.luma(y)[0]
    kk = 1 - 0.85 * torch.maximum(LK.band(hh, 80, 200, 25), LK.band(hh, 200, 290, 20) * (1 - LK.ss(0.30, 0.45, Yg)))
    Y = LK.luma(y); y = (Y + (y - Y) * kk[None]).clamp(0, 1); out.append(y)
    # 9 vignette + edge line + grain (on a 4:3 centre crop size so the edge/grain scale matches the render)
    ys, xs = torch.meshgrid(torch.linspace(-1, 1, H4, device=dev), torch.linspace(-1, 1, W4, device=dev), indexing="ij")
    rr = torch.sqrt(xs ** 2 + (ys * 0.92 + 0.06) ** 2); y = y * (1 - 0.45 * ((rr - 0.55) / 0.85).clamp(0, 1) ** 1.7)[None]
    y = LK.grain(y.clamp(0, 1), f, amt=0.016 * R.GRAIN_CAM.get(lcam, 1.0)); out.append(y)
    return out


font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22); big = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 26)
STEPS = ["0 source", "1 camera normalize", "2 diffusion + mid detail", "3 section exposure", "4 tone curve", "5 hue remap",
         "6 split tone + sat", "7 halation", "8 soft chroma + cast rule", "9 vignette + grain (= cut 12)"]
TW, TH = 480, 270
with torch.inference_mode():
    for lab, t in moments:
        S = Image.new("RGB", (220 + 4 * TW, 40 + len(STEPS) * TH), (12, 12, 14)); d0 = ImageDraw.Draw(S)
        d0.text((10, 6), f"{lab}   {int(t // 60)}:{t % 60:05.2f}   section: {R.sec_at(t)}", font=big, fill=(255, 220, 60))
        cols = []
        for nm, lc in cams:
            cols.append(ladder(frame(nm, t), nm, lc, t, int(t * 30)))
        for r, st in enumerate(STEPS):
            d0.text((10, 40 + r * TH + 110), st, font=font, fill=(220, 220, 220))
            for c, (nm, _) in enumerate(cams):
                im = Image.fromarray((cols[c][r].clamp(0, 1).permute(1, 2, 0) * 255).byte().cpu().numpy()).resize((TW, TH), Image.LANCZOS)
                if r == 0:
                    ImageDraw.Draw(im).text((6, 4), nm, font=font, fill=(255, 255, 255))
                S.paste(im, (220 + c * TW, 40 + r * TH))
        p = os.path.join(D, "check", "calib", "ladder_" + lab.split(" ")[0].replace(":", "") + ".jpg"); S.save(p, quality=88); print(p)
