"""water-sheet: frames of the rendered lyrics video (song time labels): every line while up, both sides of cuts near lines,
every refrain, the sign, the streaks"""
import importlib.util, subprocess, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
sp = importlib.util.spec_from_file_location("l14", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_14.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
m.dev = "cpu"; L = m.Layer("14"); V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\14-Come As You Are.lyrics.mp4"
T = []
for t in (8.0, 14.0, 20.4, 21.5, 22.5, 25.05, 118.0, 135.0):
    T.append((t, "streaks" if t < 19 or t > 100 else "sign"))
for it in L.items:
    T.append(((it["on"] + it["off"]) / 2, f"rows {it['rows'][0]}-{it['rows'][-1]} {it['kind']}"))
    if it["kind"] == "pair":
        T.append((it["trig"] + 1.0, f"rows {it['rows'][0]}-{it['rows'][-1]} smear"))
    for a, b, *_ in L.shots:
        if it["on"] - 0.2 < a < it["off"] + 1.0 and a > 1.5:
            T += [(a - 0.07, f"pre-cut {a:.2f}"), (a + 0.07, f"post-cut {a:.2f}")]
T = sorted({round(t, 2): l for t, l in T}.items())
tiles = []
for t, lab in T:
    f = round((t - L.S0) * 30)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{f / 30:.4f}", "-i", V, "-frames:v", "1", "-vf", "scale=640:360", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE).stdout
    im = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(360, 640, 3)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 250, 20], fill=(0, 0, 0)); d.text((4, 3), f"{t:.2f} {lab}", fill=(255, 255, 0), font=ImageFont.truetype("arial.ttf", 13)); tiles.append(im)
cols = 6; rows = math.ceil(len(tiles) / cols); S = Image.new("RGB", (cols * 640, rows * 360))
for i, im in enumerate(tiles):
    S.paste(im, ((i % cols) * 640, (i // cols) * 360))
S.save(r"$VIBECUT_SHOW_ROOT\_derived\check\own\14\water-sheet.jpg", quality=85); print(len(tiles), "tiles")
