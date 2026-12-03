"""Verify shots from cached 1920x1080 full frames (GPU seek grabs, cached by cam+time so reframing needs no re-grab).
Grabs: every shot's mid; start/end too for GoPro2 shots and panels (blockers move)."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\director"; O = D + r"\05_verify"; C = D + r"\05_frames\cache"
os.makedirs(O, exist_ok=True); os.makedirs(C, exist_ok=True)
P = json.load(open(D + r"\05-plan.json"))
OFF = {"GoPro1": 0.0, "GoPro2": 1.142}
SRC = {c: R + rf"\_derived\media\{c}\05-You Shook Me All Night Long.mp4" for c in OFF}
def path(cam, t): return os.path.join(C, f"{cam}_{t:07.1f}.jpg")
def times(s):
    a, b = round(s["start"] + 0.15, 1), round(s["end"] - 0.15, 1); m = round((s["start"] + s["end"]) / 2, 1)
    cams = [p["camera"] for p in s["panels"]] if s["panels"] else [s["camera"]]
    out = {"m": m}
    if s["panels"] or s["camera"] == "GoPro2": out.update(s=a, e=b)
    return cams, out
need = set()
for s in P["shots"]:
    cams, ts = times(s)
    for c in cams:
        for t in ts.values(): need.add((c, max(t, OFF[c] + 0.1)))
todo = [n for n in sorted(need) if not os.path.exists(path(*n))]
print("grabs", len(todo), "of", len(need), flush=True)
def g(n):
    cam, t = n
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t-OFF[cam]:.3f}", "-i", SRC[cam], "-frames:v", "1",
                    "-vf", "scale=1920:1080", "-q:v", "3", path(cam, t)])
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 3) as ex:
    for k, _ in enumerate(ex.map(g, todo)):
        if k % 10 == 0: print(k, flush=True)
def lerp(a, b, u): return [round(x + (y - x) * u) for x, y in zip(a, b)]
def crop(cam, t, r, h=360):
    im = Image.open(path(cam, max(t, OFF[cam] + 0.1))).crop(tuple(v // 2 for v in r))
    return im.resize((max(1, round(im.width * h / im.height)), h))
f = ImageFont.truetype("arial.ttf", 20)
rows = []
for s in P["shots"]:
    cams, ts = times(s)
    row = Image.new("RGB", (3 * 645, 360), (20, 20, 20))
    for k, tag in enumerate("sme"):
        if tag not in ts: continue
        u = {"s": 0, "m": .5, "e": 1}[tag]; t = ts[tag]
        parts = [crop(p["camera"], t, p["rect"]) for p in s["panels"]] if s["panels"] else [crop(s["camera"], t, lerp(s["rect_start_px"], s["rect_end_px"], u))]
        w = sum(p.width for p in parts) + 4 * (len(parts) - 1); im = Image.new("RGB", (w, 360)); x = 0
        for p in parts: im.paste(p, (x, 0)); x += p.width + 4
        if tag == "m": im.save(os.path.join(O, f"{s['i']:02d}_m.jpg"), quality=85)
        im.thumbnail((640, 360)); row.paste(im, (k * 645 + (640 - im.width) // 2, 0))
    ImageDraw.Draw(row).text((6, 4), f"#{s['i']} {s['start']:.2f}-{s['end']:.2f} {s['camera']} {s['aspect']} {s['subject']} {s['framing']}", fill="yellow", font=f)
    rows.append(row)
for k in range(0, len(rows), 8):
    ch = rows[k:k + 8]; S = Image.new("RGB", (ch[0].width, 360 * len(ch)))
    for n, r in enumerate(ch): S.paste(r, (0, 360 * n))
    S.resize((S.width // 2, S.height // 2)).save(os.path.join(O, f"sheet_{k//8:02d}.jpg"), quality=85)
cols = 8; tw, th = 480, 270; n = len(P["shots"]); CS = Image.new("RGB", (cols * tw, ((n + cols - 1) // cols) * th), "black"); d = ImageDraw.Draw(CS)
for s in P["shots"]:
    im = Image.open(os.path.join(O, f"{s['i']:02d}_m.jpg")); im.thumbnail((tw, th))
    x, y = (s["i"] % cols) * tw, (s["i"] // cols) * th
    CS.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
    m, sec = divmod(s["start"], 60)
    d.rectangle([x, y, x + 150, y + 26], fill="black"); d.text((x + 4, y + 2), f"{s['i']}  {int(m)}:{sec:05.2f}", fill="yellow", font=f)
CS.save(D + r"\05-contact.jpg", quality=85)
print("ok", len(rows))
