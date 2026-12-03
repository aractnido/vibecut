"""Song 13: is the lights' story ON SCREEN in this cut? From the renderer's geometry file and the layer's own planes (no video needed):
  - every lit word: the share of its time during which most of its letters fall inside the picture (not whether someone stands in front);
  - the three moments that must be seen: the build-up before the other side, the spark and the return, the blinking at the end: the share of
    their frames with at least 8 of the 19 bulbs inside the picture.
Usage: <gpu python> setup/qa13_words.py   (reads _derived/check/director/13-geo.json through setup/layers/layer_13.py)"""
import importlib.util
import numpy as np
R = "$VIBECUT_SHOW_ROOT"; sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); L = m.Layer("13")


def inside(e, Hc, pts):                                    # share of canvas points that land inside the picture of this frame
    cam, x0, y0, w, h, ox, oy, ow, oh = e[:9]
    if cam not in Hc:
        return 0.0
    q = Hc[cam] @ np.array([[x, y, 1.0] for x, y in pts]).T; q = q[:2] / q[2:]
    return float(np.mean((q[0] >= x0) & (q[0] < x0 + w) & (q[1] >= y0) & (q[1] < y0 + h)))


shown = []; cams = {}
for ev in L.ev:
    mk, edges, over = L._word(ev["text"], ev["side"]); xa = edges[0] - 250; xb = edges[-1]; pts = [(x, y) for x in np.linspace(xa, xb, 9) for y in (500, 640, 780)]
    fr = range(int(round(ev["t0"] * 30)), int(round(ev["off"] * 30))); v = [inside(L.frames[n - L.f0][0], L.Hl, pts) >= 0.7 for n in fr if 0 <= n - L.f0 < len(L.frames)]
    s = float(np.mean(v)) if v else 0.0; shown.append((ev, s)); c = L.frames[int(round((ev["t0"] + ev["off"]) / 2 * 30)) - L.f0][0][0]; cams.setdefault(c, [0, 0]); cams[c][0] += 1; cams[c][1] += s >= 0.6
ok = [e for e, s in shown if s >= 0.6]; print(f"words on screen for most of their time: {len(ok)} of {len(shown)}")
print("by the camera at the word's middle (words, on screen):", {k: tuple(v) for k, v in cams.items()})
rows = sorted({e["row"] for e, s in shown}); none = [r for r in rows if not any(s >= 0.6 for e, s in shown if e["row"] == r)]
print("sung rows with NO word on screen:", none, f"({len(none)} of {len(rows)})")
bp = [(L.pos[i][0], L.pos[i][1] + 40) for i in L.ids]
for nm, ta, tb in (("build-up before the other side", L.b0, L.blow), ("the spark and the return", L.os1 - 3.6, L.os1 + 1.0), ("the blinking at the end", 318.0, 335.4)):
    v = [inside(L.frames[n - L.f0][0], L.Hb, bp) * 19 >= 8 for n in range(int(ta * 30), int(tb * 30)) if 0 <= n - L.f0 < len(L.frames)]
    print(f"{nm} ({ta:.1f}-{tb:.1f} s): string in the picture {100 * float(np.mean(v)):.0f} % of the time")
first = next(e for e, s in shown); n0 = int(round(first["t0"] * 30)) - L.f0; print("first word", first["text"], "at", round(first["t0"], 2), "on", L.frames[n0][0][0], "shot", L.frames[n0][0][9], "on screen", round(shown[0][1], 2))
