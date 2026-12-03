"""GoPro2 and the Nikon's tripod (band leader, 2026-12-01: when the Nikon is there, GoPro2 must not show the tripod; "i
probably want to define rectangles that are allowed where the tripod doesn't show up"). He drew the tripod's boundary on a
full GoPro2 frame (3840x2160, the lens-corrected files in _derived/media/GoPro2): a slanted line from x=1202 at the top to
x=1573 at the bottom, because the tripod leans into the frame lower down. Everything left of it can show the tripod.
A GoPro2 rect [x0, y0, x1, y1] (source pixels) is allowed when its left edge is right of the tripod's TRACED edge over the
rect's whole height (+ MARGIN). The traced edge (edge() below) replaced the hand-drawn line on 2026-12-01 ("yes!!!").
calib/gopro2_tripod.json holds the line. This script checks every plan's GoPro2 shots and panels and lists the ones that
break it (and draws the line on a frame with --draw). Usage: py setup/gopro2_tripod.py [NN ...] [--draw]"""
import glob, json, os, subprocess, sys

R = r"$VIBECUT_SHOW_ROOT"; MARGIN = 20
C = os.path.join(R, "calib", "gopro2_tripod.json")
if not os.path.exists(C):
    json.dump(dict(camera="GoPro2", space="lens-corrected 3840x2160 (_derived/media/GoPro2)", line=[[1202, 0], [1573, 2160]],
                   rule="a rect is allowed when x0 >= x_line(y1) + margin", margin=MARGIN, by="band leader, drawn 2026-12-01 on song 17 at 62 s"),
              open(C, "w", encoding="utf-8"), indent=1)
L = json.load(open(C, encoding="utf-8"))["line"]
xline = lambda y: L[0][0] + (L[1][0] - L[0][0]) * y / (L[1][1] - L[0][1])


def edge(y):
    """The tripod's right edge as traced on the frame (approved by the band leader 2026-12-01; replaces the hand-drawn line)."""
    if y < 780: return 0
    if y < 990: return 1340          # camera body and monitor
    if y < 1070: return 1245         # head and knob
    if y < 1460: return 1205         # centre pole
    return 1220 + (1490 - 1220) * (y - 1460) / 700   # right leg to the floor


def ok(r):
    return r[0] >= max(edge(y) for y in range(int(r[1]), int(r[3]) + 1, 5)) + MARGIN


if "--draw" in sys.argv:
    src = os.path.join(R, "_derived", "check", "gopro2", "frame17.png"); out = os.path.join(R, "_derived", "check", "gopro2", "tripod_rule.jpg")
    from PIL import Image, ImageDraw
    im = Image.open(src).convert("RGB"); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.polygon([(0, 0), (L[0][0], 0), (L[1][0], 2160), (0, 2160)], fill=(255, 0, 0, 60)); d.line([tuple(L[0]), tuple(L[1])], fill=(0, 255, 0, 255), width=10)
    Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB").save(out, quality=88); print(out)
songs = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(os.path.basename(p)[:2] for p in glob.glob(os.path.join(R, "_derived", "check", "director", "[0-9][0-9]-plan.json")))
for n in songs:
    P = json.load(open(os.path.join(R, "_derived", "check", "director", f"{n}-plan.json"), encoding="utf-8")); bad = []; tot = 0
    for s in P["shots"]:
        items = [(s.get("rect_start_px"), s.get("rect_end_px"))] if s.get("camera") == "GoPro2" else []
        for p in (s.get("panels") or []):
            if isinstance(p, dict) and p.get("camera") == "GoPro2":
                items.append((p.get("rect"), p.get("rect")))
        for a, b in items:
            tot += 1
            if not (ok(a) and ok(b)):
                bad.append(f"{s['i']}@{s['start']:.1f}")
    print(f"{n}: GoPro2 framings {tot}, showing the tripod {len(bad)}  {' '.join(bad[:30])}")
