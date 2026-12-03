import sys, time, traceback
sys.path[:0] = [r"$VIBECUT_STAGING\scripts", r"$VIBECUT_SHOW_ROOT\lyric_fx"]
import lyric_fx_12 as M
def side(t):
    c, k = M.shot_at(t)
    return 875.0 if c in ("V", "SPLIT") else 0.0
t0 = time.time()
lines = M.all_lines()
for ln in lines:
    toks = " ".join(f"{tk['s']}@{tk['ts']:.2f}" for r in ln["rows"] for tk in r["toks"])
    print(f"{ln['first']:7.2f}-{ln['exit']:7.2f} {ln['sides']} {ln['row']:4s} {ln['moment'] or '':12s} glint={ln['glint']} {toks}")
bad = 0; n = 0; tt = []
t = 0.0
while t <= 256.4 + 1e-9:
    try:
        a = time.time(); img = M.draw(t, [], side(t), 0, 0.48); tt.append((time.time() - a, t)); n += 1
    except Exception:
        bad += 1; print("ERR at", t); traceback.print_exc()
    t = round(t + 0.5, 3)
print("frames", n, "errors", bad, "total", round(time.time() - t0, 1), "s; slowest", sorted(tt)[-5:])
