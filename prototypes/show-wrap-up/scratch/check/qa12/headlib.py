import json, math
P = json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\qa12\pose.json"))
def head(kp):
    ok = lambda i: kp[i][2] > 0.3
    pts = [kp[i] for i in range(5) if ok(i)]
    if not pts: return None
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    hw = 40.0
    if ok(3) and ok(4): hw = max(hw, abs(kp[3][0] - kp[4][0]))
    if ok(1) and ok(2): hw = max(hw, 2.2 * abs(kp[1][0] - kp[2][0]))
    if ok(5) and ok(6): hw = max(hw, 0.45 * abs(kp[5][0] - kp[6][0]))
    hw = min(hw, 260.0)
    cx = (min(xs) + max(xs)) / 2
    ey = min(ys)
    return (cx - 0.75 * hw, ey - 1.05 * hw, cx + 0.75 * hw, ey + 0.95 * hw)
def heads_at(t):
    k = int(round(t * 4))
    k = max(0, min(len(P) - 1, k))
    return [h for h in (head(p["kp"]) for p in P[k]["people"]) if h]
