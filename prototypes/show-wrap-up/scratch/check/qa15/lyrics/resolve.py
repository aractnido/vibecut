import os, json, re, sys, subprocess, numpy as np
ROOT = r"$VIBECUT_SHOW_ROOT"
src = open(os.path.join(ROOT, "setup", "render_creep.py"), encoding="utf-8").read()
a = src.index("def load_lyrics():"); b = src.index("_TXT = {}")
ns = {"os": os, "json": json, "ROOT": ROOT}
exec(src[a:b], ns)
L = ns["load_lyrics"]()
json.dump(L, open("resolved.json", "w"), indent=0)
# vocal stem
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "_derived", "scratch", "stems", "15", "vocals.flac"), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, dtype=np.float32); sr = 16000
hop = 160
n = len(x) // hop
rms = np.sqrt((x[:n*hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
db = 20 * np.log10(rms + 1e-9)
np.save("db.npy", db)
ref = np.percentile(db, 95)
print("dur", len(x)/sr, "p95 dB", round(ref,1), "p20", round(np.percentile(db,20),1))
thr = ref - 25
def lev(t0, t1):
    i0, i1 = max(0,int(t0*100)), max(1,int(t1*100)); return db[i0:i1].max() if i1>i0 else -99
def onset_near(t):
    # nearest time where voice goes from below thr (for >=0.15s) to above
    act = db > thr
    best = None
    for i in range(max(20,int((t-2)*100)), min(len(act)-1, int((t+2)*100))):
        if act[i] and not act[i-15:i].any():
            if best is None or abs(i/100 - t) < abs(best - t): best = i/100
    return best
for l in L:
    print(f"\nLINE t0={l['t0']:.2f} t1={l['t1']:.2f} small={l['small']}")
    for w, st, k in l["words"]:
        pre = lev(st-0.25, st-0.05); at = lev(st, st+0.25); post = lev(st+0.25, st+0.6)
        on = onset_near(st)
        print(f"   {st:7.2f} {w!r:12} key={int(k)} pre={pre-ref:6.1f} at={at-ref:6.1f} post={post-ref:6.1f} nearest_onset={on}")
    # voice at line end
    print(f"   end: level in last 0.5s {lev(l['t1']-0.5,l['t1'])-ref:6.1f}; after {lev(l['t1'],l['t1']+0.5)-ref:6.1f}")
# vocal activity intervals
act = db > thr
iv = []; s = None
for i, a_ in enumerate(act):
    if a_ and s is None: s = i
    if not a_ and s is not None:
        if iv and s - iv[-1][1] < 30: iv[-1][1] = i
        else: iv.append([s, i])
        s = None
print("\nVOCAL INTERVALS (>0.2s):")
print(" ".join(f"{a_/100:.2f}-{b_/100:.2f}" for a_, b_ in iv if b_-a_ > 20))
