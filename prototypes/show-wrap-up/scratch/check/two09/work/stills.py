import sys, os, json
from PIL import Image, ImageDraw
import lyric_annot as LA
import lyric_fx_09 as fx
D = r"$VIBECUT_SHOW_ROOT\_derived\check\two09"
bars = json.load(open(r"$VIBECUT_SHOW_ROOT\metadata\song_map\09.json"))["bars"]
beat = (bars[-1] - bars[0]) / (len(bars) - 1) / 4
ev = LA.holds(LA.events("09"), beat)
out = sys.argv[1]
for i, t in enumerate(sys.argv[2:]):
    bg = Image.open(os.path.join(D, "clean", "c_%s.jpg" % t)).convert("RGBA")
    evs = [x for x in ev if x["start"] - 0.1 <= float(t) <= (x.get("exit") or x["end"]) + 0.6]
    bg.alpha_composite(fx.draw(float(t), evs, 0, 0, beat))
    d = ImageDraw.Draw(bg)
    if out == "dbg":
        d.rectangle([263, 148, 2297, 1292], outline=(0, 255, 0, 255), width=2)
    bg.convert("RGB").save(os.path.join(D, out, "%d-%s.jpg" % (i + 1, t)) if out != "dbg" else os.path.join(D, "work", "dbg-%s.jpg" % t), quality=88)
print("ok")
