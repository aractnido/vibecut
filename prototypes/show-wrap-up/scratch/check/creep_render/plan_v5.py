"""Plan v5 = v4 + the drummer at 3:12 (the band leader 2026-11-28: "in around 03:12, can you put the drummer"). Shot v4 #119 (Phone1-02,
the band leader MCU, 189.26-194.43) is split on the beat grid: the band leader 189.26-191.85 | the drummer 191.85-193.14 (bar start, 2 beats,
between the kick runs at 191.1-191.4 and 193.8-194.4) | the band leader 193.14-194.43. the drummer from the same phone (its 4K frame is
the whole stage there), crop following the phone's drift with a slow push; highlight metering + gain cap as the other
the drummer inserts. Every other shot identical to v4."""
import json, copy
D = r"$VIBECUT_SHOW_ROOT/_derived"
plan = json.load(open(D + "/check/director/15-plan.v4.json", encoding="utf-8")); S = plan["shots"]
k = next(i for i, s in enumerate(S) if abs(s["start"] - 189.26) < 0.05 and s["camera"] == "Phone1-02")
s = S[k]
a = copy.deepcopy(s); a.update(end=191.85, dur=round(191.85 - s["start"], 4))
j = copy.deepcopy(s); j.update(start=191.85, end=193.14, dur=1.29, subject="DRUMMER", framing="DRUMS", special=[], flash_frames=0,
                              cut="plain (hard)", move="servo zoom in", rect_start_px=[1450, 815, 2210, 1385], rect_end_px=[1520, 845, 2220, 1370],
                              gain_cap=0.85, meter="highlights", bass_facing=None, why="[v5] the drummer at 3:12 (the band leader's request), between the kick runs")
b = copy.deepcopy(s); b.update(start=193.14, dur=round(s["end"] - 193.14, 4))
S[k:k + 1] = [a, j, b]
for i, x in enumerate(S): x["i"] = i
for x, y in zip(S, S[1:]): assert abs(x["end"] - y["start"]) < 1e-6
plan["n_shots"] = len(S)
json.dump(plan, open(D + "/check/director/15-plan.v5.json", "w", encoding="utf-8"), indent=1)
print(len(S), "shots;", [(x["i"], x["start"], x["end"], x["camera"], x["framing"]) for x in S[k:k + 3]])
