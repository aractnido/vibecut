"""CPU check: every placed line box (its whole time on screen) and the sign (per people-map sample) against people and heads"""
import importlib.util, numpy as np
sp = importlib.util.spec_from_file_location("l14", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_14.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
m.dev = "cpu"; L = m.Layer("14"); fr = L.pm.d["frames"]
def inter(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
bad = 0
for it in L.items:
    for bx, ln in zip(it["boxes"], it["lines"]):
        t0 = ln["words"][0]["on"]; t1 = it["off"]
        for f in fr:
            ts = f["t"] + L.S0
            if not (t0 <= ts <= t1):
                continue
            # the drawn extent: box minus its padding (text ~ inner)
            inner = (bx[0] + 30, bx[1] + 20, bx[2] - 30, bx[3] - 20)
            if ln.get("band") and L.shot_at(ts)[2] == "4:3":
                continue
            ignore = ln.get("band")
            hp = [b for b in f["people"] if inter(inner, b) > 0 and not (ignore and (b[2] <= 915 or b[0] >= 1645))]
            hh = [b for b in f["heads"] if inter(inner, b) > 0 and not (ignore and (b[2] <= 915 or b[0] >= 1645))]
            if hp or hh:
                bad += 1; print(f"row {ln['row']} t {ts:.2f} box {inner} people {hp} heads {hh}")
for f in fr:
    ts = f["t"] + L.S0
    if L.sign_on <= ts < L.sign_off:
        sb = L.sign_bbox(ts)
        hit = [b for b in f["people"] + f["heads"] if inter(sb, b) > 0]
        if hit:
            bad += 1; print(f"sign t {ts:.2f} {tuple(int(v) for v in sb)} hits {hit}")
print("overlaps:", bad)
