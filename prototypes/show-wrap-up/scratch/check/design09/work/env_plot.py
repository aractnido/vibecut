"""Plot vocal-stem and crowd-mic envelopes around Sweet Caroline's crowd-answer windows, with the bar/beat grid."""
import json, sys
import numpy as np, soundfile as sf, librosa
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = "$VIBECUT_SHOW_ROOT"
sm = json.load(open(f"{R}/metadata/song_map/09.json", encoding="utf-8"))
bars = np.array(sm["bars"])
voc, sr = sf.read(f"{R}/_derived/scratch/stems/09/vocals.flac"); voc = voc.mean(1) if voc.ndim > 1 else voc
oth, _ = sf.read(f"{R}/_derived/scratch/stems/09/other.flac"); oth = oth.mean(1) if oth.ndim > 1 else oth
g2, sr2 = sf.read(f"{R}/_derived/std/09-GoPro2.wav"); g2 = g2.mean(1)
hop = 0.02


def env(x, sr):
    h = int(sr * hop)
    n = len(x) // h
    return np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1) + 1e-12)


def db(x):
    return 20 * np.log10(x + 1e-9)


E = {"vocal stem": db(env(voc, sr)), "other stem (horns/keys)": db(env(oth, sr)), "GoPro2 (in the crowd)": db(env(g2, sr2))}
wins = [tuple(map(float, w.split(":"))) for w in sys.argv[2:]]
fig, axs = plt.subplots(len(wins), 1, figsize=(18, 3.2 * len(wins)))
for ax, (a, b) in zip(np.atleast_1d(axs), wins):
    for (k, v), c in zip(E.items(), ("C0", "C1", "C2")):
        i0, i1 = int(a / hop), int(b / hop)
        tt = np.arange(i0, i1) * hop
        vv = v[i0:i1]
        ax.plot(tt, (vv - vv.max()), c, label=k, lw=1)
    for x in bars[(bars >= a) & (bars <= b)]:
        ax.axvline(x, color="k", lw=1.2)
    for x0, x1 in zip(bars, bars[1:]):
        for q in range(1, 4):
            y = x0 + (x1 - x0) * q / 4
            if a <= y <= b:
                ax.axvline(y, color="gray", lw=0.5, ls="--")
    ax.set_xlim(a, b); ax.set_ylim(-40, 2)
    ax.set_xticks(np.arange(np.ceil(a * 2) / 2, b, 0.5))
    ax.grid(axis="x", lw=0.2)
axs.flat[0].legend(loc="lower left") if hasattr(axs, "flat") else axs.legend()
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=60)
