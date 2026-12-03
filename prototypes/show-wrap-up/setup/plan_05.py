"""Director plan for 05 You Shook Me All Night Long -> _derived/check/director/05-plan.json, 05-plan.md,
metadata/shot_overrides/05.director.json. Rects are RAW media px [x0,y0,x1,y1]; zoom = 1440 / rect height.
Roles in data: guitar, keys (lead vocal on this song, handheld mic centre stage), drums, bass."""
import json, math, statistics as st
R = r"$VIBECUT_SHOW_ROOT"; FPS = 30000 / 1001
D = json.load(open(R + r"\metadata\dynamics\05.json"))
BARS, BI = D["bars"], D["bar_intensity"]
SRC = {"GoPro1": "_derived/media/GoPro1/05-You Shook Me All Night Long.mp4",
       "GoPro2": "_derived/media/GoPro2/05-You Shook Me All Night Long.mp4"}
OFF = {"GoPro1": 0.0, "GoPro2": 1.142}
FADE = [218.6, 222.2]
END = FADE[1]


def RA(cx, top, z, aspect):
    h = 1440 / z; w = h * aspect
    return [round(cx - w / 2), round(top), round(cx + w / 2), round(top + h)]


def R169(cx, top, z):
    return RA(cx, top, z, 16 / 9)


V = 9 / 16; P2 = 1280 / 1440; P3 = (2560 / 3) / 1440; P4 = 640 / 1440; A43 = 4 / 3

F = {
    "G1_ROOM": [0, 0, 3840, 2160],
    "G1_ROOM_IN": [440, 300, 3551, 2050],
    "G1_WIDE": [1100, 650, 3600, 2056],
    "G1_WIDE_IN": [1250, 735, 3450, 1972],
    "G1_GUIT_43": RA(1950, 1150, 1.54, A43),
    "G1_GK_L": R169(1930, 1150, 1.54),
    "G1_GK_R": R169(2330, 1040, 1.54),
    "G1_KB_C": R169(2560, 1090, 1.54),
    "G1_KB": R169(2730, 1060, 1.54),
    "G1_KB_L": R169(2630, 1080, 1.54),
    "G1_KB_R": R169(2860, 1040, 1.54),
    "G1_V_GUIT": RA(1830, 1150, 1.54, V),
    "G1_V_KEYS": RA(2380, 1150, 1.54, V),
    "G1_V_BASS": RA(2990, 960, 1.2, V),
    "G1_BD_43": RA(2800, 1000, 1.54, A43),
    "G1_CROWD": R169(900, 1200, 1.54),
    "G2_STAGE": R169(1960, 820, 2.0),
    "G2_STAGE_IN": R169(1960, 880, 2.4),
    "G2_STAGE_22": R169(1960, 850, 2.2),
    "G2_GUIT": R169(1760, 930, 3.16),
    "G2_GUIT_L": R169(1640, 930, 3.16),
    "G2_CROWD_C": R169(2000, 1100, 2.0),
    "G2_GD_26": R169(1760, 890, 2.6),
    "G2_GD_30": R169(1740, 910, 3.0),
    "G2_DRUM": R169(1810, 900, 3.16),
    "G2_DRUM_T": R169(1860, 930, 4.0),
    "G2_KEYS": R169(2020, 900, 3.16),
    "G2_KEYS_R": R169(2140, 900, 3.16),
    "G2_BASS": R169(2310, 880, 3.16),
    "G2_CROWD": R169(2140, 1100, 2.0),
}
VIS = {"G1_ROOM": ["guitar", "keys", "drums", "bass"], "G1_ROOM_IN": ["guitar", "keys", "drums", "bass"],
       "G1_WIDE": ["guitar", "keys", "drums", "bass"], "G1_WIDE_IN": ["guitar", "keys", "drums", "bass"],
       "G1_GUIT_43": ["guitar", "keys"], "G1_GK_L": ["guitar", "keys"], "G1_GK_R": ["guitar", "keys"],
       "G1_KB": ["keys", "bass"], "G1_KB_C": ["guitar", "keys", "bass"], "G1_KB_L": ["keys", "bass"], "G1_KB_R": ["keys", "bass"],
       "G1_V_GUIT": ["guitar"], "G1_V_KEYS": ["keys"], "G1_V_BASS": ["bass"], "G1_BD_43": ["keys", "drums", "bass"],
       "G1_CROWD": [], "G2_STAGE": ["guitar", "keys", "drums", "bass"], "G2_STAGE_IN": ["guitar", "keys", "drums", "bass"], "G2_STAGE_22": ["guitar", "keys", "drums", "bass"],
       "G2_GUIT": ["guitar", "drums"], "G2_GUIT_L": ["guitar"], "G2_CROWD_C": [], "G2_GD_26": ["guitar", "drums"], "G2_GD_30": ["guitar", "drums"],
       "G2_DRUM": ["drums", "guitar"], "G2_DRUM_T": ["drums"], "G2_KEYS": ["keys", "drums"], "G2_KEYS_R": ["keys"],
       "G2_BASS": ["bass"], "G2_CROWD": []}
PN = {
    "p2_keysG2": ("keys", "GoPro2", RA(2020, 900, 3.16, P2)),
    "p2_bassG1": ("bass", "GoPro1", RA(2990, 960, 1.2, P2)),
    "p2_guitG1": ("guitar", "GoPro1", RA(1830, 1150, 1.54, P2)),
    "p2_drumG2": ("drums", "GoPro2", RA(1810, 900, 3.16, P2)),
    "p3_guitG1": ("guitar", "GoPro1", RA(1830, 1150, 1.54, P3)),
    "p3_keysG2": ("keys", "GoPro2", RA(2020, 900, 3.16, P3)),
    "p3_bassG1": ("bass", "GoPro1", RA(2990, 960, 1.2, P3)),
    "p4_guitG1": ("guitar", "GoPro1", RA(1830, 1150, 1.54, P4)),
    "p4_drumG2": ("drums", "GoPro2", RA(1810, 900, 3.16, P4)),
    "p4_keysG1": ("keys", "GoPro1", RA(2380, 1150, 1.54, P4)),
    "p4_bassG2": ("bass", "GoPro2", RA(2310, 880, 3.16, P4)),
}

exec(open(R + r"\setup\plan_05_shots.py", encoding="utf-8").read())   # defines SHOTS

def zoom(r): return round(1440 / (r[3] - r[1]), 2)
def sec_int(t0, t1):
    v = [BI[k] for k, b in enumerate(BARS) if t0 - 1e-6 <= b < t1]
    if not v:
        k = max([k for k, b in enumerate(BARS) if b <= t0] or [0]); v = [BI[k]]
    return round(sum(v) / len(v), 3)

shots = []
for i, s in enumerate(SHOTS):
    t0 = s["t"]; t1 = SHOTS[i + 1]["t"] if i + 1 < len(SHOTS) else END
    f0, f1 = round(t0 * FPS), round(t1 * FPS)
    cam = s["cam"]; pan = s.get("panels")
    if pan:
        panels = [{"camera": PN[k][1], "role": PN[k][0], "rect": PN[k][2], "zoom": zoom(PN[k][2]),
                   "source_file": SRC[PN[k][1]], "file_t_start": round(t0 - OFF[PN[k][1]], 3)} for k in pan]
        rs = re_ = panels[0]["rect"]; aspect = "panels"; roles = [p["role"] for p in panels]
        z0 = z1 = None; srcf = None; ft = None
    else:
        panels = None
        rs = F[s["r0"]]; re_ = F[s.get("r1") or s["r0"]]
        aspect = s.get("aspect", "16:9"); roles = sorted(set(VIS[s["r0"]]) | set(VIS[s.get("r1") or s["r0"]]),
                                                       key=["guitar", "keys", "drums", "bass"].index)
        z0, z1 = zoom(rs), zoom(re_); srcf = SRC[cam]; ft = round(t0 - OFF[cam], 3)
    rate = round(math.log(z1 / z0) / (t1 - t0), 4) if z0 else 0.0
    move = s.get("move") or ("still" if rs == re_ else ("servo push in" if z1 > z0 * 1.01 else ("servo pull out" if z1 < z0 / 1.01 else "drift")))
    shots.append({
        "i": i, "start": round(t0, 3), "end": round(t1, 3), "dur": round(t1 - t0, 2), "start_frame": f0, "end_frame": f1,
        "camera": cam, "source_file": srcf, "file_t_start": ft, "subject": s["subj"], "roles_visible": roles,
        "framing": s["name"], "aspect": aspect, "fill": "blur" if aspect == "9:16" else None,
        "rect_start_px": rs, "rect_end_px": re_, "zoom_start": z0, "zoom_end": z1, "panels": panels,
        "freeze": False, "move": move, "rate_log_per_s": rate, "cut": "plain (hard)", "cut_on": s["on"],
        "special": ["fade_out"] if i == len(SHOTS) - 1 else [], "needs": (["panels"] if panels else []) + (["vertical_9_16_fill"] if aspect == "9:16" else []) + (["fade_out"] if i == len(SHOTS) - 1 else []),
        "thumb_t": round((t0 + t1) / 2, 2), "section": s["sec"], "intensity": sec_int(t0, t1), "why": s["why"]})

# checks
probs = []
for a, b in zip(shots, shots[1:]):
    if a["camera"] == b["camera"] and not a["panels"] and not b["panels"]:
        if (a["aspect"] == "9:16") != (b["aspect"] == "9:16"):
            probs.append(f"vertical pop {a['i']}->{b['i']}")
        za, zb = a["zoom_end"], b["zoom_start"]
        if max(za, zb) / min(za, zb) < 1.5 and a["aspect"] == b["aspect"] and a["subject"] == b["subject"]:
            probs.append(f"jump cut {a['i']}->{b['i']}")
for s in shots:
    if s["panels"]: continue
    lim = {"GoPro1": 1.54, "GoPro2": 3.16}[s["camera"]]
    if max(s["zoom_start"], s["zoom_end"]) > lim + 0.01 and not (s["subject"] == "drums" and s["dur"] < 2):
        probs.append(f"zoom {s['i']} {s['zoom_start']}-{s['zoom_end']}")
    if abs(s["rate_log_per_s"]) > 0.0501: probs.append(f"speed {s['i']} {s['rate_log_per_s']}")
    if s["camera"] == "GoPro2" and s["start"] < OFF["GoPro2"]: probs.append(f"G2 before file {s['i']}")
    r = s["rect_start_px"] + s["rect_end_px"]
    if min(r[0], r[1], r[4], r[5]) < 0 or max(r[2], r[6]) > 3840 or max(r[3], r[7]) > 2160: probs.append(f"rect out {s['i']}")
print("PROBLEMS:", probs or "none")

durs = [s["dur"] for s in shots]
subj = {"guitar": 0, "keys": 0, "drums": 0, "bass": 0, "crowd": 0, "band": 0}
vis = {"guitar": 0, "keys": 0, "drums": 0, "bass": 0}
for s in shots:
    for p in s["subject"].split("+"):
        if p == "band":
            for k in vis: subj[k] += s["dur"]
        else: subj[p] += s["dur"]
    for r in s["roles_visible"]: vis[r] += s["dur"]
subj.pop("band")
plan = {
    "song": "05", "title": "You Shook Me All Night Long", "version": "v1 director draft 2026-11-29 (overnight)",
    "fps": round(FPS, 5), "n_shots": len(shots), "median_shot_s": round(st.median(durs), 2), "mean_shot_s": round(st.mean(durs), 2),
    "end": END, "fade_out": FADE,
    "sources": {"GoPro1": SRC["GoPro1"] + " (raw 3840x2160, 29.97): file t = song t, song 0-225.0, one file.",
                "GoPro2": SRC["GoPro2"] + " (raw 3840x2160, 29.97): file t = song t - 1.142, song 1.142-223.158. A white-haired man stands in front of it until ~15 s; a woman's hair fills the left 2/3 about 104-119 s; otherwise dancers' heads sit below the players' chests."},
    "rect_format": "source pixels [x0,y0,x1,y1] in the RAW _derived/media files. zoom = 1440 / rect height. 16:9 = 2560x1440 out; 4:3 pillarbox; 9:16 = 810x1440 slice centred, sides filled with the same frame blurred (fill blur); panels = N vertical panels of (2560/N)x1440, each rect aspect (2560/N)/1440, shot rect ignored. Moves rect_start -> rect_end, constant log zoom, smootherstep centre travel.",
    "zoom_limits": "GoPro1 <= 1.54x (bass verticals 1.2x to keep him whole); GoPro2 <= 3.16x; the drummer alone briefly at 4.0x (< 2 s).",
    "lead_vocal": "keys player, handheld mic centre stage all song (verified on frames 5-215 s); the bassist sings backing at his mic.",
    "structure": "count-in talk 0-4.24 | riff alone 4.24-17.31 | shout gap 17.31-19.42 | drums in 19.42, band riff to 34.55 | verse 1 34.55 | pre-chorus 57.30 | chorus 1 66.69 | riff 77.81 | verse 2 79.67 (stop-time stabs 86.08, 89.89, 93.49, 97.50, 101.25) | pre-chorus 104.19 | chorus 2 111.69-141.43 (16 bars) | turn 141.43 | guitar solo 144.44-170.42 (intensity 1.00 at 154.42, 156.27, 161.79) | outro choruses 170.42-212.60 | band stops 212.60, voice alone | final chord 217.33 rings to 222.26 | talk ~222.3.",
    "grammar": "hard plain cuts only, on bar lines, stabs, entries and hits; no dissolves, no freezes. Pace: riff intro 1-2 bars on one camera (size changes), verses 5.7 s, pre-choruses 2->1 bar, choruses 1-2 bars with panels, verse 2 on the stop-time stabs (~3.8 s), solo 1 bar building into 154-164, outro 2 bars with the four-poster row once, the voice alone held 4.7 s, a still wide for the last chord.",
    "seconds_per_role_as_subject": {k: round(v, 1) for k, v in subj.items()},
    "seconds_per_role_visible": {k: round(v, 1) for k, v in vis.items()},
    "roles_note": "subject band counts for all four; panels and two-shots count for each role in them.",
    "text_room": "16:9 GoPro1 framings start at the players' heads, lower third = stage floor/monitors; GoPro2 lower third = dancers' heads. Verticals leave both blurred side bands.",
    "lyrics_note": "metadata/lyrics/05.json is misaligned in verse 1 and verse 2 (verse 1 really starts 34.6, verse 2 ~80.0, chorus 2 111.5 per a Whisper pass on the vocal stem: _derived/check/director/05_track/whisper_05_gpu.json); outro lines after 170 were not transcribed.",
    "problems_left": probs,
    "shots": shots,
}
json.dump(plan, open(R + r"\_derived\check\director\05-plan.json", "w", encoding="utf-8"), indent=1)

# override draft in the renderer vocabulary (draft, never the live 05.json)
ov = {"why": "Director draft for 05 (2026-11-29 overnight). Shot list mirrors _derived/check/director/05-plan.json; times in song seconds, rects raw px.",
      "fade_out": FADE,
      "shots": [{"t0": s["start"], "t1": s["end"], "camera": s["camera"], "rect_start": s["rect_start_px"], "rect_end": s["rect_end_px"],
                 "aspect": s["aspect"], "panels": s["panels"], "move": s["move"], "cut": "plain", "why": s["why"], "needs": s["needs"]} for s in shots]}
json.dump(ov, open(R + r"\metadata\shot_overrides\05.director.json", "w", encoding="utf-8"), indent=1)

def mmss(t): return f"{int(t // 60)}:{t % 60:05.2f}"
L = [f"# 05 You Shook Me All Night Long: director plan v1 (2026-11-29, overnight draft)", "",
     f"{len(shots)} shots, median {plan['median_shot_s']} s, mean {plan['mean_shot_s']} s, 0:00-{mmss(END)}, fade {FADE[0]}-{FADE[1]}. Hard plain cuts only. Contact sheet: 05-contact.jpg (index = # below).", "",
     "Seconds as subject: " + ", ".join(f"{k} {v}" for k, v in plan["seconds_per_role_as_subject"].items()) + ". Visible: " + ", ".join(f"{k} {v}" for k, v in plan["seconds_per_role_visible"].items()) + ".", "",
     "| # | Start | Len | Section | Int | Camera | Format | Subject | Zoom | Move | Cut on |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for s in shots:
    z = "/".join(str(p["zoom"]) for p in s["panels"]) if s["panels"] else (f"{s['zoom_start']}x" if s["zoom_start"] == s["zoom_end"] else f"{s['zoom_start']}-{s['zoom_end']}x")
    fmt = f"panels x{len(s['panels'])}" if s["panels"] else s["aspect"]
    sub = " / ".join(p["role"] for p in s["panels"]) if s["panels"] else s["subject"]
    L.append(f"| {s['i']} | {mmss(s['start'])} | {s['dur']:.2f} | {s['section']} | {s['intensity']:.2f} | {s['camera']} | {fmt} | {sub} | {z} | {s['move']} | {s['cut_on']} |")
open(R + r"\_derived\check\director\05-plan.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print(len(shots), "shots; median", plan["median_shot_s"], "mean", plan["mean_shot_s"])
print("subject", plan["seconds_per_role_as_subject"]); print("visible", plan["seconds_per_role_visible"])
