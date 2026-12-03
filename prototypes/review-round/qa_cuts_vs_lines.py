"""Cheap lyric/cut QA (band leader 12-02: "don't cut the animation half way"; tokens matter, so a script, not an agent).
For a song: every sung line (metadata/timing/NN.json, its word span, and the vocal stem's energy to find where the voice
really ends) against the plan's cuts (video timeline). Flags a cut that falls inside a line, or less than MIN_AFTER
seconds after the line's last word ends (no time to read / the animation is cut off). CPU only, a fraction of a second.
Usage: py setup/qa_cuts_vs_lines.py NN [NN ...] [--min-after 0.6]"""
import json, os, sys
import numpy as np
R = os.environ.get("VIBECUT_SHOW_ROOT", ".")
MIN_AFTER = float(sys.argv[sys.argv.index("--min-after") + 1]) if "--min-after" in sys.argv else 0.6


def voice_end(env, t_last_end, limit):
    """Where the held voice actually stops after the last word (energy stays above the floor), capped at limit."""
    i = int(t_last_end * 50); j = i
    while j < min(len(env), int(limit * 50)) and env[j] > FLOOR:
        j += 1
    return max(t_last_end, j / 50)


for n in [a for a in sys.argv[1:] if not a.startswith("--") and a != str(MIN_AFTER)]:
    tp = os.path.join(R, "metadata", "timing", n + ".json"); pp = os.path.join(R, "_derived", "check", "director", n + "-plan.json")
    if not (os.path.exists(tp) and os.path.exists(pp)):
        print(n, "no timing or plan"); continue
    T = json.load(open(tp, encoding="utf-8")); P = json.load(open(pp, encoding="utf-8")); S0 = float(P.get("start_at", 0) or 0)
    cuts = sorted({round(s["start"], 3) for s in P["shots"]} - {round(P["shots"][0]["start"], 3)})
    env = None; FLOOR = 0
    for st in ("vocals_roformer.flac", "vocals.flac"):
        sp = os.path.join(R, "_derived", "scratch", "stems", n, st)
        if os.path.exists(sp):
            import soundfile as sf
            a, sr = sf.read(sp); a = a.mean(1) if a.ndim > 1 else a; h = sr // 50
            env = np.sqrt(np.convolve(a[: len(a) // h * h] ** 2, np.ones(h) / h, "same")[::h]); FLOOR = max(0.004, 0.08 * np.percentile(env, 98)); break
    L = sorted([l for l in T["lines"] if l["status"] == "confirmed" and l.get("words")], key=lambda l: l["start"])
    bad = []
    for k, l in enumerate(L):
        a = l["words"][0]["start"]; e = l["words"][-1]["end"]; nxt = L[k + 1]["start"] if k + 1 < len(L) else e + 3
        if env is not None:
            e = voice_end(env, e, min(nxt, e + 2.5))
        for c in cuts:
            if a + 0.05 < c < e:
                bad.append((round(c - S0, 2), l["row"], "cut inside the sung line", round(a - S0, 2), round(e - S0, 2)))
            elif e <= c < min(e + MIN_AFTER, nxt):
                bad.append((round(c - S0, 2), l["row"], f"cut {c - e:.2f} s after the line ends", round(a - S0, 2), round(e - S0, 2)))
    print(f"{n}: {len(L)} lines, {len(cuts)} cuts, {len(bad)} flagged (video times)")
    for b in bad:
        print(f"   {int(b[0] // 60)}:{b[0] % 60:05.2f}  row {b[1]:>2}  {b[2]}  (line {b[3]}-{b[4]})")
