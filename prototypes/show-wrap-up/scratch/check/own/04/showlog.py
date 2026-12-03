import importlib.util
sp = importlib.util.spec_from_file_location("l4", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_04.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("04"); print("\n".join(L.log))
r = m.load_rows()
for k in (1, 2, 5, 6, 10, 14, 15, 20, 25, 26, 29, 33):
    print(k, [(w["w"], round(w["t0"], 2)) for w in r[k]["ws"]])
