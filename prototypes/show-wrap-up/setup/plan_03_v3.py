"""03 plan v3 = plan v2 + the band director's zoom picks from zoom_picker.py (_derived/check/zoomtool/03-zoom-picks.json).
Same cuts. A picked shot takes its aspect and start/end rects from the pick; GoPro2 picks are in lens-corrected 4K pixels
(rect_space "corrected", the renderer does not map them again).
Usage: python plan_03_v3.py  ->  _derived/check/director/03-plan.v3.json"""
import json, math
D = r"$VIBECUT_SHOW_ROOT\_derived\check"
P = json.load(open(D + r"\director\03-plan.v2.json", encoding="utf-8"))
K = json.load(open(D + r"\zoomtool\03-zoom-picks.json", encoding="utf-8"))
n = 0
for s in P["shots"]:
    k = K.get(str(s["i"]))
    if not k:
        continue
    s["aspect"], s["rect_start_px"], s["rect_end_px"] = k["aspect"], k["r0"], k["r1"]
    if s["camera"] == "GoPro2":
        s["rect_space"] = "corrected"
    s["rate_log_per_s"] = round(math.log((k["r1"][2] - k["r1"][0]) / (k["r0"][2] - k["r0"][0])) / max(s["end"] - s["start"], 1e-3), 4)
    s["picked"] = True; n += 1
P["version"] = "v3 (2026-11-29): v2 + zoom picks"
json.dump(P, open(D + r"\director\03-plan.v3.json", "w", encoding="utf-8"), indent=1)
print(n, "picked shots ->", D + r"\director\03-plan.v3.json")
