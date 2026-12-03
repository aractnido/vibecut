"""13 cut 3: writes 13-plan.md (the short table) from 13-plan.json and the builder's stats. Usage: py _derived/check/director/13_cut3_md.py"""
import json
DD = "$VIBECUT_SHOW_ROOT/_derived/check/director"
P = json.load(open(DD + "/13-plan.json", encoding="utf-8")); st = json.load(open(DD + "/13_frames/cut3/stats.json"))
sw = [s["i"] for s in P["shots"] if "sway" in s]
L = [f"# 13 Separate Ways: director plan ({P['version']})", "",
     f"{P['n_shots']} shots (cut 2: 86), median {P['median_shot_s']} s, 0.0-338.9, fade 335.4-338.9. Contact sheet: 13-contact.jpg. Earlier cuts: 13-plan.cut2.json, 13-plan.cut3a.json. Built by 13_cut3_build.py + 13_cut3_shots.py.", "",
     f"Seconds per camera: {st['cam_s']}. Seconds as the subject (singles and two-shots): {st['role_subject']}; visible: {st['role_visible']}.", "",
     f"Handheld (sway 0.8) only on shots {sw[0]}-{sw[-1]} ({P['shots'][sw[0]]['start']:.2f}-{P['shots'][sw[-1]]['end']:.2f}, the solo). No panels, no freezes. Bass singles sit on his movement windows (_derived/check/own/13/bass_motion_nikon.json) and on the chorus lines he sings; none in the solos.", "",
     "| # | Start | End | Len | Section | Camera | Fmt | Subject | Framing | Zoom | Why |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for s in P["shots"]:
    z0 = 1440 / (s["rect_start_px"][3] - s["rect_start_px"][1]); z1 = 1440 / (s["rect_end_px"][3] - s["rect_end_px"][1])
    L.append(f"| {s['i']} | {s['start']:.2f} | {s['end']:.2f} | {s['dur']:.1f} | {s['section']} | {s['camera']} | {s['aspect']} | {s['subject']} | {s['framing']} | {z0:.2f}-{z1:.2f}x | {s['why']}{' SWAY 0.8' if 'sway' in s else ''} |")
open(DD + "/13-plan.md", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("wrote", DD + "/13-plan.md", len(L), "lines")
