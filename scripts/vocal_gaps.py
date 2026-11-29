"""Where the lead is NOT singing, shot by shot: candidate slots for band-member cutaways that don't cover the lead's key
moments. Per plan shot: voiced share and the longest gap (vocal stem RMS below --thr dB re the stem's p95, 50 ms frames),
plus the lyric lines under it (lyricist picks). Filter with --camera / --framing-prefix (e.g. only the lead's shots).
Usage: python vocal_gaps.py plan.json vocals.flac [--lyrics picks.json] [--framing-prefix LEAD] [--min-gap 0.8] [--thr -25]"""
import argparse, json
import numpy as np, soundfile as sf
ap = argparse.ArgumentParser()
ap.add_argument("plan"); ap.add_argument("vocals"); ap.add_argument("--lyrics"); ap.add_argument("--framing-prefix", default="")
ap.add_argument("--min-gap", type=float, default=0.0); ap.add_argument("--thr", type=float, default=-25.0)
a = ap.parse_args()
v, sr = sf.read(a.vocals); v = v.mean(1) if v.ndim > 1 else v; h = int(0.05 * sr)
e = np.sqrt(np.convolve(v ** 2, np.ones(h) / h, mode="same")[::h]); db = 20 * np.log10(e + 1e-9); db -= np.percentile(db, 95)
L = json.load(open(a.lyrics, encoding="utf-8")) if a.lyrics else []
for s in json.load(open(a.plan, encoding="utf-8"))["shots"]:
    if not str(s.get("framing", "")).startswith(a.framing_prefix):
        continue
    seg = db[int(s["start"] / 0.05):int(s["end"] / 0.05)]
    if not len(seg):
        continue
    q = seg < a.thr; best, run, st, bst = 0, 0, 0, 0
    for k, x in enumerate(q):
        if x:
            st = k if run == 0 else st; run += 1
            if run > best: best, bst = run, st
        else:
            run = 0
    if best * 0.05 < a.min_gap:
        continue
    lines = [l["text"] for l in L if l["t"] < s["end"] and l.get("end", l["t"] + 4) > s["start"]]
    print(f"#{s['i']:3d} {int(s['start'] // 60)}:{s['start'] % 60:05.2f}-{s['end'] % 60:05.2f} {s['camera']:12s} voiced {100 * (1 - q.mean()):3.0f}%  "
          f"longest gap {best * 0.05:.2f}s at {s['start'] + bst * 0.05:.2f}  {' | '.join(lines)[:80]}")
