"""13 Separate Ways: the cut for "The lights" (band leader 2026-12-02). Rule-based, so it can be re-run when a timing or a rule changes.
His rules:
  - the Nikon first (over GoPro2); GoPro2 ONLY for the people on the dance floor (its room framing, a few times);
  - GoPro1 a little, only to show the lights, 2-3 s, with a slight handheld move ("so the brain knows they are real ... not for
    too long"); on GoPro1 the bass is shown only when he is away from his mic (setup/bass_at_mic_13.py), so the usual side shot is
    a 4:3 framing of the left string over guitar, keys and drums, without him;
  - guitar and keys sing the verses, the bass helps in the choruses; the solo is the guitar's;
  - cuts fall between sung lines (setup/qa_cuts_vs_lines.py: 0 flags), on a beat when the gap allows;
  - a lit word must be seen: while letters are lit the shot shows their string (both strings: a wide; left: keys+guitar under the
    left string; right: the bass under the right string). The end of chorus 2 (bulbs blow, the flip to the other side) and the
    return (one bulb sparks, colour snaps back) are held on a wide.
Look: plan "soften" (Nikon 0.72) and "match" (GoPros matched to the Nikon per stage light), title in hollow red 80s letters.
Usage: <gpu python> setup/plan_13_st.py   (writes _derived/check/director/13-plan.json; the old one -> 13-plan.pre-lights.json)"""
import importlib.util, json, os, shutil
import numpy as np, soundfile as sf
R = "$VIBECUT_SHOW_ROOT"; PP = R + "/_derived/check/director/13-plan.json"; FPS = 30
old = json.load(open(PP, encoding="utf-8"))
if not os.path.exists(R + "/_derived/check/director/13-plan.pre-lights.json"):
    shutil.copy(PP, R + "/_derived/check/director/13-plan.pre-lights.json")
T = json.load(open(R + "/metadata/timing/13.json", encoding="utf-8")); D = json.load(open(R + "/metadata/dynamics/13.json", encoding="utf-8"))
beats = np.array(D["beats"], float); bars = np.array(D["bars"], float); fr = lambda t: round(t * FPS) / FPS
sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); LY = m.Layer("13")
EV = [(e["on"][0], min(e["off"], e["te"] + 0.6), "L" if e["slots"][0] < 4 else "R") for e in LY.ev]   # a word must be seen while sung and 0.6 s after
away = [(o["t"], (o["x"] is None) or np.hypot(o["x"] - 2599, o["y"] - 974) > 200) for o in json.load(open(R + "/_derived/check/own/13/bass_head_gopro1.json"))]
bass_away = lambda a, b: all(v for t, v in away if a - 0.3 <= t <= b + 0.3)
# the voice: where each sung line really ends (as qa_cuts_vs_lines.py)
au, sr = sf.read(R + "/_derived/scratch/stems/13/vocals_roformer.flac"); au = au.mean(1) if au.ndim > 1 else au; h = sr // 50
env = np.sqrt(np.convolve(au[: len(au) // h * h] ** 2, np.ones(h) / h, "same")[::h]); FLOOR = max(0.004, 0.08 * np.percentile(env, 98))
LN = sorted([l for l in T["lines"] if l["status"] == "confirmed" and l.get("words")], key=lambda l: l["start"]); lines = []
for k, l in enumerate(LN):
    a = l["words"][0]["start"]; e = l["words"][-1]["end"]; nxt = LN[k + 1]["start"] if k + 1 < len(LN) else e + 3; j = int(e * 50)
    while j < min(len(env), int(min(nxt, e + 2.5) * 50)) and env[j] > FLOOR:
        j += 1
    lines.append((a, max(e, j / 50), l["row"]))
# ---- where a cut may fall: in the gap after each line (>= 0.6 s after the voice, on a beat if one is there), else on the next line's first frame
cands = []
for k, (a, e, row) in enumerate(lines):
    nxt = lines[k + 1][0] if k + 1 < len(lines) else 1e9
    if nxt - e > 2.0:
        cands.append(fr(e + 0.75)); continue                                   # a long gap: beats take over below
    lo, hi = e + 0.62, nxt + 0.03; bb = beats[(beats >= lo) & (beats <= hi)]
    cands.append(fr(bb[np.argmin(np.abs(bb - (lo + hi) / 2))]) if len(bb) else (fr((lo + hi) / 2) if hi > lo else fr(nxt + 0.02)))
sung = lambda t: any(a - 0.3 < t < e + 0.62 for a, e, _ in lines)
cands += [fr(b) for b in beats if not sung(b) and 6.9 <= b <= 334]; cands = sorted(set(cands)); isbar = lambda t: np.abs(bars - t).min() < 0.05
c1, c2, c3 = LY.chor; v2 = LY.rows[21]["start"]
SECT = [("talk", 0.0, 6.9), ("riff", 6.9, LY.v1 - 0.4), ("verse", LY.v1 - 0.4, c1[0] - 0.3), ("chorus", c1[0] - 0.3, c1[1] + 0.6), ("riff", c1[1] + 0.6, v2 - 0.4),
        ("verse", v2 - 0.4, c2[0] - 0.3), ("chorus", c2[0] - 0.3, LY.os0), ("solo", LY.os0, LY.os1), ("chorus", LY.os1, c3[1] + 0.6), ("outro", c3[1] + 0.6, 328.0), ("end", 328.0, old["end"])]
DUR = dict(talk=(6.9, 6.9, 6.9), riff=(2.6, 3.63, 4.6), verse=(2.6, 4.4, 7.6), chorus=(3.0, 4.0, 7.9), solo=(1.8, 3.4, 5.2), outro=(2.6, 3.63, 5.5), end=(9, 11, 12))
HOLD = [(c2[1] - 2.2, LY.os0 + 1.6), (LY.os1 - 4.4, c3[0] + 1.5)]            # the bulbs blow + the flip; the spark + the return: no cut, on a wide
sect_at = lambda t: next((n for n, a, b in SECT if a <= t < b), "end")
cuts = [0.0]; t = 0.0; END = fr(old["end"]); segno = dict(riff=0, solo=0, outro=0); SHORT = set()
while t < END - 0.05:
    kind = sect_at(t + 0.01); dmin, dt, dmax = DUR[kind]; sec_end = next(b for n, a, b in SECT if a <= t + 0.01 < b)
    short = False
    if kind in segno:                                                          # every third instrumental shot is a short one (6 beats) for the side camera
        segno[kind] += 1; short = segno[kind] % 3 == 2
        if short:
            dmin, dt, dmax = 2.2, 2.72, 3.2
    ok = [c for c in cands if t + dmin <= c <= t + dmax and not any(a < c < b for a, b in HOLD)]
    if short and ok:
        SHORT.add(t)
    if kind in ("riff", "solo", "outro") and not short:
        ok = [c for c in ok if isbar(c) or kind == "solo"] or ok
    if kind == "end" or not ok:
        nx = [c for c in cands if c > t + dmin and not any(a < c < b for a, b in HOLD)]; c = min(nx) if (nx and kind != "end") else END
    else:
        c = min(ok, key=lambda c: abs(c - (t + dt)) + (0.0 if abs(c - sec_end) > 0.5 else -1.0))
    if kind == "talk":
        c = fr(6.9)
    c = min(c, END); cuts.append(c); t = c
if cuts[-1] - cuts[-2] < 2.0:
    cuts.pop(-2)
# ---- framings (source pixels). sees = which string's letters the framing shows
N, G1, G2 = "Nikon", "GoPro1", "GoPro2"
FRM = dict(
    N_WIDE_A=(N, "16:9", [0, 100, 3333, 1975], [0, 130, 3180, 1919], "band", "LR"), N_WIDE_B=(N, "16:9", [0, 120, 3240, 1943], [0, 95, 3360, 1985], "band", "LR"),
    N_WIDE_C=(N, "16:9", [0, 110, 3120, 1865], [0, 100, 3333, 1975], "band", "LR"),       # all start at x 0 and above y 130: the left letters hang at y 250-470
    N_LEFT=(N, "16:9", [0, 150, 2100, 1331], [30, 170, 2040, 1301], "guitar+keys", "L"), N_RIGHT=(N, "16:9", [1750, 230, 3410, 1164], [1790, 252, 3370, 1141], "bass", "R"),
    N_GK_TWO=(N, "16:9", [0, 480, 2000, 1605], [50, 508, 1950, 1577], "guitar+keys", ""), N_KEYS_MED=(N, "16:9", [0, 528, 1607, 1432], [0, 552, 1523, 1408], "keys", ""),
    N_GUITAR_MED=(N, "16:9", [783, 485, 2257, 1315], [834, 514, 2206, 1286], "guitar", ""), N_GUITAR_WIDE=(N, "16:9", [700, 450, 2300, 1350], [740, 472, 2260, 1328], "guitar", ""),
    N_DRUMS_MED=(N, "16:9", [1086, 630, 2474, 1410], [1122, 650, 2438, 1390], "drums", ""), N_BASS_MED=(N, "16:9", [2119, 539, 3581, 1361], [2158, 561, 3542, 1339], "bass", ""),
    N_GUITAR_VERT=(N, "9:16", [1098, 350, 1942, 1850], [1098, 350, 1942, 1850], "guitar", ""), N_KEYS_VERT=(N, "9:16", [0, 350, 844, 1850], [0, 350, 844, 1850], "keys", ""),
    G1_43=(G1, "4:3", [1280, 330, 2527, 1265], [1310, 352, 2497, 1242], "lights", "L"), G1_WIDE=(G1, "16:9", [958, 379, 3342, 1721], [823, 335, 3342, 1753], "lights", "L"),
    G2_ROOM=(G2, "16:9", [1400, 650, 3300, 1719], [1400, 650, 3300, 1719], "room", "LR"))
POOL = dict(
    riff=["N_KEYS_MED", "N_WIDE_A", "G1_43", "N_GUITAR_MED", "N_LEFT", "G2_ROOM", "N_DRUMS_MED", "N_WIDE_B", "G1_WIDE", "N_GK_TWO", "N_WIDE_C"],
    verse=["N_GK_TWO", "N_KEYS_MED", "N_GUITAR_MED", "N_LEFT", "N_KEYS_VERT", "N_GUITAR_WIDE", "N_WIDE_B"],
    chorus=["N_WIDE_A", "N_GK_TWO", "N_LEFT", "N_WIDE_B", "G2_ROOM", "N_BASS_MED", "N_RIGHT", "N_WIDE_C", "N_GUITAR_MED", "N_LEFT", "N_DRUMS_MED"],
    solo=["N_GUITAR_MED", "N_WIDE_A", "N_GUITAR_VERT", "N_DRUMS_MED", "N_GUITAR_WIDE", "G2_ROOM", "N_GUITAR_MED", "N_KEYS_MED", "N_GUITAR_VERT", "N_WIDE_B", "N_GUITAR_WIDE"],
    outro=["N_WIDE_A", "G1_43", "N_GUITAR_MED", "N_WIDE_B", "G2_ROOM", "N_GUITAR_WIDE", "G1_WIDE", "N_DRUMS_MED", "N_WIDE_C", "N_GUITAR_VERT"],
    talk=["N_WIDE_A"], end=["N_WIDE_A"])
shots = []; idx = {k: 0 for k in POOL}; last = dict(G1=-99.0, G2=-99.0, name=None, bass=-99.0); flip = False
for a, b in zip(cuts, cuts[1:]):
    kind = sect_at(a + 0.01); need = {s for on, off, s in EV if on < b - 0.3 and off > a + 0.25}; hold = any(x < b and y > a for x, y in HOLD)

    def fits(nm):
        cam, asp, r0, r1, subj, sees = FRM[nm]
        if nm == last["name"] or not need <= set(sees):
            return False
        if hold and not nm.startswith("N_WIDE"):
            return False
        if cam == G1 and (b - a > 3.25 or a - last["G1"] < 9 or (nm == "G1_WIDE" and not bass_away(a, b))):
            return False
        if cam == G2 and (not 2.4 <= b - a <= 5.3 or a - last["G2"] < 24):
            return False
        if nm == "N_BASS_MED" and a - last["bass"] < 40:
            return False
        if need and not sees and kind != "solo":
            return False
        return True

    pool = POOL[kind]; pick = next((pool[(idx[kind] + j) % len(pool)] for j in range(len(pool)) if fits(pool[(idx[kind] + j) % len(pool)])), None)
    side = next((nm for nm in ("G1_WIDE", "G1_43") if a in SHORT and fits(nm)), None)        # the short instrumental shots belong to the side camera
    if side:
        pick = side
    elif pick is None:                                                          # nothing in the rotation fits: a wide always shows the words
        pick = next(nm for nm in ("N_WIDE_A", "N_WIDE_B", "N_WIDE_C") if nm != last["name"])
    else:
        idx[kind] = (pool.index(pick) + 1) % len(pool) if pick in pool else idx[kind]
    cam, asp, r0, r1, subj, sees = FRM[pick]; flip = not flip
    if flip and pick.startswith(("N_WIDE", "N_LEFT", "N_RIGHT")):
        r0, r1 = r1, r0                                                        # pushes and pulls alternate on the wide framings
    s = dict(i=len(shots), start=a, end=b, dur=round(b - a, 3), camera=cam, subject=subj, framing=pick, aspect=asp, fill="blur" if asp == "9:16" else None,
             rect_start_px=r0, rect_end_px=r1, panels=None, freeze=False, section=kind, needs=sorted(need), cut="plain (hard)",
             why=f"{kind}: {pick}" + (f", shows the lit letters ({'+'.join(sorted(need))})" if need else "") + (", held through the bulbs" if hold else ""))
    if cam == G1:
        s["sway"] = 0.8; last["G1"] = b
    if cam == G2:
        last["G2"] = b
    if pick in ("N_BASS_MED", "N_RIGHT"):
        last["bass"] = b
    last["name"] = pick; shots.append(s)
P = {k: v for k, v in old.items() if k not in ("shots", "n_shots", "median_shot_s", "mean_shot_s", "seconds_per_role_as_subject", "seconds_per_role_visible", "roles_note",
                                                "tripod_note", "gopro2_room_note", "text_room", "zoom_limits", "version", "title_style")}
P.update(version="v2 'The lights' 2026-12-02 (setup/plan_13_st.py)", shots=shots, n_shots=len(shots), median_shot_s=round(float(np.median([s["dur"] for s in shots])), 2),
         soften={"Nikon": 0.72}, match={"file": R + "/setup/design_13/tone_13.json", "strength": 1.0, "outside": 0.35},
         match_why="band leader 12-02: frame 1 of the tone sheet = GoPros matched to the Nikon per stage light, no cold tone (the cold tone is the layer's, on the solo)",
         title_over_fade=True, fade_in_s=2.2,
         title_style={"font": r"C:\Windows\Fonts\BOOKOSB.TTF", "size": 150, "year_size": 96, "color": [0.93, 0.10, 0.08], "outline": 5, "rules": True, "center": True, "upper": True, "drift": [1.10, 3.4],
                      "why": "hollow red 80s title-card letters that drift in and lock (band leader 12-02, his pick of the concept sheet)"},
         year="1983", sections_13=[[n, round(a, 2), round(b, 2)] for n, a, b in SECT])
json.dump(P, open(PP, "w", encoding="utf-8"), indent=1)
cam_s = {c: round(sum(s["dur"] for s in shots if s["camera"] == c), 1) for c in (N, G1, G2)}
print(len(shots), "shots; seconds per camera", cam_s, "; GoPro1 shots", [(round(s["start"], 1), s["dur"], s["framing"]) for s in shots if s["camera"] == G1])
print("GoPro2 shots", [(round(s["start"], 1), s["dur"]) for s in shots if s["camera"] == G2]); print("framings", {k: sum(1 for s in shots if s["framing"] == k) for k in FRM})
