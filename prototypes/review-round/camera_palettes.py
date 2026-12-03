"""Colour palette per camera, to start tuning the cameras' colour (the band leader 12-01: "let's open the palette of
colors per camera, to start tuning them"). For each camera, frames spread over the show (one per song file, mid-song,
up to 8), each with its 6 dominant colours (median cut), then the camera's overall palette and measured numbers:
black floor (luma p1), mid (median luma), highlights (p99), saturation (mean HSV S), and white balance (mean R/G, B/G
of near-neutral pixels). Frames are decoded on the GPU (NVDEC); the palette maths is tiny (160x90 thumbnails).
Out: _derived/check/color/camera_palettes.jpg + camera_palettes.json. Usage: py setup/camera_palettes.py"""
import glob, json, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = os.environ.get("VIBECUT_SHOW_ROOT", "."); OUT = os.path.join(R, "_derived", "check", "color"); os.makedirs(OUT, exist_ok=True)
CAMS = ["Nikon", "GoPro1", "GoPro2", "Phone1", "Phone2"]
TW, TH, N = 320, 180, 8
F = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", s)


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip()
    return float(r or 0)


def grab(p, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.2f}", "-i", p, "-frames:v", "1",
                          "-vf", f"scale={TW}:{TH}:force_original_aspect_ratio=decrease,pad={TW}:{TH}:(ow-iw)/2:(oh-ih)/2,format=rgb24",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (TW, TH), raw[:TW * TH * 3]) if len(raw) >= TW * TH * 3 else None


def palette(img, k=6):
    q = img.quantize(k, method=Image.Quantize.MEDIANCUT); pal = q.getpalette()[:k * 3]; cnt = sorted(q.getcolors(), reverse=True)
    return [(tuple(pal[i * 3:i * 3 + 3]), c) for c, i in cnt]


def stats(imgs):
    a = np.concatenate([np.asarray(i, np.float32).reshape(-1, 3) / 255 for i in imgs]); a = a[a.max(1) > 0.004]   # drop pad
    y = 0.2126 * a[:, 0] + 0.7152 * a[:, 1] + 0.0722 * a[:, 2]; mx, mn = a.max(1), a.min(1); s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    neu = a[(s < 0.18) & (y > 0.15) & (y < 0.9)]
    wb = (float(np.mean(neu[:, 0] / np.maximum(neu[:, 1], 1e-3))), float(np.mean(neu[:, 2] / np.maximum(neu[:, 1], 1e-3)))) if len(neu) > 50 else (None, None)
    return dict(black_p1=round(float(np.percentile(y, 1)), 3), mid=round(float(np.median(y)), 3), high_p99=round(float(np.percentile(y, 99)), 3),
                sat=round(float(s.mean()), 3), wb_r_over_g=wb[0] and round(wb[0], 3), wb_b_over_g=wb[1] and round(wb[1], 3))


rows, data = [], {}
for cam in CAMS:
    files = sorted(f for f in glob.glob(os.path.join(R, "_derived", "media", cam, "*")) if f.lower().endswith((".mp4", ".mov")) and not os.path.basename(f).startswith("00-"))
    if not files:
        continue
    pick = [files[int(i)] for i in np.linspace(0, len(files) - 1, min(N, len(files)))]
    thumbs = []
    for f in dict.fromkeys(pick):
        d = dur(f); im = grab(f, d * 0.5) if d > 2 else None
        if im is not None:
            thumbs.append((os.path.basename(f)[:2], im))
    allimg = Image.new("RGB", (TW * len(thumbs), TH)); [allimg.paste(im, (k * TW, 0)) for k, (_, im) in enumerate(thumbs)]
    st = stats([im for _, im in thumbs]); pal = palette(allimg, 8)
    data[cam] = dict(stats=st, palette=["#%02x%02x%02x" % c for c, _ in pal], songs=[s for s, _ in thumbs]); rows.append((cam, thumbs, pal, st))
    print(cam, st, flush=True)

W = 260 + N * (TW + 8) + 420; H = len(rows) * (TH + 70) + 20
sheet = Image.new("RGB", (W, H), (22, 22, 24)); d = ImageDraw.Draw(sheet)
for r, (cam, thumbs, pal, st) in enumerate(rows):
    y = 10 + r * (TH + 70); d.text((14, y + 8), cam, font=F(34), fill=(240, 240, 240))
    d.text((14, y + 56), f"black {st['black_p1']}  mid {st['mid']}", font=F(17), fill=(190, 190, 190))
    d.text((14, y + 80), f"high {st['high_p99']}  sat {st['sat']}", font=F(17), fill=(190, 190, 190))
    d.text((14, y + 104), f"WB R/G {st['wb_r_over_g']}  B/G {st['wb_b_over_g']}", font=F(17), fill=(190, 190, 190))
    for k, (song, im) in enumerate(thumbs):
        x = 260 + k * (TW + 8); sheet.paste(im, (x, y)); d.text((x + 6, y + 4), song, font=F(20), fill=(255, 230, 0))
        for j, (c, n) in enumerate(palette(im, 6)):
            d.rectangle([x + j * (TW // 6), y + TH + 4, x + (j + 1) * (TW // 6) - 2, y + TH + 40], fill=c)
    x0 = 260 + N * (TW + 8) + 10; tot = sum(n for _, n in pal); xx = x0
    d.text((x0, y + 4), "camera palette", font=F(18), fill=(200, 200, 200))
    for c, n in pal:
        w = max(8, int(400 * n / tot)); d.rectangle([xx, y + 34, xx + w - 2, y + TH + 40], fill=c); xx += w
sheet.save(os.path.join(OUT, "camera_palettes.jpg"), quality=90)
json.dump(data, open(os.path.join(OUT, "camera_palettes.json"), "w"), indent=1)
print(os.path.join(OUT, "camera_palettes.jpg"))
