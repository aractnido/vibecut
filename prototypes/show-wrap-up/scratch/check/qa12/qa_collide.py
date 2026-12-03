"""Every 0.25 s with text up: overlap (px) of the lyric layer (alpha > 60) with each head box (pose, unpadded) and the
BAND sign box of the shot. Prints the worst frames per line."""
import sys, numpy as np
sys.path[:0] = [r"$VIBECUT_STAGING\scripts", r"$VIBECUT_SHOW_ROOT\lyric_fx", r"$VIBECUT_SHOW_ROOT\_derived\check\qa12"]
import lyric_fx_12 as M
from headlib import P, head
SIGN = {"n3": (585, 20, 870, 330), "n5": (590, 20, 870, 320), "n10": (820, 40, 1090, 330), "n12": (640, 30, 930, 335),
        "n14": (910, 30, 1210, 350), "g1a": (2000, 90, 2230, 400), "g1b": (1960, 100, 2140, 360), "g1c": (1960, 100, 2140, 360),
        "g2": (960, 380, 1240, 640)}
lines = M.all_lines()
hits = []
for k in range(len(P)):
    t = k / 4
    f = M.F(t)
    vis = [ln for ln in lines if M.F(ln["first"]) <= f < M.F(ln["exit"])]
    hang = M._C["hanger"] and M.F(63.73) <= f < M.F(71.19)
    if not vis and not hang and not (107.6 <= t < 109.45):
        continue
    cls_, key = M.shot_at(t)
    img = M.draw(t, [], 875.0 if cls_ in ("V", "SPLIT") else 0.0)
    a = np.asarray(img.getchannel("A")) > 60
    boxes = [("head", head(p["kp"])) for p in P[k]["people"] if head(p["kp"])]
    if key in SIGN:
        boxes.append(("sign", SIGN[key]))
    for nm, b in boxes:
        x0, y0, x1, y1 = [int(round(v)) for v in b]
        x0, y0 = max(0, x0), max(0, y0)
        ov = int(a[y0:y1, x0:x1].sum()) if x1 > x0 and y1 > y0 else 0
        if ov > 0:
            who = ",".join(f"{ln['first']:.2f}" for ln in vis) or ("hanger" if hang else "eyes")
            hits.append((ov, t, nm, (x0, y0, x1, y1), who))
hits.sort(reverse=True)
print(len(hits), "frames with overlap")
for h in hits[:60]:
    print(h)
