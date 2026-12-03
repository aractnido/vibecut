"""Place Phone2's short clips by stage-light colour: her frames (3 points of the clip) against the reference camera
sampled every 0.5 s across the whole song (GPU decode, small frames); score = mean colour-histogram similarity
(hue weighted by saturation x brightness) with the clip's internal timing kept. Top 4 offsets -> picture sheet.
Out: _derived\\check\\phone2_sheet.jpg, phone2_candidates.json"""
import json, os, subprocess
from io import BytesIO
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = r"$VIBECUT_SHOW_ROOT"
STD = os.path.join(ROOT, "_derived", "standard", "Phone2")
t = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))
anchor = {c["song_num"]: c for c in t["cameras"]["anchor"]}
nikon = {c["song_num"]: c for c in t["cameras"].get("Nikon", []) if c["verified"]}
ale = {os.path.basename(c["file"]): c for c in t["cameras"]["Phone2"]}
CLIPS = ["12-Rock you like a Hurricane-02 (the guitarist, the drummer).mp4", "15-Creep-01.mp4", "16-Don't Cry-04 (the guitarist).mp4",
         "18-Smells Like Teen Spirit-10 (the guitarist).mp4"]
FPS = 2.0
SW, SH = 96, 96


def frames(path, fps=FPS, ss=None, dur=None):
    cmd = ["ffmpeg", "-v", "error", "-hwaccel", "cuda"] + (["-ss", f"{ss:.2f}"] if ss is not None else []) + ["-i", path]
    cmd += (["-t", f"{dur:.2f}"] if dur else []) + ["-vf", f"fps={fps},scale={SW}:{SH}", "-f", "rawvideo", "-pix_fmt",
                                                      "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, SH, SW, 3)


def hist(img):
    x = img.reshape(-1, 3).astype(np.float32) / 255
    mx, mn = x.max(1), x.min(1)
    s = (mx - mn) / (mx + 1e-6)
    r, g, b = x.T
    h = np.where(mx == r, (g - b) / (mx - mn + 1e-6) % 6, np.where(mx == g, (b - r) / (mx - mn + 1e-6) + 2,
                                                                     (r - g) / (mx - mn + 1e-6) + 4)) / 6
    w = s * mx
    hh = np.histogram(h, bins=24, range=(0, 1), weights=w)[0]
    return hh / (hh.sum() + 1e-9)


def big(path, sec, w=300, h=300):
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(0, sec):.2f}", "-i", path, "-frames:v", "1",
                        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2",
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    return Image.open(BytesIO(r.stdout)).convert("RGB") if r.stdout else Image.new("RGB", (w, h), (60, 0, 0))


font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 20)
small = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 15)
rows, record = [], []
for i, name in enumerate(CLIPS, 1):
    num = name[:2]
    cp = os.path.join(STD, name)
    cf = frames(cp, fps=FPS)
    pts = sorted({0, len(cf) // 2, max(0, len(cf) - 1)})
    ch = [hist(cf[k]) for k in pts]
    if num in nikon:
        src, shift, cam = nikon[num]["file"], nikon[num]["offset_in_song"], "Nikon"
    else:
        src, shift, cam = anchor[num]["file"], 0.0, "GoPro1"
    rf = frames(src)
    rh = np.array([hist(f) for f in rf])
    # reference index k <-> anchor time k/FPS + shift; clip frame p at clip time p/FPS
    scores = []
    for k in range(len(rf)):
        sim = []
        for p, h in zip(pts, ch):
            q = k + p
            if q >= len(rf):
                break
            sim.append(np.minimum(h, rh[q]).sum())  # histogram intersection
        if len(sim) == len(pts):
            scores.append((float(np.mean(sim)), k / FPS + shift))
    scores.sort(reverse=True)
    picks = []
    for sc, off in scores:
        if all(abs(off - o) > 4.0 for o, _ in picks):
            picks.append((off, f"light {sc:.2f}"))
        if len(picks) == 4:
            break
    mid = len(cf) / FPS / 2
    tile = Image.new("RGB", (300 * 5 + 80, 356), (16, 16, 16))
    tile.paste(big(cp, mid), (0, 50))
    g = ImageDraw.Draw(tile)
    clock = ale.get(name, {}).get("offset_in_song")
    g.text((6, 4), f"{i}. Phone2 {name[:42]}" + (f"   (her clock says {clock + mid:.0f}s)" if clock is not None else ""),
           font=font, fill=(255, 230, 120))
    for j, (off, why) in enumerate(picks):
        at = off + mid
        x = 320 * (j + 1)
        tile.paste(big(src, at - shift), (x, 50))
        g.text((x + 4, 28), f"{chr(97 + j)}) {cam} song time {at:.0f}s  [{why}]", font=small, fill=(210, 210, 210))
        record.append({"n": i, "pick": chr(97 + j), "clip": name, "offset_in_song": round(off, 2), "why": why})
    rows.append(tile)
    print(i, name, [(round(o, 1), w) for o, w in picks], "clock", clock)
sheet = Image.new("RGB", (rows[0].width, sum(r.height + 12 for r in rows)), (0, 0, 0))
y = 0
for r in rows:
    sheet.paste(r, (0, y))
    y += r.height + 12
out = os.path.join(ROOT, "_derived", "check", "phone2_sheet.jpg")
sheet.save(out, quality=88)
json.dump(record, open(os.path.join(ROOT, "_derived", "check", "phone2_candidates.json"), "w"), indent=1)
print("sheet:", out)
