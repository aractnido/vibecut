"""Calibration sheets: the layer-0 moments (one per stage light + the band leader's 1:34 / 2:12), four cameras side by side, with a
calibration layer applied (no look). Layer 1 = per-light source match to the Nikon from metadata/cameras/calib_15.json:
black floor removal, linear RGB gains, contrast gamma in linear light (0.08 kept in place). GPU math (torch).
Usage: py -3.12 calib_sheet.py <layer> <out.jpg>     layer: 0 = untouched, 1 = per-light match"""
import json, subprocess, sys
import torch
from PIL import Image, ImageDraw, ImageFont
D = r"$VIBECUT_SHOW_ROOT/_derived"; LAYER = int(sys.argv[1]); OUT = sys.argv[2]
C = json.load(open(r"$VIBECUT_SHOW_ROOT/metadata/cameras/calib_15.json"))
LS = {s["t"]: s for s in json.load(open(D + "/check/calib/light_states.json"))["per_second"]}
cams = [("Nikon", D + "/media/Nikon/15-Creep.mp4", 1.106), ("GoPro1", D + "/corrected/GoPro1/15-Creep.mp4", 0.0),
        ("GoPro2", D + "/corrected/GoPro2/15-Creep.mp4", 1.12), ("Phone1-02", D + "/stabilized/Phone1/15-Creep-02.MOV", 48.942)]
moments = [("red", 72.5), ("orange", 53.5), ("green", 105.5), ("cyan", 144.5), ("blue", 165.5), ("violet", 141.5), ("magenta", 196.5),
           ("your 1:34", 94.2), ("your 2:12", 132.25)]
lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
enc = lambda l: torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)


def correct(x, cam, cls):
    k = C.get(cls) if cls in C and cam in C[cls] else C["all"]
    p = k[cam]
    fl = p["floor"]
    l = lin(((x - fl) / (1 - fl)).clamp(0, 1)) * torch.tensor(p["gains"], device="cuda").view(3, 1, 1)
    g = p["gamma"]; l = (0.08 ** (1 - g)) * l.clamp(min=0) ** g
    return enc(l)


font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22); big = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 30)
TW, TH = 480, 270
S = Image.new("RGB", (4 * TW + 200, len(moments) * TH), (12, 12, 14)); d0 = ImageDraw.Draw(S)
for r, (lab, t) in enumerate(moments):
    l = LS.get(int(t), {}); cls = l.get("dominant", "all")
    d0.text((10, r * TH + 80), lab, font=big, fill=(255, 220, 60)); d0.text((10, r * TH + 120), "%d:%05.2f" % (int(t // 60), t % 60), font=font, fill=(220, 220, 220))
    d0.text((10, r * TH + 150), "light: %s" % cls, font=font, fill=(170, 170, 170)); d0.text((10, r * TH + 180), "layer %d" % LAYER, font=font, fill=(120, 200, 255))
    for c, (nm, f, off) in enumerate(cams):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-noautorotate", "-ss", "%.3f" % (t - off), "-i", f, "-frames:v", "1", "-vf", f"scale={TW * 2}:{TH * 2}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        x = torch.frombuffer(bytearray(raw[:TW * TH * 12]), dtype=torch.uint8).cuda().view(TH * 2, TW * 2, 3).permute(2, 0, 1).float() / 255
        if LAYER >= 1:
            x = correct(x, nm, cls if cls in C else "all")
        im = Image.fromarray((x.permute(1, 2, 0) * 255).byte().cpu().numpy()).resize((TW, TH), Image.LANCZOS)
        d = ImageDraw.Draw(im); d.rectangle((0, 0, len(nm) * 12 + 10, 28), fill=(0, 0, 0)); d.text((4, 2), nm, font=font, fill=(255, 255, 255))
        S.paste(im, (200 + c * TW, r * TH))
S.save(OUT, quality=90); print("ok", OUT)
