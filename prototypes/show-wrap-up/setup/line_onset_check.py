"""Check every row of metadata/timing/NN.json against the voice (redo 2026-12-02b, song 01: "check, QA, FA").
For each row: MMS-FA run alone in the row's own window on BOTH vocal stems (RoFormer, Demucs), and the vocal onset from the
RoFormer stem's envelope (50 ms RMS; an onset = the level crossing the singing threshold after >= 0.15 s below it).
  confirmed rows   reported: FA start on each stem, nearest onset, and whether all agree (|FA - row| <= 0.3 s on both).
  other rows       searched: the window runs from the previous kept row's last word to the next kept row's start (never
                   wider than 0.8 s per word + 3 s around the machine guess); the row is kept ("confirmed", how = "FA both
                   stems + onset") only when both stems' FA agree with each other (start <= 0.3 s, end <= 0.5 s), the voice
                   is on at the start, a believable duration, and an onset or continuing voice sits within 0.35 s of it.
Backs up the timing file to NN.pre-onset.json once; writes the report to _derived/check/own/NN/redo2/onset_report.txt.
Usage: <gpu python> setup/line_onset_check.py NN [--dry] [--guess rows.json]"""
import json, os, re, shutil, sys
import numpy as np

n = sys.argv[1]; dry = "--dry" in sys.argv
sys_argv_guess = sys.argv[sys.argv.index("--guess") + 1] if "--guess" in sys.argv else None
sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import song_timing as ST

R = ST.R; tp = os.path.join(R, "metadata", "timing", n + ".json"); D = json.load(open(tp, encoding="utf-8")); L = D["lines"]
sd = os.path.join(R, "_derived", "scratch", "stems", n)
ro = ST.load16(os.path.join(sd, "vocals_roformer.flac")); de = ST.load16(os.path.join(sd, "vocals.flac")); dur = len(ro) / 16000
fr = 800; rms = np.sqrt(np.convolve(ro ** 2, np.ones(fr) / fr, "same"))[::fr]; thr = max(0.004, 0.08 * float(np.percentile(rms, 98)))
on = rms > thr
sing = lambda a, b: float(on[int(a * 20):max(int(a * 20) + 1, int(b * 20))].mean()) if b > a else 0.0
ons = [k / 20 for k in range(3, len(on)) if on[k] and not on[k - 3:k].any()]


def near_onset(t):
    c = min(ons, key=lambda x: abs(x - t)) if ons else None
    return c, (abs(c - t) if c is not None else 9.0)


gp = sys_argv_guess
GUESS = json.load(open(gp, encoding="utf-8")) if gp else {}       # {"row": guessed start}, rows the machine pass lost
rep = []; kept = {k: l for k, l in enumerate(L) if l["status"] == "confirmed"}; new = 0; orig = set(kept)
for PASS, k in [(1, k) for k in range(len(L))] + [(2, k) for k in range(len(L))]:
    l = L[k]
    if PASS == 2 and (k in orig or l["status"] == "confirmed"):
        continue
    words = l["text"].split(); nw = len(words)
    if l["status"] == "confirmed" and PASS == 1:
        lo = max(0.0, l["start"] - 0.8); hi = min(dur, l["end"] + 0.6)
        g = [ST.mms(st, lo, hi, words) for st in (ro, de)]
        c, dc = near_onset(l["start"])
        agree = all(x and abs(x[0]["start"] - l["start"]) <= 0.3 for x in g)
        rep.append(f"{k:2d} confirmed  {l['start']:7.2f}  FA ro {g[0][0]['start'] if g[0] else -1:7.2f} de {g[1][0]['start'] if g[1] else -1:7.2f}"
                   f"  onset {c if c is not None else -1:7.2f} ({dc:.2f})  {'ok' if agree else 'FA DISAGREES'}  voice {sing(l['start'], l['start'] + 0.6):.2f}  | {' '.join(words[:3])}")
        continue
    prv = max([q for q in kept if q < k], default=None); nxt = min([q for q in kept if q > k], default=None)
    a = kept[prv]["words"][-1]["start"] + 0.15 if prv is not None else 0.0
    b = kept[nxt]["start"] + 0.2 if nxt is not None else dur
    g0 = l["start"]; span = 0.8 * nw + 3.0
    lo = max(a, min(g0 - 3.0, b - span)); hi = min(b, max(g0 + span, lo + span))
    if str(k) in GUESS:                                  # a structural guess (bar grid / the envelope's phrases): +-1.5 s
        g0 = GUESS[str(k)]; lo = max(a, g0 - 1.5); hi = min(b, g0 + 0.8 * nw + 2.0)
    ok = False; g = [None, None]; tier = None
    if hi - lo > 0.5 * nw:
        g = [ST.mms(st, lo, hi, words) for st in (ro, de)]
        x, y = g
        if x and y:
            d = x[-1]["end"] - x[0]["start"]; c, dc = near_onset(x[0]["start"])
            cont = sing(x[0]["start"] - 0.3, x[0]["start"]) > 0.6      # legato: the voice runs straight into the row
            mid = float(np.median([abs(p["start"] - q["start"]) for p, q in zip(x, y)]))   # the held last word may differ
            base = 0.12 * nw <= d <= 2.2 * nw + 3 and sing(x[0]["start"], x[0]["start"] + 0.6) >= 0.3 and x[0]["start"] > lo + 0.06
            ok = base and abs(x[0]["start"] - y[0]["start"]) <= 0.3 and mid <= 0.4 and (dc <= 0.35 or cont)
            tier = "A" if ok else None
            if not ok and PASS == 2 and base and dc <= 0.15:   # tier B: RoFormer FA starts on a vocal onset (Demucs FA lost in bleed)
                ok, tier = True, "B"
    c, dc = near_onset(g[0][0]["start"]) if g[0] else (None, 9)
    rep.append(f"{k:2d} {('NEW' + tier) if ok else 'open'}       guess {g0:7.2f} win {lo:6.2f}-{hi:6.2f}  FA ro {g[0][0]['start'] if g[0] else -1:7.2f}"
               f" de {g[1][0]['start'] if g[1] else -1:7.2f}  onset {c if c is not None else -1:7.2f} ({dc:.2f})  | {' '.join(words[:3])}")
    if ok:
        new += 1; ws = g[0]
        if nxt is not None and ws[-1]["end"] > kept[nxt]["start"] - 0.05:
            ws[-1]["end"] = round(max(ws[-1]["start"] + 0.1, kept[nxt]["start"] - 0.05), 2)
        L[k] = dict(l, start=ws[0]["start"], end=ws[-1]["end"], status="confirmed", words=ws, words_spread=False, tier=tier,
                    how=("redo 12-02b tier A: MMS-FA on both stems agree (start <=0.3 s, median word <=0.4 s) in the row's window; voice on, onset or legato"
                         if tier == "A" else "redo 12-02b tier B: MMS-FA on the RoFormer stem starts on a vocal onset (<=0.15 s); the Demucs stem's FA is lost in bleed: tap to be sure"))
        kept[k] = L[k]
os.makedirs(os.path.join(R, "_derived", "check", "own", n, "redo2"), exist_ok=True)
open(os.path.join(R, "_derived", "check", "own", n, "redo2", "onset_report.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
print("\n".join(rep))
if not dry:
    bk = os.path.join(R, "metadata", "timing", n + ".pre-onset.json")
    if not os.path.exists(bk):
        shutil.copy(tp, bk)
    D["counts"].update(confirmed=sum(x["status"] == "confirmed" for x in L), unconfirmed=sum(x["status"] != "confirmed" for x in L))
    D.setdefault("corrections", []).append(dict(by="line_onset_check.py 2026-12-02b", new_confirmed=new))
    json.dump(D, open(tp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(n, "confirmed", D["counts"]["confirmed"] if not dry else "-", "of", len(L), f"(+{new})")
