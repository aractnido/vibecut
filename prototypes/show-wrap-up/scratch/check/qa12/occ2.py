import numpy as np, sys
sys.path.insert(0, ".")
from headlib import P, head
shots=[(37.0,42.733,"G1 s1"),(50.4,88.733,"N s3"),(88.733,101.333,"G2 s4"),(101.333,148.767,"N s5"),(148.767,164,"G1 s6"),
       (171.733,176.467,"N s8"),(184.1,191.7,"N s10"),(191.7,221.967,"G1 s11"),(221.967,248.733,"N s12"),(252.567,256.4,"N s14")]
C = 80
for t0, t1, name in shots:
    ks = [k for k in range(len(P)) if t0 + 0.1 <= k / 4 < t1 - 0.1]
    occ = np.zeros((1440 // C, 2560 // C))
    for k in ks:
        m = np.zeros_like(occ, bool)
        for p in P[k]["people"]:
            h = head(p["kp"])
            if not h: continue
            x0, y0, x1, y1 = h[0] - 20, h[1] - 20, h[2] + 20, h[3] + 20
            m[max(0, int(y0 // C)):max(0,int(y1 // C) + 1), max(0, int(x0 // C)):max(0,int(x1 // C) + 1)] = True
        occ += m
    occ /= max(1, len(ks))
    print(name, len(ks))
    print("     " + "".join(f"{x:<4d}" for x in range(0, 2560, 160)))
    for y in range(0, 11):
        print(f"{y*C:4d} " + "".join(("##" if v > 0.05 else ("++" if v > 0.01 else ("..") if v > 0 else "  ")) for v in occ[y]))
