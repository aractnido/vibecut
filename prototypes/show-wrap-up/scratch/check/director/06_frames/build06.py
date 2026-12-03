# executed at the end of plan06.py (shares its globals)
SECTIONS = [(0, "intro"), (18.92, "hook1"), (41.38, "verse1"), (63.83, "pre1"), (71.28, "chorus1"), (86.26, "verse2"),
            (108.69, "pre2"), (116.17, "chorus2"), (147.95, "solo"), (175.96, "riff_ooh"), (181.53, "drum_break"),
            (187.14, "bass_vocal"), (190.89, "breakdown"), (198.34, "build"), (205.84, "chorus3"), (235.71, "hook2"),
            (250.64, "chorus4"), (265.57, "outro")]


def section(t):
    n = SECTIONS[0][1]
    for a, name in SECTIONS:
        if t >= a - 1e-6:
            n = name
    return n


def inten(a, e):
    xs = [BI[j] for j, t in enumerate(BARS) if a - 0.01 <= t < e]
    if not xs:
        xs = [BI[[j for j, t in enumerate(BARS) if t <= a][-1]]] if a >= BARS[0] else [BI[0]]
    return round(sum(xs) / len(xs), 3)


def zoom(r):
    return round(1440 / (r[3] - r[1]), 3)


shots = []
for i, x in enumerate(S):
    start = x["start"]
    end = S[i + 1]["start"] if i + 1 < len(S) else END
    d = dict(i=i, start=round(start, 3), end=round(end, 3), dur=round(end - start, 3),
             start_frame=round(start * FPS), end_frame=round(end * FPS))
    if x["camera"] == "panels":
        n = len(x["r0"])
        pans = []
        for k in x["r0"]:
            cam = "GoPro1" if k.startswith("G1") else "GoPro2"
            r = P[n][k]
            pans.append(dict(camera=cam, role=k.split("_")[1], rect=r, zoom=zoom(r), source_file=SRC[cam],
                             file_t_start=round(start - OFF[cam], 3)))
        d.update(camera="panels", source_file=None, file_t_start=None, subject=x["subject"],
                 roles_visible=sorted({p_["role"] for p_ in pans}), framing=x["framing"], aspect="panels", fill=None,
                 rect_start_px=None, rect_end_px=None, zoom_start=None, zoom_end=None, panels=pans,
                 move="still", rate_log_per_s=0.0)
        d["needs"] = ["panels"] + x["needs"]
    else:
        cam = x["camera"]
        r0, r1 = R[x["r0"]], R[x["r1"]]
        z0, z1 = zoom(r0), zoom(r1)
        rate = round(math.log(z1 / z0) / (end - start), 4)
        if x["r0"] == x["r1"]:
            mv = "still"
        elif abs(z1 - z0) < 0.01:
            mv = "drift"
        else:
            mv = "servo push in" if z1 > z0 else "servo pull out"
        d.update(camera=cam, source_file=SRC[cam], file_t_start=round(start - OFF[cam], 3), subject=x["subject"],
                 roles_visible=ROLES_IN[x["r0"]].split(), framing=x["framing"],
                 aspect=x["aspect"], fill="blur" if x["aspect"] == "9:16" else None, rect_start_px=r0, rect_end_px=r1,
                 zoom_start=z0, zoom_end=z1, panels=None, move=mv, rate_log_per_s=rate)
        d["needs"] = (["vertical_9_16_fill"] if x["aspect"] == "9:16" else []) + x["needs"]
    d.update(freeze=False, cut="plain (hard)", cut_on=x["cut_on"], special=x["special"],
             thumb_t=round((start + end) / 2, 3), section=section(start), intensity=inten(start, end), why=x["why"])
    shots.append(d)

LIM = {"GoPro1": 1.54, "GoPro2": 3.16}
probs = []
for k, s_ in enumerate(shots):
    if s_["panels"]:
        items = [(p_["camera"], p_["zoom"]) for p_ in s_["panels"]]
        for a_, b_ in zip(s_["panels"], s_["panels"][1:]):
            if a_["camera"] == b_["camera"]:
                probs.append(f"{k}: adjacent panels same camera")
    else:
        items = [(s_["camera"], s_["zoom_start"]), (s_["camera"], s_["zoom_end"])]
    for c, z in items:
        a, e = CAMS[c][0][2], CAMS[c][0][3]
        if not (a <= s_["start"] and s_["end"] <= e):
            probs.append(f"{k}: {c} outside coverage")
        if z > LIM[c] + 0.01 and not (s_["subject"] == "drums" and s_["dur"] < 2.0):
            probs.append(f"{k}: zoom {z} > {LIM[c]}")
    if abs(s_["rate_log_per_s"]) > 0.05:
        probs.append(f"{k}: rate {s_['rate_log_per_s']}")
    if s_["aspect"] == "9:16":
        for nb in (k - 1, k + 1):
            if 0 <= nb < len(shots) and shots[nb]["camera"] == s_["camera"]:
                probs.append(f"{k}: vertical next to same camera {nb}")
    if k and shots[k - 1]["camera"] == s_["camera"] != "panels":
        p_ = shots[k - 1]
        ratio = max(p_["zoom_end"], s_["zoom_start"]) / min(p_["zoom_end"], s_["zoom_start"])
        if ratio < 1.5 and p_["aspect"] == s_["aspect"]:
            probs.append(f"{k}: same camera, same format, zoom ratio {ratio:.2f} ({p_['subject']} -> {s_['subject']})")
    if s_["dur"] < 1.0:
        probs.append(f"{k}: short {s_['dur']}")
print("\n".join(probs) or "checks ok")

durs = [s_["dur"] for s_ in shots]
role_subj = {r: 0.0 for r in ["guitar", "keys", "drums", "bass", "crowd"]}
role_vis = {r: 0.0 for r in ["guitar", "keys", "drums", "bass"]}
for s_ in shots:
    subj = s_["subject"].split("+") if s_["subject"] != "band" else ["guitar", "keys", "drums", "bass"]
    for r in subj:
        role_subj[r] += s_["dur"]
    for r in s_["roles_visible"]:
        role_vis[r] += s_["dur"]
role_subj = {k: round(v, 1) for k, v in role_subj.items()}
role_vis = {k: round(v, 1) for k, v in role_vis.items()}
print(len(shots), "shots; median", statistics.median(durs), "mean", round(statistics.mean(durs), 2))
print("subject", role_subj)
print("visible", role_vis)

plan = {
    "song": "06", "title": "I Was Made for Lovin' You", "version": "v1 director draft 2026-11-29 (overnight)",
    "fps": 29.97003, "n_shots": len(shots), "median_shot_s": round(statistics.median(durs), 2),
    "mean_shot_s": round(statistics.mean(durs), 2), "end": END, "fade_out": FADE,
    "sources": {
        "GoPro1": SRC["GoPro1"] + " (raw 3840x2160 AV1, 29.97): file t = song t, song 0-302.0, one file.",
        "GoPro2": SRC["GoPro2"] + " (raw 3840x2160 HEVC, 29.97): file t = song - 1.142, song 1.142-276.15. Centre covered by a woman's hair 62-68 s and by two women from ~211 s to the end: after 211 only the keys (left, x1190-1440) and the bassist (right) are used from it."},
    "rect_format": "source pixels [x0,y0,x1,y1] in the RAW _derived/media files. zoom = 1440 / rect height. aspect 16:9 = 2560x1440 output; 9:16 = 810x1440 vertical slice centred, sides filled with the same frame blurred and darkened (fill \"blur\"); panels = N vertical panels of (2560/N)x1440 with a 2 px dark gap, each rect of aspect (2560/N)/1440, cameras alternate between adjacent panels. Moves: rect_start -> rect_end, constant log zoom, smootherstep centre travel.",
    "zoom_limits": "GoPro1 <= 1.54x (bass portraits 675x1200 = 1.2x to keep him whole); GoPro2 <= 3.16x (verticals 256x456); one brief drummer close-up 2.0x (< 2 s).",
    "music": MUSIC, "voices": VOICES, "pacing": PACING,
    "seconds_per_role_as_subject": role_subj, "seconds_per_role_visible": role_vis,
    "roles_note": "subject 'band' counts for all four; panels and two-shots count for each role in them; crowd = dancers cutaways.",
    "text_room": "16:9 GoPro1 shots keep the stage floor and monitors in the lower third; verticals leave both blurred side bands; GoPro1 dead areas for text: ceiling rig (y<700) and the left wall/screen (x<1300).",
    "shots": shots,
}
json.dump(plan, open(os.path.join(ROOT, "_derived", "check", "director", "06-plan.json"), "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
