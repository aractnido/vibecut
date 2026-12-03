"""03 plan v5 (2026-12-02, band leader): v4 (published cut 9) + the GoPro2 tripod rule (setup/gopro2_tripod.py, traced edge).
Rects are checked as rendered (cut 9 = render_03.py --vhs 0 --new-fps 30, NO --all-wide: 4:3 shots stay 4:3, pillarboxed).
A GoPro2 shot whose rendered rect reaches the tripod: keys as subject -> the keys window x0 1270, y 990-1446 (16:9, keys at its
left edge with guitar beside it, the camera's zoom limit); anything else -> same size, shifted right until it clears the edge
(+ margin + room for the sway). Nothing else changes (GoPro1 shots, times, flashes)."""
import json, copy
D = r"$VIBECUT_SHOW_ROOT\_derived\check\director"
P = json.load(open(D + r"\03-plan.v4.json", encoding="utf-8"))
W, H, MARGIN, SWAY = 3840, 2160, 20, 10


def edge(y):
    if y < 780: return 0
    if y < 990: return 1340
    if y < 1070: return 1245
    if y < 1460: return 1205
    return 1220 + (1490 - 1220) * (y - 1460) / 700


need = lambda r: max(edge(y) for y in range(int(r[1]), int(r[3]) + 1, 5)) + MARGIN
def widen(r):
    cx, h_ = (r[0] + r[2]) / 2, r[3] - r[1]; w_ = min(h_ * 16 / 9, W); h_ = w_ * 9 / 16; cy = (r[1] + r[3]) / 2
    x0_ = min(max(cx - w_ / 2, 0), W - w_); y0_ = min(max(cy - h_ / 2, 0), H - h_)
    return [x0_, y0_, x0_ + w_, y0_ + h_]
KEYS = [1270, 990, 1270 + round(456 * 16 / 9), 1446]
log = []
for s in P["shots"]:
    if s["camera"] != "GoPro2":
        continue
    rs = [s["rect_start_px"], s["rect_end_px"]]
    if all(r[0] >= need(r) for r in rs):
        continue
    old = (s["rect_start_px"], s["rect_end_px"], s.get("aspect"))
    new = []
    for r in rs:
        if r[0] >= need(r):
            new.append([round(v) for v in r]); continue
        if "keys" in s["subject"] and s["subject"] != "band":
            new.append(KEYS); continue
        dx = need(r) + SWAY - r[0]
        new.append([round(r[0] + dx), round(r[1]), round(r[2] + dx), round(r[3])])
    if s["subject"].startswith("keys") and any(r == KEYS for r in new):      # keys window held (no pan out of it)
        new = [KEYS, KEYS] if s["subject"] == "keys" else new
    s["rect_start_px"], s["rect_end_px"] = new[0], new[1]
    if new[0] == KEYS:
        s["aspect"] = "16:9"                      # the keys window is 16:9 (keys at its left, guitar beside: a two-shot)
    s["tripod_fix_1202"] = dict(old_start=old[0], old_end=old[1], old_aspect=old[2])
    log.append(f"{s['i']:2d} {s['start']:7.2f}-{s['end']:7.2f} {s['subject']:14s} {old[0]} -> {new[0]}  end {old[1]} -> {new[1]}")
for s in P["shots"]:                             # 28 pans keys -> guitar: the guitar end in the same 16:9 window
    if s["i"] == 28:
        s["rect_end_px"] = [1370, 951, 2355, 1505]
P["version"] = "v5 (2026-12-02): v4 + GoPro2 tripod rule"
json.dump(P, open(D + r"\03-plan.v5.json", "w", encoding="utf-8"), indent=1)
print("\n".join(log)); print(len(log), "GoPro2 shots changed")
