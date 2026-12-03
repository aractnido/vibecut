"""every shown line of layer_14: its text box vs heads/people on the people map over its whole time on screen; cuts it straddles"""
import sys, json
sys.path[:0] = [r"$VIBECUT_SHOW_ROOT\setup\layers", r"$VIBECUT_SHOW_ROOT\setup"]
import layer_14 as LY
L = LY.Layer("14"); S0 = L.S0; out = []
def ov(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
for e in L.lines:
    bx = [min(w["cx"] - w["w"] / 2 for w in e["words"]), min(w["cy"] - w["size"] * 0.37 for w in e["words"]),
          max(w["cx"] + w["w"] / 2 for w in e["words"]), max(w["cy"] + w["size"] * 0.37 for w in e["words"])]
    t0, t1 = e["on"] - S0 + 0.15, e["off"] - S0 - 0.15
    hd = sum(1 for h in L.pm.heads(t0, t1) if ov(bx, h) > 0); pp = max([ov(bx, p) / ((bx[2] - bx[0]) * (bx[3] - bx[1])) for p in L.pm.people(t0, t1)] or [0])
    cuts = [round(c, 2) for c in L.pm.cut_in(t0 + 0.05, t1 - 0.05)]
    hand = e["i"] in LY.TEXT
    print(f"row {e['i']:2d} {'HAND' if hand else 'auto'} {e['act']:8s} song {e['on']:6.2f}-{e['off']:6.2f} box {[int(v) for v in bx]} heads_hit {hd} people_frac {pp:.2f} cuts {cuts}")
    out.append(dict(row=e["i"], on=e["on"], off=e["off"], box=bx, heads=hd, people=pp, cuts=cuts, hand=hand))
shown = {e["i"] for e in L.lines}
print("not shown:", sorted(set(L.rows) - shown))
json.dump(out, open(r"$VIBECUT_SHOW_ROOT\_derived\check\own\14\work\boxes.json", "w"), indent=1)
