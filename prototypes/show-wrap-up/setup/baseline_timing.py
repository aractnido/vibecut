"""Lyric timing from a previous show as a BASELINE, refined on this show's singing (the band leader 2026-11-26: the band plays
to a click track with fixed lyric screens, so timing carries over between shows; "that is your baseline").
1. Offset: median (this show - previous show) start over lines both alignments trust (same text, same position).
2. Baseline per line: the previous show's validated fix line (else its ok line) + offset, words shifted with it.
3. Refine: a line this show aligned within TOL of its baseline keeps this show's own word times (it agrees). Every
   other line is re-aligned jointly with its neighbours in a window around the baseline (realign_window.py, the
   validator must pass); when the validator rejects, the shifted baseline is used and flagged timing=baseline.
In: metadata/lyrics/NN.json (this show), PREV lyrics + fix files. Out: metadata/lyrics/NN.json (previous version kept as
metadata/lyrics_pre_baseline/NN.json). Usage: baseline_timing.py NN PREV_LYRICS.json PREV_FIX.json"""
import json, os, re, shutil, subprocess, sys
import numpy as np

ROOT = r"$VIBECUT_SHOW_ROOT"
PY = r"$GPU_PYTHON"
RW = r"$VIBECUT_STAGING\scripts\realign_window.py"
TOL = 0.5
num, prev_lyr, prev_fix = sys.argv[1], sys.argv[2], sys.argv[3]
n = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
P = os.path.join(ROOT, "metadata", "lyrics", num + ".json")
B = os.path.join(ROOT, "metadata", "lyrics_pre_baseline", num + ".json")
os.makedirs(os.path.dirname(B), exist_ok=True)
if not os.path.exists(B):
    shutil.copy2(P, B)
L = json.load(open(B, encoding="utf-8"))
ll = [l for b in L["blocks"] for l in b["lines"]]
cl = [l for b in json.load(open(prev_lyr, encoding="utf-8"))["blocks"] for l in b["lines"]]
cf = json.load(open(prev_fix, encoding="utf-8"))["lines"]
assert [n(x["text"]) for x in cl] == [n(x["text"]) for x in ll], "karaoke text differs between shows"
d = [b["start"] - a["start"] for a, b in zip(cl, ll) if a.get("ok") and b.get("ok") and n(a["text"]) == n(b["text"])]
off = float(np.median(d))
print(f"offset {off:+.2f}s from {len(d)} lines (spread {np.percentile(d, 25):+.2f}..{np.percentile(d, 75):+.2f})")

# previous show's best line per position: a validated fix line of the same text near its global time, else ok line
used = set()
base = []
for a in cl:
    fx = [(k, f) for k, f in enumerate(cf) if k not in used and n(f["text"]) == n(a["text"])]
    fx.sort(key=lambda kf: abs(kf[1]["start"] - a["start"]))
    if fx and (not a.get("ok") or abs(fx[0][1]["start"] - a["start"]) < 3):
        used.add(fx[0][0]); src = fx[0][1]
    elif a.get("ok"):
        src = a
    else:
        src = None
    base.append(None if src is None else {"start": src["start"] + off, "end": src["end"] + off,
                                          "words": [dict(w, start=round(w["start"] + off, 2), end=round(w.get("end", w["start"] + .3) + off, 2))
                                                    for w in src["words"]]})
# monotonic baselines only (a fix matched to the wrong repeat would break order)
last = -1
for i, b in enumerate(base):
    if b and b["start"] <= last:
        base[i] = None
    elif b:
        last = b["start"]

agree = [i for i, (l, b) in enumerate(zip(ll, base)) if b and l.get("ok") and abs(l["start"] - b["start"]) <= TOL]
todo = [i for i in range(len(ll)) if i not in agree and base[i] and re.sub(r"[^A-Za-z0-9]", "", ll[i]["text"])]
print(f"{len(agree)} lines agree with the baseline, {len(todo)} to refine, "
      f"{sum(1 for b in base if b is None)} without a baseline")
runs, cur = [], []
for i in todo:
    if cur and i != cur[-1] + 1:
        runs.append(cur); cur = []
    cur.append(i)
if cur:
    runs.append(cur)
env = dict(os.environ, VIBECUT_SHOW_ROOT=ROOT)
fixp = os.path.join(ROOT, "metadata", "lyrics_fix", num + ".json")
stats = {"validated": 0, "baseline": 0}
for run in runs:
    t0 = base[run[0]]["start"] - 1.0
    t1 = base[run[-1]]["end"] + 1.0
    prv = next((ll[j] for j in range(run[0] - 1, -1, -1) if j in agree), None)
    nxt = next((ll[j] for j in range(run[-1] + 1, len(ll)) if j in agree), None)
    t0 = max(t0, prv["end"] + 0.05) if prv else max(0.0, t0)
    t1 = min(t1, nxt["start"] - 0.05) if nxt else t1
    texts = [re.sub(r"[\"“”()]", "", ll[i]["text"]).strip() for i in run]
    r = subprocess.run([PY, "-X", "utf8", RW, num, f"{t0:.2f}", f"{t1:.2f}", "|".join(texts)], capture_output=True,
                       text=True, encoding="utf-8", env=env)
    got = None
    if "VALIDATED" in r.stdout:
        fx = json.load(open(fixp, encoding="utf-8"))["lines"]
        got = sorted((x for x in fx if t0 - .01 <= x["start"] <= t1 + .01), key=lambda x: x["start"])
        if len(got) != len(run) or any(abs(g["start"] - base[i]["start"]) > 1.5 for g, i in zip(got, run)):
            got = None                                  # validated but far from the baseline: trust the baseline
    for k, i in enumerate(run):
        if got:
            g = got[k]
            ll[i].update(start=g["start"], end=g["end"], words=g["words"], ok=True, timing="refined")
            stats["validated"] += 1
        elif ll[i].get("ok"):                           # this show's own alignment is evidence, the baseline a prior:
            ll[i]["timing"] = "own"                     # an ok line the refinement could not confirm keeps its time
            stats.setdefault("own", 0); stats["own"] += 1
        else:
            b = base[i]
            ll[i].update(start=round(b["start"], 2), end=round(b["end"], 2), words=b["words"], ok=True, timing="baseline")
            stats["baseline"] += 1
for i in agree:
    ll[i]["timing"] = "agrees"
# Order guard: a refined/baseline line that lands out of order (a repeated filler matched to the wrong repeat, or a
# section the band stretched that night) goes back to this show's own first-pass values.
pre = [l for b in json.load(open(B, encoding="utf-8"))["blocks"] for l in b["lines"]]
for _ in range(3):
    for i, l in enumerate(ll):
        if l.get("timing") not in ("refined", "baseline"):
            continue
        prv = max((x["start"] for x in ll[:i] if x.get("ok")), default=-1)
        nxt = min((x["start"] for x in ll[i + 1:] if x.get("ok")), default=1e9)
        if not (prv - 0.05 <= l["start"] <= nxt + 0.05):
            l.clear(); l.update(pre[i], timing="reverted-order")      # in place: L (written below) holds these objects
            stats["reverted"] = stats.get("reverted", 0) + 1
L["baseline"] = {"from": prev_lyr, "offset_s": round(off, 2), **stats, "agree": len(agree)}
L["lines_ok"] = sum(1 for l in ll if l.get("ok"))
json.dump(L, open(P, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
bad = [i for i in range(1, len(ll)) if ll[i]["start"] < ll[i - 1]["start"] - 0.05]
print(f"{num}: ok {L['lines_ok']}/{len(ll)}  agree {len(agree)}, refined {stats['validated']}, baseline {stats['baseline']}"
      + (f"  ORDER BREAKS {bad}" if bad else "  order ok"))
