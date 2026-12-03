"""Rows the machine pass lost in the last verse (the guitar solo pulled stable-ts off): MMS-FA in each row's tight window
(one line of the 2-bar grid, set from the envelope's phrase onsets) on BOTH stems -> fa_probe.txt. Kept where both stems
agree (first word <= 0.3 s, median word <= 0.3 s). Word times = RoFormer stem."""
import json, re, numpy as np
R = r"$VIBECUT_SHOW_ROOT"; tp = R + r"\metadata\timing\01.json"; D = json.load(open(tp, encoding="utf-8"))
got = {}
for ln in open(R + r"\_derived\check\own\01\redo2\fa_probe.txt", encoding="utf-8"):
    m = re.match(r"(\d+) (ro|de) (.*)", ln.strip())
    if m:
        got.setdefault(int(m[1]), {})[m[2]] = [(w.rsplit("@", 1)[0], float(w.rsplit("@", 1)[1])) for w in m[3].split()]
for k, g in sorted(got.items()):
    ro, de = g["ro"], g["de"]; d0 = abs(ro[0][1] - de[0][1]); md = float(np.median([abs(a[1] - b[1]) for a, b in zip(ro, de)]))
    ok = d0 <= 0.3 and md <= 0.3
    print(k, "kept" if ok else "NOT kept", f"first {d0:.2f} median {md:.2f}", ro[0][1])
    if not ok:
        continue
    nxt = next((l["start"] for l in D["lines"][k + 1:] if l["status"] == "confirmed" and l["start"] > ro[-1][1]), ro[-1][1] + 1.0)
    ws = [dict(w=w, start=t, end=round((ro[j + 1][1] if j + 1 < len(ro) else min(nxt - 0.05, t + 0.8)), 2)) for j, (w, t) in enumerate(ro)]
    D["lines"][k] = dict(D["lines"][k], start=ws[0]["start"], end=ws[-1]["end"], status="confirmed", words=ws, words_spread=False, tier="A",
                         how="redo 12-02b tight window (one 2-bar grid line from the envelope's phrase onset): MMS-FA on both stems agree (first word <=0.3 s, median <=0.3 s)")
L = D["lines"]; D["counts"].update(confirmed=sum(x["status"] == "confirmed" for x in L), unconfirmed=sum(x["status"] != "confirmed" for x in L))
D.setdefault("corrections", []).append(dict(by="redo2/apply_probe.py 2026-12-02b", rows=sorted(got)))
json.dump(D, open(tp, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(D["counts"])
