import sys; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\_derived\check\director\phone1_1623")
from lib import *
n = "19"; backup(n); P = load(n); d = dyn(n)
F = "19-Home Sweet Home-01 (the band leader).MOV"; OFF = 167.06
new = [phone1(n, d, 168.20, 174.40, [0, 0, 2160, 3840], [108, 160, 2052, 3528], "crowd>band", ["crowd", "guitar", "drums", "bass"],
               "Solo D19 (0.63-0.69), bars 168.17-174.42: Phone1 first (another show) - her phone is on the dance floor, a couple dances the "
               "guitar solo with the band and the BAND sign behind them; 4 bars, slow push from the bar line; cut back to the keys player at 174.40. "
               "Her clip starts at song 167.06 (audio xcorr, both halves agree; the sync file's -95.08 was wrong); 175-183 is blocked by heads.", F, OFF)]
# GoPro2 keys verticals -> band cameras
new.append(mk(n, d, "GoPro1", 95.13, 98.23, [1150, 700, 2397, 1635], [1150, 700, 2397, 1635], "keys+guitar", ["keys", "guitar"],
              "D13 (0.65): was a GoPro2 keys vertical; GoPro2 is for the room now -> GoPro1 side 4:3, the keys player at the piano beside the singing guitarist, held 2 bars",
              "_derived/media/GoPro1/19-Home Sweet Home.mp4", 0.0, aspect="4:3", framing="SIDE 4:3"))
old45 = [s for s in P["shots"] if abs(s["start"] - 155.80) < 0.02][0]
s45 = dict(old45); s45["start"] = 154.20; s45["why"] = ("fill 154.2 (0.84) into the solo: hard cut ON the fill to GoPro1 side 4:3, the soloist in front with the keys "
                                                      "player behind him, 3 bars (the GoPro2 keys vertical that was here moved off GoPro2: room only)")
new.append(s45)
old62 = [s for s in P["shots"] if abs(s["start"] - 210.50) < 0.02][0]
s62 = mk(n, d, "Nikon", 210.50, 223.30, [0, 620, 1040, 1400], [0, 700, 880, 1360], "keys", ["keys"],
         "C24/B25 quiet (0.28-0.56): the keys player alone at the piano, one long slow push over 8 bars (0.013 log/s) - the song breathes and stays with her; "
         "the GoPro2 keys vertical that was at 216.9 is gone (GoPro2 = room only)", old62["source_file"], -old62["file_t_start"] + 210.50 if False else 210.50 - old62["file_t_start"],
         aspect="4:3", framing="KEYS 4:3", move="slow push in (eased)")
new.append(s62)
gone = splice(P, new)
# GoPro2: room framings only
for s in P["shots"]:
    if s["camera"] == "GoPro2":
        pull = "pull" in s.get("move", "") or s["rect_start_px"][2] - s["rect_start_px"][0] < s["rect_end_px"][2] - s["rect_end_px"][0]
        held = s["rect_start_px"] == s["rect_end_px"]
        s["rect_start_px"], s["rect_end_px"] = (ROOM_W, ROOM_W) if held else ((ROOM_T, ROOM_W) if pull else (ROOM_W, ROOM_T))
        s["zoom_start"], s["zoom_end"] = zoom(s["rect_start_px"]), zoom(s["rect_end_px"])
        s["subject"] = "room"; s["framing"] = "ROOM (stage + BAND sign + dance floor)"
        s["why"] = s["why"] + " [GoPro2 = the room (band leader 2026-12-01): reframed to the stage, the sign and the dance floor from the back, right of the tripod]"
finalize(P)
P["phone1_note"] = ("Phone1 (another show's way) where she covers: 19-01 at song 167.06-183.04 (audio xcorr; the sync file said -95.08, wrong), used 168.20-174.40 "
                     "(dance floor + band in the solo), 175-183 blocked by heads. GoPro2 = room only; its keys verticals moved to GoPro1/Nikon. Backup 19-plan.pre-phone1.json. "
                     f"Replaced/trimmed old shots {gone}.")
save(n, P); register(n, F, OFF, 167.06, 183.02)
print(gone); print(share(P))
