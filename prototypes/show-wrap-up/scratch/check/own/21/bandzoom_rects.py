"""Band-zoom 4:3 rects for vertical phone shots (same rule as 21 shot 30 / 20): window from the band skeletons
(portrait_zoom.band_limits: heads with headroom, feet with footroom), lights row kept, height 1418..1620 px
(width 4/3 h <= 2160), centred on the band; end = tighter (>= 1418 px high), slow push.
usage: py bandzoom_rects.py SONG i1,i2,...   -> prints rects (does not write)"""
import json, sys, numpy as np
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import portrait_zoom as PZ
R = "$VIBECUT_SHOW_ROOT"
song, idx = sys.argv[1], [int(x) for x in sys.argv[2].split(",")]
p = json.load(open(f"{R}/_derived/check/director/{song}-plan.json", encoding="utf-8"))
out = {}
for i in idx:
    s = p["shots"][i]; clip = R + "/" + s["source_file"]
    npz = R + "/_derived/people/Phone1/" + s["source_file"].split("/")[-1].rsplit(".", 1)[0] + ".npz"
    t, top, bot = PZ.band_limits(npz)
    a = s["file_t_start"]; b = a + (s["end"] - s["start"])
    m = (t >= a) & (t <= b)
    tp, bt = float(top[m].min()), float(bot[m].max())
    lights = PZ.lights_row(clip, float(np.median(top[m])))
    SH, SW = 3840, 2160
    y_top = (lights - PZ.LIGHTS_ROOM) if (lights is not None and tp - 0.12 <= lights < tp) else tp - 0.03
    y_top = max(0.0, y_top) * SH; y_bot = bt * SH
    h0 = min(1620.0, max(1418.0, y_bot - y_top)); w0 = h0 * 4 / 3
    d = np.load(npz); fi, box = d["frame_idx"], d["box"]; fps = float(d["fps"])
    sel = (fi >= a * fps) & (fi <= b * fps) & ((box[:, 3] - box[:, 1]) > 0.05 * 1920) & (box[:, 3] < 0.97 * 1920)
    cx = float(np.median((box[sel, 0] + box[sel, 2]) / 2)) * 2 if sel.any() else SW / 2
    x0 = min(max(cx - w0 / 2, 0), SW - w0)
    y0 = min(max(y_top, 0), SH - h0)
    # a band taller than the window keeps the heads (window from the top: lights / headroom), legs go
    h1 = max(1418.0, min(h0, (y_bot - y_top) * 0.9)); w1 = h1 * 4 / 3
    if h1 >= h0 - 20: h1 = max(1418.0, h0 * 0.875); w1 = h1 * 4 / 3
    x1 = min(max(cx - w1 / 2, 0), SW - w1); y1 = min(max(y0 + (h0 - h1) * 0.45, 0), SH - h1)
    r0 = [int(x0), int(y0), int(x0 + w0), int(y0 + h0)]; r1 = [int(x1), int(y1), int(x1 + w1), int(y1 + h1)]
    out[i] = dict(r0=r0, r1=r1, lights=lights, top=tp, bot=bt, cx=cx)
    print(i, s["start"], out[i])
json.dump(out, open(f"{R}/_derived/check/own/{song}/bandzoom_rects.json", "w"), indent=1)
