"""Frame sheet of every v4 insert for the band leader's OK: per insert, the last frame before it, 4 frames of it, the first after."""
import json, subprocess
from PIL import Image, ImageDraw, ImageFont
D = r"$VIBECUT_SHOW_ROOT/_derived/check/creep_render/v4test"
P = json.load(open(r"$VIBECUT_SHOW_ROOT/_derived/check/director/15-plan.v4.json", encoding="utf-8"))["shots"]
INS = [("Phone3 1 (after 'angel'?)", 13, "t_32.6", 32.6), ("Phone3 2", 37, "t_72.6", 72.6), ("Phone3 3", 63, "t_114.6", 114.6),
       ("the drummer 1", 74, "t_129.6", 129.6), ("the guitarist hands", 97, "t_158.2", 158.2), ("Phone3 4", 112, "t_176.6", 176.6),
       ("the drummer 2", 128, "t_212.8", 212.8)]
font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)
TW, TH = 320, 240
S = Image.new("RGB", (6 * TW, len(INS) * TH)); n = 0
for r, (lab, i, f, t_in) in enumerate(INS):
    s = P[i]; a, b = s["start"], s["end"]
    ts = [a - 0.08] + [a + 0.04 + (b - a - 0.12) * k / 3 for k in range(4)] + [b + 0.08]
    for c, t in enumerate(ts):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % (t - t_in), "-i", f"{D}/{f}.mp4", "-frames:v", "1",
                              "-vf", "crop=1920:1440:320:0,scale=%d:%d" % (TW, TH), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        im = Image.frombytes("RGB", (TW, TH), raw[:TW * TH * 3]) if len(raw) >= TW * TH * 3 else Image.new("RGB", (TW, TH))
        d = ImageDraw.Draw(im); n += 1
        tag = "before" if c == 0 else ("after" if c == 5 else lab)
        txt = "%d  %d:%05.2f  %s" % (n, int(t // 60), t % 60, tag)
        d.rectangle((0, 0, min(TW, len(txt) * 11 + 8), 28), fill=(0, 0, 0)); d.text((4, 2), txt, font=font, fill=(255, 220, 60) if 0 < c < 5 else (170, 170, 170))
        S.paste(im, (c * TW, r * TH))
S.save(f"{D}/v4_inserts.jpg", quality=88); print("ok")
