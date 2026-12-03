import sys, os, json, glob
from PIL import Image
import lyric_annot as LA
import lyric_fx_09 as fx
D = r"$VIBECUT_SHOW_ROOT\_derived\check\slosh09"
bars = json.load(open(r"$VIBECUT_SHOW_ROOT\metadata\song_map\09.json"))["bars"]
beat = (bars[-1] - bars[0]) / (len(bars) - 1) / 4
ev = LA.holds(LA.events("09"), beat)
ts = sorted(os.path.basename(p)[2:-4] for p in glob.glob(os.path.join(D, "c_*.jpg")))
crops = []
for i, t in enumerate(ts):
    bg = Image.open(os.path.join(D, "c_%s.jpg" % t)).convert("RGBA")
    evs = [x for x in ev if x["start"] - 0.1 <= float(t) <= (x.get("exit") or x["end"]) + 0.6]
    bg.alpha_composite(fx.draw(float(t), evs, 0, 0, beat))
    bg = bg.convert("RGB")
    bg.save(os.path.join(D, "%02d-%s.jpg" % (i + 1, t)), quality=88)
    crops.append(bg.crop((1180, 120, 1860, 480)))
w, h = crops[0].size
cols = 4
sheet = Image.new("RGB", (cols * w, ((len(crops) + cols - 1) // cols) * h))
for i, c in enumerate(crops):
    sheet.paste(c, ((i % cols) * w, (i // cols) * h))
sheet.save(os.path.join(D, "sheet.jpg"), quality=90)
print("ok", ts)
