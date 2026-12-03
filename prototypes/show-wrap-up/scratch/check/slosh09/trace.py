import json, sys
import numpy as np
import lyric_annot as LA
import lyric_fx_09 as fx
bars = json.load(open(r"$VIBECUT_SHOW_ROOT\metadata\song_map\09.json"))["bars"]
beat = (bars[-1] - bars[0]) / (len(bars) - 1) / 4
ev = LA.holds(LA.events("09"), beat)
gain = None
pass
rec = []
orig_g, orig_w = fx.draw_glass, fx.draw_wine
fx.draw_glass = lambda *a, **k: (rec.append(("B", k["sl"]["phi"])), orig_g(*a, **k))[1]
fx.draw_wine = lambda *a, **k: (rec.append(("W", k["sl"]["phi"])), orig_w(*a, **k))[1]
for t0, t1 in ((61.1, 65.0), (133.4, 137.6)):
    for t in [float(x) for x in sys.argv[2:]] if t0 < 100 else []:
        rec.clear()
        evs = [x for x in ev if x["start"] - 0.1 <= t <= (x.get("exit") or x["end"]) + 0.6]
        fx.draw(float(t), evs, 0 if t < 100 else 650, 0, beat)
        if rec:
            print("%.3f " % t + " ".join("%s%+6.2f" % r for r in rec))
