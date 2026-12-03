import json, os
R = "$VIBECUT_SHOW_ROOT"
P = json.load(open(R + "/_derived/check/director/07-plan.json"))
def mmss(t): m, s = divmod(t, 60); return f"{int(m)}:{s:05.2f}"
L = [f"# 07 Talk Dirty To Me: director plan v1 (2026-11-29, overnight draft)", "",
     f"{P['n_shots']} shots, median {P['median_shot_s']} s, mean {P['mean_shot_s']} s, 0:00-{mmss(P['end'])}, fade {P['fade_out'][0]}-{P['fade_out'][1]} (picture + audio, before the singer talks at 223.5). Hard plain cuts only. Contact sheet: 07-contact.jpg (index = # below). Cameras: GoPro1 + GoPro2 (no Nikon).", "",
     "Seconds as subject: " + ", ".join(f"{k} {v}" for k, v in P["seconds_per_role_as_subject"].items()) + ". Visible: " + ", ".join(f"{k} {v}" for k, v in P["seconds_per_role_visible"].items() if k != "crowd") + ".", "",
     "Lead vocal = keys player (handheld mic at the centre mic); bass sings backing. The spoken cue at 140.4 names the band's guitarist.", "",
     "| # | Start | Len | Section | Int | Camera | Format | Subject | Zoom | Move | Cut on |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for s in P["shots"]:
    fmt = s["aspect"] if not s["panels"] else f"panels x{len(s['panels'])}"
    subj = s["subject"] if not s["panels"] else " / ".join(f"{p['role']} (G{p['camera'][-1]})" for p in s["panels"])
    z = f"{s['zoom_start']}x" if s["zoom_start"] == s["zoom_end"] else f"{s['zoom_start']}-{s['zoom_end']}x"
    if s["panels"]: z = "/".join(str(p["zoom"]) for p in s["panels"])
    L.append(f"| {s['i']} | {mmss(s['start'])} | {s['dur']:.2f} | {s['section']} | {s['intensity']:.2f} | {s['camera']} | {fmt} | {subj} | {z} | {s['move']} | {s['cut_on']} |")
L += ["", "Gaps for the renderer: vertical_9_16_fill, panels, exact crops; rects are RAW media px (GoPro1 file t = song t; GoPro2 file t = song t + 4.874)."]
open(R + "/_derived/check/director/07-plan.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
os.makedirs(R + "/metadata/shot_overrides", exist_ok=True)
keys = ["start", "end", "camera", "subject", "aspect", "fill", "rect_start_px", "rect_end_px", "panels", "move", "rate_log_per_s", "cut", "cut_on", "special", "needs", "why"]
D = {"why": "07 Talk Dirty To Me, director draft 2026-11-29 (overnight). Loud the whole song (bar intensity 0.65-1.0), so the pace follows the arrangement: bar-cut intro, 3-4.6 s verse shots on the lead singer (keys player), choruses = the roll call of hiding places with one cut per place on each vocal entry, the drum stop at 138.99 held on the singer until she names the guitarist (cut ON the name 141.24), one-bar solo cuts, a held drums-out break at 205.83, the shortest shots in the drum barrage 214.9-219.4 ending on the only four-panel row, fade 219.8-223.3 before the talk. Plan + checks: _derived/check/director/07-plan.json.",
     "fade_out": P["fade_out"], "rect_format": P["rect_format"], "shots": [{k: s[k] for k in keys} for s in P["shots"]]}
json.dump(D, open(R + "/metadata/shot_overrides/07.director.json", "w"), indent=1)
print("ok")
