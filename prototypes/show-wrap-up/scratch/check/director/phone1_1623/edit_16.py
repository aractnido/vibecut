import sys; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\_derived\check\director\phone1_1623")
from lib import *
n = "16"; backup(n); P = load(n); d = dyn(n)
F, OFF = "16-Don't Cry-01 (the guitarist, the band leader).MOV", 113.29
FULL = [0, 0, 2160, 3840]
G1G = [1026, 790, 2493, 1616]
old = {round(s["start"], 2): s for s in P["shots"]}
def ext(t_old, t0, t1, why):
    s = dict(old[t_old]); s["start"], s["end"] = t0, t1; s["why"] = s["why"] + " " + why; return s
new = [
 phone1(n, d, 114.27, 120.06, FULL, [0, 300, 1912, 3700], "guitar+band", ["guitar", "drums", "bass"],
         "Refrain 2 (D7, 0.67-0.71), on the build +4.1 dB at 114.27 through 'And don't you cry tonight' (117.83-120.65): Phone1 first (another show) - from the stage edge, the singer with the drummer and the bass player; 3 bars, slow push anchored on the singer.", F, OFF),
 phone1(n, d, 123.92, 127.79, FULL, [60, 170, 2100, 3800], "guitar+band", ["guitar", "drums", "bass", "keys"],
         "Bar 64 (0.68), the voice climbs to F5 124.8 / G#5 125.5, 'Don't you cry tonight' (125.8): Phone1 again (was the GoPro2 push on the singer), 2 bars, slow push; her clip runs to 130.3.", F, OFF),
 room(n, d, 108.51, 112.35, "push", "Refrain 2 downbeat 108.51 (0.77): the room on the refrain (was the Nikon band wide)"),
 room(n, d, 66.18, 69.98, "push", "Refrain 1 bar 34 (0.74), into the high G#5 at 68.72: the room (was a GoPro2 push on the singer)"),
 band(n, d, "GoPro1", 135.51, 139.37, G1G, G1G, "guitar", ["guitar", "keys"], "Bar 70 'cause I'm in love with you baby' (136.0): the singer from the side (was GoPro2: room only; the Nikon vertical before needs a non-Nikon neighbour)"),
 band(n, d, "GoPro1", 166.25, 168.18, G1G, G1G, "guitar", ["guitar"], "PEAK of the solo, bar 86 (0.94): the soloist from the side (was GoPro2 at 3.0x: GoPro2 = room only)"),
 room(n, d, 220.67, 224.51, "push", "Outro bar 114 (0.79) 'don't you cry': the room, hands up"),
 ext(255.37, 255.37, 259.22, "[extended over the old GoPro2 bass bar 257.29: GoPro2 = room only]"),
 band(n, d, "GoPro1", 268.72, 270.61, [800, 600, 2700, 1669], [800, 600, 2700, 1669], "guitar", ["guitar", "keys"], "PEAK bar 139 (~1.0): the singer bends low into the last line, GoPro1 held wide enough to keep him whole (was GoPro2 at 3.16x: GoPro2 = room only)"),
 room(n, d, 270.61, 274.00, "pull", "last bar 270.61 and the final chord (hit 272.87), fade 271-274: the room from the back, slow pull"),
]
gone = splice(P, new)
for s in P["shots"]:
    if s.get("panels"):
        for p in s["panels"]:
            if p["camera"] == "GoPro2":
                p["camera"] = "Nikon"; p["rect"] = [1400, 520, 1960, 1465]
                s["why"] += " [singer panel GoPro2 -> Nikon (GoPro2 = room only)]"
            if p["camera"] == "Nikon" and p["rect"] == [347, 600, 773, 1320]:
                p["rect"] = [0, 620, 470, 1412]
                s["why"] += " [keys panel moved left: at 264 s the old crop showed only smoke, the keys player stands at x 0-320]"
finalize(P)
P["phone1_note"] = ("Phone1 (another show's way): 16-01 at song 113.29-130.36 (audio xcorr, halves agree), used 114.27-120.06 and 123.92-127.79 "
                     "(the singer, drums and bass from the stage edge). GoPro2 = room only (refrain downbeats, outro, last chord). "
                     f"Backup 16-plan.pre-phone1.json. Replaced/trimmed old shots {gone}.")
save(n, P); register(n, F, OFF, 113.29, 130.34)
print(gone); print(share(P))
