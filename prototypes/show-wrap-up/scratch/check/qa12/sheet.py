"""Lyric layer composited on real frames of the no-lyrics render -> a contact sheet. Usage: sheet.py out.jpg t1 t2 ..."""
import os, subprocess, sys
sys.path[:0] = [r"$VIBECUT_STAGING\scripts", r"$VIBECUT_SHOW_ROOT\lyric_fx"]
from PIL import Image, ImageDraw, ImageFont
import lyric_fx_12 as M
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\12-Rock you like a Hurricane.mp4"
D = r"$VIBECUT_SHOW_ROOT\_derived\check\qa12\frames"
out, ts = sys.argv[1], [float(x) for x in sys.argv[2:]]
procs = []
for t in ts:
    p = os.path.join(D, f"x_{t:.3f}.png")
    if not os.path.exists(p):                     # frame-exact: the frame index F(t) of the 30 fps render
        procs.append(subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{M.F(t) / 30:.4f}", "-i", V,
                                       "-frames:v", "1", p]))
for p in procs:
    p.wait()
TW, TH = 1280, 720
cols = 3 if len(ts) > 4 else len(ts)
rows = (len(ts) + cols - 1) // cols
S = Image.new("RGB", (cols * TW, rows * TH), (0, 0, 0))
fn = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 34)
for i, t in enumerate(ts):
    fr = Image.open(os.path.join(D, f"x_{t:.3f}.png")).convert("RGBA")
    cls_, key = M.shot_at(t)
    lay = M.draw(t, [], 875.0 if cls_ in ("V", "SPLIT") else 0.0)
    fr.alpha_composite(lay)
    tile = fr.convert("RGB").resize((TW, TH), Image.LANCZOS)
    d = ImageDraw.Draw(tile)
    d.rectangle((0, TH - 46, 330, TH), fill=(0, 0, 0))
    d.text((10, TH - 42), f"{t:.2f}  {cls_} {key or ''}", font=fn, fill=(255, 230, 0))
    S.paste(tile, ((i % cols) * TW, (i // cols) * TH))
S.save(out, quality=88)
print(out)
