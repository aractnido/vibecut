"""Raise a machine timing's confirmed rows honestly with the anchor method (redo 2026-12-02, song 14: "needs more lyrics").
1. The concert transcript of THIS performance: stable-ts (large-v3) transcribes the RoFormer vocal stem with word times
   (cached in _derived/overnight/whisper_NN.anchor.json).
2. The karaoke rows (metadata/timing/NN.json, their order) are the anchor: every place where a run of transcript words is a
   near match of a row (>= MIN of its words, same() as anchor_align.py) is a candidate; the best chain that keeps row order
   and time order, and that agrees with the rows already confirmed, is kept. A row never lands on words it does not match.
3. A matched row becomes "confirmed" only when MMS-FA, run alone in the row's own window on BOTH stems (RoFormer and Demucs),
   gives the same row on both (starts within 0.3 s, ends within 0.4 s of each other), starting within 1.2 s of the transcript's
   first matched word (Whisper's word starts run up to ~1 s early on sung vowels), with the voice on there (vocal stem level).
   Word times = MMS-FA on the RoFormer stem. (The first run used song_timing.py's 0.45 s-to-transcript check: +2 rows.)
   Everything else stays unconfirmed (never displayed). Rows already confirmed are kept as they are.
Backs up the timing file to NN.pre-1202.json once. Usage: <gpu python> setup/anchor_confirm.py NN [--min 0.6]"""
import json, os, re, shutil, sys
import numpy as np

n = sys.argv[1]; MIN = float(sys.argv[sys.argv.index("--min") + 1]) if "--min" in sys.argv else 0.6
sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import song_timing as ST                                         # loads stable-ts + MMS-FA; its main loop runs over no songs

R = ST.R; tp = os.path.join(R, "metadata", "timing", n + ".json"); D = json.load(open(tp, encoding="utf-8"))
bk = os.path.join(R, "metadata", "timing", n + ".pre-1202.json")
if not os.path.exists(bk):
    shutil.copy(tp, bk)
sd = os.path.join(R, "_derived", "scratch", "stems", n)
ro = ST.load16(os.path.join(sd, "vocals_roformer.flac")); de = ST.load16(os.path.join(sd, "vocals.flac")); dur = len(ro) / 16000
wp = os.path.join(R, "_derived", "overnight", f"whisper_{n}.anchor.json")
if os.path.exists(wp):
    TW = json.load(open(wp, encoding="utf-8"))["words"]
else:
    TW = []                                                      # in 20 s windows (hop 15 s): one pass over a whole song
    for w0 in np.arange(0.0, dur, 15.0):                         # skips most of a live vocal; no lyric prompt (it would bias)
        seg = ro[int(w0 * 16000):int(min(dur, w0 + 20) * 16000)]
        res = ST.sts.transcribe(seg, language="en", word_timestamps=True, verbose=None, condition_on_previous_text=False)
        lo_, hi_ = (w0 + 2.5 if w0 > 0 else 0.0), (w0 + 17.5 if w0 + 20 < dur else dur)
        TW += [dict(w=w.word.strip(), start=round(float(w.start) + w0, 2), end=round(float(w.end) + w0, 2), p=round(float(w.probability), 3))
               for s in res.segments for w in s.words if lo_ <= float(w.start) + w0 < hi_]
    json.dump(dict(song=n, source="stable-ts large-v3 on vocals_roformer.flac (anchor_confirm.py)", words=TW), open(wp, "w", encoding="utf-8"), indent=0)
old = os.path.join(R, "_derived", "overnight", f"whisper_{n}.json")   # an earlier transcript of the same stem (segments with words)
if os.path.exists(old):
    try:
        seen = {(round(w["start"], 1)) for w in TW}
        TW += [dict(w=w["w"], start=w["start"], end=w["end"], p=w.get("p", 0)) for sg in json.load(open(old, encoding="utf-8")) for w in sg.get("words", [])
               if round(w["start"], 1) not in seen and not any(abs(w["start"] - q["start"]) < 0.15 for q in TW)]
        TW.sort(key=lambda w: w["start"])
    except Exception:
        pass
fr = 800; rms = np.sqrt(np.convolve(ro ** 2, np.ones(fr) / fr, "same"))[::fr]; thr = max(0.004, 0.08 * float(np.percentile(rms, 98)))
sing = lambda a, b: float((rms[int(a * 20):max(int(a * 20) + 1, int(b * 20))] > thr).mean()) if b > a else 0.0
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower().replace("’", "'").replace("in'", "ing"))


def same(x, y):
    if not x or not y:
        return False
    if x == y or (len(x) > 3 and len(y) > 3 and (x.startswith(y[:4]) or y.startswith(x[:4]))):
        return True
    return len(x) >= 4 and len(x) == len(y) and sum(c != d for c, d in zip(x, y)) == 1


tw = [norm(w["w"]) for w in TW]; L = D["lines"]
cands = {}                                                       # row index -> [(score, transcript start index, first matched word index)]
for k, l in enumerate(L):
    rw = [norm(w) for w in l["text"].split()]; nw = len(rw); out = []
    for i in range(len(tw)):
        if not any(same(tw[i], x) for x in rw[:2]):              # a candidate starts on the row's first or second word
            continue
        j = i; hit = 0; first = None
        for q, x in enumerate(rw):                               # greedy in-order match within a short span
            for jj in range(j, min(j + 3, len(tw))):
                if same(tw[jj], x):
                    hit += 1; first = jj if first is None else first; j = jj + 1; break
        sc = hit / nw
        if sc >= MIN and TW[j - 1]["end"] - TW[first]["start"] < 2.2 * nw + 3:
            out.append((sc, first, j - 1))
    cands[k] = out
# best chain: rows in order, times increasing; already confirmed rows act as fixed points (their own start)
fixed = {k: l["start"] for k, l in enumerate(L) if l["status"] == "confirmed"}
best = {}                                                        # DP over rows: state = (last time, score)
states = [(-1.0, 0.0, [])]
for k, l in enumerate(L):
    nxt = []
    for (tl, sc, ch) in states:
        if k in fixed:
            if fixed[k] >= tl - 0.2:
                nxt.append((fixed[k], sc + 1.0, ch + [(k, None)]))
            continue
        nxt.append((tl, sc, ch + [(k, None)]))                   # leave the row unmatched
        for c in cands[k]:
            t = TW[c[1]]["start"]
            nf = min([fixed[q] for q in fixed if q > k] or [1e9]); pf = max([fixed[q] for q in fixed if q < k] or [-1])
            if t > tl + 0.3 and pf - 0.2 < t < nf + 0.2:
                nxt.append((TW[c[2]]["end"], sc + c[0], ch + [(k, c)]))
    nxt.sort(key=lambda s: -s[1]); keep = {}
    for s in nxt:                                                # prune: best score per rounded last time
        keep.setdefault(round(s[0], 1), s)
    states = sorted(keep.values(), key=lambda s: -s[1])[:400]
chain = dict(max(states, key=lambda s: s[1])[2])
starts = sorted([(fixed[k], k) for k in fixed] + [(TW[c[1]]["start"], k) for k, c in chain.items() if c])
newc = 0; report = []
for k, l in enumerate(L):
    c = chain.get(k)
    if l["status"] == "confirmed" or not c:
        report.append((k, l["status"], None)); continue
    words = l["text"].split(); nw = len(words); t = TW[c[1]]["start"]
    t2 = min([s for s, q in starts if s > t + 0.3] + [min(dur, t + 0.6 * nw + 2.5)])     # the row's own window, never a long stretch
    lo = max(0.0, t - 1.2); hi = min(dur, max(lo + 1.5, t2 + 0.2)); ag = []; got = []
    for st in (ro, de):                                           # Whisper's word starts run up to ~1 s early on sung vowels, so
        try:                                                      # the check is: both stems' MMS-FA agree with EACH OTHER within
            w2 = ST.mms(st, lo, hi, words)                        # 0.3 s (start and end), start within 1.2 s of the transcript's
        except Exception:                                         # word, and the voice is on there (vocal stem level)
            w2 = None
        got.append(w2)
    a_, b_ = got
    if a_ and b_ and ST.agrees(a_, t, lo, nw, 1.2) and ST.agrees(b_, t, lo, nw, 1.2) and abs(a_[0]["start"] - b_[0]["start"]) <= 0.3             and abs(a_[-1]["end"] - b_[-1]["end"]) <= 0.4 and sing(a_[0]["start"], a_[0]["start"] + 0.6) >= 0.3:
        ag = [a_, b_]
    ok = len(ag) == 2
    report.append((k, "NEW" if ok else "matched, MMS disagrees", f"{t:.2f} mms " + " ".join(f"{g[0]['start']:.2f}-{g[-1]['end']:.2f}" if g else "-" for g in got)))
    if ok:
        newc += 1; ws = ag[0]
        if ws[-1]["end"] > t2 - 0.05 and t2 - 0.05 > ws[-1]["start"] + 0.1:
            ws[-1]["end"] = round(t2 - 0.05, 2)
        L[k] = dict(l, start=ws[0]["start"], end=ws[-1]["end"], status="confirmed", words=ws, words_spread=False,
                    how=f"anchor 2026-12-02: transcript near match ({c[0]:.2f} of words) at {t:.2f}; MMS-FA on both stems agree with each other (<=0.3 s) near it; voice on")
D["counts"].update(confirmed=sum(x["status"] == "confirmed" for x in L), unconfirmed=sum(x["status"] != "confirmed" for x in L))
D.setdefault("corrections", []).append(dict(by="anchor_confirm.py 2026-12-02", new_confirmed=newc))
json.dump(D, open(tp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for k, st, t in report:
    print(k, st, t if t is not None else "")
print(n, "confirmed", D["counts"]["confirmed"], "of", len(L), f"(+{newc})")
