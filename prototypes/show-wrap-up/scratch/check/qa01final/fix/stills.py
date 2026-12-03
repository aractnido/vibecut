"""Before/after stills of lyric_fx_01 over real frames of the render. usage: stills.py tag t1 t2 ..."""
import sys, os, subprocess, importlib.util, io
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
import lyric_annot as LA
import lyric_fx_01 as NEW
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("lyric_fx_01_orig", os.path.join(HERE, "orig", "lyric_fx_01_orig.py"))
OLD = importlib.util.module_from_spec(spec); spec.loader.exec_module(OLD)
VID = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\01-Summer Of 69.mp4"
ev = LA.holds(LA.events("01"), 0.5)
for e in ev:
    e["panel_w"] = 600.0
def frame(t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", VID, "-frames:v", "1",
                        "-vf", f"scale={NEW.OW}:{NEW.OH}", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    return Image.open(io.BytesIO(r.stdout)).convert("RGBA")
tag = sys.argv[1]
rows = []
for a in sys.argv[2:]:
    t = float(a)
    evs = [x for x in ev if x["start"] - 0.1 <= t <= (x.get("exit") or x["end"]) + 0.5]
    bg = frame(t)
    out = []
    for mod in (OLD, NEW):
        im = bg.copy(); im.alpha_composite(mod.draw(t, evs, 650, 0, 0.5))
        box = (mod.FX0 - 20, mod.FY0 - 20, mod.FX1 + 20, mod.FY1 + 20)
        out.append(im.crop(box).resize(((box[2] - box[0]) * 2, (box[3] - box[1]) * 2), Image.LANCZOS))
    w, h = out[0].size
    row = Image.new("RGB", (2 * w + 10, h + 30), (0, 0, 0))
    row.paste(out[0], (0, 30)); row.paste(out[1], (w + 10, 30))
    ImageDraw.Draw(row).text((8, 6), f"t={t:.2f}  BEFORE | AFTER", fill=(255, 255, 0))
    rows.append(row)
sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)))
y = 0
for r in rows:
    sheet.paste(r, (0, y)); y += r.height
sheet.save(os.path.join(HERE, f"{tag}.jpg"), quality=88)
print("ok", tag)
