import sys, os, json, importlib.util
from PIL import Image, ImageDraw
import lyric_annot as LA
D = r"$VIBECUT_SHOW_ROOT\_derived\check\qa09\fix"
def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
old = load("fx09_old", os.path.join(D, "lyric_fx_09.before.py"))
import lyric_fx_09 as new
import lyric_fx_base as B
NEWBOX = {k: v for k, v in B.PIC_BOXES.items() if k.startswith("09")}
OLDBOX = {"09" + k: v for k, v in old.BOXES.items()}
bars = json.load(open(r"$VIBECUT_SHOW_ROOT\metadata\song_map\09.json"))["bars"]
beat = (bars[-1] - bars[0]) / (len(bars) - 1) / 4
ev = LA.holds(LA.events("09"), beat)
cuts = [(0, 18.533, 0), (18.533, 34.3, 875), (34.3, 64.967, 0), (64.967, 72.467, 875), (72.467, 78.8, 0), (78.8, 93.3, 875),
        (93.3, 128.867, 0), (128.867, 144.867, 875), (144.867, 201.433, 0), (201.433, 208.9, 875), (208.9, 240, 0)]
def side(t): return next(s for a, b, s in cuts if a <= t < b)
def frame(mod, boxes, t):
    B.PIC_BOXES.update(boxes)
    evs = [x for x in ev if x["start"] - 0.1 <= t <= (x.get("exit") or x["end"]) + 0.6]
    return mod.draw(t, evs, side(t), 0, beat)
def comp(t, mod, boxes):
    bg = Image.open(os.path.join(D, "clean", "c_%s.jpg" % t)).convert("RGBA")
    bg.alpha_composite(frame(mod, boxes, float(t)))
    d = ImageDraw.Draw(bg)
    if side(float(t)) == 0:
        d.rectangle([263, 148, 2297, 1292], outline=(0, 255, 0, 255), width=2)
    return bg.convert("RGB")
name = sys.argv[1]; ts = sys.argv[2:]
W = Image.new("RGB", (2560, 720 * len(ts)))
for i, t in enumerate(ts):
    a, b = comp(t, old, OLDBOX), comp(t, new, NEWBOX)
    for j, im in enumerate((a, b)):
        ImageDraw.Draw(im).text((300, 1300), ("BEFORE " if j == 0 else "AFTER ") + t, fill=(255, 255, 0), font_size=70)
        W.paste(im.resize((1280, 720)), (j * 1280, i * 720))
W.save(os.path.join(D, name + ".jpg"), quality=85)
print("ok", name)
