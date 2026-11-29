"""Calibration sheets: one moment per stage light (the purest second of each light class where every camera runs, plus any
--moments the user cares about), all cameras side by side, full scene. --layer 0 = untouched sources ("how the cameras see
the light"); --layer 1 = with calib_per_light.py's per-light match applied (no look). The user compares the two.
GPU math (torch). Usage: python calib_sheets.py config.json --layer 0|1 --out sheet.jpg [--moments 94.2,132.25]
(config = calib_per_light.py's config; layer 1 reads its "out" calibration)"""
import argparse, json, os, subprocess
import torch
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser()
ap.add_argument("config"); ap.add_argument("--layer", type=int, default=0); ap.add_argument("--out", required=True)
ap.add_argument("--moments", default=""); ap.add_argument("--font", default=r"C:\Windows\Fonts\bahnschrift.ttf")
a = ap.parse_args()
ROOT = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()); P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
C = json.load(open(a.config, encoding="utf-8")); cams = [(k, P(v["path"]), float(v["offset"])) for k, v in C["cameras"].items()]
LS = {s["t"]: s for s in json.load(open(P(C["light_states"])))["per_second"]}
CAL = json.load(open(P(C["out"]))) if a.layer >= 1 else {}
t0, t1 = C["times"]
moments = []
for cls in ("red", "orange", "yellow", "green", "cyan", "blue", "violet", "magenta"):
    best = sorted([s for s in LS.values() if s["dominant"] == cls and t0 <= s["t"] <= t1], key=lambda s: -s["purity"])
    if best:
        moments.append((cls, best[0]["t"] + 0.5))
for m in filter(None, a.moments.split(",")):
    moments.append(("t " + m, float(m)))
lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
enc = lambda l: torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)


def correct(x, cam, cls):
    if cam == CAL.get("reference"):
        return x
    p = (CAL[cls] if cls in CAL and cam in CAL[cls] else CAL["all"])[cam]
    l = lin(((x - p["floor"]) / (1 - p["floor"])).clamp(0, 1)) * torch.tensor(p["gains"], device="cuda").view(3, 1, 1)
    y = enc((0.08 ** (1 - p["gamma"])) * l.clamp(min=0) ** p["gamma"])
    Y = 0.2126 * y[0] + 0.7152 * y[1] + 0.0722 * y[2]; return (Y + (y - Y) * CAL["sat"][cam]).clamp(0, 1)


font = ImageFont.truetype(a.font, 22); big = ImageFont.truetype(a.font, 30); TW, TH = 480, 270
S = Image.new("RGB", (200 + len(cams) * TW, len(moments) * TH), (12, 12, 14)); d0 = ImageDraw.Draw(S)
for r, (lab, t) in enumerate(moments):
    cls = LS.get(int(t), {}).get("dominant", "all")
    d0.text((10, r * TH + 90), lab, font=big, fill=(255, 220, 60)); d0.text((10, r * TH + 130), "%d:%05.2f  light: %s" % (int(t // 60), t % 60, cls), font=font, fill=(220, 220, 220))
    for c, (nm, f, off) in enumerate(cams):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-noautorotate", "-ss", "%.3f" % (t - off), "-i", f, "-frames:v", "1", "-vf", f"scale={TW * 2}:{TH * 2}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        x = torch.frombuffer(bytearray(raw[:TW * TH * 12]), dtype=torch.uint8).cuda().view(TH * 2, TW * 2, 3).permute(2, 0, 1).float() / 255
        if a.layer >= 1:
            x = correct(x, nm, cls)
        im = Image.fromarray((x.permute(1, 2, 0) * 255).byte().cpu().numpy()).resize((TW, TH), Image.LANCZOS)
        ImageDraw.Draw(im).text((6, 4), nm, font=font, fill=(255, 255, 255)); S.paste(im, (200 + c * TW, r * TH))
S.save(a.out, quality=90); print("ok", a.out)
