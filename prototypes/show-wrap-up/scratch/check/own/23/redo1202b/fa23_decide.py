"""Song 23 redo 12-02b: decide word times from the raw two-stem FA (fa23_raw.json) and the line's true sung end from the
vocal envelope (env23.json). Tapped song: the tap-based word times are the baseline.
  - a word takes the FA start when both stems agree (<= 0.20 s) and the FA start is within 0.25 s of the baseline;
  - a bigger move needs the audio to say it clearly: both stems agree within 0.10 s in BOTH windows (tight and wide)
    and the stem level rises at that time (onset >= 6 dB within 0.12 s); else the baseline stays;
  - words stay in order; ends follow the FA ends where the start was taken.
  - sung_end = when the voice really stops (both stems' envelope, the earlier of the two), at least the file end,
    at most file end + 3.0 s.
Usage: py fa23_decide.py [--write]   (--write: metadata/timing/23.json, backup 23.pre-1202b.json made before)"""
import json, os, sys
import numpy as np, soundfile as sf
R = "$VIBECUT_SHOW_ROOT"; d = R + "/_derived/check/own/23/redo1202b"
WRITE = "--write" in sys.argv
D = json.load(open(R + "/metadata/timing/23.pre-1202b.json", encoding="utf-8"))
raw = {x["row"]: x for x in json.load(open(d + "/fa23_raw.json", encoding="utf-8"))} if os.path.exists(d + "/fa23_raw.json") else {}
env = json.load(open(d + "/env23.json"))
a, sr = sf.read(R + "/_derived/scratch/stems/23/vocals_roformer.flac", dtype="float32"); a = a.mean(1) if a.ndim > 1 else a
h = int(sr * 0.01); k = len(a) // h; lv = 20 * np.log10(np.sqrt((a[:k * h].reshape(k, h) ** 2).mean(1) + 1e-10))


def onset(t):
    i = int(t / 0.01)
    return lv[i:i + 12].max() - lv[max(0, i - 10):i].mean() if i > 10 else 0.0


log = []; nsmall = nbig = 0; deltas = []
for l in D["lines"]:
    r = l["row"]; x = raw.get(r)
    if x and all(x["fa"].get(w, {}).get("ro") and x["fa"].get(w, {}).get("dm") for w in ("tight", "wide")):
        T, Wd = x["fa"]["tight"], x["fa"]["wide"]
        new = [dict(w) for w in l["words"]]
        for i, w in enumerate(new):
            ta, tb = T["ro"][i], T["dm"][i]; wa, wb = Wd["ro"][i], Wd["dm"][i]
            if abs(ta["start"] - tb["start"]) > 0.20:
                continue
            s = round((ta["start"] + tb["start"]) / 2, 2); e = round((ta["end"] + tb["end"]) / 2, 2); dlt = s - w["start"]
            if abs(dlt) <= 0.25:
                if abs(dlt) >= 0.03:
                    nsmall += 1; deltas.append(dlt)
                w["start"], w["end"] = s, max(e, s + 0.08)
            elif (abs(ta["start"] - tb["start"]) <= 0.10 and abs(wa["start"] - wb["start"]) <= 0.10
                  and abs((wa["start"] + wb["start"]) / 2 - s) <= 0.10 and onset(s) >= 6.0):
                nbig += 1; deltas.append(dlt)
                log.append(f"row {r} word {i}: {w['start']:.2f} -> {s:.2f} ({dlt:+.2f}, both stems + onset {onset(s):.0f} dB)")
                w["start"], w["end"] = s, max(e, s + 0.08)
            else:
                log.append(f"row {r} word {i}: FA says {s:.2f} ({dlt:+.2f}) but not clear (stems {ta['start']:.2f}/{tb['start']:.2f}, wide {wa['start']:.2f}/{wb['start']:.2f}, onset {onset(s):.0f} dB): kept {w['start']:.2f}")
        ok = all(p["start"] <= q["start"] for p, q in zip(new, new[1:]))
        if ok:
            ch = [(o["start"], n_["start"]) for o, n_ in zip(l["words"], new) if abs(o["start"] - n_["start"]) >= 0.01]
            if ch:
                l["how"] = l.get("how", "") + " | 12-02b FA (two stems, within 0.25 s of the taps)"
            l["words"] = new; l["start"] = new[0]["start"]; l["end"] = round(max(l["end"] if not ch else 0, new[-1]["end"], new[-1]["start"] + 0.15), 2)
        else:
            log.append(f"row {r}: FA order broken, kept")
    e = env[str(r)]
    se = min(e["env_end_ro"], e["env_end_dm"])
    l["sung_end"] = round(min(max(se, l["end"]), l["end"] + 3.0), 2)
print("\n".join(log))
print(f"small refinements (<=0.25 s): {nsmall}; big moves: {nbig}; mean |delta| {np.mean(np.abs(deltas)) if deltas else 0:.3f} s")
for l in D["lines"]:
    if l["sung_end"] > l["end"] + 0.25:
        print(f"row {l['row']:2d} end {l['end']:.2f} sung_end {l['sung_end']:.2f} (held +{l['sung_end'] - l['end']:.2f})")
out = R + "/metadata/timing/23.json" if WRITE else d + "/timing23_preview.json"
json.dump(D, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out)
