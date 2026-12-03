"""Plan v5b (the band leader 2026-11-28): after "whatever makes you happy" the camera leaves him: the band leader -> the drummer -> the guitarist, the guitarist
when the riff comes back. Measured: the band leader's line ends ~191.2 (vocal stem); the guitar dips 195.2-196.5 and returns
~197.0-197.4 (other stem). Beat grid: the band leader 189.26-191.21 | the drummer 191.21-196.37 (same phone, its 4K frame is the whole
stage; crop follows the phone's drift, slow push; highlight metering) | the guitarist = v4's GoPro1 GUITAR shot moved to start
196.37 (was 197.46) -> 199.60 | then v4 unchanged (Nikon the band leader CU for "so very special"). Replaces v4's split of this
stretch (the band leader MCU 189.26-194.43 + Nikon GUITAR_HANDS 194.43-197.46)."""
import json, copy
D = r"$VIBECUT_SHOW_ROOT/_derived"
plan = json.load(open(D + "/check/director/15-plan.v4.json", encoding="utf-8")); S = plan["shots"]
k = next(i for i, s in enumerate(S) if abs(s["start"] - 189.26) < 0.05 and s["camera"] == "Phone1-02")
dan, hands, car = S[k], S[k + 1], S[k + 2]
assert hands["framing"] == "GUITAR_HANDS" and car["camera"] == "GoPro1"
a = copy.deepcopy(dan); a.update(end=191.21, dur=round(191.21 - dan["start"], 4))
j = copy.deepcopy(dan); j.update(start=191.21, end=196.37, dur=5.16, subject="DRUMMER", framing="DRUMS", special=[], flash_frames=0,
                                cut="plain (hard)", move="servo zoom in", rect_start_px=[1450, 815, 2210, 1385], rect_end_px=[1560, 840, 2240, 1350],
                                gain_cap=0.85, meter="highlights", bass_facing=None, why="[v5b] the drummer after 'whatever makes you happy', until the riff")
c = copy.deepcopy(car); c.update(start=196.37, dur=round(car["end"] - 196.37, 4), why=car["why"] + " [v5b: starts when the riff returns]")
S[k:k + 3] = [a, j, c]
for i, x in enumerate(S): x["i"] = i
for x, y in zip(S, S[1:]): assert abs(x["end"] - y["start"]) < 1e-6
plan["n_shots"] = len(S)
json.dump(plan, open(D + "/check/director/15-plan.v5b.json", "w", encoding="utf-8"), indent=1)
print([(x["i"], x["start"], x["end"], x["camera"], x["framing"]) for x in S[k - 1:k + 4]])
