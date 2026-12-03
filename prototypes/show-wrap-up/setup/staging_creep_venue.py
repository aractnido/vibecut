"""Write Creep's reference-look package and the venue's venue light profile into Production-Staging\\library (the band leader
2026-11-29: "metadata about creep in specific, and venue (lights for each camera, colors) ... keep it in Production-Staging")."""
import json, os, shutil, collections
L = r"$VIBECUT_STAGING\library"
W = r"$VIBECUT_SHOW_ROOT"; D = W + r"\_derived"
R = os.path.join(L, "designs", "Creep", "reference_look"); V = os.path.join(L, "venues", "the venue (City)")
for d in (R, os.path.join(R, "plans"), os.path.join(R, "code"), os.path.join(R, "notes"), os.path.join(R, "sheets"), V):
    os.makedirs(d, exist_ok=True)
cp = shutil.copy2
cp(W + r"\setup\look15b.json", os.path.join(R, "look.json"))
cp(W + r"\metadata\cameras\calib_15.json", os.path.join(R, "camera_match_per_light.json"))
cp(D + r"\check\calib\light_states.json", os.path.join(R, "light_states.json"))
for f in ("15-plan.v4.json", "15-plan.v5b.json"):
    cp(os.path.join(D, "check", "director", f), os.path.join(R, "plans", f))
for f in ("plan_v3.py", "plan_v4.py", "plan_v5b.py"):
    p = os.path.join(D, "check", "creep_render", f)
    if os.path.exists(p): cp(p, os.path.join(R, "plans", f))
cp(D + r"\check\creep_render\render_creep.cut14.py", os.path.join(R, "code", "render_creep.py"))
cp(D + r"\check\creep_render\creep_look.cut14.py", os.path.join(R, "code", "creep_look.py"))
for f in ("light_states.py", "calib_layer1.py", "calib_sat.py", "look_ladder.py", "look_ladder2.py", "look_ladder3.py", "match_cameras.py", "ref_grain_shots.py", "phone3_scan.py"):
    p = os.path.join(W, "setup", f)
    if os.path.exists(p): cp(p, os.path.join(R, "code", f))
cp(D + r"\check\creep_render\FEEDBACK_ROUND.md", os.path.join(R, "notes", "FEEDBACK_ROUND.md"))
for i, d in enumerate(("calib", "calib2", "calib3", "calib4"), 1):
    cp(os.path.join(D, "check", d, "NOTES.txt"), os.path.join(R, "notes", f"calibration_round{i}.txt"))
cp(D + r"\check\calib\official_stats.txt", os.path.join(R, "notes", "official_video_stats.txt"))
for src, name in ((r"\check\calib\layer0_sources.jpg", "layer0_sources.jpg"), (r"\check\calib\ladder_your.jpg", "ladder_cut12_steps.jpg"),
                  (r"\check\calib3\ladder3_your.jpg", "ladder_round3.jpg"), (r"\check\creep_render\look13\cut12_vs_look13.jpg", "cut12_vs_look13.jpg"),
                  (r"\check\creep_render\fb\cut13c_100.jpg", "purple_tamer_0100.jpg"), (r"\check\calib4\same_moment_4cams.jpg", "same_moment_4cams.jpg")):
    if os.path.exists(D + src): cp(D + src, os.path.join(R, "sheets", name))
README = """# Creep (song 15, the venue 2026-10-10) - the reference look, as published (cut 15, 2026-11-29)

Published: `Shows\\2026-10-10 the venue\\Videos\\15-Creep.mp4` (no lyrics) and `Videos.WithLyrics\\15-Creep.mp4`.
The song follows the official 1992 video: 4:3 pillarbox, analog only, ~16 new frames/s judder, crowd as a
silhouette-aware vignette, flashes as film overexposure, the tape's hot left-edge line, grain per shot type.

## Files
| File | What |
|---|---|
| `look.json` | vibecut `ref_look_render.py` config that reproduces cut 15's look pixel-for-pixel (cameras, per-light match, look multipliers, purple tamer, grain) |
| `camera_match_per_light.json` | every camera matched to the Nikon per stage light (floor, linear gains, contrast gamma, saturation factor) |
| `light_states.json` | the stage light's colour every second, measured on the Nikon |
| `plans/15-plan.v5b.json` | the published shot plan (137 shots); `15-plan.v4.json` = the plan before the 3:11 change; `plan_v4.py`, `plan_v5b.py` build them |
| `code/render_creep.py`, `code/creep_look.py` | the exact song-specific renderer used for cut 15 (`CREEP_LOOK=12` renders the older cut-12 look) |
| `code/*` | the calibration / scan prototypes as they ran (generic versions are in vibecut, PR #27 and #28) |
| `notes/FEEDBACK_ROUND.md` | every note the band leader gave and what changed, cut 10 -> cut 15 |
| `notes/calibration_round1-4.txt` | the calibration rounds passed to the outside reviewer |
| `notes/official_video_stats.txt` | tones / luma / hue / grain / cadence of the official video |
| `sheets/*.jpg` | layer-0 sources per light, the cut-12 ladder, round 3, cut 12 vs look 13 on real shots, the purple tamer at 1:00, the same moment on 4 cameras |

## What makes cut 15
- Plan v5b: plan v4 (the approved edit, with band moments: the guitarist at 2:39, the drummer at 2:11 and 3:33.8, Phone3 at 1:13 and 1:55)
  + after "whatever makes you happy": the band leader -> the drummer 3:11.21-3:16.37 -> the guitarist (GoPro1) from 3:16.37 when the riff returns.
- Look 13c: GoPro1 / GoPro2 / Phone1-02 (and Phone1-01, the crowd cam via their sibling) matched to the Nikon per stage
  light; crush x0.3, hue pull x0.18, split tone x0.35, saturation x0.9, black lift 0.065 (the official's milky floor);
  GoPro1's magenta side spots x0.5 under blue/violet/cyan light; per-frame purple tamer (15 deg / 38 %); greens -40 %,
  no blue/violet cast rule; GoPro2 metered on its highlights, grain x0.6; the left-edge tape line per scan line.
- the band leader's rules: the cuts are set in stone unless he asks; Phone3 never on a love line (treat her like one of the guys);
  the Nikon's own image is the reference; analog only.

## Re-render
vibecut (generic): `set VIBECUT_SHOW_ROOT=$VIBECUT_SHOW_ROOT`, then
`python <vibecut>\\scripts\\ref_look_render.py look.json [--lyrics] [--t0 S --t1 S] [--out file.mp4]` (paths in look.json
are relative to the show root; plan = `_derived/check/director/15-plan.v5b.json`).
Original: copy `code\\render_creep.py` + `code\\creep_look.py` to `$VIBECUT_SHOW_ROOT\\setup\\` and run
`python render_creep.py --plan <15-plan.v5b.json> [--lyrics]`.
"""
open(os.path.join(R, "README.md"), "w", encoding="utf-8").write(README)
# ---- venue
C = json.load(open(W + r"\metadata\cameras\calib_15.json")); LSj = json.load(open(D + r"\check\calib\light_states.json"))["per_second"]
cnt = collections.Counter(s["dominant"] for s in LSj)
cams = {
    "Nikon": dict(position="front-left of the room, static tripod, wide (the reference)", source="3840x2160",
                  sees="the whole stage front-on; crowd heads in the lower third", renders="calm: deep blacks, dark curtain, moderate saturation; magenta reads purple"),
    "GoPro1": dict(position="side of the stage, static", source="2458x1382 (lens-corrected)",
                   sees="the band from the side; back and side lights head-on (red/magenta spots the front cameras barely see)",
                   renders="hotter and more saturated in every light (red -> orange, magenta -> hot pink); mostly the light it sees: only ~7 % more saturated on the subject"),
    "GoPro2": dict(position="behind the crowd, static", source="2150x1208 (lens-corrected)",
                   sees="the stage over the crowd; small band, crowd fills the lower half", renders="darkest, coolest (blue -> violet), lowest contrast, milky black floor (0.14)"),
    "Phone1-02": dict(position="handheld phone at the front (Phone1), wide 4K", source="3840x2160 (stabilized)",
                       sees="the whole stage front-on, often wide enough to crop any member", renders="brightest, HDR-lifted shadows, saturated; ~1 stop darker on the singer"),
    "Phone1-01": dict(position="handheld phone, portrait (rotated -90)", source="phone", sees="the first ~47 s of the song only", renders="as Phone1-02 (same phone)"),
    "GoPro1 original (crowd cam)": dict(position="GoPro1's uncorrected original, left half used for crowd shots", source="3840x2160", sees="the crowd", renders="as GoPro1")}
match = {k: v for k, v in C.items() if isinstance(v, dict) and "samples" in v}
venue = {"venue": "the venue, City WA", "show": "2026-10-10", "measured_on": "song 15 (Creep); other songs use other light cues",
         "stage_light_seconds_by_colour": dict(cnt.most_common()), "cameras": cams,
         "camera_match_to_nikon_per_light": match, "saturation_factor_after_match": C.get("sat")}
json.dump(venue, open(os.path.join(V, "venue_lights.json"), "w", encoding="utf-8"), indent=1)
cp(D + r"\check\calib\layer0_sources.jpg", os.path.join(V, "cameras_per_light_creep.jpg"))
cp(D + r"\check\calib\light_states.json", os.path.join(V, "light_states_creep.json"))
rows = []
for cls in sorted(match, key=lambda k: -match[k]["samples"]):
    m = match[cls]
    rows.append(f"| {cls} | {m['samples']} | " + " | ".join(f"{tuple(m[c]['gains'])} {m[c]['stops']:+.2f} st, g {m[c]['gamma']}" for c in ("GoPro1", "GoPro2", "Phone1-02")) + " |")
md = f"""# the venue (City) - stage light and cameras (measured 2026-11-28 on Creep, show 2026-10-10)

## Stage light
Measured every second on the Nikon (upper frame, saturated lit pixels). Creep: {', '.join(f'{k} {v} s' for k, v in cnt.most_common())}.
The rig is mostly BLUE LED with violet, magenta, cyan, green and red cues; almost no yellow/amber. A warm look has to come
from the grade, not the room, and forcing blue light to gold breaks the image (washed, blotchy): keep the light, add a light
tint. Haze is used; the MC logo is lit on the back curtain; the drum kit and cymbals catch hot highlights.

## Cameras (what each sees from where)
| Camera | Position | Source | Sees | Renders |
|---|---|---|---|---|
""" + "\n".join(f"| {k} | {v['position']} | {v['source']} | {v['sees']} | {v['renders']} |" for k, v in cams.items()) + """

## Match to the Nikon per stage light (linear RGB gains, exposure stops, contrast gamma), singer's upper body
| Light | Samples | GoPro1 | GoPro2 | Phone1-02 |
|---|---|---|---|---|
""" + "\n".join(rows) + f"""

Saturation factor after the match: {C.get('sat')}.

## Notes for the next song here
- The cameras do not see the same light: GoPro1 (side) catches back/side spots; judge colour per light, per camera.
- Re-measure per song (light cues differ): vibecut `light_states.py` + `calib_per_light.py`; this is Creep's measurement.
- Files: `venue_lights.json` (structured), `light_states_creep.json`, `cameras_per_light_creep.jpg` (layer-0 sheet).
"""
open(os.path.join(V, "VENUE.md"), "w", encoding="utf-8").write(md)
print("ok\n" + R + "\n" + V)
