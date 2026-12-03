"""Fix a machine timing from one line on, with the band leader's correction (review player, "it starts until 2:41"):
row ROW starts at time T. Every row before ROW keeps its time; ROW and all later rows are re-aligned with stable-ts on the
RoFormer stem from T - 0.4 s to the end, so the rest of the song follows the corrected place. ROW is marked confirmed
(his ear); later rows keep the same confirmed/unconfirmed check as song_timing.py (both MMS-FA stems must agree).
Usage: <gpu python> setup/retime_from.py NN ROW T"""
import json, os, sys
import numpy as np
sys.argv_saved = list(sys.argv); n, ROW, T = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); sys.argv = [sys.argv[0]]
import song_timing as ST                                   # loads the models; its main loop runs over no songs

R = ST.R; p = os.path.join(R, "metadata", "timing", n + ".json"); D = json.load(open(p, encoding="utf-8"))
ro = ST.load16(os.path.join(R, "_derived", "scratch", "stems", n, "vocals_roformer.flac")); dur = len(ro) / 16000
dp = os.path.join(R, "_derived", "scratch", "stems", n, "vocals.flac"); stems = [ro] + ([ST.load16(dp)] if os.path.exists(dp) else [])
keep = [l for l in D["lines"] if l["row"] < ROW]; todo = [l for l in D["lines"] if l["row"] >= ROW]
lo = max(0.0, T - 0.4)
segs = list(ST.sts.align(ro[int(lo * 16000):], "\n".join(l["text"] for l in todo), language="en", original_split=True, verbose=None).segments)
if len(segs) != len(todo):
    raise SystemExit(f"{len(segs)} segments for {len(todo)} rows")
fr = 800; rms = np.sqrt(np.convolve(ro ** 2, np.ones(fr) / fr, "same"))[::fr]; thr = max(0.004, 0.08 * float(np.percentile(rms, 98)))
sing = lambda a, b: float((rms[int(a * 20):max(int(a * 20) + 1, int(b * 20))] > thr).mean()) if b > a else 0.0
A = [dict(t=float(s.start) + lo, end=float(s.end) + lo, sw=[dict(w=w.word.strip(), start=round(float(w.start) + lo, 2), end=round(float(w.end) + lo, 2)) for w in s.words]) for s in segs]
out = []
for k, (l, o) in enumerate(zip(todo, A)):
    words = l["text"].split(); nw = len(words); t = o["t"]; d = o["end"] - t; t2 = A[k + 1]["t"] if k + 1 < len(A) else t + 6
    ws = o["sw"] if len(o["sw"]) == nw else ST.spread(words, t, max(t + 0.3, o["end"]))
    if k == 0:
        st = "confirmed"; how = f"band leader's correction 12-01: this line starts at {T:.2f}; word times by stable-ts after it"
        if abs(ws[0]["start"] - T) > 0.6:
            ws = ST.spread(words, T, max(T + 0.3, min(t2 - 0.1, T + 0.45 * nw))); how += " (aligner disagreed: words spread)"
    else:
        basic = d >= 0.12 * nw and d <= 2.2 * nw + 3 and sing(t, t + min(d, 1.0)) >= 0.3 and t >= A[k - 1]["t"]
        lw = max(0.0, t - 0.75); hw = min(dur, max(lw + 1.5, t2 + 0.2)); ag = []
        if basic:
            for s_ in stems:
                try:
                    w2 = ST.mms(s_, lw, hw, words)
                except Exception:
                    w2 = None
                if ST.agrees(w2, t, lw, nw, 0.45):
                    ag.append(w2)
        ok = basic and len(ag) == len(stems) == 2
        st = "confirmed" if ok else "unconfirmed"; how = f"re-aligned after the correction at row {ROW} ({'both MMS checks agree' if ok else 'not confirmed: do not display'})"
        if ok:
            ws = ag[0]
    out.append(dict(l, start=ws[0]["start"], end=ws[-1]["end"], status=st, how=how, words=ws))
D["lines"] = keep + out
D["counts"].update(confirmed=sum(x["status"] == "confirmed" for x in D["lines"]), unconfirmed=sum(x["status"] != "confirmed" for x in D["lines"]))
D.setdefault("corrections", []).append(dict(row=ROW, t=T, by="band leader, review player, 2026-12-01"))
json.dump(D, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(n, "re-timed from row", ROW, "at", T, D["counts"])
