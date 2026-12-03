import importlib.util
sp = importlib.util.spec_from_file_location("l14", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_14.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
m.dev = "cpu"; L = m.Layer("14")
for t0,t1 in ((100.86,104.01),):
    hb=L.boxes(t0,t1,"heads"); pb=L.boxes(t0,t1,"people")
    print([b for b in pb if not (b[2]<=915 or b[0]>=1645)]); print([b for b in hb if not (b[2]<=915 or b[0]>=1645)])
