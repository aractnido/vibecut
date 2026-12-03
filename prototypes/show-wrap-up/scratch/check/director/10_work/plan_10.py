"""Director plan for 10 You Give Love A Bad Name (GoPro1 + GoPro2). Writes _derived/check/director/10-plan.json.
Rects are RAW media px (3840x2160). Role positions measured on the 2 fps frame dumps (10_frames/f1, f2), fixed per
camera with per-shot overrides (FIX) from the contact-sheet check."""
import json, math, statistics as st
R = r"$VIBECUT_SHOW_ROOT"; W = R + r"\_derived\check\director\10_work"
FPS = 29.97003
D = json.load(open(R + r"\metadata\dynamics\10.json"))
BARS, BI = D["bars"], D["bar_intensity"]
G2OFF = -1.759
SRC = {"GoPro1": "_derived/media/GoPro1/10-You Give Love A Bad Name.mp4", "GoPro2": "_derived/media/GoPro2/10-You Give Love A Bad Name.mp4"}
FILE_OFF = {"GoPro1": 0.0, "GoPro2": G2OFF}
END = 232.40
FADE = [228.90, 232.40]

G1 = {"guitar": 1980, "keys": 2156, "drums": 2800, "bass": 3014}
G2 = {"keys": 1320, "guitar": 1760, "drums": 1960, "bass": 2260}
FIX = {}   # (start, role) -> centre x override
exec(open(W + r"\fix_10.py", encoding="utf-8").read()) if __import__("os").path.exists(W + r"\fix_10.py") else None

def cx_of(cam, role, t0):
    return FIX.get((round(t0, 2), cam, role), (G1 if cam == "GoPro1" else G2)[role])
def clampx(x0, w): return int(min(max(x0, 0), 3840 - w))

def g1_vertical(role, t0, zoom=None):
    if role == "bass": w, h, y0 = 675, 1200, 940
    elif role == "drums":
        z = zoom or 1.54; h = int(1440 / z); w = int(h * 9 / 16); y0 = 1250 - int(h * 0.30)
    elif role == "keys": w, h, y0 = 526, 935, 1150
    else: w, h, y0 = 526, 935, 1100
    x0 = clampx(cx_of("GoPro1", role, t0) - w / 2, w)
    return [x0, y0, x0 + w, y0 + h]
def g1_wide_rect(z):
    w = 2540 / (z / 1.0077); h = w * 9 / 16
    cx, cy = 2570 + (z - 1.0) * 600, 1404 + (z - 1.0) * 120   # anchored right/down: keep the bassist whole
    x0 = min(max(cx - w / 2, 1300), 3840 - w); y0 = min(max(cy - h / 2, 600), 2160 - h)
    return [int(x0), int(y0), int(x0 + w), int(y0 + h)]
def g1_med(cx, y0=1000):
    w, h = 1662, 935
    x0 = clampx(cx - w / 2, w); return [x0, y0, x0 + w, y0 + h]
def g2_vertical(role, t0):
    w, h = 256, 456
    y0 = 960 if role in ("keys", "drums") else 905
    x0 = int(cx_of("GoPro2", role, t0) - w / 2)
    return [x0, y0, x0 + w, y0 + h]
def g2_three(cx, z):
    h = 1440 / z; w = h * 16 / 9; y0 = 1135 - h * 0.5
    return [int(cx - w / 2), int(y0), int(cx + w / 2), int(y0 + h)]
def g2_band(z, cx=1800):
    h = 1440 / z; w = h * 16 / 9; y0 = 1150 - h * 0.5
    return [int(cx - w / 2), int(y0), int(cx + w / 2), int(y0 + h)]
G2_ROOM = [560, 420, 3120, 1860]   # 1.0x: stage + the dancing floor (still)
def panel_rect(cam, role, n, t0):
    a = (2560 / n) / 1440
    if cam == "GoPro1":
        h = 1200 if role == "bass" else 935; w = int(h * a)
        y0 = 940 if role == "bass" else (1030 if role == "drums" else (1150 if role == "keys" else 1100))
    else:
        h = 456; w = int(h * a); y0 = 960 if role in ("keys", "drums") else 905
    x0 = clampx(cx_of(cam, role, t0) - w / 2, w)
    return [x0, y0, x0 + w, y0 + h]
def zoom_of(r): return round(1440 / (r[3] - r[1]), 2)

S = []
def add(*a): S.append(a if len(a) == 7 else (a[0], a[1], a[1]) + a[2:])
exec(open(W + r"\shots_10.py", encoding="utf-8").read())

def bar_int(t0, t1):
    v = [BI[i] for i, b in enumerate(BARS) if t0 - 1.0 < b < t1 - 0.2] or [BI[max(i for i, b in enumerate(BARS) if b <= t0)]]
    return round(sum(v) / len(v), 3)
def ft(cam, t): return round(t - FILE_OFF[cam], 3)

shots = []
for i, (t0, cam, kind, subj, sec, cut_on, why) in enumerate(S):
    t1 = S[i + 1][0] if i + 1 < len(S) else END
    dur = round(t1 - t0, 3)
    aspect, fill, panels, move, needs, roles_vis = "16:9", None, None, "still", [], []
    if cam.startswith("P:"):
        parts = [p.split(":") for p in cam[2:].split("|")]
        n = len(parts); aspect = "panels"; needs = ["panels"]; panels = []
        for c, r in parts:
            pr = panel_rect(c, r, n, t0)
            panels.append({"camera": c, "role": r, "rect": pr, "zoom": zoom_of(pr), "source_file": SRC[c], "file_t_start": ft(c, t0)})
        camera = "+".join(sorted({c for c, r in parts})); rs = re_ = panels[0]["rect"]; roles_vis = [r for c, r in parts]
        framing = f"PANELS_{n}"; src = SRC[parts[0][0]]; fts = ft(parts[0][0], t0)
    else:
        camera = cam; src = SRC[cam]; fts = ft(cam, t0)
        if kind.startswith("V:"):
            role = kind[2:]; aspect = "9:16"; fill = "blur"; needs = ["vertical_9_16_fill"]
            if cam == "GoPro1":
                z = 1.8 if (role == "drums" and dur < 2.0) else None
                rs = re_ = g1_vertical(role, t0, z)
            else:
                rs = re_ = g2_vertical(role, t0)
            framing = f"{role.upper()}_VERTICAL"; roles_vis = [role]
        elif kind in ("WIDE_IN", "WIDE_OUT", "WIDE"):
            z0 = 1.01; z1 = round(min(1.30, z0 * math.exp(0.04 * dur)), 3) if kind != "WIDE" else z0
            a_, b_ = (z0, z1) if kind != "WIDE_OUT" else (z1, z0)
            rs, re_ = g1_wide_rect(a_), g1_wide_rect(b_)
            move = {"WIDE_IN": "servo push in", "WIDE_OUT": "servo pull out", "WIDE": "still"}[kind]
            framing = "BAND_WIDE_SIDE"; roles_vis = ["guitar", "keys", "drums", "bass"]
        elif kind.startswith("MED:"):     # GoPro1 16:9 medium 1.54x, drift between two players
            a, b = kind[4:].split(">")
            ca = (cx_of("GoPro1", a.split("+")[0], t0) + cx_of("GoPro1", a.split("+")[-1], t0)) / 2
            cb = (cx_of("GoPro1", b.split("+")[0], t0) + cx_of("GoPro1", b.split("+")[-1], t0)) / 2
            rs, re_ = g1_med(ca), g1_med(cb); move = "drift" if rs != re_ else "still"
            framing = "SIDE_MEDIUM"; roles_vis = sorted(set(a.split("+") + b.split("+")))
        elif kind in ("BAND_IN", "BAND_OUT"):
            z0 = 2.0; z1 = round(min(2.37, z0 * math.exp(0.045 * dur)), 3)
            a_, b_ = (z0, z1) if kind == "BAND_IN" else (z1, z0)
            rs, re_ = g2_band(a_), g2_band(b_); move = "servo push in" if kind == "BAND_IN" else "servo pull out"
            framing = "BAND_FRONT_SIGN"; roles_vis = ["keys", "guitar", "drums", "bass"]
        elif kind.startswith("THREE:"):
            role = kind[6:]; still = kind.endswith("!")
            role = role.rstrip("!")
            cx = cx_of("GoPro2", role, t0)
            z1 = 3.16; z0 = 3.16 if still else round(max(2.6, 3.16 * math.exp(-0.045 * dur)), 3)
            rs, re_ = g2_three(cx, z0), g2_three(cx, z1); move = "still" if still else "servo push in"
            framing = "FRONT_MEDIUM"
            roles_vis = [r for r, x in G2.items() if abs(x - cx) < 700 * (3.16 / z0) / 1.0 * 0.6]
        elif kind == "ROOM":
            rs = re_ = G2_ROOM; framing = "ROOM_CROWD_BAND"; roles_vis = ["keys", "guitar", "drums", "bass"]
    zs, ze = zoom_of(rs), zoom_of(re_)
    rate = round(abs(math.log(ze / zs)) / dur, 4) if dur > 0 else 0
    shots.append({"i": i, "start": round(t0, 3), "end": round(t1, 3), "dur": dur, "start_frame": round(t0 * FPS), "end_frame": round(t1 * FPS),
                  "camera": camera, "source_file": src, "file_t_start": fts, "subject": subj, "roles_visible": roles_vis,
                  "framing": framing, "aspect": aspect, "fill": fill, "rect_start_px": rs, "rect_end_px": re_,
                  "zoom_start": zs, "zoom_end": ze, "panels": panels, "freeze": False, "move": move, "rate_log_per_s": rate,
                  "cut": "plain (hard)", "cut_on": cut_on, "special": [], "needs": needs, "thumb_t": round((t0 + t1) / 2, 3),
                  "section": sec, "intensity": bar_int(t0, t1), "why": why})
shots[-1]["special"] = ["fade_out"]; shots[-1]["needs"] = shots[-1]["needs"] + ["fade_out"]

probs = []
for a, b in zip(shots, shots[1:]):
    if a["camera"] == b["camera"] and a["aspect"] == b["aspect"] and a["aspect"] != "panels":
        size = max(a["zoom_end"], b["zoom_start"]) / min(a["zoom_end"], b["zoom_start"])
        if size < 1.5 and a["subject"] == b["subject"]: probs.append(f"jump cut {a['i']}->{b['i']}")
for s in shots:
    if s["rate_log_per_s"] > 0.05: probs.append(f"fast move {s['i']}")
    if "GoPro2" in s["camera"] and s["end"] > 231.2: probs.append(f"GoPro2 out of range {s['i']}")
    rects = [(s["camera"], s["rect_start_px"]), (s["camera"], s["rect_end_px"])] if not s["panels"] else [(p["camera"], p["rect"]) for p in s["panels"]]
    for c, r in rects:
        z = zoom_of(r); lim = {"GoPro1": 1.54, "GoPro2": 3.16}[c] + 0.02
        if c == "GoPro1" and "drums" in s["subject"] and s["dur"] < 2.0: lim = 2.0
        if z > lim: probs.append(f"zoom {s['i']} {c} {z}")
        if r[0] < 0 or r[1] < 0 or r[2] > 3840 or r[3] > 2160: probs.append(f"rect out {s['i']} {r}")
dur = [s["dur"] for s in shots]
secs = {"guitar": 0, "keys": 0, "drums": 0, "bass": 0, "crowd": 0}; vis = {"guitar": 0, "keys": 0, "drums": 0, "bass": 0}
for s in shots:
    subj = s["subject"]
    roles = ["guitar", "keys", "drums", "bass"] if subj in ("band", "band+crowd") else subj.split("+")
    for r in roles: secs[r] = secs.get(r, 0) + s["dur"]
    if subj == "band+crowd": secs["crowd"] += s["dur"]
    for r in s["roles_visible"]: vis[r] += s["dur"]
plan = {"song": "10", "title": "You Give Love A Bad Name", "version": "v1 director draft 2026-11-30 (overnight)", "fps": FPS,
        "n_shots": len(shots), "median_shot_s": round(st.median(dur), 2), "mean_shot_s": round(st.mean(dur), 2), "end": END, "fade_out": FADE,
        "sources": {"GoPro1": SRC["GoPro1"] + " (raw 3840x2160, 29.97): file t = song t, song 0-234.0, one file. Positions: guitar x~1980 (centre mic), keys ~2156 (behind him), drums ~2800-2900 (often behind the bassist), bass ~3014.",
                    "GoPro2": SRC["GoPro2"] + " (raw 3840x2160, 29.97): file t = song t + 1.759, song 0-231.25. A woman's head fills the centre (x 1450-2000) from 0 to ~33 s: only keys (x~1320) and bass (x~2260) are used then. The Nikon tripod stands at the left edge (x<1150). Crowd heads below y~1190: framings stay upper body. Positions: keys 1320, guitar 1760, drums 1960, bass 2260."},
        "rect_format": "source pixels [x0,y0,x1,y1] in the RAW _derived/media files. zoom = 1440 / rect height. 16:9 = 2560x1440 output; 9:16 = 810x1440 vertical slice centred, sides filled with the same frame blurred and darkened (fill 'blur'); panels = N vertical panels of (2560/N)x1440, each rect of aspect (2560/N)/1440. Moves: rect_start -> rect_end, constant log zoom, smootherstep centre travel.",
        "zoom_limits": "GoPro1 <= 1.54x (portraits 526x935; bass 675x1200 = 1.2x to keep him whole; drummer 1.8x only in shots < 2 s), GoPro2 <= 3.16x (portraits 256x456, mediums 810x456).",
        "lead_vocal": "a cappella intro: the guitarist holds the centre mic (GoPro1 3 s); verses: the bassist at his mic (GoPro1 33, 50, 100 s); pre-choruses and choruses: guitar + bass (+ keys) together.",
        "music_end": "final hit 229.62 (accent +3.3 dB), last wail 230.27-231.84 (F#5-A5), keys out 231.6; 'thank you' (talk) 232.48. Fade 228.9-232.4 picture + audio, before the talk.",
        "grammar": "hard plain cuts only, on bar lines, vocal entries or hits; no dissolves, no freezes. A cappella intro = one slow push, then the two stabs 6.38/7.36 cut on; the band lands 8.34; intro riff 1-bar cuts; verses 4-6 s on the bassist (singer); pre-choruses tighten bar by bar into each chorus; choruses open on panels; riff break 84.66 one-bar cuts; solo on the guitarist; the breakdown 160.86 (guitar out, intensity 0.57->0.43) = held wides with the room clapping; the drums' build 168.61-176.6 tightens to half bars; the release 176.6 on the wide; outro 2-bar call/response; climax half bars to the only 4-panel row (221.37) and the drummer on the peak fill (223.31, intensity 1.0); the chord hold 225.25 cuts to a still wide held through the final hit and the fade.",
        "seconds_per_role_as_subject": {k: round(v, 1) for k, v in secs.items()},
        "seconds_per_role_visible": {k: round(v, 1) for k, v in vis.items()},
        "roles_note": "subject 'band' counts for all four; panels count for each role in them.",
        "text_room": "verticals leave both blurred side bands free; GoPro1 wide: ceiling rig and left wall/screen are dead areas; GoPro2: curtain above the band, crowd heads in the lower third.",
        "checks": probs, "shots": shots}
json.dump(plan, open(R + r"\_derived\check\director\10-plan.json", "w"), indent=1)
print(len(shots), "shots; median", plan["median_shot_s"], "mean", plan["mean_shot_s"]); print("problems:", probs)
print(plan["seconds_per_role_as_subject"]); print(plan["seconds_per_role_visible"])
