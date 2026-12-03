"""GPU frame grabs for the 06 director plan.
usage: py grab.py sheet CAM t0 t1 step out.jpg        (contact sheet with x/y grid labels)
       py grab.py one CAM t out.jpg [x0 y0 x1 y1 ...]  (full frame, rects drawn)
song time -> file time via cams_06.json offsets."""
import json, subprocess, sys, os, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

CAMS = json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\overnight\cams_06.json", encoding="utf-8"))["cams"]
TMP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tmp")
os.makedirs(TMP, exist_ok=True)


def src(cam, t):
    for f, off, a, b in CAMS[cam]:
        if a <= t <= b:
            return f, t - off
    raise SystemExit(f"{cam} has no coverage at {t}")


def grab(cam, t, w=1920):
    f, ft = src(cam, t)
    out = os.path.join(TMP, f"{cam}_{t:08.2f}_{w}.png")
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{ft:.3f}", "-i", f,
                        "-frames:v", "1", "-vf", f"scale={w}:-2", out], check=True)
    return Image.open(out).convert("RGB")


def grid(im, scale):
    d = ImageDraw.Draw(im)
    for x in range(0, 3840, 320):
        X = int(x * scale); d.line([(X, 0), (X, im.height)], fill=(0, 255, 255), width=1)
        d.text((X + 2, 2), str(x), fill=(0, 255, 255))
    for y in range(0, 2160, 270):
        Y = int(y * scale); d.line([(0, Y), (im.width, Y)], fill=(0, 255, 255), width=1)
        d.text((2, Y + 2), str(y), fill=(0, 255, 255))


if __name__ == "__main__":
    mode, cam = sys.argv[1], sys.argv[2]
    if mode == "sheet":
        t0, t1, step, out = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
        ts = []
        t = t0
        while t <= t1 + 1e-6:
            ts.append(round(t, 2)); t += step
        w = 960
        with ThreadPoolExecutor(8) as ex:
            ims = list(ex.map(lambda t: grab(cam, t, w), ts))
        cols = 3
        rows = (len(ims) + cols - 1) // cols
        H = ims[0].height
        sheet = Image.new("RGB", (cols * w, rows * H))
        for i, (t, im) in enumerate(zip(ts, ims)):
            grid(im, w / 3840)
            ImageDraw.Draw(im).text((w - 120, H - 20), f"{cam} {t:.2f}", fill=(255, 255, 0))
            sheet.paste(im, ((i % cols) * w, (i // cols) * H))
        sheet.save(out, quality=85)
    else:
        t, out = float(sys.argv[3]), sys.argv[4]
        im = grab(cam, t, 1920)
        grid(im, 0.5)
        r = [int(v) for v in sys.argv[5:]]
        d = ImageDraw.Draw(im)
        for i in range(0, len(r), 4):
            d.rectangle([r[i] / 2, r[i + 1] / 2, r[i + 2] / 2, r[i + 3] / 2], outline=(255, 0, 0), width=3)
        im.save(out, quality=88)


def crop_sheet(cam, ts, rect, out, cols=4, w=640):
    with ThreadPoolExecutor(8) as ex:
        ims = list(ex.map(lambda t: grab(cam, t, 1920), ts))
    x0, y0, x1, y1 = [v // 2 for v in rect]
    h = int(w * (y1 - y0) / (x1 - x0))
    rows = (len(ts) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h))
    for i, (t, im) in enumerate(zip(ts, ims)):
        c = im.crop((x0, y0, x1, y1)).resize((w, h))
        d = ImageDraw.Draw(c)
        for x in range(0, 3840, 160):
            if rect[0] <= x <= rect[2]:
                X = int((x - rect[0]) * w / (rect[2] - rect[0])); d.line([(X, 0), (X, 8)], fill=(0, 255, 255))
                if x % 320 == 0: d.text((X + 1, 8), str(x), fill=(0, 255, 255))
        d.text((4, h - 14), f"{cam} {t:.2f}", fill=(255, 255, 0))
        sheet.paste(c, ((i % cols) * w, (i // cols) * h))
    sheet.save(out, quality=85)


if __name__ == "__main__" and sys.argv[1] == "crop":
    pass
