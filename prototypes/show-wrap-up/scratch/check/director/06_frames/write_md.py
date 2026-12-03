"""06-plan.md (readable table) + metadata/shot_overrides/06.director.json (draft, never the live 06.json)."""
import json, os
ROOT = r"$VIBECUT_SHOW_ROOT"
D = os.path.join(ROOT, "_derived", "check", "director")
plan = json.load(open(os.path.join(D, "06-plan.json"), encoding="utf-8"))


def mmss(t):
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:05.2f}"


L = [f"# 06 I Was Made for Lovin' You: director plan ({plan['version']})", "",
     f"{plan['n_shots']} shots, median {plan['median_shot_s']} s, mean {plan['mean_shot_s']} s; end {plan['end']} s; "
     f"fade {plan['fade_out'][0]}-{plan['fade_out'][1]} (picture + audio, before the talk at 278.6).", "",
     "Seconds as subject: " + ", ".join(f"{k} {v}" for k, v in plan["seconds_per_role_as_subject"].items()) +
     ". Visible: " + ", ".join(f"{k} {v}" for k, v in plan["seconds_per_role_visible"].items()) + ".", "",
     "Music: " + plan["music"], "", "Voices: " + plan["voices"], "", "Pacing: " + plan["pacing"], "",
     "| # | Start | Len | Section | Int | Camera | Aspect | Subject | Zoom | Move | Cut on | Why |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for s in plan["shots"]:
    if s["panels"]:
        cam = " / ".join(p["camera"] for p in s["panels"])
        z = " / ".join(f"{p['zoom']:.2f}x" for p in s["panels"])
    else:
        cam = s["camera"]
        z = f"{s['zoom_start']:.2f}x" + ("" if abs(s["zoom_start"] - s["zoom_end"]) < 0.005 else f" -> {s['zoom_end']:.2f}x")
    why = s["why"].replace("|", "/")
    L.append(f"| {s['i']} | {mmss(s['start'])} | {s['dur']:.2f} | {s['section']} | {s['intensity']:.2f} | {cam} | "
             f"{s['aspect']} | {s['subject']} | {z} | {s['move']} | {s['cut_on']} | {why} |")
open(os.path.join(D, "06-plan.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

# override draft in the renderer vocabulary (render_cinematic.shot_overrides) + the plan's own fields
ov = {"why": "Director draft for 06 (2026-11-29 overnight), built from _derived/check/director/06-plan.json. NOT the live "
             "override file. Rects are RAW-file source pixels (the per-song renderer path of 03/04), not the std-file "
             "fractions render_cinematic's 'move' expects: see each shot's needs.",
      "fade_out": plan["fade_out"], "shots": []}
for s in plan["shots"]:
    o = {"start": s["start"], "end": s["end"], "source": s["camera"] if s["camera"] != "panels" else s["panels"][0]["camera"],
         "mode": "land", "cut": "plain", "why": s["why"], "aspect": s["aspect"]}
    if s["panels"]:
        o["split_screen"] = [{"camera": p["camera"], "role": p["role"], "rect_px": p["rect"]} for p in s["panels"]]
    else:
        o["move"] = {"from_px": s["rect_start_px"], "to_px": s["rect_end_px"], "ease": [0.0, 1.0]}
        if s["rect_start_px"] == s["rect_end_px"]:
            o["hold"] = True
    needs = list(s["needs"]) + ["raw_px_rects"]
    if s["panels"]:
        needs.append("split_screen_two_cameras")
    if s.get("special"):
        o["special"] = s["special"]
        needs += ["fade_out_audio_video"] if "fade_out" in s["special"] else []
    o["needs"] = sorted(set(needs))
    ov["shots"].append(o)
json.dump(ov, open(os.path.join(ROOT, "metadata", "shot_overrides", "06.director.json"), "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
print("written")
