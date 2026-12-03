"""Cut 12 vs look 13 on real rendered stretches (crops, silhouettes, cadence, grain): per stretch 3 moments, each shown as
a pair [cut 12 | look 13]."""
import json, subprocess
from PIL import Image, ImageDraw, ImageFont
D = r"$VIBECUT_SHOW_ROOT/_derived"; O = D + "/check/creep_render/look13"
CUT12 = D + "/ReviewCine-nolyrics/15-Creep.mp4"
P = json.load(open(D + "/check/director/15-plan.v4.json", encoding="utf-8"))["shots"]
ST = [(43.3, 46.0), (93.0, 97.5), (130.9, 134.3), (181.3, 185.4), (196.0, 199.5), (104.5, 107.5), (71.0, 74.0), (158.2, 161.0), (33.0, 36.0)]
font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 18)
TW, TH = 320, 240
S = Image.new("RGB", (6 * TW + 20, len(ST) * TH), (10, 10, 12))


def grab(f, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", f, "-frames:v", "1", "-vf", "crop=1920:1440:320:0,scale=%d:%d" % (TW, TH),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (TW, TH), raw[:TW * TH * 3]) if len(raw) >= TW * TH * 3 else Image.new("RGB", (TW, TH))


for r, (a, b) in enumerate(ST):
    for k in range(3):
        t = a + 0.25 + (b - a - 0.5) * k / 2
        s = [x for x in P if x["start"] <= t < x["end"]][0]
        for j, (lab, f, tt) in enumerate((("cut12", CUT12, t), ("look13", f"{O}/l13_{a}.mp4", t - a))):
            im = grab(f, tt); d = ImageDraw.Draw(im)
            txt = f"{lab} {int(t // 60)}:{t % 60:05.2f} {s['camera']}"
            d.rectangle((0, 0, len(txt) * 9 + 8, 22), fill=(0, 0, 0)); d.text((4, 1), txt, font=font, fill=(255, 220, 60) if j else (190, 190, 190))
            S.paste(im, (k * (2 * TW + 10) + j * TW, r * TH))
S.save(f"{O}/cut12_vs_look13.jpg", quality=88); print("ok")
