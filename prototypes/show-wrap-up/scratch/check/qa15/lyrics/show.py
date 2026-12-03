import numpy as np, json, sys, librosa
z = np.load("feat.npz"); db, on, f0 = z["db"], z["on"], z["f0"]; sr, hop = 22050, 220
L = json.load(open("resolved.json")); marks = sorted((st, w) for l in L for w, st, k in l["words"])
step = float(sys.argv[1])
for s in sys.argv[2:]:
    a, b = map(float, s.split("-")); row = []
    print(f"--- {s}")
    for t in np.arange(a, b, step):
        i = int(t*sr/hop); j = int((t+step)*sr/hop)
        k = int(t*sr/(hop*2)); k2 = int((t+step)*sr/(hop*2)); ff = f0[k:k2]; ff = ff[~np.isnan(ff)]
        midi = f"{librosa.hz_to_midi(np.median(ff)):.0f}" if len(ff) >= max(2,(k2-k)//2) else "--"
        mk = "".join("<"+w+">" for st, w in marks if t <= st < t + step)
        row.append(f"{t:.1f}:{db[i:j].max():.0f}/{midi}/{on[i:j].max():.1f}{mk}")
    for q in range(0, len(row), 10): print("  ".join(row[q:q+10]))
