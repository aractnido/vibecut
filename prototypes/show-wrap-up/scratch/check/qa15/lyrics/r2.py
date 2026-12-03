import os, json, numpy as np
ROOT = r"$VIBECUT_SHOW_ROOT"
src = open(os.path.join(ROOT, "setup", "render_creep.py"), encoding="utf-8").read()
a = src.index("def load_lyrics():"); b = src.index("_TXT = {}")
ns = {"os": os, "json": json, "ROOT": ROOT}; exec(src[a:b], ns)
L = ns["load_lyrics"]()
json.dump(L, open("resolved.json", "w"))
z = np.load("feat.npz"); db = z["db"]; sr, hop = 22050, 220
def lev(t0, t1): return db[int(t0*sr/hop):max(int(t0*sr/hop)+1, int(t1*sr/hop))].max()
prev = None
for l in L:
    ws = " ".join(f"{w}@{st:.2f}[{lev(st-0.25,st-0.05):.0f}>{lev(st,st+0.25):.0f}]" for w, st, k in l["words"])
    gap = "" if prev is None else f" gap={l['t0']-prev:.2f}"
    print(f"{l['t0']:.2f}-{l['t1']:.2f} sm={int(l['small'])} tail_after_end={lev(l['t1'],l['t1']+0.4):.0f}{gap} | {ws}")
    prev = l["t1"]
