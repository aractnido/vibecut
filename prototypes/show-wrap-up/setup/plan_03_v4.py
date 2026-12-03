"""03 plan v4 = v2 + the band director's pacing notes and his per-camera zoom limits (2026-11-29). No cut moves; cuts are
only REMOVED (neighbouring shots merged into one longer shot).
  - Intro (0-52.8) and riff break (77-104.2) stay fast ("I love that").
  - Verses 1/2/3 slow down from the first sung line: neighbouring shots merge into ~6 s shots (two phrases). Same camera ->
    the shot drifts from the first framing to the last (one player to the next); different cameras -> the shot of a
    singer (guitar / keys) is kept, else the first.
  - "I promise you, I [...]" (68.69-75.02): one shot, the keys player close widening to the two singers (the
    guitar+keys framing of shot 14), no cut to the bassist ("stay with the guitarist and Phone3 a little longer").
  - Chorus, instrumental, last chorus unchanged.
  - Zoom limits from zoom_picker.py --cameras (zoomtool/03-zoom-limits.json): a shot tighter than its camera's limit
    zooms out around its centre (the frame grows mostly downward), shots under 2 s keep their framing.
Writes _derived/check/director/03-plan.v4.json and 03-plan.v4-changes.md."""
import json, math
D = r"$VIBECUT_SHOW_ROOT\_derived\check"
P = json.load(open(D + r"\director\03-plan.v2.json", encoding="utf-8")); S = P["shots"]
LIM = json.load(open(D + r"\zoomtool\03-zoom-limits.json", encoding="utf-8"))
W, H = 3840, 2160
VERSES = [(52.8, 77.0), (104.2, 129.75), (171.36, 198.5)]
MAXLEN, BRIEF = 6.8, 2.0
by = {s["i"]: s for s in S}
SINGERS = ("guitar", "keys")
log = []


def fit(r, aspect, h=None, top_keep=0.0):
    x0, y0, x1, y1 = r; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; h0 = y1 - y0
    h = h or h0; h = min(h, H, W / aspect); w = h * aspect; cy += (h - h0) / 2 * top_keep
    x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    return [round(x0), round(y0), round(x0 + w), round(y0 + h)]


AR = {"16:9": 16 / 9, "4:3": 4 / 3}
ROLE_T = {"guitar": 0.0, "keys": 0.0, "bass": 0.0, "drums": 0.0, "band": 0.0}
for g in S:
    rs = [r for r in g["subject"].split("+") if r in ROLE_T] or ["band"]
    for r in rs: ROLE_T[r] += (g["end"] - g["start"]) / len(rs)
out, k = [], 0
while k < len(S):
    s = S[k]
    if s["i"] == 19:                                                 # the promise: keys close -> the two singers
        a, b = by[19], by[20]; two = by[14]
        m = dict(a, end=b["end"], subject="guitar+keys", framing="KEYS_TO_SINGERS_TWO", aspect="4:3",
                 rect_start_px=fit(a["rect_start_px"], 4 / 3), rect_end_px=fit(two["rect_start_px"], 4 / 3),
                 move="drift / widen: keys close -> guitar+keys", why="'I promise you ... I'll run away with you': stay with the singers (director)")
        out.append(m); log.append(f"| 19+20 | {a['start']:.2f}-{b['end']:.2f} | merged: keys close widening to the two singers (no cut to bass) |"); k += 2; continue
    inv = next((v for v in VERSES if v[0] <= s["start"] < v[1]), None)
    grp = [s]
    if inv:
        while k + len(grp) < len(S):
            nx = S[k + len(grp)]
            if not (nx["start"] < inv[1] and nx["end"] <= inv[1] + 3.5) or nx["end"] - s["start"] > MAXLEN or nx["i"] == 19:
                break
            grp.append(nx)
    if len(grp) == 1:
        out.append(s); k += 1; continue
    a, b = grp[0], grp[-1]
    if all(g["camera"] == a["camera"] for g in grp):
        asp = next((g["aspect"] for g in grp if any(r in g["subject"] for r in SINGERS)), a["aspect"])
        m = dict(a, end=b["end"], aspect=asp, rect_start_px=fit(a["rect_start_px"], AR[asp]), rect_end_px=fit(b["rect_end_px"], AR[asp]),
                 subject="+".join(dict.fromkeys(p for g in grp for p in g["subject"].split("+"))), framing="DRIFT_" + "_TO_".join(g["framing"] for g in grp),
                 move="drift between players", why=" / ".join(g.get("why", "")[:80] for g in grp))
        how = "same camera: drift " + " -> ".join(g["subject"] for g in grp)
    else:
        # balance (director: "balance phone3, guitar, drums, bass too, this is a band video"): keep the shot whose
        # role has had the least screen time so far in the plan; ties -> a singer
        def tot(g):
            rs = [r for r in g["subject"].split("+") if r in ROLE_T] or ["band"]
            return min(ROLE_T.get(r, 0) for r in rs) - (0.5 if any(r in g["subject"] for r in SINGERS) else 0)
        keep = min(grp, key=tot)
        for g in grp:
            rs = [r for r in g["subject"].split("+") if r in ROLE_T] or ["band"]
            for r in rs: ROLE_T[r] = ROLE_T.get(r, 0) - (g["end"] - g["start"]) / len(rs)
        rs = [r for r in keep["subject"].split("+") if r in ROLE_T] or ["band"]
        for r in rs: ROLE_T[r] = ROLE_T.get(r, 0) + (b["end"] - a["start"]) / len(rs)
        m = dict(keep, start=a["start"], end=b["end"], cut=a.get("cut", "plain"), why=keep.get("why", ""))
        how = f"kept {keep['camera']} {keep['subject']} (least screen time) over " + ", ".join(f"{g['camera']} {g['subject']}" for g in grp if g is not keep)
    out.append(m); log.append(f"| {'+'.join(str(g['i']) for g in grp)} | {a['start']:.2f}-{b['end']:.2f} | merged ({b['end'] - a['start']:.1f} s): {how} |")
    k += len(grp)
# director's moment edits (2026-11-29): 1:47 the bassist flubbed the line and looks nervous -> the two singers instead
# (the guitar+keys two-shot of shot 37), no reshuffle; he comes back on "I had to make [...]" (the guitar slot 113.17)
by_start = {round(m["start"], 2): m for m in out}
if 106.8 in by_start:
    m = by_start[106.8]; two = [1000, 880, 1950, 1592]                # GoPro2: keys and guitar from the front (checked at 109.7)
    m.update(camera="GoPro2", subject="guitar+keys", framing="SINGERS_TWO_FRONT", aspect="4:3", rect_start_px=two, rect_end_px=two,
             why="1:47: the two singers held (director: bassist off this line); GoPro2 so GoPro1 does not run four shots in a row")
    m.pop("rect_space", None); log.append("| 32+33 | 106.80-113.17 | director: the two singers instead of the bassist (flubbed line) |")
if 113.17 in by_start:
    m = by_start[113.17]; bs = by[33]
    m.update(camera="GoPro1", subject="bass", framing="BASS_MS", aspect="4:3", rect_start_px=fit(bs["rect_start_px"], 4 / 3),
             rect_end_px=fit(bs["rect_end_px"], 4 / 3), why="'I had to make [...]': the bassist (director)")
    m.pop("rect_space", None); log.append("| 34 | 113.17-116.36 | director: the bassist on 'I had to make [...]' |")
# per-camera zoom limits
lim_rows = []
for s in out:
    L = LIM.get(s["camera"])
    if not L:
        continue
    zmax = 1440 / (L["r0"][3] - L["r0"][1]); dur = s["end"] - s["start"]
    z = max(1440 / (s["rect_start_px"][3] - s["rect_start_px"][1]), 1440 / (s["rect_end_px"][3] - s["rect_end_px"][1]))
    # brief exemption only for the drummer (hidden on both cameras most of the song; "the drummer in 31 is fine"); a brief
    # tight shot of anyone else is held to the limit too (director: "01:24 is too much zoom (guitar)")
    if z > zmax + 0.02 and (dur >= BRIEF or s["subject"] != "drums"):
        hh = 1440 / zmax; asp = s.get("aspect", "16:9")
        s["rect_start_px"] = fit(s["rect_start_px"], AR[asp], max(hh, s["rect_start_px"][3] - s["rect_start_px"][1]), 0.7)
        s["rect_end_px"] = fit(s["rect_end_px"], AR[asp], max(hh, s["rect_end_px"][3] - s["rect_end_px"][1]), 0.7)
        lim_rows.append(f"| {s['i']} | {s['start']:.2f} | {s['camera']} {s['subject']} | {z:.2f}x -> {zmax:.2f}x |")
for n, s in enumerate(out):
    s["orig_i"] = s["i"]; s["i"] = n
    s["upscale_v2"] = round(max(1440 / (s["rect_start_px"][3] - s["rect_start_px"][1]), 1440 / (s["rect_end_px"][3] - s["rect_end_px"][1])), 2)
    s["rate_log_per_s"] = round(math.log((s["rect_end_px"][2] - s["rect_end_px"][0]) / (s["rect_start_px"][2] - s["rect_start_px"][0])) / max(s["end"] - s["start"], 1e-3), 4)
P["shots"] = out; P["n_shots"] = len(out)
P["version"] = f"v4 (2026-11-29): v2 + slower verses, the promise held on the singers, per-camera zoom limits (GoPro1 {1440 / (LIM['GoPro1']['r0'][3] - LIM['GoPro1']['r0'][1]):.2f}x, GoPro2 {1440 / (LIM['GoPro2']['r0'][3] - LIM['GoPro2']['r0'][1]):.2f}x)"
json.dump(P, open(D + r"\director\03-plan.v4.json", "w", encoding="utf-8"), indent=1)
md = ["# 03 plan v4: changes from v2 (cuts only removed, never moved)", "", "## Merges (verses slow down; the promise stays on the singers)", "",
      "| Shots (v2) | Time | What |", "|---|---|---|"] + log + ["", "## Zoom limits (per camera, from the picker)", "",
      "| Shot (v4) | Start | Camera / subject | Zoom |", "|---|---|---|---|"] + lim_rows
open(D + r"\director\03-plan.v4-changes.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
print(len(S), "->", len(out), "shots;", len(log), "merges;", len(lim_rows), "zoomed out to the camera limit")
print("\n".join(log))
