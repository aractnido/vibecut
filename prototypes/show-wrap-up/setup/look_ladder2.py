"""Look ladder 2: candidate replacements for steps 5 (hue remap) and 6 (split tone + saturation), next to cut 12's.
Steps 1-4 are kept exactly as cut 12 (the band leader + a second reviewer: they hold the Nikon's natural look).
Rows (per stage-light sheet; columns Nikon, GoPro1, GoPro2, Phone1-02, full scene):
  0  source
  4  steps 1-4 (kept): camera normalize, diffusion + mid detail, section exposure, tone curve
  5  CURRENT hue remap (blue -> rose, cyan -> mint; full pull)
  5A hue remap OFF: blue stays blue
  5B hue remap GENTLE: pull x0.3 (blue leans slightly toward violet/rose, no islands)
  6  CURRENT split tone + saturation on current 5 (warm low tint, gold high tint, k 0.4-0.75)
  6A on 5A: split tone x0.35, saturation x0.9, blacks lifted to ~0.065 (the reference's milky floor)
  6B on 5B: same as 6A
  9  CURRENT full look (= cut 12, steps 7-9 after current 6)
  9A full look after 6A (steps 7-9 unchanged)
  9B full look after 6B
GoPro1 only, in A/B: where the Nikon sees blue light, GoPro1's magenta/pink spots (hue 290-345) are desaturated x0.5
(light only GoPro1 sees from the side of the stage; it made GoPro1 read pink next to the other cameras).
GPU (torch). Out: _derived/check/calib2/ladder2_<light>.jpg"""
import json, os, subprocess, sys
import torch
sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_creep as R
LK = R.LK
from PIL import Image, ImageDraw, ImageFont
D = r"$VIBECUT_SHOW_ROOT/_derived"; OUT = D + "/check/calib2"; os.makedirs(OUT, exist_ok=True); dev = "cuda"
LS = {s["t"]: s for s in json.load(open(D + "/check/calib/light_states.json"))["per_second"]}
cams = [("Nikon", "nikon"), ("GoPro1", "gopro1"), ("GoPro2", "gopro2"), ("Phone1-02", "phone1")]
moments = [("blue", 165.5), ("your 2:12 (blue+red spots)", 132.25), ("magenta", 196.5), ("violet", 141.5), ("green", 105.5), ("red", 72.5)]
W4, H4 = 1920, 1080


def frame(cam, t):
    c = R.CAMS[cam]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-noautorotate", "-ss", "%.3f" % (t - c[1]), "-i", c[0], "-frames:v", "1",
                          "-vf", f"scale={W4}:{H4}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return torch.frombuffer(bytearray(raw[:W4 * H4 * 3]), dtype=torch.uint8).to(dev).view(H4, W4, 3).permute(2, 0, 1).float() / 255


def steps_1_4(x, lcam, sec):
    Ys = LK.luma(x)[0].flatten()[::7]; cf = LK.CAM[lcam][0]
    fl_s = float(min(max(torch.quantile(Ys, 0.005) - 0.004, cf * 0.5), cf + 0.12))
    lit = ((Ys - fl_s) / (1 - fl_s)).clamp(0, 1); lit = lit[lit > 0.10]
    med = float(lit.median()) if lit.numel() > 2000 else 0.30
    g_s = min(max((0.30 / max(med, 0.05)) ** 0.7, 0.60), 1.9)
    if lcam == "gopro2":
        v97 = float(torch.quantile(((Ys - fl_s) / (1 - fl_s)).clamp(0, 1), 0.97))
        g_s = min(g_s, max(0.5, (0.80 / max(v97 * 2 ** sec["ev"], 1e-3)) ** 2.2))
    floor, soft, gains, kh, presat = LK.CAM[lcam]
    y = ((x - fl_s) / (1 - fl_s)).clamp(0, 1)
    lin = torch.where(y <= 0.04045, y / 12.92, ((y + 0.055) / 1.055) ** 2.4) * torch.tensor(gains, device=dev).view(3, 1, 1) * g_s
    if lcam in LK.GAMMA:
        g_ = LK.GAMMA[lcam]; lin = (0.08 ** (1 - g_)) * lin.clamp(min=0) ** g_
    y = torch.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)
    if presat != 1.0:
        Y0 = LK.luma(y); y = (Y0 + (y - Y0) * presat).clamp(0, 1)
    y = torch.lerp(y, LK.gblur(y, soft * 0.75), 0.85)
    Y = LK.luma(y); y = (y - 0.25 * (Y - LK.gblur(Y, 9)) * 4 * Y * (1 - Y)).clamp(0, 1)
    y = (y * 2 ** sec['ev']).clamp(0, 1)
    Y = LK.luma(y); xx = ((Y - sec['crush']) / (1 - sec['crush'])).clamp(0, 1)
    toe = xx ** 1.15; yy = torch.lerp(toe, xx, LK.ss(0.5, 0.6, xx)); kn = LK.KNEE.get(lcam, 0.85)
    yy = torch.where(yy > kn, kn + (1 - kn) * torch.tanh((yy - kn) / (1 - kn)), yy)
    return (y * (yy / Y.clamp(min=1e-4))).clamp(0, 1)


def skin_prot(y):
    h, s, v = LK.rgb2hsv(y); Y = LK.luma(y)[0]
    return 1 - 0.65 * LK.band(h, 5, 45, 10) * LK.ss(0.08, 0.12, s) * (1 - LK.ss(0.65, 0.75, s)) * LK.ss(0.12, 0.18, Y)


def remap(y, pal, pull):
    if pull <= 0:
        return y
    h, s, v = LK.rgb2hsv(y); Y = LK.luma(y)[0]; prot = skin_prot(y)
    wl = LK.ss(0.04, 0.12, Y) * prot * pull
    hin = torch.tensor(pal['h_in'], device=dev); dd = torch.tensor(pal['h_d'], device=dev); cmul = torch.tensor(pal['c_mul'], device=dev)
    idx = torch.bucketize(h.contiguous(), hin).clamp(1, len(pal['h_in']) - 1)
    a0, a1 = hin[idx - 1], hin[idx]; fr = ((h - a0) / (a1 - a0).clamp(min=1e-6)).clamp(0, 1)
    d = dd[idx - 1] + (dd[idx] - dd[idx - 1]) * fr; cm = cmul[idx - 1] + (cmul[idx] - cmul[idx - 1]) * fr
    return LK.hsv2rgb(h + d * wl, (s * (1 + (cm - 1) * wl)).clamp(0, 1), v)


def split(y, pal, k, sat, lift=0.0, g1_magenta=False):
    if g1_magenta:                                         # GoPro1-only light: its magenta spots x0.5 saturation
        h, s, v = LK.rgb2hsv(y); m = LK.band(h, 290, 345, 15)
        Y = LK.luma(y); y = (Y + (y - Y) * (1 - 0.5 * m)[None]).clamp(0, 1)
    prot = skin_prot(y)
    Y = LK.luma(y); wh = LK.ss(0.25, 0.55, Y)
    tt = LK.tint(pal['lo_h'], pal['lo_s']) * (1 - wh) + LK.tint(pal['hi_h'], pal['hi_s']) * wh
    y = torch.lerp(y, (Y * tt).clamp(0, 1), k * prot); Y = LK.luma(y); y = (Y + (y - Y) * sat).clamp(0, 1)
    if lift:
        y = lift + (1 - lift) * y
    return y


def finish(y, lcam, f):
    kh = LK.CAM[lcam][3]
    Y = LK.luma(y); hi = ((Y - 0.8) / 0.2).clamp(0, 1) * y
    y = (y + kh * (0.6 * LK.gblur(hi, 7.5) + 0.4 * LK.gblur(hi, 21)) * torch.tensor([1.0, 0.70, 0.35], device=dev).view(3, 1, 1)).clamp(0, 1)
    Y = LK.luma(y); Cc = LK.gblur(y - Y, (8.0 if lcam == "phone1" else 5.0) * 0.75)
    Cc = Cc * LK.ss(0.06, 0.30 if lcam in ("gopro1", "phone1") else 0.18, Y); y = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
    hh, _, _ = LK.rgb2hsv(y); Yg = LK.luma(y)[0]
    kk = 1 - 0.85 * torch.maximum(LK.band(hh, 80, 200, 25), LK.band(hh, 200, 290, 20) * (1 - LK.ss(0.30, 0.45, Yg)))
    Y = LK.luma(y); y = (Y + (y - Y) * kk[None]).clamp(0, 1)
    ys, xs = torch.meshgrid(torch.linspace(-1, 1, H4, device=dev), torch.linspace(-1, 1, W4, device=dev), indexing="ij")
    rr = torch.sqrt(xs ** 2 + (ys * 0.92 + 0.06) ** 2); y = y * (1 - 0.45 * ((rr - 0.55) / 0.85).clamp(0, 1) ** 1.7)[None]
    return LK.grain(y.clamp(0, 1), f, amt=0.016 * R.GRAIN_CAM.get(lcam, 1.0))


def rows_for(x, lcam, t, light):
    sec = dict(LK.SEC[R.sec_at(t)])
    for k_, m_ in R.SEC_CAM.get(lcam, {}).items():
        sec[k_] = sec[k_] * m_
    pal = LK.palette("gold", sec); f = int(t * 30)
    y4 = steps_1_4(x, lcam, sec)
    y5, y5a, y5b = remap(y4, pal, sec["pull"]), y4, remap(y4, pal, sec["pull"] * 0.3)
    g1 = (lcam == "gopro1" and light in ("blue", "violet", "cyan"))
    y6 = split(y5, pal, sec["k"], sec["sat"])
    y6a = split(y5a, pal, sec["k"] * 0.35, sec["sat"] * 0.9, lift=0.065, g1_magenta=g1)
    y6b = split(y5b, pal, sec["k"] * 0.35, sec["sat"] * 0.9, lift=0.065, g1_magenta=g1)
    return [x, y4, y5, y5a, y5b, y6, y6a, y6b, finish(y6, lcam, f), finish(y6a, lcam, f), finish(y6b, lcam, f)]


STEPS = ["0 source", "4 steps 1-4 (kept)", "5 CURRENT hue remap", "5A remap OFF (blue stays)", "5B remap gentle x0.3",
         "6 CURRENT split tone", "6A light tone + lift (on 5A)", "6B light tone + lift (on 5B)", "9 CURRENT = cut 12", "9A full look from 6A",
         "9B full look from 6B"]
if __name__ == "__main__":
    font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 21); big = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 26)
    TW, TH = 480, 270
    with torch.inference_mode():
        for lab, t in moments:
            light = LS.get(int(t), {}).get("dominant", "?")
            S = Image.new("RGB", (240 + 4 * TW, 40 + len(STEPS) * TH), (12, 12, 14)); d0 = ImageDraw.Draw(S)
            d0.text((10, 6), f"{lab}   {int(t // 60)}:{t % 60:05.2f}   section: {R.sec_at(t)}   Nikon light: {light}", font=big, fill=(255, 220, 60))
            cols = [rows_for(frame(nm, t), lc, t, light) for nm, lc in cams]
            for r, st in enumerate(STEPS):
                d0.text((10, 40 + r * TH + 115), st, font=font, fill=(255, 220, 60) if ("A" in st.split(" ")[0] or "B" in st.split(" ")[0]) else (220, 220, 220))
                for c, (nm, _) in enumerate(cams):
                    im = Image.fromarray((cols[c][r].clamp(0, 1).permute(1, 2, 0) * 255).byte().cpu().numpy()).resize((TW, TH), Image.LANCZOS)
                    if r == 0:
                        ImageDraw.Draw(im).text((6, 4), nm, font=font, fill=(255, 255, 255))
                    S.paste(im, (240 + c * TW, 40 + r * TH))
            p = os.path.join(OUT, "ladder2_" + lab.split(" ")[0].replace(":", "") + ".jpg"); S.save(p, quality=88); print(p)
