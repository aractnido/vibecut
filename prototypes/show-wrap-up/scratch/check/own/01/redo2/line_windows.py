"""Per board line: sung start, last shown word, end of its chalk activity (board frames), exit; and the plan's cuts near it."""
import json, sys, numpy as np
R = r"$VIBECUT_SHOW_ROOT"
sys.path[:0] = [R + r"\lyric_fx", r"$VIBECUT_STAGING\scripts", r"$VIBECUT_STAGING\library\designs\Summer Of 69"]
import os; os.chdir(R)
import lyric_fx_01 as L
k, A = np.load(R + r"\_derived\check\own\01\redo2\activity.npy"); k0 = int(k[0])
plan = sys.argv[1] if len(sys.argv) > 1 else R + r"\_derived\check\director\01-plan.json"
cuts = [s["start"] for s in json.load(open(plan, encoding="utf-8"))["shots"]][1:]
act = lambda t: A[int(round(t * 30)) - k0] if 0 <= int(round(t * 30)) - k0 < len(A) else 0
out = []
for e in sorted([e for e in L.all_events() if (e.get("cfg") or {}).get("id") not in (None, "BOARD", "TITLE3")], key=L.ns):
    s, x = L.ns(e), L.nx(e); lw = L.tn(e, e["words"][-1][1])
    fr = [t / 30 for t in range(int(s * 30), int(x * 30)) if act(t / 30) > 0.8]
    # activity end: the last frame of the first burst after the last word (a gap >= 0.3 s ends it)
    end = lw; f2 = [f for f in fr if f >= lw]
    for f in f2:
        if f - end > 0.3: break
        end = f
    out.append(dict(id=e["cfg"]["id"], start=round(s, 2), last=round(lw, 2), wdone=round(end + 1 / 30, 2), exit=round(x, 2)))
bad = []
for o in out:
    near = [c for c in cuts if o["start"] - 0.15 < c < o["wdone"] + 0.6]
    o["cuts_inside"] = near
    print(f"{o['id']:9s} {o['start']:7.2f} last {o['last']:7.2f} done {o['wdone']:7.2f} exit {o['exit']:7.2f}  {'CUT ' + str(near) if near else ''}")
json.dump(out, open(R + r"\_derived\check\own\01\redo2\line_windows.json", "w"), indent=0)
