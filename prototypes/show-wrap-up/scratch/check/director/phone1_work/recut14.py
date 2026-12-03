from clib import *
import copy
n = "14"; P = load(n); S = {s["i"]: s for s in P["shots"]}; D = dyn(n)
F = "14-Come As You Are-01.MOV"
WIDE, MED = [1400, 650, 3300, 1719], [1500, 760, 3100, 1660]
def room(i, r0, r1, why):
    s = copy.deepcopy(S[i]); src = S[3]
    s.update(camera="GoPro2", subject="room", framing="ROOM (stage + BAND sign + dance floor)", rect_start_px=r0, rect_end_px=r1, aspect="16:9",
             move=("held" if r0 == r1 else ("slow push in" if r1[2] - r1[0] < r0[2] - r0[0] else "slow pull out")), source_file=src.get("source_file"),
             roles_visible=["crowd", "guitar", "keys", "drums", "bass"], why=why + " GoPro2 = the room (band leader 2026-12-01: 'move GoPro2 band shots to the room'); framing right of the Nikon's tripod (gopro2_tripod.py).")
    for k in ("file_t_start",):
        if k in src and src.get(k) is not None: s[k] = round(s["start"] - 0.118, 3)
    return s
out = [s for s in P["shots"] if s["i"] not in (3, 7, 20, 28, 59, 72)]
out += [room(3, WIDE, MED, "Intro bar 7.88 before the kick-in (11.70): the room from the back, stage and BAND sign over the first dancers, slow push (was a GoPro2 band close-up that showed the tripod)."),
        phone1(F, 15.51, 19.34, rect_aspect(1080, 2150, 1620, "4:3"), rect_aspect(1080, 2170, 1450, "4:3"), "4:3", "band",
                ["guitar", "keys", "drums", "bass"], "4:3 STAGE FROM THE DANCE FLOOR (from the portrait)", "B2", intensity(D, 15.51),
                "Verse start B2 15.51 (the breath before the voice at 19.34): Phone1 first, her steady view from the dance floor, the whole "
                "band under the BAND sign, 4:3 crop of her portrait, slow push 0.029 log/s; replaces the Nikon bass push. Her clip (11.94-31.67) "
                "drifts low later; this is its steadiest stretch with the band centred."),
        room(20, MED, WIDE, "Refrain 1 end 59.65 (intensity 0.91): the dance floor answers the refrain, slow pull out to the room."),
        room(28, WIDE, WIDE, "Refrain 2 crash 84.78 (0.80): cut ON the crash to the room, the dance floor full (the dancer in red)."),
        room(59, WIDE, MED, "Refrain 3 153.04 (dip 0.77 then 0.89): the room sings the last refrain, slow push in, 2 bars."),
        room(72, MED, WIDE, "181.48, the bar before the last section (D8): the room breathes, pull out, before the Nikon wide at 183.34.")]
for s in out:
    if s.get("camera") == "GoPro2": s.setdefault("needs", [])
save(n, P, out, "Phone1 15.51-19.34; GoPro2 = room (7.88, 59.65, 84.78, 153.04, 181.48)")
register(n, [(F, 11.941, 31.67, None)])
