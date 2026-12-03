import importlib.util, sys
R = r"$VIBECUT_SHOW_ROOT"
sp = importlib.util.spec_from_file_location("layer_19", R + r"\setup\layers\layer_19.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("19")
gs = [min(w[2] for li in g for w in L.words_of(li)) for g in m.GROUPS]
for gi, g in enumerate(m.GROUPS):
    last = max(w[3] for li in g for w in L.words_of(li))
    nxt = gs[gi + 1] if gi + 1 < len(gs) else 999
    print("group", g, "start %.2f last %.2f next %.2f slack %.2f" % (gs[gi], last, nxt, min(m.HOLD, nxt - 0.05 - last)))
for r in L.report:
    print(r)
print(len(L.blocks), "blocks;", sorted({li for b in L.blocks for li in b["lines"]}) == list(range(46)))
