"""13 Separate Ways, band leader 2026-12-02: the verses are sung by guitar and keys; the bassist only helps in the chorus (and
may show when dancing: no dancing found on the Nikon at any of these times). Every bass-featured shot outside the choruses
(76.0-109.0, 167.4-196.0, 256.9-281.4; research arc + timing) moves to guitar / keys / the guitar+keys two-shot, same
camera where possible, same cut times. Backup: 13-plan.pre-1202.json. Usage: py setup/plan_13_1202.py"""
import json
D = r"$VIBECUT_SHOW_ROOT\_derived\check\director"
P = json.load(open(D + r"\13-plan.pre-1202.json", encoding="utf-8"))
CHORUS = [(76.0, 109.0), (167.4, 196.0), (256.9, 281.4)]


def push(r, k=0.05):
    cx, cy, w, h = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, (r[2] - r[0]) * (1 - k), (r[3] - r[1]) * (1 - k)
    return [round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2)]


F = {   # name: camera, subject, framing, aspect, rect
    "N_GK": ("Nikon", "guitar+keys", "GUITAR_KEYS_TWO_FRONT", "16:9", [0, 480, 2000, 1605]),
    "N_G": ("Nikon", "guitar", "GUITAR_MEDIUM_FRONT", "16:9", [789, 489, 2251, 1311]),
    "N_K": ("Nikon", "keys", "KEYS_MEDIUM_FRONT", "16:9", [0, 528, 1607, 1432]),
    "N_GV": ("Nikon", "guitar", "GUITAR_VERTICAL", "9:16", [1098, 350, 1942, 1850]),
    "G1_GV": ("GoPro1", "guitar", "GUITAR_VERTICAL_SIDE", "9:16", [1525, 743, 2014, 1613]),
    "G1_GK": ("GoPro1", "guitar", "GUITAR_KEYS_SIDE", "16:9", [1035, 754, 2587, 1627]),
    "N_GW": ("Nikon", "guitar", "GUITAR_WIDE_FRONT", "16:9", [700, 450, 2300, 1350]),   # he walks 1800 -> 1260 in this bar
    "N_D": ("Nikon", "guitar+drums", "DRUMS_MEDIUM_FRONT", "16:9", [1086, 630, 2474, 1410]),
}
# the GoPro1 drums+bass side shots in the verses / pre-choruses put the bassist big at the right: moved too
DB = {16: "N_D", 21: "G1_GK", 42: "N_D"}
# checked on frames: 46 the guitarist stands at the keys' right edge; 80 and 127 he walks with his back turned / bends at the
# keys (two-shot keeps both); 108 he crosses from the drums to his spot (wider)
SWAP = {5: "N_K", 9: "N_GK", 13: "N_GV", 15: "N_GK", 18: "N_GV", 24: "N_G", 41: "N_GK", 45: "G1_GV", 46: "N_GK", 50: "N_GK",
        54: "G1_GK", 70: "G1_GV", 71: "N_K", 77: "N_G", 80: "N_GK", 108: "N_GW", 117: "N_G", 122: "N_GK", 127: "N_GK"}
src = {s["camera"]: s.get("source_file") for s in P["shots"] if s["camera"] in ("Nikon", "GoPro1") and s.get("source_file")}
for s in P["shots"]:
    if s["i"] in DB:
        SWAP[s["i"]] = DB[s["i"]]
    elif "bass" not in (s.get("subject") or "") or s["camera"] == "panels":
        continue
    mid = (s["start"] + s["end"]) / 2
    if any(a <= mid < b for a, b in CHORUS):
        continue
    assert s["i"] in SWAP, s["i"]
    cam, subj, fr, asp, r = F[SWAP[s["i"]]]
    s["was_1202"] = dict(camera=s["camera"], subject=s["subject"], framing=s["framing"], rect_start_px=s["rect_start_px"], rect_end_px=s["rect_end_px"], aspect=s.get("aspect"))
    s.update(camera=cam, subject=subj, framing=fr, aspect=asp, rect_start_px=list(r), rect_end_px=push(r) if asp == "16:9" else list(r),
             roles_visible=subj.split("+"), source_file=src.get(cam, s.get("source_file")))
    s["why"] = (s.get("why") or "") + f" [2026-12-02 band leader: guitar and keys sing, bass only in the chorus: {s['was_1202']['subject']} -> {subj}]"
    print(f"{s['i']:3d} {s['start']:7.2f}-{s['end']:7.2f}  {s['was_1202']['camera']} {s['was_1202']['framing']} -> {cam} {fr}")
json.dump(P, open(D + r"\13-plan.json", "w", encoding="utf-8"), indent=1)
