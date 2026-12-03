"""Song 23: vocal envelope per tapped line (CPU). For each row: when the voice really stops after the last word starts
(held notes), on both vocal stems. Prints a table; writes env23.json."""
import json, sys
import numpy as np, soundfile as sf
R = "$VIBECUT_SHOW_ROOT"; n = "23"; HOP = 0.01


def level(p):
    a, sr = sf.read(p, dtype="float32"); a = a.mean(1) if a.ndim > 1 else a
    h = int(sr * HOP); k = len(a) // h
    r = np.sqrt((a[:k * h].reshape(k, h) ** 2).mean(1) + 1e-10)
    db = 20 * np.log10(r)
    return np.convolve(db, np.ones(5) / 5, mode="same")     # 50 ms smoothing


ro = level(f"{R}/_derived/scratch/stems/{n}/vocals_roformer.flac"); dm = level(f"{R}/_derived/scratch/stems/{n}/vocals.flac")
D = json.load(open(f"{R}/metadata/timing/{n}.json", encoding="utf-8"))
L = sorted(D["lines"], key=lambda l: l["start"])
ref_ro, ref_dm = np.percentile(ro, 97), np.percentile(dm, 97)


def voice_end(lv, ref, t_last, t_cap, peak):
    thr = max(peak - 18.0, ref - 32.0)
    i = int(t_last / HOP); cap = int(t_cap / HOP); quiet = 0
    while i < cap:
        if lv[i] < thr:
            quiet += 1
            if quiet >= 15:                                    # 150 ms below: the voice stopped
                return (i - quiet + 1) * HOP, thr
        else:
            quiet = 0
        i += 1
    return cap * HOP, thr


out = {}
for k, l in enumerate(L):
    last = l["words"][-1]["start"]
    nxt = [m["start"] for m in L[k + 1:] if m["start"] > last + 0.2]
    cap = min(last + 5.0, (nxt[0] if nxt else last + 5.0))
    a, b = int(l["start"] / HOP), int(max(l["end"], last + 0.2) / HOP)
    pk_ro = np.percentile(ro[a:b], 90); pk_dm = np.percentile(dm[a:b], 90)
    e_ro, th = voice_end(ro, ref_ro, last, cap, pk_ro); e_dm, _ = voice_end(dm, ref_dm, last, cap, pk_dm)
    out[l["row"]] = dict(file_end=l["end"], last_word=last, env_end_ro=round(e_ro, 2), env_end_dm=round(e_dm, 2), cap=round(cap, 2),
                         peak_ro=round(pk_ro, 1))
    print(f"row {l['row']:2d} start {l['start']:7.2f} last {last:7.2f} file_end {l['end']:7.2f}  voice_end ro {e_ro:7.2f} dm {e_dm:7.2f}  cap {cap:7.2f}  "
          f"{'HELD +%.2f' % (min(e_ro, e_dm) - l['end']) if min(e_ro, e_dm) > l['end'] + 0.25 else ''}")
json.dump(out, open(f"{R}/_derived/check/own/23/redo1202b/env23.json", "w"), indent=1)
