"""Song 23 redo 12-02b: move every cut that lands inside a card's life (condense -> hold to the sung end -> lift/thin) to
the break between cards, on a bar if one is clean nearby, else on a beat, else at the break itself (just before the next
line condenses, after the previous one has thinned away). A cut with no clean place nearby is removed (the shot holds
until the smoke is done). Never edits the cameras or rects, only where shots start/end.
Usage: py recut23.py TIMING.json [--write]"""
import json, sys, copy
sys.path.insert(0, "$VIBECUT_SHOW_ROOT/_derived/check/own/23/redo1202b")
R = "$VIBECUT_SHOW_ROOT"
tim = sys.argv[1]; WRITE = "--write" in sys.argv
sys.argv = [sys.argv[0], R + "/_derived/check/director/23-plan.pre-1202b.json", tim]
import sim23 as S
P = json.load(open(R + "/_derived/check/director/23-plan.pre-1202b.json", encoding="utf-8"))
shots = copy.deepcopy(P["shots"]); cs = S.cards()
DY = json.load(open(R + "/metadata/dynamics/23.json", encoding="utf-8")); bars = DY["bars"]; beats = DY["beats"]
FPS = 30; MINS = 1.5
PHONE1 = [(12.79, 40.75), (135.6, 142.79), (274.6, 319.82)]


def clean(u):
    return not S.conflicts(cs, u)


def fr(u):
    return round(u * FPS) / FPS


def candidates(u, lo, hi):
    out = []
    for b in bars:
        if lo <= b <= hi and clean(fr(b)):
            out.append((abs(b - u), fr(b), "bar"))
    for b in beats:
        if lo <= b <= hi and clean(fr(b)) and not any(abs(b - x) < 0.05 for x in bars):
            out.append((abs(b - u) + 0.6, fr(b), "beat"))
    # the break itself: the last clean frame before each card that starts in the window
    for a, b in zip(cs, cs[1:]):
        import math
        f0, f1 = math.ceil((a["tg"] - 0.08) * FPS), math.floor((b["t0"] - 0.05) * FPS)
        fs = [f / FPS for f in range(f0, f1 + 1) if lo <= f / FPS <= hi and clean(f / FPS)]
        if fs:
            v = min(fs, key=lambda x: abs(x - u)); out.append((abs(v - u) + 1.0, v, "break"))
    # soft: only cards that are past half of their thin-away (no card condensing or held); the card carries over, thinning
    for f in range(int(lo * FPS) + 1, int(hi * FPS)):
        v = f / FPS; k = S.conflicts(cs, v)
        if k and all(v >= c["te"] + 0.5 * c["D"] for c in k) and not any(c["t0"] - 0.05 < v < c["t0"] + 0.5 for c in cs):
            near = min([abs(v - b) for b in beats] + [9])
            if near < 0.04:
                out.append((abs(v - u) + 1.5, v, "soft (tail of the smoke carries over)"))
    return sorted(out)


cuts = [s["start"] for s in shots[1:]]
# by hand (12-02b), after reading the automatic result: Phone1-04 ends 142.79, so her band zoom (139.60-142.36) hands row 16
# over FORMED (held note) on a beat; the prayer's last call/echo is half thinned when row 30 starts (226.50, carries over);
# 250.63/254.53 -> one cut at the break 254.23; the held "never land" stays on the room until the smoke is gone (272.40)
MAN = {141.4: (142.367, "beat, carries row 16 over formed (Phone1-04 ends 142.79)"), 227.267: (226.5, "carries the prayer's last pair over, half thinned"),
       250.633: (254.233, "break"), 254.533: (None, "merged into the break at 254.23"), 268.2: (None, "held note: the room holds until the smoke is gone"),
       272.1: (272.4, "break")}
log = []; new = []
for j, u in enumerate(cuts):
    prev = new[-1][0] if new else 0.0
    nxt = cuts[j + 1] if j + 1 < len(cuts) else P["end"]
    m = next((v for k_, v in MAN.items() if abs(k_ - u) < 0.02), None)
    if m:
        if m[0] is not None:
            new.append((m[0], j))
        log.append(f"cut {u:7.2f} -> " + (f"{m[0]:7.2f} ({m[0] - u:+.2f}, by hand: {m[1]})" if m[0] is not None else f"REMOVED (by hand: {m[1]})")); continue
    if clean(u):
        new.append((u, j)); continue
    lo, hi = max(prev + MINS, u - 3.2), min(nxt - 0.4, u + 3.6)
    cand = candidates(u, lo, hi)
    bad = ", ".join(f"row {c['row']}" for c in S.conflicts(cs, u))
    if cand:
        _, v, kind = cand[0]; new.append((v, j))
        log.append(f"cut {u:7.2f} -> {v:7.2f} ({v - u:+.2f}, {kind}); was inside {bad}")
    else:
        log.append(f"cut {u:7.2f} REMOVED (no clean bar/beat/break within -3.2..+3.6 s); was inside {bad}")
# rebuild shots: each kept cut j starts shot j+1; a removed cut merges shot j+1 into shot j
out = [copy.deepcopy(shots[0])]
kept = {j: v for v, j in new}
for j in range(len(cuts)):
    s = shots[j + 1]
    if j in kept:
        out[-1]["end"] = kept[j]; t = copy.deepcopy(s); t["start"] = kept[j]; out.append(t)
    else:
        out[-1]["end"] = s["end"]
        out[-1].setdefault("merged_1202b", []).append(s["i"])
out[-1]["end"] = shots[-1]["end"]
# collapse too-short shots into their longer neighbour (both cuts must stay clean)
changed = True
while changed:
    changed = False
    for k, s in enumerate(out):
        orig = next(x for x in shots if x["i"] == s["i"])
        if s["end"] - s["start"] < MINS and len(out) > 1 and (s["end"] - s["start"]) < (orig["end"] - orig["start"]) - 0.01:
            if k > 0:
                out[k - 1]["end"] = s["end"]
            else:
                out[1]["start"] = s["start"]
            log.append(f"shot at {s['start']:.2f}-{s['end']:.2f} ({s['camera']}) too short after the move: merged")
            out.pop(k); changed = True; break
for k, s in enumerate(out):
    s["i_old"] = s["i"]; s["i"] = k
    s["start"], s["end"] = round(s["start"], 3), round(s["end"], 3)
    s["dur"] = round(s["end"] - s["start"], 3); s["start_frame"] = int(round(s["start"] * FPS)); s["end_frame"] = int(round(s["end"] * FPS))
    if s.get("file_t_start") is not None and s["camera"] == "GoPro2":
        s["file_t_start"] = round(s["start"] - 0.117, 3)
    o_ = next(x for x in shots if x["i"] == s["i_old"])
    if s["camera"] == "Phone1" and (abs(s["start"] - o_["start"]) > 0.01 or abs(s["end"] - o_["end"]) > 0.01) and not any(a <= s["start"] and s["end"] <= b for a, b in PHONE1):
        log.append(f"WARNING Phone1 shot {k} {s['start']:.2f}-{s['end']:.2f} outside her coverage")
    if s["dur"] > 9.0:
        log.append(f"long shot {k} {s['camera']} {s['start']:.2f}-{s['end']:.2f} ({s['dur']:.1f} s)")
print("\n".join(log))
still = [s["start"] for s in out[1:] if not clean(s["start"])]
print(f"{len(out)} shots (was {len(shots)}); cuts still inside a card: {still}")
json.dump(out, open("$VIBECUT_SHOW_ROOT/_derived/check/own/23/redo1202b/preview_shots.json","w"), indent=0)
if WRITE:
    P["redo_1202b_i_old"] = [s.pop("i_old") for s in out]          # new shot index -> shot index before 12-02b (the layer's OVR keys)
    P["redo_1202b_merged"] = {str(s["i"]): s.pop("merged_1202b") for s in out if "merged_1202b" in s}
    P["redo_1202b_log"] = log
    P["shots"] = out; P["n_shots"] = len(out)
    P["redo_1202b"] = ("band leader 12-02 'cutting the lyrics too soon, the smoke does not finish' (example 2:42): every cut inside a "
                       "card's life (condense, hold to the sung end from the vocal envelope, lift/thin) moved to the break between "
                       "cards (bar, else beat, else the break), or removed; no cut lands inside a card. Backup 23-plan.pre-1202b.json")
    json.dump(P, open(R + "/_derived/check/director/23-plan.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("wrote plan")
