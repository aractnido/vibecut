"""Director plan for 07 Talk Dirty To Me (GoPro1 + GoPro2). Writes _derived/check/director/07-plan.json.
Rects are RAW media px (3840x2160). GoPro1 role x from boxes.json (pose model, 2 fps), GoPro2 role x from
boxes_g2stage.json (stage crop, 2 fps) with fixed fallbacks; every framing was checked on the contact sheet."""
import json, math, os, statistics as st
R = r"$VIBECUT_SHOW_ROOT"; W = R + r"\_derived\check\director\07_work"
FPS = 29.97003
D = json.load(open(R + r"\metadata\dynamics\07.json"))
BARS, BI = D["bars"], D["bar_intensity"]
B1 = json.load(open(W + r"\boxes.json"))["GoPro1"]
B2 = []  # stage detections were too sparse at this distance; GoPro2 centres = fixed stage positions + G2FIX, verified on frames
G2OFF = -4.874
SRC = {"GoPro1": "_derived/media/GoPro1/07-Talk Dirty To Me.mp4", "GoPro2": "_derived/media/GoPro2/07-Talk Dirty To Me.mp4"}
FILE_OFF = {"GoPro1": 0.0, "GoPro2": G2OFF}
END = 223.30
FADE = [219.80, 223.30]

# ---------------- role positions ----------------
def g1_roles(s):
    r = {}
    for x0, y0, x1, y1, c in s["boxes"]:
        cx = (x0 + x1) / 2; h = y1 - y0
        if x0 > 2400 and h > 850 and "bass" not in r: r["bass"] = (x0, y0, x1, y1)
        elif 1550 < cx < 2180 and 1100 < y0 < 1350 and h > 550 and "guitar" not in r: r["guitar"] = (x0, y0, x1, y1)
        elif 2150 <= cx < 2700 and 1100 < y0 < 1350 and h > 550 and "keys" not in r: r["keys"] = (x0, y0, x1, y1)
        elif 2650 < cx < 3150 and 1050 < y0 < 1250 and h < 800 and "drums" not in r: r["drums"] = (x0, y0, x1, y1)
    return r
G1DEF = {"guitar": 1985, "keys": 2360, "drums": 2915, "bass": 3040}
def g1x(role, t0, t1):
    xs = [(r[role][0] + r[role][2]) / 2 for s in B1 if t0 <= s["t"] <= t1 for r in [g1_roles(s)] if role in r]
    return st.median(xs) if xs else G1DEF[role]
G2DEF = {"guitar": 1680, "drums": 1820, "keys": 2010, "bass": 2300}
def g2_roles(s):
    r = {}
    for x0, y0, x1, y1, c in s["boxes"]:
        cx = (x0 + x1) / 2; h = y1 - y0
        if not (940 < y0 < 1120 and h > 150): continue
        if 1450 < cx < 1800 and h > 250 and "guitar" not in r: r["guitar"] = cx
        elif 1730 < cx < 1920 and y0 > 1030 and "drums" not in r: r["drums"] = cx
        elif 1880 < cx < 2160 and h > 250 and "keys" not in r: r["keys"] = cx
        elif 2160 <= cx < 2520 and h > 250 and "bass" not in r: r["bass"] = cx
    return r
# manual GoPro2 centre x overrides keyed by shot start (panels: (start, role)), from the contact-sheet check
G2FIX = {5.54: 1650, 11.47: 1650, (19.05, "bass"): 2345, (40.25, "bass"): 2290, 105.63: 1990, 119.25: 2010, 125.0: 1720,
         141.21: 1760, 85.37: 1740, 98.02: 1990, 136.05: 1990, 185.98: 1960, 145.08: 1800, (154.18, "guitar"): 1880, 156.28: 1960, 166.35: 1950, 178.85: 1740,
         (199.21, "keys"): 1985, (89.91, "keys"): 1990, (67.67, "keys"): 1990}
def g2x(role, t0, t1):
    xs = [r[role] for s in B2 if t0 <= s["t"] <= t1 for r in [g2_roles(s)] if role in r]
    return st.median(xs) if xs else G2DEF[role]

def clampx(x0, w, lo=0, hi=3840):
    return int(min(max(x0, lo), hi - w))

# ---------------- framings ----------------
def g1_vertical(role, t0, t1, zoom=None):
    if role == "bass":
        w, h = 675, 1200; y0 = 955
    elif role == "drums":
        z = zoom or 1.54; h = int(1440 / z); w = int(h * 9 / 16); y0 = 1290 - int(h * 0.38)
    else:
        w, h = 526, 935; y0 = 1100
    cx = g1_drum_cx(t0, t1) if role == "drums" else g1x(role, t0, t1)
    x0 = clampx(cx - w / 2, w)
    return [x0, y0, x0 + w, y0 + h]
def g1_drum_cx(t0, t1):
    # centre on the part of the drummer NOT covered by the bassist (who stands in front of the kit)
    xs = []
    for s in B1:
        if t0 <= s["t"] <= t1:
            r = g1_roles(s)
            if "drums" in r:
                d0, d1 = r["drums"][0], r["drums"][2]
                if "bass" in r and r["bass"][0] < d1 and r["bass"][0] > d0: d1 = r["bass"][0]
                xs.append((d0 + d1) / 2)
    return st.median(xs) if xs else G1DEF["drums"]
G1_WIDE = [1300, 690, 3840, 2119]       # 1.01x
def g1_wide_rect(z):
    w = 2540 / (z / 1.0077); h = w * 9 / 16
    cx, cy = 2570 + (z - 1.0) * 600, 1404 + (z - 1.0) * 120   # anchored right/down: keep the bassist whole
    x0 = min(max(cx - w / 2, 1300), 3840 - w); y0 = min(max(cy - h / 2, 600), 2160 - h)
    return [int(x0), int(y0), int(x0 + w), int(y0 + h)]
def g2_vertical(role, t0, t1, cx=None):
    w, h = 256, 456
    cx = cx or g2x(role, t0, t1)
    y0 = 930 if role != "drums" else 960
    x0 = int(cx - w / 2)
    return [x0, y0, x0 + w, y0 + h]
def g2_three(role, t0, t1, z, cx=None):
    h = 1440 / z; w = h * 16 / 9
    cx = cx or g2x(role, t0, t1)
    y0 = 1150 - h * 0.5 if z > 2.9 else 1160 - h * 0.5
    return [int(cx - w / 2), int(y0), int(cx + w / 2), int(y0 + h)]
def g2_band(z, cx=2000):
    h = 1440 / z; w = h * 16 / 9
    y0 = 1165 - h * 0.5
    return [int(cx - w / 2), int(y0), int(cx + w / 2), int(y0 + h)]
G2_ROOM = [[160, 160, 3680, 2140], [400, 300, 3440, 2010]]  # 0.73 -> 0.84x, the whole room

def panel_rect(cam, role, n, t0, t1, cx=None):
    a = (2560 / n) / 1440
    if cam == "GoPro1":
        h = 1200 if role == "bass" else 935; w = int(h * a)
        cx = cx or g1x(role, t0, t1); y0 = 955 if role == "bass" else (925 if role == "drums" else 1100)
    else:
        h = 456; w = int(h * a); cx = cx or g2x(role, t0, t1); y0 = 960 if role == "drums" else 930
    x0 = int(cx - w / 2)
    return [x0, y0, x0 + w, y0 + h]

def zoom_of(r): return round(1440 / (r[3] - r[1]), 2)

# ---------------- the shot list ----------------
# (start, camera, kind, subject, section, cut_on, why)   end = next start
S = []
def add(*a): S.append(a)
exec(open(W + r"\shots_07.py", encoding="utf-8").read())

# ---------------- build ----------------
def bar_int(t0, t1):
    v = [BI[i] for i, b in enumerate(BARS) if t0 - 1.5 < b < t1]
    return round(sum(v) / len(v), 3) if v else 0.0
def ft(cam, t): return round(t - FILE_OFF[cam], 3)

shots = []
for i, a in enumerate(S):
    t0, cam, kind, subj, sec, cut_on, why = a if len(a) == 7 else (a[0], a[1], a[1], a[2], a[3], a[4], a[5])
    t1 = S[i + 1][0] if i + 1 < len(S) else END
    dur = round(t1 - t0, 3)
    aspect, fill, panels, rs, re_, move, needs = "16:9", None, None, None, None, "still", []
    roles_vis = []
    if cam.startswith("P:"):
        parts = [p.split(":") for p in cam[2:].split("|")]
        n = len(parts); aspect = "panels"; needs = ["panels"]
        panels = []
        for c, r in parts:
            pr = panel_rect(c, r, n, t0, t1, G2FIX.get((round(t0, 2), r)) if c == "GoPro2" else None)
            panels.append({"camera": c, "role": r, "rect": pr, "zoom": zoom_of(pr), "source_file": SRC[c], "file_t_start": ft(c, t0)})
        cams = sorted({c for c, r in parts}); camera = "+".join(cams)
        rs = re_ = panels[0]["rect"]; roles_vis = [r for c, r in parts]
        framing = f"PANELS_{n}"; src = SRC[parts[0][0]]; fts = ft(parts[0][0], t0)
    else:
        camera = cam; src = SRC[cam]; fts = ft(cam, t0)
        if kind.startswith("V:"):
            role = kind[2:]; aspect = "9:16"; fill = "blur"; needs = ["vertical_9_16_fill"]
            if cam == "GoPro1":
                z = 1.8 if (role == "drums" and dur < 2.0) else None
                rs = re_ = g1_vertical(role, t0, t1, z)
            else:
                rs = re_ = g2_vertical(role, t0, t1, G2FIX.get(round(t0, 2)))
            framing = f"{role.upper()}_VERTICAL"; roles_vis = [role]
        elif kind in ("WIDE_IN", "WIDE_OUT"):
            z0 = 1.01; z1 = round(min(1.15, z0 * math.exp(0.045 * dur)), 3)
            a_, b_ = (z0, z1) if kind == "WIDE_IN" else (z1, z0)
            rs, re_ = g1_wide_rect(a_), g1_wide_rect(b_); move = "servo push in" if kind == "WIDE_IN" else "servo pull out"
            framing = "BAND_WIDE_SIDE"; roles_vis = ["guitar", "keys", "drums", "bass"]
        elif kind in ("BAND_IN", "BAND_OUT"):
            z0 = 2.0; z1 = round(min(2.37, z0 * math.exp(0.045 * dur)), 3)
            a_, b_ = (z0, z1) if kind == "BAND_IN" else (z1, z0)
            rs, re_ = g2_band(a_), g2_band(b_); move = "servo push in" if kind == "BAND_IN" else "servo pull out"
            framing = "BAND_FRONT_SIGN"; roles_vis = ["guitar", "drums", "keys", "bass"]
        elif kind.startswith("THREE:"):
            role = kind[6:]
            still = sec == "break"
            z1 = 3.16; z0 = 3.16 if still else round(max(2.6, 3.16 * math.exp(-0.045 * dur)), 3)
            cx = G2FIX.get(round(t0, 2)) or (g2x(role, t0, t1) if role != "drums" else None)
            if role == "drums": cx = G2FIX.get(round(t0, 2)) or 1840
            rs, re_ = g2_three(role, t0, t1, z0, cx), g2_three(role, t0, t1, z1, cx)
            move = "still" if still else "servo push in"
            framing = "FRONT_MEDIUM_3"; roles_vis = ["guitar", "drums", "keys"] if cx < 2050 else ["drums", "keys", "bass"]
        elif kind == "ROOM":
            rs, re_ = G2_ROOM; move = "servo push in"; framing = "ROOM_TO_BAND"; roles_vis = ["guitar", "drums", "keys", "bass"]
    zs, ze = zoom_of(rs), zoom_of(re_)
    rate = round(abs(math.log(ze / zs)) / dur, 4) if dur > 0 else 0
    shots.append({"i": i, "start": round(t0, 3), "end": round(t1, 3), "dur": dur, "start_frame": round(t0 * FPS), "end_frame": round(t1 * FPS),
                  "camera": camera, "source_file": src, "file_t_start": fts, "subject": subj, "roles_visible": roles_vis,
                  "framing": framing, "aspect": aspect, "fill": fill, "rect_start_px": rs, "rect_end_px": re_,
                  "zoom_start": zs, "zoom_end": ze, "panels": panels, "freeze": False, "move": move, "rate_log_per_s": rate,
                  "cut": "plain (hard)", "cut_on": cut_on, "special": [], "needs": needs, "thumb_t": round((t0 + t1) / 2, 3),
                  "section": sec, "intensity": bar_int(t0, t1), "why": why})
shots[-1]["special"] = ["fade_out"]

# ---------------- checks ----------------
probs = []
def subj_set(s): return set(s["roles_visible"]) if s["aspect"] != "16:9" or s["framing"] != "BAND_WIDE_SIDE" else {"band"}
for a, b in zip(shots, shots[1:]):
    if a["camera"] == b["camera"] and a["aspect"] == b["aspect"] and a["aspect"] != "panels":
        size = max(a["zoom_end"], b["zoom_start"]) / min(a["zoom_end"], b["zoom_start"])
        if size < 1.5 and a["subject"] == b["subject"]:
            probs.append(f"jump cut {a['i']}->{b['i']}")
for s in shots:
    if s["rate_log_per_s"] > 0.05: probs.append(f"fast move {s['i']}")
    if s["camera"] == "GoPro2" and s["end"] > 229.14: probs.append(f"GoPro2 out of range {s['i']}")
    zl = {"GoPro1": 1.54, "GoPro2": 3.16}
    rects = [(s["camera"], s["rect_start_px"]), (s["camera"], s["rect_end_px"])] if not s["panels"] else [(p["camera"], p["rect"]) for p in s["panels"]]
    for c, r in rects:
        z = zoom_of(r)
        lim = zl[c] + 0.02
        if c == "GoPro1" and "drums" in s["subject"] and s["dur"] < 2.0: lim = 2.0
        if z > lim: probs.append(f"zoom {s['i']} {c} {z}")
        if r[0] < 0 or r[1] < 0 or r[2] > 3840 or r[3] > 2160: probs.append(f"rect out {s['i']} {r}")
dur = [s["dur"] for s in shots]
secs = {"guitar": 0, "keys": 0, "drums": 0, "bass": 0, "crowd": 0}
vis = dict(secs)
for s in shots:
    subj = s["subject"]
    roles = ["guitar", "keys", "drums", "bass"] if subj in ("band", "band+crowd") else subj.split("+")
    for r in roles: secs[r] = secs.get(r, 0) + s["dur"]
    if subj == "band+crowd": secs["crowd"] += s["dur"]
    for r in s["roles_visible"]: vis[r] = vis.get(r, 0) + s["dur"]
plan = {"song": "07", "title": "Talk Dirty To Me", "version": "v1 director draft 2026-11-29 (overnight)", "fps": FPS,
        "n_shots": len(shots), "median_shot_s": round(st.median(dur), 2), "mean_shot_s": round(st.mean(dur), 2), "end": END, "fade_out": FADE,
        "sources": {"GoPro1": SRC["GoPro1"] + " (raw 3840x2160, 29.97): file t = song t, song 0-242.0, one file",
                    "GoPro2": SRC["GoPro2"] + " (raw 3840x2160, 29.97): file t = song t + 4.874, song 0-229.14. 0-55 s a woman (and a man in a white shirt at the start) stand in front: only the guitarist (x~1500-1700) and the bassist (x~2150-2450) are usable then; after ~57 s the band is clear above two standing people at the stage foot (heads at y>=1100), so GoPro2 framings stay upper-body (y 900-1390)."},
        "rect_format": "source pixels [x0,y0,x1,y1] in the RAW _derived/media files. zoom = 1440 / rect height. 16:9 = 2560x1440 output; 9:16 = 810x1440 vertical slice centred, sides filled with the same frame blurred and darkened (fill 'blur'); panels = N vertical panels of (2560/N)x1440, each rect of aspect (2560/N)/1440. Moves: rect_start -> rect_end, constant log zoom, smootherstep centre travel.",
        "zoom_limits": "GoPro1 <= 1.54x (portraits 526x935; bass 675x1200 = 1.2x to keep him whole; one brief 1.8x drummer frame at the climax), GoPro2 <= 3.16x (portraits 256x456, mediums 810x456).",
        "lead_vocal": "keys player sings lead tonight with a handheld mic at the centre mic (seen on GoPro1 frames 20-220 s); the bassist sings backing at his mic; the spoken cue at 140.36 names the band's guitarist ('Come on, <guitarist>, rock that guitar'), not C.C.",
        "music_end": "vocals end 219.7 (last high F#5 218.2-219.8); drums + guitar play out; the singer TALKS from 223.5 ('we have a little bit more for you', whisper on the vocal stem and the mix), then a sustained guitar and 'thank you' at 237. Fade 219.8-223.3 picture + audio, finished before the talk.",
        "grammar": "hard plain cuts only, on bar lines, vocal entries (1 frame early) or hits; no dissolves, no freezes. Intro bar-cut (1.5 s) one player per entry; verses 3-4.6 s on the singer; choruses = the roll call of hiding places, one cut per place on the vocal entry; the stop at 138.99 holds on the singer until she names the guitarist (cut ON the name 141.24); solo one-bar cuts building to the 0.91 bars; the drums-out break at 205.83 holds still; the climax 214.9-219.4 has the shortest shots, ending on the only 4-panel row; still-ish wide pull out under the fade.",
        "seconds_per_role_as_subject": {k: round(v, 1) for k, v in secs.items()},
        "seconds_per_role_visible": {k: round(v, 1) for k, v in vis.items()},
        "roles_note": "subject 'band' counts for all four; panels and mediums count for each role in them. Lead vocal = keys player.",
        "text_room": "verticals leave both blurred side bands free for lyric text; GoPro1 wide: ceiling rig (y<700 of the frame) and the left wall/screen are dead areas; GoPro2 band: the dark curtain above the band and the lower third (crowd heads) are free.",
        "checks": probs, "shots": shots}
json.dump(plan, open(R + r"\_derived\check\director\07-plan.json", "w"), indent=1)
print(len(shots), "shots; median", plan["median_shot_s"], "mean", plan["mean_shot_s"]); print("problems:", probs)
print(plan["seconds_per_role_as_subject"]); print(plan["seconds_per_role_visible"])
