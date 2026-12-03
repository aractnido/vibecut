"""Verify every shot from the 5 fps 1920x1080 proxies (made with one NVDEC pass): start/mid/end crops of the plan rect."""
import json, os
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\director"; O = D + r"\05_verify"; os.makedirs(O, exist_ok=True)
P = json.load(open(D + r"\05-plan.json"))
OFF = {"GoPro1": 0.0, "GoPro2": 1.142}
N = {c: len(os.listdir(D + rf"\05_proxy\{c}")) for c in OFF}
def frame(cam, t):
    k = min(max(round((t - OFF[cam]) * 5) + 1, 1), N[cam])
    return Image.open(D + rf"\05_proxy\{cam}\{k:05d}.jpg")
def crop(cam, t, r, h=360):
    im = frame(cam, t).crop(tuple(v // 2 for v in r)); return im.resize((max(1, round(im.width * h / im.height)), h))
def lerp(a, b, u): return [round(x + (y - x) * u) for x, y in zip(a, b)]
f = ImageFont.truetype("arial.ttf", 20)
def shot_img(s, tag):
    a, b = s["start"] + 0.1, s["end"] - 0.1; t = {"s": a, "m": (a + b) / 2, "e": b}[tag]; u = {"s": 0, "m": .5, "e": 1}[tag]
    parts = [crop(p["camera"], t, p["rect"]) for p in s["panels"]] if s["panels"] else [crop(s["camera"], t, lerp(s["rect_start_px"], s["rect_end_px"], u))]
    w = sum(p.width for p in parts) + 4 * (len(parts) - 1); out = Image.new("RGB", (w, 360)); x = 0
    for p in parts: out.paste(p, (x, 0)); x += p.width + 4
    return out
rows = []
for s in P["shots"]:
    row = Image.new("RGB", (3 * 645, 360), (20, 20, 20)); x = 0
    for tag in "sme":
        im = shot_img(s, tag)
        if tag == "m": im.save(os.path.join(O, f"{s['i']:02d}_m.jpg"), quality=85)
        im.thumbnail((640, 360)); row.paste(im, (x + (640 - im.width) // 2, 0)); x += 645
    ImageDraw.Draw(row).text((6, 4), f"#{s['i']} {s['start']:.2f}-{s['end']:.2f} {s['camera']} {s['aspect']} {s['subject']} {s['framing']}", fill="yellow", font=f)
    rows.append(row)
for k in range(0, len(rows), 8):
    ch = rows[k:k + 8]; S = Image.new("RGB", (ch[0].width, 360 * len(ch)))
    for n, r in enumerate(ch): S.paste(r, (0, 360 * n))
    S.resize((S.width // 2, S.height // 2)).save(os.path.join(O, f"sheet_{k//8:02d}.jpg"), quality=85)
cols = 8; tw, th = 480, 270; n = len(P["shots"]); C = Image.new("RGB", (cols * tw, ((n + cols - 1) // cols) * th), "black"); d = ImageDraw.Draw(C)
for s in P["shots"]:
    im = Image.open(os.path.join(O, f"{s['i']:02d}_m.jpg")); im.thumbnail((tw, th))
    x, y = (s["i"] % cols) * tw, (s["i"] // cols) * th
    C.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
    m, sec = divmod(s["start"], 60)
    d.rectangle([x, y, x + 150, y + 26], fill="black"); d.text((x + 4, y + 2), f"{s['i']}  {int(m)}:{sec:05.2f}", fill="yellow", font=f)
C.save(D + r"\05-contact.jpg", quality=85)
print("ok", len(rows))
