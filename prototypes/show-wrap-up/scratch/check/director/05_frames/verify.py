"""Grab every shot at start/mid/end (panels: mid per panel), crop to the plan rect, compose; GPU decode."""
import json, subprocess, os, sys, io
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; O = R + r"\_derived\check\director\05_verify"; os.makedirs(O, exist_ok=True)
P = json.load(open(R + r"\_derived\check\director\05-plan.json"))
OFF = {"GoPro1": 0.0, "GoPro2": 1.142}
SRC = {c: R + rf"\_derived\media\{c}\05-You Shook Me All Night Long.mp4" for c in OFF}
def lerp(a, b, u): return [round(x + (y - x) * u) for x, y in zip(a, b)]
def grab(cam, t, rect, h=360):
    x0, y0, x1, y1 = rect
    t = min(max(t, OFF[cam] + 0.05), 224.9 if cam == "GoPro1" else 223.1)
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t-OFF[cam]:.3f}", "-i", SRC[cam], "-frames:v", "1",
                        "-vf", f"crop={x1-x0}:{y1-y0}:{x0}:{y0},scale=-2:{h}", "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "3", "-"], capture_output=True)
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")
jobs = []
for s in P["shots"]:
    a, b = s["start"] + 0.1, s["end"] - 0.1
    if s["panels"]:
        jobs.append((s["i"], "m", [(p["camera"], (a + b) / 2, p["rect"]) for p in s["panels"]]))
        jobs.append((s["i"], "s", [(p["camera"], a, p["rect"]) for p in s["panels"]]))
        jobs.append((s["i"], "e", [(p["camera"], b, p["rect"]) for p in s["panels"]]))
    else:
        for tag, u, t in (("s", 0, a), ("m", .5, (a + b) / 2), ("e", 1, b)):
            jobs.append((s["i"], tag, [(s["camera"], t, lerp(s["rect_start_px"], s["rect_end_px"], u))]))
def run(j):
    i, tag, parts = j
    ims = [grab(*p) for p in parts]
    w = sum(im.width for im in ims) + 4 * (len(ims) - 1)
    out = Image.new("RGB", (w, 360)); x = 0
    for im in ims: out.paste(im, (x, 0)); x += im.width + 4
    out.save(os.path.join(O, f"{i:02d}_{tag}.jpg"), quality=85)
with ThreadPoolExecutor(6) as ex: list(ex.map(run, jobs))
# sheets: one row per shot (s | m | e), 8 shots per sheet; contact = mids
f = ImageFont.truetype("arial.ttf", 20)
rows = []
for s in P["shots"]:
    ims = [Image.open(os.path.join(O, f"{s['i']:02d}_{t}.jpg")) for t in "sme"]
    W = 3 * 640 + 10; row = Image.new("RGB", (W, 360), (20, 20, 20)); x = 0
    for im in ims:
        im.thumbnail((640, 360)); row.paste(im, (x + (640 - im.width) // 2, 0)); x += 645
    d = ImageDraw.Draw(row); d.text((6, 4), f"#{s['i']} {s['start']:.2f}-{s['end']:.2f} {s['camera']} {s['aspect']} {s['subject']} {s['framing']}", fill="yellow", font=f)
    rows.append(row)
for k in range(0, len(rows), 8):
    ch = rows[k:k + 8]; S = Image.new("RGB", (ch[0].width, 360 * len(ch)))
    for n, r in enumerate(ch): S.paste(r, (0, 360 * n))
    S.resize((S.width // 2, S.height // 2)).save(os.path.join(O, f"sheet_{k//8:02d}.jpg"), quality=85)
# contact sheet
cols = 8; tw, th = 480, 270; n = len(P["shots"]); C = Image.new("RGB", (cols * tw, ((n + cols - 1) // cols) * th), "black"); d = ImageDraw.Draw(C)
for s in P["shots"]:
    im = Image.open(os.path.join(O, f"{s['i']:02d}_m.jpg")); im.thumbnail((tw, th))
    x, y = (s["i"] % cols) * tw, (s["i"] // cols) * th
    C.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
    m, sec = divmod(s["start"], 60)
    d.rectangle([x, y, x + 150, y + 26], fill="black"); d.text((x + 4, y + 2), f"{s['i']}  {int(m)}:{sec:05.2f}", fill="yellow", font=f)
C.save(R + r"\_derived\check\director\05-contact.jpg", quality=85)
print("ok")
