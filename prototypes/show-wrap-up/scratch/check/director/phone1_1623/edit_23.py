import sys; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\_derived\check\director\phone1_1623")
from lib import *
n = "23"; backup(n); P = load(n); d = dyn(n)
F1, O1 = "23-Enter Sandman-01.MOV", 12.79
F4, O4 = "23-Enter Sandman-04.MOV", 135.60
F13, O13 = "23-Enter Sandman-13.MOV", 274.60
FULL = [0, 0, 2160, 3840]; PUSH = [124, 300, 2036, 3700]; L0 = [0, 0, 3840, 2160]; L1 = [192, 108, 3648, 2052]
NB = [480, 200, 3680, 2000]; NBP = [700, 330, 3460, 1882]; G1W = [940, 522, 3342, 1874]
old = {round(s["start"], 2): s for s in P["shots"]}
def ext(t_old, t0, t1, why):
    s = dict(old[t_old]); s["start"], s["end"] = t0, t1; s["why"] = s["why"] + " " + why; return s
new = [
 phone1(n, d, 14.57, 20.40, FULL, PUSH, "band", ["guitar", "keys", "drums", "bass"],
         "A1 intro build (0.34-0.47), bars 14.56-20.40: Phone1 first (another show) - at the stage edge, the band and the BAND sign while the layers stack; 3 bars, slow push; she turns to the crowd at 20.5.", F1, O1),
 phone1(n, d, 34.07, 37.97, FULL, PUSH, "band", ["guitar", "keys", "drums", "bass"],
         "B2 riff, accent bar 16 (34.06, 0.52): Phone1's stage view from the floor (after her crowd pan 20-32), 2 bars, slow push.", F1, O1),
 phone1(n, d, 137.47, 141.40, FULL, [0, 200, 2025, 3800], "keys+bass", ["keys", "bass", "drums"],
         "D8 'Dreams of war ... dragons' fire' (135.4-139.1): Phone1 close on the keys player singing out front, the bass player beside her, 2 bars (her 7 s clip, first half verified by audio; the second half disagrees, so cut at 141.40).", F4, O4),
 phone1(n, d, 274.07, 281.87, L0, L1, "band", ["guitar", "keys", "drums", "bass"],
         "D15 (0.48-0.63) 'Oh, yeah, yeah' (276.8-283.4): Phone1's landscape clip, the whole band face-on from the floor, singer centred under the BAND sign; 4 bars, slow push (0.013 log/s).", F13, O13, aspect="16:9", fill=None,
         framing="LANDSCAPE BAND FRONT", special=["landscape phone clip, full frame"]),
 phone1(n, d, 289.70, 295.53, L0, L1, "band", ["guitar", "keys", "drums", "bass"],
         "B16 quiet (0.29-0.36), the call before the crowd answers: Phone1 face-on, 3 bars, slow push; the room answers at 295.53 (GoPro2).", F13, O13, aspect="16:9", fill=None,
         framing="LANDSCAPE BAND FRONT", special=["landscape phone clip, full frame"]),
 phone1(n, d, 303.33, 311.13, L0, L1, "band", ["guitar", "keys", "drums", "bass"],
         "B16 (0.46-0.52) 'never never let them take...': Phone1 face-on, 4 bars, slow push.", F13, O13, aspect="16:9", fill=None,
         framing="LANDSCAPE BAND FRONT", special=["landscape phone clip, full frame"]),
 phone1(n, d, 315.07, 318.97, L0, L1, "band", ["guitar", "keys", "drums", "bass"],
         "B16 end (0.40): Phone1 face-on, 2 bars, before her clip ends (319.8).", F13, O13, aspect="16:9", fill=None,
         framing="LANDSCAPE BAND FRONT", special=["landscape phone clip, full frame"]),
 # GoPro2: room on crowd moments only
 room(n, d, 6.77, 8.70, "push", "A1 layer 2 arrives (0.37): the room from the back as the song opens"),
 room(n, d, 41.87, 45.77, "push", "B2 accent bar 20 (41.87, 0.55): the room, the riff fills the floor"),
 room(n, d, 65.27, 69.17, "push", "C3 (0.55) before the first verse: the room, 2 bars"),
 room(n, d, 96.53, 100.40, "push", "D6 'Exit light, enter night' (97.95): the hook the room shouts"),
 room(n, d, 131.87, 133.57, "held", "cut ON the mix hit 131.88 (+8.3 dB): the room"),
 room(n, d, 149.20, 153.10, "pull", "second 'Exit light, enter night' (150.99): the room"),
 room(n, d, 162.83, 166.73, "push", "'We're off to Never-Neverland' (160.1-163.9): the room before the solo"),
 room(n, d, 196.00, 199.90, "held", "solo (0.71-0.78): the solo seen from the room"),
 room(n, d, 205.77, 209.67, "pull", "B12 descent after the solo (0.52): the room, pull"),
 room(n, d, 254.53, 258.43, "push", "D15 'Exit light, enter night' (255.06): the room"),
 room(n, d, 295.53, 299.43, "pull", "B16 the crowd answers (295.5): the room"),
 room(n, d, 333.70, 335.50, "pull", "after the peak bar (1.00): the room, pull, before the last still wide"),
 # GoPro2 band shots -> band cameras
 band(n, d, "GoPro1", 82.87, 86.73, G1W, [1060, 590, 3222, 1806], "band", ["bass", "guitar", "keys", "drums"], "verse 1 'I tuck you in' (82.8): the band from the side while the bass player sings (was GoPro2 band: GoPro2 = room only)"),
 band(n, d, "Nikon", 119.90, 123.83, NB, NBP, "band", ["keys", "guitar", "drums", "bass"], "[Nikon full-stage wide: the plan's Nikon medium is blocked by a head in the crowd here] C7 rising (0.53-0.62): the band wide, slow push (was GoPro2 band: GoPro2 = room only)"),
 room(n, d, 172.60, 176.50, "push", "solo (0.78): the room - a tall man stands in front of the Nikon through the solo, so the band is seen over the dancers from the back"),
 band(n, d, "Nikon", 188.20, 190.13, NB, NB, "band", ["keys", "guitar", "drums", "bass"], "solo (0.65) into the peak bar: the band wide (was GoPro2 band: GoPro2 = room only)"),
 ext(190.13, 190.13, 192.10, "[extended over the old GoPro2 half bar 191.13: GoPro2 = room only]"),
 band(n, d, "Nikon", 223.33, 227.27, NB, NB, "band", ["keys", "guitar", "drums", "bass"], "prayer (0.19), quiet: the band wide, held still (was GoPro2 band: GoPro2 = room only)"),
 ext(233.10, 233.10, 240.90, "[extended over the old GoPro2 shot 237.0: 'Hush little baby' ... 'beast under your bed', the bass player's two lines in one 4-bar shot]"),
 room(n, d, 264.30, 268.20, "pull", "'We're off to Never-Neverland' (265.5): the room sings it (the Nikon is blocked by a man in front here)"),
 ext(330.73, 330.73, 332.73, "[extended over the old GoPro2 bar 331.77 into the peak]"),
]
gone = splice(P, new); finalize(P)
P["phone1_note"] = ("Phone1 (another show's way): 23-01 (12.79-40.77) used 14.57-20.40 and 34.07-37.97 (stage; 20.5-32 is her crowd pan, skipped); "
                     "23-04 (135.60, first half verified) used 137.47-141.40; 23-13 is LANDSCAPE, at song 274.60 (audio xcorr, halves agree; the sync file's -249.7 was wrong), "
                     "used 274.07-281.87, 289.70-295.53, 303.33-311.13, 315.07-318.97 face-on; 23-05 (2.4 s) and 23-14 (1.1 s) skipped (too short to sync). "
                     f"GoPro2 = room only, on the hooks/hits; its band shots moved to Nikon/GoPro1. Backup 23-plan.pre-phone1.json. Replaced/trimmed old shots {gone}.")
save(n, P)
register(n, F1, O1, 12.79, 40.75); register(n, F4, O4, 135.60, 142.79); register(n, F13, O13, 274.60, 319.82)
print(gone); print(share(P))
# post-fixes (re-run safe: edit_23 always starts from the backup)
P = json.load(open(rf"{D}\{n}-plan.json", encoding="utf-8"))
for s in P["shots"]:
    for p in (s.get("panels") or []):
        if p["camera"] == "GoPro2":
            p["camera"] = "Nikon"; p["rect"] = [1130, 600, 1690, 1545]
            s["why"] += " [middle panel GoPro2 keys+drums -> Nikon drummer (GoPro2 = room only; the keys player is out front here)]"
    if s["camera"] == "Nikon" and s.get("aspect") == "9:16" and abs(s["start"] - 166.73) < 0.02:
        f, off = cam_src(n, "GoPro1")
        s.update(camera="GoPro1", rect_start_px=[2177, 720, 2830, 1880], rect_end_px=[2177, 720, 2830, 1880], source_file=f, file_t_start=round(s["start"] - off, 3),
                 zoom_start=zoom([2177, 720, 2830, 1880]), zoom_end=zoom([2177, 720, 2830, 1880]))
        s["why"] += " [Nikon -> GoPro1 portrait: the next shot is a Nikon 16:9, and a vertical never sits next to the same camera horizontal]"
save(n, P)
