import sys, copy; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\_derived\check\director\phone1_1623")
from lib import *
n = "21"; backup(n); P = load(n); d = dyn(n)
F = "21-Zombie-01 (the guitarist, the band leader).MOV"; OFF = 41.21
FULL = [0, 0, 2160, 3840]; PUSH = [124, 300, 2036, 3700]; PUSHW = [124, 250, 2036, 3650]
G1G = [1044, 617, 2599, 1491]
C = lambda t0, t1, r1, subj, roles, why, **k: phone1(n, d, t0, t1, FULL, r1, subj, roles, why, F, OFF, **k)
new = [
 C(43.38, 49.37, PUSH, "guitar", ["guitar", "keys", "drums"],
   "D7 (0.47) 'They would hurt' (42.60/48.58): Phone1 first (another show) - at the singing guitarist's feet, keys player and drummer behind, 4 bars, slow push from the section line."),
 C(55.31, 61.35, PUSH, "guitar", ["guitar", "keys", "drums"],
   "C9 verse (0.59-0.60) 'So if you were [...]' (55.81): Phone1 on the singer, 4 bars, slow push; cut on the D10 line 61.35 before her phone moves (63-65)."),
 C(67.36, 73.38, PUSHW, "band", ["keys", "guitar", "drums", "bass"],
   "E11 (0.56) the instrumental breath before the pre-chorus: Phone1's whole stage from the front-left edge, all four and the BAND sign, 4 bars, slow push."),
 C(85.36, 91.37, PUSHW, "band", ["keys", "guitar", "drums", "bass"],
   "E13 end into the first chorus 'Oh, I know that I [...]' (86.86, 0.69): Phone1's whole stage, 4 bars, slow push; the F14 chorus line 91.37 cuts to the Nikon wide (kept)."),
 C(103.40, 109.37, PUSH, "guitar", ["guitar", "keys", "drums"],
   "C16 (0.91) 'Would you even want [...]' (102.06-108.34): Phone1 close on the singing guitarist under the BAND sign, 4 bars, slow push."),
 C(113.86, 116.87, [135, 150, 2160, 3750], "bass+drums", ["bass", "drums"],
   "F17 end / C18 (0.75-0.80), the gap after 'want me' (113.63) before 'spaceship' (116.07): Phone1 swings to the bass player, whole, drummer behind; 2 bars, slow push anchored right (frame high, not his belly)."),
 C(127.36, 133.35, PUSH, "guitar", ["guitar", "keys", "drums"],
   "E20 (0.53-0.56) 'It wouldn't last' (126.32-130.88): Phone1 on the singer from the front-left, keys and drums behind, 4 bars, slow push."),
 C(139.37, 145.38, PUSHW, "band", ["keys", "guitar", "drums"],
   "D22 (0.62-0.65) 'A blank stare' / 'They don't care' (138.6-146.6): Phone1's stage view, 4 bars, slow push; cut on the E23 line 145.38 (her clip ends 150.3)."),
 band(n, d, "GoPro1", 28.37, 29.88, G1G, G1G, "guitar", ["guitar"], "E5 (0.90): the guitarist from the side (was a GoPro2 band shot: GoPro2 = room only)"),
 band(n, d, "GoPro1", 35.89, 37.38, G1G, G1G, "guitar", ["guitar"], "C6 (0.87): the guitarist from the side before the verse (was a GoPro2 band shot: GoPro2 = room only)"),
 room(n, d, 175.40, 178.36, "push", "D27 (0.64) 'But this world will [...]' (175.37): the room listens, 2 bars, slow push"),
 room(n, d, 184.33, 187.34, "push", "C28 chorus 'Would you even want [...]' (180.5-186.4): the room on the hook; also keeps the Nikon guitar vertical at 187.34 from following a Nikon horizontal (was Nikon keys)"),
 room(n, d, 211.35, 214.31, "held", "F32 (0.69), the long held 'zombie' line (189.3-214.1): the room, phones-up moment (was a GoPro2 guitar vertical)"),
 room(n, d, 235.36, 238.36, "pull", "F35 last chorus 'want me, want me, want me' (234.5-239.7): the room, 2 bars, pull"),
 room(n, d, 244.42, 248.80, "pull", "last chord and fade (A36 247.48, fade 245.4-248.8): the room from the back, slow pull"),
]
gone = splice(P, new)
for s in P["shots"]:
    for p in (s.get("panels") or []):
        if p["camera"] == "GoPro2":
            p["camera"] = "Nikon"; p["rect"] = [2654, 700, 3246, 1700]
            s["why"] += " [GoPro2 bass panel -> Nikon bass panel (GoPro2 = room only); no overlap with the keys panel]"
finalize(P)
P["phone1_note"] = ("Phone1 (another show's way): 21-01 at song 41.21-150.29 (audio xcorr, halves agree), 8 shots on section lines (guitarist singing, "
                     "whole stage, the bass player in a vocal gap); skipped her moves at 63-65, 97-101, 111-113, 121-123. GoPro2 = room only "
                     f"(guitar shots -> GoPro1 / Phone1; bass panel -> Nikon). Backup 21-plan.pre-phone1.json. Replaced/trimmed old shots {gone}.")
save(n, P); register(n, F, OFF, 41.21, 150.27)
print(gone); print(share(P))
