"""13 Separate Ways, cut 3: "a normal band edit with the lights as the steady line" (band leader 2026-12-02 night).
Hand-directed shot list (times on the 30 fps grid: bars / beats from metadata/dynamics/13.json, vocal entries from metadata/timing/13.json),
framings verified on real frames (_derived/check/director/13_frames/cut3). Writes _derived/check/director/13-plan.json; the cut-2 plan is
13-plan.cut2.json. Usage: py _derived/check/director/13_cut3_build.py [--dry]"""
import json, math, os, shutil, statistics, sys
R = "$VIBECUT_SHOW_ROOT"; DD = R + "/_derived/check/director"; PP = DD + "/13-plan.json"; BK = DD + "/13-plan.cut2.json"; BK3 = DD + "/13-plan.cut3a.json"; FPS = 30
if not os.path.exists(BK):
    shutil.copy(PP, BK)
assert os.path.exists(BK3), "13-plan.cut3a.json (the first cut 3) must exist before cut 3b is written"
old = json.load(open(BK, encoding="utf-8"))
D = json.load(open(R + "/metadata/dynamics/13.json", encoding="utf-8")); BARS = D["bars"]; BI = D["bar_intensity"]
N, G1, G2 = "Nikon", "GoPro1", "GoPro2"
SIZE = {N: (3840, 2160), G1: (3342, 1880), G2: (3840, 2160)}; ZMAX = {N: 2.0, G1: 1.54, G2: 3.16}
LET = {N: {"L": (38, 294, 1411, 541), "R": (1797, 490, 2447, 642)}, G1: {"L": (1997, 720, 2567, 897), "R": (2841, 500, 3342, 764)},
       G2: {"L": (1219, 866, 1749, 952), "R": (1909, 927, 2179, 986)}}
f = lambda t: math.floor(t * FPS + 0.4999) / FPS            # nearest frame, a tie goes early (never late on a hit)
bar = lambda i: f(BARS[i])
entry = lambda t: math.ceil(round(t * FPS, 6)) / FPS        # the first frame of a sung line (cut ON the vocal entry)


def r169(x, y, w): return [x, y, x + w, y + round(w * 9 / 16)]
def r43(x, y, w): return [x, y, x + w, y + round(w * 3 / 4)]


# ---- framings: name -> (camera, aspect, rect a, rect b, subject). A shot goes a -> b ("in"), b -> a ("out"), or holds a ("hold") / b ("hold_b").
FR = {
    "N_WIDE_A": (N, "16:9", [0, 100, 3333, 1975], [0, 130, 3180, 1919], "band"),
    "N_WIDE_B": (N, "16:9", [0, 95, 3360, 1985], [0, 120, 3240, 1943], "band"),
    "N_WIDE_C": (N, "16:9", [0, 100, 3333, 1975], [0, 110, 3120, 1865], "band"),
    "N_LEFT": (N, "16:9", r169(0, 150, 1786), r169(10, 158, 1776), "guitar+keys"),          # right edge 1786: the whole left word, nothing of the right word (starts at 1797)
    "N_LEFT_LONG": (N, "16:9", r169(0, 144, 1786), r169(16, 162, 1770), "guitar+keys"),
    "N_LEFT_END": (N, "16:9", [0, 150, 2100, 1331], [30, 170, 2040, 1301], "keys+guitar+drums"),   # the end (no words): taller, the guitarist crouches
    "N_GK_TWO": (N, "16:9", [0, 480, 2000, 1605], [50, 508, 1950, 1577], "guitar+keys"),
    "N_KEYS_43": (N, "4:3", r43(0, 240, 1264), r43(0, 262, 1240), "keys"),              # right edge <= 1264: left of the guitarist at his mic (x >= 1268)
    "N_KEYS_T43": (N, "4:3", r43(0, 545, 1060), r43(0, 550, 1040), "keys"),             # tighter, for when the guitarist stands further left
    "N_KEYS_MED": (N, "16:9", [0, 528, 1607, 1432], [0, 552, 1523, 1408], "keys"),
    "N_KEYS_MED_S": (N, "16:9", r169(50, 528, 1600), r169(80, 550, 1520), "keys"),
    "N_GUITAR_MED": (N, "16:9", [783, 485, 2257, 1315], [834, 514, 2206, 1286], "guitar"),
    "N_GUITAR_43": (N, "4:3", r43(520, 240, 1440), r43(560, 250, 1400), "guitar"),
    "N_BASS_R": (N, "16:9", r169(1760, 390, 1560), r169(1784, 412, 1490), "bass"),
    "N_BASS_R_AWAY": (N, "16:9", r169(1600, 380, 1540), r169(1640, 400, 1440), "bass"),
    "N_BASS_43": (N, "4:3", r43(1770, 340, 1420), r43(1784, 385, 1326), "bass"),
    # cut 3b (band leader 12-03: more of the bass when he moves): 4:3 mediums that show his body, low / right, the right word box (x 1797-2447, y 490-642) above him
    "N_BASS_BODY": (N, "4:3", r43(1776, 470, 1404), r43(1784, 480, 1346), "bass"),            # left edge <= 1784: the whole right word above him
    "N_BASS_BODY_I": (N, "4:3", r43(1860, 470, 1400), r43(1900, 490, 1320), "bass"),          # the intro (no words): right of the guitarist, who stands further right there
    "N_BASS_ARRIVE": (N, "4:3", r43(1780, 380, 1332), r43(1784, 385, 1326), "bass"),
    "N_BASS_STEP": (N, "4:3", r43(1776, 470, 1404), r43(1784, 385, 1326), "bass"),
    "N_BASS_END": (N, "4:3", r43(1880, 420, 1340), r43(1850, 400, 1400), "bass"),
    "N_GB_INTRO": (N, "16:9", r169(1100, 420, 1800), r169(1130, 435, 1740), "guitar+bass"),
    "N_GB_LOW": (N, "16:9", r169(1200, 648, 1920), r169(1240, 655, 1840), "guitar+bass"),      # below both word boxes (y > 642): no cut letters
    "N_GUITAR_LOW": (N, "16:9", r169(840, 645, 1360), r169(860, 648, 1320), "guitar"),         # the singer close, below the word boxes
    "N_GB_RIFF": (N, "16:9", r169(1180, 440, 1760), r169(1200, 450, 1720), "guitar+bass"),
    "N_WIDE_S": (N, "16:9", r169(60, 130, 3200), r169(90, 150, 3120), "band"),               # the wide with room for the handheld move
    "N_GB_TWO": (N, "16:9", r169(1060, 450, 1840), r169(1100, 470, 1760), "guitar+bass"),
    "N_GB_JAM": (N, "16:9", r169(1260, 458, 1680), r169(1300, 480, 1600), "guitar+bass+drums"),
    "N_DG": (N, "16:9", r169(820, 478, 1520), r169(860, 500, 1440), "drums+guitar"),
    "N_SOLO_MED": (N, "16:9", r169(700, 500, 1520), r169(740, 520, 1440), "guitar+drums"),
    "N_SOLO_43": (N, "4:3", r43(600, 410, 1360), r43(640, 440, 1280), "guitar+drums"),
    "N_SOLO_TIGHT": (N, "16:9", r169(520, 618, 1360), r169(560, 640, 1280), "guitar+drums"),
    "N_DG_43": (N, "4:3", r43(600, 410, 1360), r43(640, 440, 1280), "drums+guitar"),
    "N_OUT_GUITAR": (N, "16:9", r169(860, 458, 1680), r169(900, 480, 1600), "guitar+drums"),
    "N_OUT_TIGHT": (N, "16:9", r169(660, 618, 1520), r169(700, 640, 1440), "guitar+drums"),
    "G1_ROOM": (G1, "16:9", r169(40, 420, 2400), r169(140, 455, 2300), "guitar+room"),   # the room and the stage from the side, the bass left out
    "G1_SOLO": (G1, "16:9", r169(520, 540, 1920), r169(560, 560, 1880), "guitar"),
    "G1_WORD": (G1, "16:9", r169(1108, 346, 1722), r169(1168, 380, 1662), "guitar+keys"),      # sung lines: the WHOLE left word (x 1997-2567); right edge 2830 < the right word (2841, runs off the sensor); the bass chest-up at the right
    "G1_43": (G1, "4:3", r43(1103, 473, 1337), r43(1193, 540, 1247), "guitar+keys"),     # right edge 2440: left of the bass at his mic (his left edge >= 2490 there)
    "N_END_MED": (N, "16:9", r169(380, 140, 1960), r169(400, 150, 1900), "guitar+drums"),
    "G2_ROOM": (G2, "16:9", [1400, 650, 3300, 1719], [1500, 760, 3100, 1660], "room"),
    "G2_STAGE": (G2, "16:9", r169(1400, 700, 1500), r169(1400, 720, 1400), "band+room"),
}
S = []


def shot(a, b, name, move, section, why, subject=None, sway=None):
    cam, asp, ra, rb, subj = FR[name]
    r0, r1 = {"in": (ra, rb), "out": (rb, ra), "hold": (ra, ra), "hold_b": (rb, rb)}[move]
    S.append(dict(start=a, end=b, name=name, cam=cam, asp=asp, r0=list(r0), r1=list(r1), subj=subject or subj, section=section, why=why, sway=sway))


E = entry; B = bar
exec(open(DD + "/13_cut3_shots.py", encoding="utf-8").read())      # the shot list (kept apart so it reads as a list)
# ---- assemble ----
shots = []; shows = {}; partial = []
for i, s in enumerate(S):
    cam = s["cam"]; show = []
    for side, bx in LET[cam].items():
        fr = min(max(0, min(bx[2], r[2]) - max(bx[0], r[0])) * max(0, min(bx[3], r[3]) - max(bx[1], r[1])) / ((bx[2] - bx[0]) * (bx[3] - bx[1])) for r in (s["r0"], s["r1"]))
        if fr >= 0.985:
            show.append(side)
        elif fr > 0.02:
            partial.append((i, s["name"], side, round(fr, 2)))
    k = min(range(len(BARS)), key=lambda j: abs(BARS[j] - (s["start"] + s["end"]) / 2)); dur = round(s["end"] - s["start"], 3)
    rate = abs(math.log((s["r0"][2] - s["r0"][0]) / (s["r1"][2] - s["r1"][0]))) / dur
    mv = "hold" if rate < 1e-6 else (("push" if s["r1"][2] - s["r1"][0] < s["r0"][2] - s["r0"][0] else "pull") + f" {rate:.3f} log/s")
    d = dict(i=i, start=s["start"], end=s["end"], dur=dur, camera=cam, subject=s["subj"], framing=s["name"], aspect=s["asp"], fill="blur" if s["asp"] == "9:16" else None,
             rect_start_px=s["r0"], rect_end_px=s["r1"], panels=None, freeze=False, section=s["section"], needs=[], cut="plain (hard)",
             why=s["why"] + f" [{mv}; int {BI[k]:.2f}; letters in frame: {'+'.join(show) if show else 'none'}]")
    if s["sway"]:
        d["sway"] = s["sway"]
    shows[i] = show; shots.append(d)
# ---- checks ----
bad = []
for a, b in zip(shots, shots[1:]):
    if abs(a["end"] - b["start"]) > 1e-9:
        bad.append(("gap/overlap", a["i"], a["end"], b["start"]))
if shots[0]["start"] != 0.0 or abs(shots[-1]["end"] - 338.9) > 1e-9:
    bad.append("ends")
for s in shots:
    cam = s["camera"]; W, H = SIZE[cam]
    for t in (s["start"], s["end"]):
        if abs(t * FPS - round(t * FPS)) > 1e-6:
            bad.append(("off frame grid", s["i"], t))
    if s["dur"] < 2.5:
        bad.append(("short", s["i"], s["dur"]))
    asp = {"16:9": 16 / 9, "4:3": 4 / 3, "9:16": 9 / 16}[s["aspect"]]
    for r in (s["rect_start_px"], s["rect_end_px"]):
        w, h = r[2] - r[0], r[3] - r[1]
        if r[0] < 0 or r[1] < 0 or r[2] > W or r[3] > H:
            bad.append(("outside frame", s["i"], r))
        if abs(w / h - asp) > 0.004:
            bad.append(("aspect", s["i"], r, round(w / h, 4)))
        if 1440 / h > ZMAX[cam] + 0.005:
            bad.append(("zoom", s["i"], round(1440 / h, 3)))
    rate = abs(math.log((s["rect_start_px"][2] - s["rect_start_px"][0]) / (s["rect_end_px"][2] - s["rect_end_px"][0]))) / s["dur"]
    if rate > 0.05:
        bad.append(("move too fast", s["i"], round(rate, 3)))
    if cam == N and s["end"] > 334.24:
        bad.append(("Nikon past 334.24", s["i"]))
    if cam == G1 and s["start"] < 37.82 and s["end"] > 37.753:
        bad.append(("GoPro1 chapter straddle", s["i"]))
    if ("sway" in s) != (s["start"] >= 199.5 - 1e-9 and s["end"] <= 256.7):
        bad.append(("sway rule", s["i"]))
    if s["panels"]:
        bad.append(("panel", s["i"]))
for a, b in zip(shots, shots[1:]):
    if a["framing"] == b["framing"]:
        bad.append(("same framing twice", a["i"]))
    if a["camera"] == b["camera"] and a["aspect"] == b["aspect"] and a["subject"] == b["subject"]:
        za, zb = 1440 / (a["rect_end_px"][3] - a["rect_end_px"][1]), 1440 / (b["rect_start_px"][3] - b["rect_start_px"][1])
        if max(za, zb) / min(za, zb) < 1.5:
            bad.append(("jump cut", a["i"], b["i"]))
    if "9:16" in (a["aspect"], b["aspect"]) and a["camera"] == b["camera"]:
        bad.append(("vertical next to the same camera", a["i"]))
LING = lambda row: 3.25 if row == 12 else (0.55 if row in (2, 3, 6, 7, 23, 24, 27, 28) else (0.95 if row >= 13 and row not in range(21, 34) else 1.15))   # how long the layer keeps a word lit after it is sung (echo / chorus / verse; row 12 lingers)
TLs = [(l["words"][0]["start"], min(l["words"][-1]["end"] + LING(l["row"]), 199.44 if l["row"] == 41 else 1e9)) for l in json.load(open(R + "/metadata/timing/13.json", encoding="utf-8"))["lines"] if l.get("words")]
OKP = {("N_KEYS_43", "L")}   # the keys 4:3 ends at x 1264 (the guitarist stands at 1268): its lines carry short left words (5 and 4 letters, centred), which fit
for i, nm, side, fr in partial:
    if any(a < shots[i]["end"] and b > shots[i]["start"] for a, b in TLs) and (nm, side) not in OKP:
        bad.append(("a word box is cut by the frame on a sung line", i, nm, side, fr))
print("CHECKS:", "all pass" if not bad else bad)
durs = [s["dur"] for s in shots]
P = dict(old)
P.update(version="v3b 'normal edit, lights as the steady line, more bass on his moves' 2026-12-03", shots=shots, n_shots=len(shots), median_shot_s=round(statistics.median(durs), 2))
assert list(old) == list(P), (list(old), list(P))
for k in old:
    if k not in ("shots", "n_shots", "median_shot_s", "version"):
        assert P[k] == old[k], k
cam_s = {c: round(sum(s["dur"] for s in shots if s["camera"] == c), 1) for c in (N, G1, G2)}
subj = {}
for s in shots:
    subj[s["subject"]] = round(subj.get(s["subject"], 0) + s["dur"], 1)
VIS = {"N_LEFT": "keys guitar", "N_LEFT_END": "keys guitar drums", "N_LEFT_LONG": "keys guitar", "N_GK_TWO": "keys guitar", "N_KEYS_43": "keys", "N_KEYS_T43": "keys", "N_KEYS_MED": "keys", "N_KEYS_MED_S": "keys guitar drums",
       "N_GUITAR_MED": "guitar", "N_GUITAR_43": "guitar", "N_BASS_R": "bass", "N_BASS_R_AWAY": "bass", "N_BASS_43": "bass", "N_GB_TWO": "guitar bass drums", "N_GB_JAM": "guitar bass drums", "N_BASS_BODY": "bass", "N_BASS_ARRIVE": "bass", "N_BASS_STEP": "bass", "N_BASS_END": "bass",
       "N_GB_INTRO": "guitar bass drums", "N_GB_LOW": "guitar bass", "N_GB_RIFF": "guitar bass drums", "N_BASS_BODY_I": "bass", "N_GUITAR_LOW": "guitar", "G1_WORD": "guitar keys bass drums",
       "N_DG": "guitar drums", "N_SOLO_MED": "guitar drums", "N_SOLO_43": "guitar drums", "N_SOLO_TIGHT": "guitar drums", "N_DG_43": "guitar drums", "N_OUT_GUITAR": "guitar drums",
       "N_OUT_TIGHT": "guitar drums", "N_END_MED": "guitar drums", "G1_43": "guitar keys", "G1_ROOM": "guitar keys", "G1_SOLO": "guitar keys", "G2_ROOM": "keys guitar bass drums", "G2_STAGE": "keys guitar bass drums"}
drum_seen = lambda a, b: (a >= 199 and b <= 257) or a >= 284          # on the front camera the drummer is hidden behind the guitarist while he stands at his mic
vis = {r: 0.0 for r in ("guitar", "keys", "bass", "drums")}; sub = dict(vis)
for s in shots:
    v = VIS.get(s["framing"], "keys guitar bass" + (" drums" if drum_seen(s["start"], s["end"]) else "")).split()
    if s["framing"] == "N_LEFT" and s["start"] > 300:
        v.append("drums")
    for r in v:
        vis[r] += s["dur"]
    for r in s["subject"].split("+"):
        if r in sub:
            sub[r] += s["dur"]
        elif r == "band":
            for q in sub:
                if q != "drums" or drum_seen(s["start"], s["end"]):
                    sub[q] += 0  # band wides are counted apart
vis = {k: round(v, 1) for k, v in vis.items()}; sub = {k: round(v, 1) for k, v in sub.items()}
print("role s as the subject (singles and two-shots)", sub, "| band wides + room", round(sum(s["dur"] for s in shots if s["subject"] in ("band", "room", "band+room")), 1)); print("role s visible", vis)
TL = [(l["words"][0]["start"], l["words"][-1]["end"]) for l in json.load(open(R + "/metadata/timing/13.json", encoding="utf-8"))["lines"] if l.get("words")]
show_list = [(s["i"], "+".join(shows[s["i"]])) for s in shots if shows[s["i"]] and any(a < s["end"] and b > s["start"] for a, b in TL)]
print(len(shots), "shots, median", P["median_shot_s"], "mean", round(sum(durs) / len(durs), 2), "min", min(durs), "max", max(durs)); print("camera s", cam_s); print("subject s", subj)
print("letters:", show_list)
json.dump(dict(cam_s=cam_s, subj=subj, letters=show_list, role_subject=sub, role_visible=vis), open(DD + "/13_frames/cut3/stats.json", "w"))
if "--dry" not in sys.argv:
    json.dump(P, open(PP, "w", encoding="utf-8"), indent=1); print("wrote", PP)
