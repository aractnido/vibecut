"""14 re-pace (2026-12-02b): cuts only in the gaps between sung lines (on a bar, or at the next line's onset), shots hold whole lines."""
import json, copy, statistics
R = r"$VIBECUT_SHOW_ROOT"; pp = R + r"\_derived\check\director\14-plan.json"
B = json.load(open(R + r"\_derived\check\director\14-plan.pre-1202b.json", encoding="utf-8")); old = B["shots"]
# (start, end, template old shot index, why)
NEW = [(19.34, 25.10, 8, "rows 0-1 held; cut at row 2's onset"),
       (25.10, 28.94, 9, "row 2 (keys high voice 25.3); cut on bar 28.94 after the voice"),
       (28.94, 32.79, 10, "rows 3-4; cut at row 5's onset"),
       (32.79, 36.55, 11, "row 5 (keys high voice 33.7); cut at row 6's onset"),
       (36.55, 42.12, 12, "rows 6-8 held; cut at row 9's onset"),
       (42.12, 48.08, 13, "rows 9-11 (rows 9 and 10 share the RATE dial in one shot); cut at row 12's onset"),
       (48.08, 53.87, 16, "row 12 and its held voice (keys high voice 49.05); cut on bar 53.87"),
       (53.87, 57.70, 17, "row 13 held; cut at row 14's onset"),
       (57.70, 61.58, 20, "row 14: the room answers the refrain (Nikon soft 58.9-91.6); cut on bar 61.58 at row 15's onset"),
       (61.58, 65.91, 21, "row 15 and its held voice; cut on the beat 65.91 before row 16"),
       (65.91, 71.15, 22, "rows 16-17; cut at row 18's onset"),
       (71.15, 75.03, 24, "row 18 (keys high voice 71.5); cut at row 19's onset"),
       (75.03, 78.90, 25, "rows 19-20; cut at row 21's onset"),
       (78.90, 84.76, 26, "row 21 and its held voice; cut at row 22's onset"),
       (84.76, 88.54, 28, "row 22: the room (Nikon soft); cut at row 23's onset"),
       (88.54, 92.45, 29, "row 23 (Nikon soft until 91.6: GoPro1 chest-up 4:3); cut at row 24's onset"),
       (92.45, 96.81, 32, "row 24 and its held voice; cut on the beat 96.81"),
       (96.81, 103.94, 35, "rows 25-26 on the vertical slice (text in the side bands); cut on bar 103.94"),
       (103.94, 107.72, 36, "row 27, bassist on the Nikon; cut on bar 107.72"),
       (107.72, 113.43, 39, "row 28 and its held voice, then the solo starts; cut on bar 113.43")]
NEW2 = [(149.27, 153.04, 57, "row 29 held; cut on bar 153.04"),
        (153.04, 156.87, 59, "row 30: the room sings the last refrain; cut at row 31's onset"),
        (156.87, 160.79, 60, "row 31 (Nikon soft 156.9-159.1); cut at row 32's onset"),
        (160.79, 164.99, 62, "row 32 (keys sings it with him); cut on the beat 164.99"),
        (164.99, 169.20, 66, "row 33; cut at row 34's onset"),
        (169.20, 175.80, 68, "rows 34-35 on the band wide; cut at row 36's onset"),
        (175.80, 179.47, 70, "row 36, bassist on the Nikon; cut at row 37's onset"),
        (179.47, 183.34, 71, "row 37; cut on bar 183.34 at row 38's onset"),
        (183.34, 187.12, 73, "row 38; cut on bar 187.12 after the voice"),
        (187.12, 190.81, 74, "no line (keys high voice 188.3); cut at row 39's onset"),
        (190.81, 198.48, 75, "rows 39-40 held; cut on bar 198.48"),
        (198.48, 202.20, 76, "bass, no line")]
def mk(a, b, k, why):
    s = copy.deepcopy(old[k]); s["start"], s["end"] = a, b
    if "dur" in s: s["dur"] = round(b - a, 2)
    s["redo_1202b"] = f"re-paced (was {old[k]['start']}-{old[k]['end']}): {why}"; return s
shots = [copy.deepcopy(s) for s in old if s["end"] <= 19.35]
shots += [mk(*x) for x in NEW]
shots += [copy.deepcopy(s) for s in old if s["start"] >= 113.42 and s["end"] <= 149.28]
shots += [mk(*x) for x in NEW2]
shots += [copy.deepcopy(s) for s in old if s["start"] >= 202.19]
for i, s in enumerate(shots): s["i"] = i
for p, q in zip(shots, shots[1:]): assert abs(p["end"] - q["start"]) < 1e-6, (p["start"], q["start"])
assert shots[0]["start"] == 0 and abs(shots[-1]["end"] - B["shots"][-1]["end"]) < 1e-6
P = copy.deepcopy(B); P["shots"] = shots; d = [s["end"] - s["start"] for s in shots]
P["n_shots"] = len(shots); P["median_shot_s"] = round(statistics.median(d), 2); P["mean_shot_s"] = round(statistics.mean(d), 2)
P["version"] += " | 1202b re-paced: no cut inside a sung line or before its reading time (band leader 12-02); shots hold whole lines"
json.dump(P, open(pp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(shots), P["median_shot_s"], P["mean_shot_s"])
