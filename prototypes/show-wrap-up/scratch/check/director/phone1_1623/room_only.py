"""Songs without Phone1 footage: keep every cut, only reframe GoPro2 band shots to the room. Usage: room_only.py NN"""
import sys; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\_derived\check\director\phone1_1623")
from lib import *
n = sys.argv[1]; backup(n); P = load(n); k = 0; ch = []
for s in P["shots"]:
    if s["camera"] == "GoPro2":
        dur = s["end"] - s["start"]
        if dur >= 3.5:
            r0, r1, mv = (ROOM_W, ROOM_T, "slow push in") if k % 2 == 0 else (ROOM_T, ROOM_W, "slow pull out")
        else:
            r0 = r1 = ROOM_W if k % 2 == 0 else ROOM_T; mv = "held"
        k += 1; ch.append(s["i"])
        s.update(rect_start_px=r0, rect_end_px=r1, zoom_start=zoom(r0), zoom_end=zoom(r1), move=mv, subject="room",
                 framing="ROOM (stage + BAND sign + dance floor)", rate_log_per_s=round(abs(math.log(zoom(r1) / zoom(r0))) / dur, 4))
        if "roles_visible" in s: s["roles_visible"] = ["crowd", "guitar", "drums", "bass"]
        s.pop("rect_space", None)
        if s.get("aspect") == "9:16":
            s["aspect"] = "16:9"; s["fill"] = None; s["why"] += " [was a 9:16 band vertical; the room is 16:9]"
        s["why"] += " [GoPro2 = the room (band leader 2026-12-01): reframed from a band close-up to the stage, BAND sign and dance floor from the back, right of the tripod; cut unchanged]"
    for p in (s.get("panels") or []):
        if p.get("camera") == "GoPro2": print("  PANEL with GoPro2 in shot", s["i"], "- needs a manual fix")
FIX = {"13": {262.93: ("Nikon", [0, 700, 800, 1600], "keys panel GoPro2 -> Nikon keys (GoPro2 = room only)"),
              291.87: ("GoPro1", [1600, 800, 2193, 1800], "guitar panel GoPro2 -> GoPro1 guitar (GoPro2 = room only); no overlap with the GoPro1 bass panel")}}
for s in P["shots"]:
    for p in (s.get("panels") or []):
        if p.get("camera") == "GoPro2":
            f = FIX.get(n, {}).get(round(s["start"], 2))
            if f: p["camera"], p["rect"] = f[0], f[1]; s["why"] += " [" + f[2] + "]"; print("  panel fixed in shot", s["i"])
if n == "13":
    for s in P["shots"]:
        if s.get("panels") and abs(s["start"] - 291.87) < 0.01:
            s["panels"] = [{"camera": "Nikon", "rect": [0, 600, 560, 1545]}] + [p for p in s["panels"] if not (p["camera"] == "GoPro1" and p["rect"] == [1600, 800, 2193, 1800])]
            s["why"] += " [panels re-set: keys (Nikon) | drums (Nikon) | bass (GoPro1) - a GoPro1 guitar panel would repeat the guitarist and drummer of the middle panel]"
        if s["camera"] == "GoPro2" and abs(s["start"] - 57.77) < 0.01:
            f = "_derived/media/GoPro1/" + os.path.basename(json.load(open(rf"{R}\_derived\overnight\cams_13.json", encoding="utf-8"))["cams"]["GoPro1"][0][0])
            r0, r1 = [1100, 450, 3342, 1711], [1250, 520, 3342, 1697]
            s.update(camera="GoPro1", subject="keys+band", roles_visible=["guitar", "keys", "drums", "bass"], rect_start_px=r0, rect_end_px=r1, zoom_start=zoom(r0), zoom_end=zoom(r1),
                     source_file=f, file_t_start=round(s["start"], 3), move="slow push in", framing="SIDE BAND (keys behind the singer)",
                     rate_log_per_s=round(math.log(zoom(r1) / zoom(r0)) / (s["end"] - s["start"]), 4))
            s["why"] += " [the GoPro2 room is blocked here by a man dancing right in front of the camera (57.8-61.5), and the Nikon is the vertical before it: GoPro1 side view, keys player behind the singer, slow push]"
P["gopro2_room_note"] = f"GoPro2 = room only (2026-12-01): shots {ch} reframed to the room, timing unchanged. Backup {n}-plan.pre-phone1.json."
save(n, P); print(n, "reframed", len(ch), share(P))
