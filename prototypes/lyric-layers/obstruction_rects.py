"""Keep a fixed camera's framings clear of an obstruction (a tripod, a speaker stack, a pillar) that stands in its view.

Why (band leader, one show): the wide room camera had another camera's tripod in front of the left of the stage; any shot
from it that showed the tripod was rejected ("use [that camera] only if it is the full frame without the tripod"). A
hand-drawn straight boundary was too cautious (it cut off a player who was visible beside the tripod's pole); tracing the
obstruction's real edge per height range, and fitting 16:9 framings tight against it, was approved at first sight.

The obstruction is described per camera in a JSON file as its right (or left) edge, piecewise by height, in the camera's
source pixels (the lens-corrected file the renderer reads):
  {"camera": "GoPro2", "size": [3840, 2160], "side": "left", "margin": 20,
   "edge": [[780, 990, 1340], [990, 1070, 1245], [1070, 1460, 1205], [1460, 2160, 1220, 1490]]}
  each entry: [y_from, y_to, x] (vertical edge) or [y_from, y_to, x_at_from, x_at_to] (a slanted leg); no entry = clear.
side "left": the obstruction is on the left, a framing [x0, y0, x1, y1] is allowed when x0 >= edge(y) + margin for every
y in [y0, y1]. side "right": mirror (x1 <= edge(y) - margin).

Usage:
  py obstruction_rects.py CALIB.json --check PLAN.json [PLAN.json ...]   list shots/panels of that camera that show it
  py obstruction_rects.py CALIB.json --fit FRAME.png OUT.jpg [--band 1000 1300]
      draw the edge and the largest 16:9 framings at 5 sizes pushed tight against it (each must contain the y band, e.g.
      the players' heads to hands), save them into the calib as "fit_16x9" for the director to reuse
How it was traced: crop the obstruction at full resolution with a 100 px grid (ffmpeg crop + drawgrid), read the edge per
height range by eye, draw it back on the frame and show it to the band leader before using it. One frame is enough for a
camera that never moved; check it on frames from a few songs."""
import json, sys


def load(p):
    return json.load(open(p, encoding="utf-8"))


def edge_at(C, y):
    for e in C["edge"]:
        if e[0] <= y < e[1]:
            return e[2] if len(e) == 3 else e[2] + (e[3] - e[2]) * (y - e[0]) / (e[1] - e[0])
    return None


def allowed(C, r):
    xs = [edge_at(C, y) for y in range(int(r[1]), int(r[3]) + 1, 5)]; xs = [x for x in xs if x is not None]
    if not xs:
        return True
    m = C.get("margin", 20)
    return r[0] >= max(xs) + m if C.get("side", "left") == "left" else r[2] <= min(xs) - m


def check(C, plans):
    for pp in plans:
        P = load(pp); bad = []; tot = 0
        for s in P["shots"]:
            items = [s.get("rect_start_px"), s.get("rect_end_px")] if s.get("camera") == C["camera"] else []
            items += [p.get("rect") for p in (s.get("panels") or []) if isinstance(p, dict) and p.get("camera") == C["camera"]]
            if items:
                tot += 1
                if not all(allowed(C, r) for r in items if r):
                    bad.append(f"{s.get('i')}@{s['start']:.1f}")
        print(f"{pp}: {C['camera']} shots {tot}, showing the obstruction {len(bad)}  {' '.join(bad)}")


def fit(C, frame, out, band):
    from PIL import Image, ImageDraw
    W, H = C["size"]; best = []
    for h in (int(H * 0.6), int(H * 0.5), int(H * 0.42), int(H / 3), int(H / 4)):
        w = round(h * 16 / 9); cand = []
        for y0 in range(0, H - h + 1, 10):
            y1 = y0 + h
            if not (y0 <= band[0] and y1 >= band[1]):
                continue
            xs = [edge_at(C, y) for y in range(y0, y1 + 1, 5)]; xs = [x for x in xs if x is not None]
            x0 = int((max(xs) if xs else 0) + C.get("margin", 20) + 0.999)
            if x0 + w <= W:
                cand.append((x0, y0))
        if cand:
            x0, y0 = min(cand); best.append(dict(h=h, rect=[x0, y0, x0 + w, y0 + h], zoom=round(H / h, 2)))
    im = Image.open(frame).convert("RGB"); d = ImageDraw.Draw(im)
    d.line([(edge_at(C, y), y) for y in range(0, H, 10) if edge_at(C, y) is not None], fill=(0, 255, 0), width=8)
    for r in best:
        d.rectangle(r["rect"], outline=(255, 220, 0), width=10); d.text((r["rect"][0] + 16, r["rect"][1] + 10), f"{r['h']}p {r['zoom']}x", fill=(255, 220, 0))
    im.save(out, quality=88); return best


if __name__ == "__main__":
    C = load(sys.argv[1])
    if "--check" in sys.argv:
        check(C, sys.argv[sys.argv.index("--check") + 1:])
    elif "--fit" in sys.argv:
        i = sys.argv.index("--fit"); band = [1000, 1300]
        if "--band" in sys.argv:
            j = sys.argv.index("--band"); band = [int(sys.argv[j + 1]), int(sys.argv[j + 2])]
        C["fit_16x9"] = fit(C, sys.argv[i + 1], sys.argv[i + 2], band)
        json.dump(C, open(sys.argv[1], "w", encoding="utf-8"), indent=1); print(C["fit_16x9"])
