"""Apply tripod fixes to a plan (songs 13/16/17/18). usage: fix.py NN ops.json; always starts from NN-plan.pre-tripod.json"""
import json, math, os, shutil, sys
R = r"$VIBECUT_SHOW_ROOT"; n = sys.argv[1]
P_ = os.path.join(R, "_derived", "check", "director", f"{n}-plan.json"); B = P_.replace("-plan.json", "-plan.pre-tripod.json")
if not os.path.exists(B): shutil.copy2(P_, B)
P = json.load(open(B, encoding="utf-8")); S = P["shots"]; S0 = json.load(open(B, encoding="utf-8"))["shots"]
ops = json.load(open(sys.argv[2], encoding="utf-8"))
def zh(r): return round(1440 / (r[3] - r[1]), 2)
changed = []
for op in ops:
    k = op["op"]; s = S[op["i"]]; assert s["i"] == op["i"]
    note = op.get("note", "")
    if k == "rect":
        s["rect_start_px"] = op["rs"]; s["rect_end_px"] = op.get("re", op["rs"])
        s["zoom_start"] = zh(s["rect_start_px"]); s["zoom_end"] = zh(s["rect_end_px"])
        for f in ("framing", "subject", "roles_visible", "aspect", "move", "fill"):
            if f in op: s[f] = op[f]
        s["tripod_fix"] = "moved right on GoPro2"
    elif k == "panel":
        p = s["panels"][op["j"]]; p["rect"] = op["rect"]; p["zoom"] = zh(op["rect"])
        if "camera" in op: p["camera"] = op["camera"]
        s["tripod_fix"] = "GoPro2 panel moved right" if "camera" not in op else f"GoPro2 panel switched to {op['camera']}"
    elif k == "donor":
        d = S0[op["d"]]
        for f in ("camera", "source_file", "subject", "roles_visible", "framing", "aspect", "fill", "rect_start_px", "rect_end_px",
                  "zoom_start", "zoom_end", "panels", "move", "rate_log_per_s"):
            if f in d: s[f] = d[f]
        for f in ("rect_start_px", "rect_end_px", "move"):
            if f in op: s[f] = op[f]
        if "rect_start_px" in op or "rect_end_px" in op:
            s["zoom_start"] = zh(s["rect_start_px"]); s["zoom_end"] = zh(s["rect_end_px"])
        if d.get("file_t_start") is not None:
            s["file_t_start"] = round(s["start"] + (d["file_t_start"] - d["start"]), 3)
        s["tripod_fix"] = f"switched to {d['camera']} (framing of shot {d['i']})"
    if s.get("zoom_start") and s.get("zoom_end") and s.get("dur"):
        s["rate_log_per_s"] = round(math.log(s["zoom_end"] / s["zoom_start"]) / s["dur"], 3)
    s["why"] = s["why"] + f" [tripod 2026-12-01: {s['tripod_fix']}{'; ' + note if note else ''}]"
    changed.append(s["i"])
P["tripod_note"] = "2026-12-01: GoPro2 framings kept right of the Nikon tripod's traced edge (setup/gopro2_tripod.py); backup " + os.path.basename(B)
json.dump(P, open(P_, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("changed", len(changed), changed)
