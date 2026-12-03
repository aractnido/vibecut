"""21 Zombie, band leader 2026-12-02 (second note): "no time to read" -> cuts fall in the breaks between sung lines, and
"around 7 seconds per scene, no hurry". Re-paced from 80 shots (~3 s) to 40 shots (~6 s), every cut on a bar line and
in a vocal gap (timing/21.json), except one deliberate carry-over (241.37, after the last plea is sung; the line stays
formed in place). Framings are reused from the previous plan (shot index in "from_1202"), keeping his earlier notes:
the guitarist's song, keys on the choruses, bass only in a few chorus/dance moments, phone shots = band zoom 4:3,
GoPro2 = room framings right of the tripod. Backup: 21-plan.pre-1202b.json. Usage: py setup/plan_21_1202b.py"""
import json
D = r"$VIBECUT_SHOW_ROOT\_derived\check\director"
P = json.load(open(D + r"\21-plan.pre-1202b.json", encoding="utf-8"))
OLD = P["shots"]; FPS = 29.97003
# (start, end, old shot to copy the framing from, why)
NEW = [
    (0.00, 5.13, 0, "count-in over the band wide, slow push; title"),
    (5.13, 13.38, 5, "intro stabs and the build: the guitarist, slow push (5.5 bars)"),
    (13.38, 19.36, 15, "the loud chorus riff: guitar + keys, 4 bars"),
    (19.36, 25.36, 12, "riff continues: guitar and drums split, 4 bars"),
    (25.36, 31.39, 4, "drums on the riff's second half, slow push, 4 bars (the Nikon keys crop had two dancers in front)"),
    (31.39, 37.38, 56, "the riff winds down to the verse: the room, slow push, 4 bars"),
    (37.38, 44.87, 18, "verse 1, the singer: rows 0-1 whole in one shot; cut 0.8 s after row 1 ends"),
    (44.87, 52.34, 19, "phone band zoom (band leader: celu band zoom), row 2 unshown; 5 bars"),
    (52.34, 59.84, 28, "row 3 whole; cut in the gap 59.30-60.59"),
    (59.84, 65.86, 24, "row 4 (the lie) whole on the band wide, slow pull; cut 1.4 s after it ends"),
    (65.86, 71.87, 25, "phone band zoom after the phone's move (63-65); row 5 unshown, ends 70.80"),
    (71.87, 76.38, 26, "pre-chorus: drums; row 6 unshown inside; cut before row 7 comes on (77.55)"),
    (76.38, 82.37, 27, "row 7 (the clock) whole on the singer; cut 1.9 s after"),
    (82.37, 89.87, 30, "rows 8-9 (running out): phone band zoom (side band text), 5 bars"),
    (89.87, 95.88, 41, "chorus 1: keys + guitar (keys on the chorus), row 10 whole (Nikon gk had the crowd in front)"),
    (95.88, 101.89, 56, "row 11 (the world keeps turning) over the room; cut in the 1 s gap before row 12"),
    (101.89, 107.87, 36, "row 12 (the zombie word) on the singer's face, front"),
    (107.87, 115.36, 34, "row 13, the plea (three wants): the whole band incl. bass on the chorus, 5 bars"),
    (115.36, 121.39, 18, "row 14 (the escape) on the singer; cut in the gap before row 15"),
    (121.39, 125.87, 0, "row 15 (the crash) on the band wide, held"),
    (125.87, 131.85, 42, "phone band zoom (after the phone's move at 121-123); row 16 unshown"),
    (131.85, 137.86, 43, "row 17 unshown, the singer; cut in the 0.6 s gap before row 18"),
    (137.86, 143.88, 53, "row 18 (blank stare) on the singer from the side"),
    (143.88, 149.87, 45, "phone band zoom, row 19 unshown"),
    (149.87, 155.86, 48, "the hush: drums, row 20 unshown"),
    (155.86, 161.85, 50, "row 21 unshown, the singer"),
    (161.85, 169.34, 58, "pre-chorus 2, rows 22-23 unshown, 5 bars"),
    (169.34, 173.89, 57, "chorus 2: keys + guitar, row 24 unshown"),
    (173.89, 179.84, 56, "the room listens (row 25 unshown), slow push"),
    (179.84, 185.84, 70, "keys + guitar on the chorus, row 26 unshown"),
    (185.84, 193.40, 69, "row 27 (the plea) whole on the singer, 5 bars; cut after it has faded"),
    (193.40, 197.86, 62, "the extended chorus: the bass player's dance (kept from 12-02)"),
    (197.86, 203.84, 68, "the room in the instrumental; cut before row 28 comes on"),
    (203.84, 209.84, 67, "row 28 whole: keys + guitar on the chorus"),
    (209.84, 215.79, 66, "row 29 unshown, the singer from the side"),
    (215.79, 221.85, 73, "row 30 (who he will become) whole on the singer's face"),
    (221.85, 227.89, 72, "the turn, row 31 whole: guitar + keys + bass panels"),
    (227.89, 233.87, 78, "last chorus, row 32 whole: keys + guitar"),
    (233.87, 241.37, 69, "row 33, the last plea, whole on the singer; cut after it is sung"),
    (241.37, 248.80, 79, "the room, slow pull out; row 33 stays formed in place and empties (no answer)"),
]
shots = []
for i, (a, b, j, why) in enumerate(NEW):
    s = json.loads(json.dumps(OLD[j]))
    s.update(i=i, start=a, end=b, dur=round(b - a, 2), start_frame=int(round(a * FPS)), end_frame=int(round(b * FPS)),
             from_1202=j, why=f"[12-02b re-pace: ~6 s shots, cuts in the lyric gaps] {why}. Framing from shot {j}: " + (OLD[j].get("why") or "")[:160])
    if "file_t_start" in s and s.get("source_file"):
        off = {"GoPro1": 0.0, "GoPro2": 1.137, "Nikon": 4.785, "Phone1": 41.21}[s["camera"]]
        s["file_t_start"] = round(a - off, 3)
    if s.get("thumb_t") is not None:
        s["thumb_t"] = round((a + b) / 2, 2)
    shots.append(s)
for x, y in zip(shots, shots[1:]):
    assert abs(x["end"] - y["start"]) < 1e-6
for s in shots:
    if s["camera"] == "Phone1":
        assert 41.21 <= s["start"] and s["end"] <= 150.27, s["i"]
P["shots"] = shots
d = [s["end"] - s["start"] for s in shots]
P["n_shots"] = len(shots); P["mean_shot_s"] = round(sum(d) / len(d), 2); P["median_shot_s"] = round(sorted(d)[len(d) // 2], 2)
P["version"] = "v3 2026-12-02b re-paced (band leader: cut in the lyric breaks, ~7 s a scene)"
P["redo_1202b"] = ("band leader 12-02 (2nd): 'you cut when things are half way displaying ... no time to read' and 'around 7 seconds "
                   "per scene'. 40 shots, mean %.1f s; every cut on a bar and in a gap between sung lines (241.37 is after the last "
                   "line is sung, the line carries over formed). Backup 21-plan.pre-1202b.json; builder setup/plan_21_1202b.py" % P["mean_shot_s"])
json.dump(P, open(D + r"\21-plan.json", "w", encoding="utf-8"), indent=1)
print(len(shots), P["mean_shot_s"], P["median_shot_s"], min(d), max(d))
