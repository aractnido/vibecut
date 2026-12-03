"""Revision 2026-11-27 test: lyric layer over REAL frames (GPU decode) + a contact sheet; draw() every 0.5 s."""
import os, subprocess, sys, time, traceback
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont

V = r"$VIBECUT_ARCHIVE\Videos\02-Hit Me With Your Best Shot.mp4"
OUT = r"$VIBECUT_SHOW_ROOT\_derived\check\board02\impl"
SHEET = r"$VIBECUT_SHOW_ROOT\_derived\check\board02\impl_sheet.jpg"
TIMES = [45.9, 46.8, 53.2, 66.6, 76.9, 125.8, 136.2, 137.2, 137.9, 150.9, 151.07, 151.14, 151.24, 151.5, 152.4,
         153.3, 154.5]
CROP = (560, 30, 1680, 660)                               # board + zone L
W, H = 2560, 1440


def frame(t):
    b = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.4f}", "-i", V, "-frames:v", "1",
                        "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True).stdout
    return Image.frombytes("RGB", (W, H), b).convert("RGBA")


def one(t):
    import lyric_fx_02 as M
    t = round(t * 30) / 30
    im = frame(t)
    ov = M.draw(t, [], 0, 0, 0.5)
    im.alpha_composite(ov)
    im = im.convert("RGB")
    im.save(os.path.join(OUT, f"{t:07.3f}.jpg"), quality=90)
    return t


def sweep(t):
    import lyric_fx_02 as M
    try:
        M.draw(t, [], 0, 0, 0.5)
        return t, None
    except Exception:
        return t, traceback.format_exc()


def sheet(ts):
    tw = 560
    th = tw * (CROP[3] - CROP[1]) // (CROP[2] - CROP[0])
    cols = 4
    rows = (len(ts) + cols - 1) // cols
    sh = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * (th + 8) + 8), (20, 20, 20))
    f = ImageFont.truetype("bahnschrift.ttf", 22)
    for k, t in enumerate(ts):
        im = Image.open(os.path.join(OUT, f"{t:07.3f}.jpg")).crop(CROP).resize((tw, th), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        lab = f"{t:.3f}  f{round(t * 30)}"
        d.rectangle([0, th - 30, 200, th], fill=(0, 0, 0))
        d.text((6, th - 28), lab, font=f, fill=(255, 230, 0))
        sh.paste(im, (8 + (k % cols) * (tw + 8), 8 + (k // cols) * (th + 8)))
    sh.save(SHEET, quality=90)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("all", "frames"):
        with Pool(17) as p:
            ts = p.map(one, TIMES)
        sheet(ts)
        print("sheet", SHEET, flush=True)
    if mode in ("all", "sweep"):
        grid = [k * 0.5 for k in range(0, 362)]
        t0 = time.time()
        with Pool(16) as p:                                  # 62 workers x ~0.6 GB hung the pool
            res = []
            for k, r in enumerate(p.imap(sweep, grid, chunksize=4)):
                res.append(r)
                if k % 60 == 0:
                    print("progress", k, flush=True)
        bad = [(t, e) for t, e in res if e]
        print(f"sweep {len(grid)} times, {len(bad)} errors, {time.time() - t0:.0f}s", flush=True)
        for t, e in bad[:5]:
            print(t, e)
