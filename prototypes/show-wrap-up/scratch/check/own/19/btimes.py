import importlib.util, sys
R = r"$VIBECUT_SHOW_ROOT"
sp = importlib.util.spec_from_file_location("layer_19", R + r"\setup\layers\layer_19.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("19"); ts = []
for b in L.blocks:
    last = max(w["t0"] for w in b["words"])
    ts.append(round(min(b["out"] - 0.1, b["s1"] - 0.1, last + 0.55), 2))
print(" ".join(str(t) for t in ts))
