"""Tone for song 13: "a little bit like the tone of gemini, but considering we have different quality in camera"
(band leader 12-02). Reference: his Gemini repaint of our three-camera sheet. Two parts, both static (nothing pumps):
A. per camera, levelling: a brightness curve from the camera's own levels over the WHOLE song (24 moments) to the
   levels of its Gemini panel (black floor, upper mids, highlights; a monotone curve through 3 anchors), and a
   saturation factor to the panel's saturation. This is where the cameras' different quality is absorbed.
B. shared, the mood: colours are pulled toward the reference's dominant colour (a cold blue, measured, not chosen);
   warm colours lose saturation on the way, cold ones keep it. Independent of which stage light is on.
A strength 0..1 says how far to go. (v1 measured a tint per brightness band at one purple-lit moment: green mud under
other lights. Dropped.) GPU (torch). Out: tone_13.json + tone_sheet.jpg. Usage: <gpu python> tone_sheet.py"""
import json, subprocess
import numpy as np, torch, torch.nn.functional as F
from scipy.interpolate import PchipInterpolator
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"; dev = "cuda"
CAMS = dict(GoPro1=(R + r"\_derived\media\GoPro1\13-Separate Ways.mp4", 0.2), GoPro2=(R + r"\_derived\corrected\GoPro2\13-Separate Ways.mp4", 0.0),
            Nikon=(R + r"\_derived\media\Nikon\13-Separate Ways.mp4", 4.617))                              # file, file t - song t
MOMENTS = [("chorus 1", 98.383), ("verse 2", 128.0), ("solo", 205.0)]; LEVELS = [0.0, 0.4, 0.7, 1.0]; PW, PH = 512, 288
SONG_T = np.linspace(12, 325, 24); QS = [0.02, 0.90, 0.995]; PULL = 0.6                                  # anchors of the curve; hue pull at full strength
LW = torch.tensor([0.2126, 0.7152, 0.0722], device=dev).view(3, 1, 1)


def grab(path, t, w=1280, h=720):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(h, w, 3).to(dev).permute(2, 0, 1).float() / 255


luma = lambda x: (x * LW).sum(-3, keepdim=True)
qtl = lambda Y: torch.quantile(Y.flatten()[::max(1, Y.numel() // 2_000_000)], torch.tensor(QS, device=dev)).cpu().numpy()
sat_of = lambda x: float(((x - luma(x)).abs() / (luma(x) + 0.05)).mean())


def tone(x, p, cold, a):
    """x: 3xHxW 0..1 display values; p: the camera's levelling; cold: unit colour direction of the mood; a: strength 0..1"""
    if a <= 0:
        return x
    Y = luma(x); lut = torch.tensor(p["curve"], device=dev, dtype=torch.float32); q = Y.clamp(0, 1) * (len(lut) - 1)
    i0 = q.floor().long().clamp(max=len(lut) - 2); Yn = Y + a * (lut[i0] + (lut[i0 + 1] - lut[i0]) * (q - i0) - Y)
    c = (x - Y) * (Yn / Y.clamp(min=1e-4)); k = PULL * a                                                   # colour part, carried to the new brightness
    c = (1 - k) * c + k * c.norm(dim=0, keepdim=True) * torch.tensor(cold, device=dev, dtype=torch.float32).view(3, 1, 1)
    return (Yn + c * (p["sat"] ** a)).clamp(0, 1)


gem = torch.from_numpy(np.asarray(Image.open(D + r"\gemini_ref.jpg").convert("RGB")).copy()).to(dev).permute(2, 0, 1).float() / 255
GH, GW = gem.shape[1] / 3, gem.shape[2] / 2; gpan = {cam: gem[:, int(r * GH) + 2:int((r + 1) * GH) - 2, 2:int(GW) - 2] for r, cam in enumerate(CAMS)}
cv = torch.cat([(g - luma(g)).flatten(1) for g in gpan.values()], 1).sum(1); COLD = (cv / cv.norm()).cpu().numpy().round(4).tolist()   # the reference's dominant colour
TONE = {}
for cam, (path, off) in CAMS.items():
    fr = torch.stack([grab(path, t + off, 480, 270) for t in SONG_T]); qs = qtl(luma(fr)); qd = qtl(luma(gpan[cam]))
    xs = np.r_[0.0, qs, 1.0]; ys = np.r_[0.0, qd, min(1.0, qd[-1] + (1 - qs[-1]) * 0.5)]; xs = np.maximum.accumulate(xs) + np.arange(len(xs)) * 1e-4
    curve = np.clip(PchipInterpolator(xs, np.maximum.accumulate(ys))(np.linspace(0, 1, 65)), 0, 1)
    p = dict(curve=curve.round(4).tolist(), sat=1.0); s1 = float(np.mean([sat_of(tone(f, p, COLD, 1.0)) for f in fr])); p["sat"] = round(float(np.clip(sat_of(gpan[cam]) / s1, 0.35, 1.3)), 3)
    TONE[cam] = p; out = torch.stack([tone(f, p, COLD, 1.0) for f in fr])
    print(f"{cam}: song levels (floor / upper mids / highlights) {qs.round(3).tolist()} -> reference {qd.round(3).tolist()}; at full strength {qtl(luma(out)).round(3).tolist()}; "
          f"saturation {np.mean([sat_of(f) for f in fr]):.3f} -> {np.mean([sat_of(f) for f in out]):.3f} (reference {sat_of(gpan[cam]):.3f}), factor {p['sat']}")
print("cold direction (rgb):", COLD)
json.dump(dict(note="song 13 tone toward the band leader's Gemini reference (tone_sheet.py). Per camera: brightness curve (65 points over 0..1) and saturation factor; shared: "
                    "the cold colour direction and the pull. out = luma' + ((1-k) c + k |c| cold) * sat^a, k = pull * a, luma' = luma + a (curve(luma) - luma)",
               pull=PULL, cold=COLD, cameras=TONE), open(D + r"\tone_13.json", "w"), indent=1)
Fn = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", s); cols = len(LEVELS) + 1; rows = len(MOMENTS) * len(CAMS)
sh = Image.new("RGB", (cols * (PW + 6), rows * (PH + 6) + 44), (0, 0, 0)); dd = ImageDraw.Draw(sh)
for c, lab in enumerate(["1  now", "2  a little (0.4)", "3  more (0.7)", "4  full (1.0)", "5  Gemini (its own moment)"]):
    dd.text((c * (PW + 6) + 8, 8), lab, font=Fn(26), fill=(255, 220, 0))
to_im = lambda x: Image.fromarray((F.interpolate(x[None], size=(PH, PW), mode="area")[0].clamp(0, 1) * 255).byte().permute(1, 2, 0).cpu().numpy())
for mi, (mname, ts) in enumerate(MOMENTS):
    for ci, cam in enumerate(CAMS):
        y = 44 + (mi * len(CAMS) + ci) * (PH + 6); x = grab(CAMS[cam][0], ts + CAMS[cam][1])
        for c, a in enumerate(LEVELS):
            sh.paste(to_im(tone(x, TONE[cam], COLD, a)), (c * (PW + 6), y))
        if mi == 0:
            sh.paste(to_im(gpan[cam]), (4 * (PW + 6), y))
        dd.text((8, y + PH - 30), f"{cam}  {mname}", font=Fn(20), fill=(255, 255, 255))
sh.save(D + r"\tone_sheet.jpg", quality=92); print("ok")
