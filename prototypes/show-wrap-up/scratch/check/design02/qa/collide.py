"""Mechanical collision check for lyric_fx_02: render the overlay on every GoPro1 frame that has people boxes
(people_out/02-Phone3.json "occluders") and test it against every box's head region (top 22 %). Alpha > THR counts.
Usage: collide.py [dx dy]   -> prints the collisions and a JSON summary."""
import json, os, sys
import numpy as np
from multiprocessing import Pool

THR = 40
P = r"$VIBECUT_SHOW_ROOT\_derived\people_out\02-Phone3.json"
_M = None


def init(dx, dy):
    global _M
    import lyric_fx_02 as M
    M.set_layout(dx, dy)
    _M = M


def check(f):
    t = f / 30.0
    boxes = _M.occ_db().get(f)
    if not boxes or t < _M.BOARD_ON:
        return f, []
    ov = _M.draw(t, [], 0, 0, 0.5)
    a = np.asarray(ov.getchannel("A"))
    hits = []
    for b in boxes:
        x0, y0, x1, y1 = b
        hy1 = y0 + 0.22 * (y1 - y0)
        X0, Y0, X1, Y1 = max(0, int(x0)), max(0, int(y0)), min(2560, int(x1)), min(1440, int(hy1))
        if X1 <= X0 or Y1 <= Y0:
            continue
        sub = a[Y0:Y1, X0:X1]
        if sub.max() > THR:
            ys, xs = np.where(sub > THR)
            hits.append({"box": [round(v) for v in b], "px": int(len(xs)),
                         "hit": [int(xs.min() + X0), int(ys.min() + Y0), int(xs.max() + X0), int(ys.max() + Y0)]})
    return f, hits


if __name__ == "__main__":
    dx, dy = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 0)
    frames = sorted(int(k) for k, v in json.load(open(P))["occluders"].items() if v)
    with Pool(60, initializer=init, initargs=(dx, dy)) as pool:
        res = pool.map(check, frames, chunksize=8)
    bad = [(f, h) for f, h in res if h]
    print(f"layout ({dx},{dy}): {len(frames)} GoPro1 frames checked, {len(bad)} frames with collisions")
    for f, h in bad[:400]:
        print(f, round(f / 30, 2), h)
    json.dump(bad, open(os.path.join(os.path.dirname(__file__), f"collide_{dx}_{dy}.json"), "w"))
