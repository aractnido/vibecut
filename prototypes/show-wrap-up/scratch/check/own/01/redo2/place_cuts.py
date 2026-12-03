"""Move the plan's cuts so no board line's writing is cut: a cut may not fall in (line start - 0.15, writing done + 0.6).
Candidates: the bar grid first, then half bars, then beats, within +-1.75 s of the cut; nearest wins (bars preferred).
4:3 shots (no board) may not overlap a line between its start and writing done + 0.6. Prints old -> new."""
import json, numpy as np
R = r"$VIBECUT_SHOW_ROOT"
bars = np.array(json.load(open(R + r"\metadata\song_map\01.json"))["bars"])
grid = []
for a, b in zip(bars, bars[1:]):
    grid += [(a + (b - a) * q / 4, (0.0, 0.5, 0.25, 0.5)[q]) for q in range(4)]   # (time, penalty): bar 0, half 0.25, beats 0.5
W = json.load(open(R + r"\_derived\check\own\01\redo2\line_windows.json"))
busy = [(w["start"] - 0.15, w["wdone"] + 0.6, w["id"]) for w in W]
ok = lambda c: not any(a < c < b for a, b, _ in busy)
import importlib.util, sys
spec = importlib.util.spec_from_file_location("p", R + r"\setup\plan_01_redo.py")
src = open(R + r"\setup\plan_01_redo.py", encoding="utf-8").read()
CUTS = eval(src[src.index("CUTS = [") + 7:src.index("]\nEND")] + "]")
G1, G2, AL = "GoPro1", "GoPro2", "Phone2"
F = eval(src[src.index("F = {") + 4:src.index("}\nCUTS")] + "}")
new = [CUTS[0][0]]
for i, (t, fr, why) in enumerate(CUTS[1:], 1):
    if t in (6.34, 211.99) or ok(t):
        new.append(t); continue
    cands = [(abs(g - t) + p, g) for g, p in grid if abs(g - t) <= 1.75 and ok(g) and g > new[-1] + 1.5]
    new.append(round(min(cands)[1], 2) if cands else t)
for i, ((t, fr, why), n) in enumerate(zip(CUTS, new)):
    asp = F[fr][1]; end = new[i + 1] if i + 1 < len(new) else 219.0
    hit = [w for a, b, w in busy if asp == "4:3" and a < end and n < b]
    print(f"{i:2d} {t:7.2f} -> {n:7.2f} {'MOVED' if abs(n - t) > 0.02 else '     '} {fr:6s} {asp} {'4:3 OVER LINE ' + str(hit) if hit else ''}{'' if ok(n) or n in (0, 6.34, 211.99) else ' STILL IN A LINE'}")
json.dump(new, open(R + r"\_derived\check\own\01\redo2\new_cuts.json", "w"))
