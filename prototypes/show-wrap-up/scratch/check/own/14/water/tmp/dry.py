import importlib.util, sys, time, json
sp = importlib.util.spec_from_file_location("l14", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_14.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
m.dev = "cpu"; t0 = time.time()
L = m.Layer("14")
print("built", round(time.time() - t0, 1), "s", len(L.items), "items")
for it in L.items:
    s = L.shot_at(it["on"] + 0.05)
    print(f"rows {it['rows']} {it['kind']:7s} {it['on']:.2f}-{it['off']:.2f} " + " ".join(str(tuple(int(v) for v in b)) + ("B" if L_.get("band") else "") for b, L_ in zip(it["boxes"], it["lines"])) + f" shot {s[0]:.2f}-{s[1]:.2f} {s[3]} {s[2]}")
print("sign", L.sign_on, L.sign_off, [tuple(int(v) for v in L.sign_bbox(t)) for t in (19.8, 22, 25.0)])
