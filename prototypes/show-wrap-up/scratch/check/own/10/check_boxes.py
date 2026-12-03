"""Builds layer_10 on the CPU (no GPU) and checks each sprayed word box against heads (people_10.json) and shot cuts."""
import sys, importlib.util
sys.path.insert(0, "$VIBECUT_SHOW_ROOT/setup")
import people_map as PM
spec = importlib.util.spec_from_file_location("layer_10", "$VIBECUT_SHOW_ROOT/setup/layers/layer_10.py")
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L); L.dev = "cpu"
lay = L.Layer("10"); pm = PM.load("10")
for s in sorted(lay.sc, key=lambda s: s.t0):
    cuts = pm.cut_in(s.t0, s.t1)
    if cuts:
        print(f"scene {s.t0:.2f}-{s.t1:.2f} crosses cuts {cuts}")
for txt, (x0, y0, x1, y1), t, t1 in lay.boxes:
    hits = [b for b in pm.heads(t, t1) if x0 < b[2] and x1 > b[0] and y0 < b[3] and y1 > b[1]]
    print(f"{t:7.2f}-{t1:7.2f} {txt:16s} ({x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f}) heads hit: {len(hits)} {hits[:3]}")
