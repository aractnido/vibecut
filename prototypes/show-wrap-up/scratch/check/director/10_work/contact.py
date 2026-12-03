"""Contact sheet for the 07 plan from the 2 fps half-res frame dumps (f1 = GoPro1, f2 = GoPro2, index = song t * 2).
usage: contact.py [out.jpg] [mode: mid|sme]   sme = start/mid/end per shot (verification)"""
import json, sys, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = r"$VIBECUT_SHOW_ROOT"; W = R + r"\_derived\check\director\10_frames"
P = json.load(open(os.environ.get("PLAN") or (R + "/_derived/check/director/10-plan.json")))
out = sys.argv[1] if len(sys.argv) > 1 else R + r"\_derived\check\director\10-contact.jpg"
mode = sys.argv[2] if len(sys.argv) > 2 else "mid"
import os
TW = int(os.environ.get("TW", 480)); TH = TW * 9 // 16
F = ImageFont.truetype("arial.ttf", 20)
def frame(cam, t):
    d = "f1" if cam == "GoPro1" else "f2"
    n = int(round(t * 2)); n = max(0, min(n, 467 if d == "f1" else 461))
    return Image.open(f"{W}\\{d}\\{n:04d}.jpg")
def crop(im, r):
    return im.crop(tuple(int(v / 2) for v in r))
def lerp(a, b, u):
    u = u * u * u * (u * (u * 6 - 15) + 10)
    za, zb = math.log(a[3] - a[1]), math.log(b[3] - b[1])
    h = math.exp(za + (zb - za) * u); w = h * (a[2] - a[0]) / (a[3] - a[1])
    cx = (a[0] + a[2]) / 2 + ((b[0] + b[2]) / 2 - (a[0] + a[2]) / 2) * u
    cy = (a[1] + a[3]) / 2 + ((b[1] + b[3]) / 2 - (a[1] + a[3]) / 2) * u
    return [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
def render(s, t):
    u = (t - s["start"]) / max(1e-6, s["dur"])
    if s["panels"]:
        n = len(s["panels"]); img = Image.new("RGB", (TW, TH)); pw = TW // n
        for k, p in enumerate(s["panels"]):
            img.paste(crop(frame(p["camera"], t), p["rect"]).resize((pw - 2, TH)), (k * pw, 0))
        return img
    cam = s["camera"]; fr = frame(cam, t); r = lerp(s["rect_start_px"], s["rect_end_px"], u)
    c = crop(fr, r)
    if s["aspect"] == "9:16":
        bg = c.resize((TW, int(TW * c.height / c.width))).crop((0, 0, TW, TH)).filter(ImageFilter.GaussianBlur(12))
        bg = Image.eval(bg, lambda v: int(v * 0.45))
        vw = int(TH * 9 / 16); bg.paste(c.resize((vw, TH)), ((TW - vw) // 2, 0)); return bg
    return c.resize((TW, TH))
shots = P["shots"]
if mode == "mid":
    cols = 6; rows = math.ceil(len(shots) / cols)
    S = Image.new("RGB", (cols * TW, rows * (TH + 26)), "black"); d = ImageDraw.Draw(S)
    for k, s in enumerate(shots):
        x, y = (k % cols) * TW, (k // cols) * (TH + 26)
        S.paste(render(s, s["thumb_t"]), (x, y + 26))
        m, sec = divmod(s["start"], 60)
        d.text((x + 4, y + 2), f"{s['i']}  {int(m)}:{sec:05.2f}  {s['camera']} {s['subject']} {s['aspect']}", fill="yellow", font=F)
else:
    a = int(sys.argv[3]) if len(sys.argv) > 3 else 0; b = int(sys.argv[4]) if len(sys.argv) > 4 else len(shots)
    sel = shots[a:b]; TWs = TW
    S = Image.new("RGB", (3 * TW, len(sel) * (TH + 26)), "black"); d = ImageDraw.Draw(S)
    for k, s in enumerate(sel):
        y = k * (TH + 26)
        for j, t in enumerate([s["start"] + 0.05, s["thumb_t"], s["end"] - 0.1]):
            S.paste(render(s, t), (j * TW, y + 26))
        d.text((4, y + 2), f"{s['i']}  {s['start']:.2f}-{s['end']:.2f}  {s['camera']} {s['subject']} {s['aspect']} {s['zoom_start']}-{s['zoom_end']}x", fill="yellow", font=F)
S.save(out, quality=82)
print(out, S.size)
