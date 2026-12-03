"""Arrival-time structure between mic pairs (the venue, from the aligned std WAVs of one song).
For each pair and band: GCC-PHAT on 2 s windows (hop 1 s) where both mics cover, averaged over the song; peaks within
+-40 ms. Lag > 0 = the sound reaches mic B LATER than mic A (after the global alignment, so only the DIFFERENCES between
peaks/bands are geometry; 1 ms ~ 0.343 m). CPU process pool (numpy FFT), CPU_WORKERS processes.
Usage: arrivals.py NN      Out: _derived\\check\\arrivals-NN.png + .json"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, find_peaks, windows

ROOT = r"$VIBECUT_SHOW_ROOT"
STD = os.path.join(ROOT, "_derived", "std")
SR = 48000
BANDS = {"bass 40-200 Hz": (40, 200), "low-mid 200-1k": (200, 1000), "mid 1k-4k": (1000, 4000), "high 4k-10k": (4000, 10000)}
PAIRS = [("anchor", "GoPro2"), ("anchor", "Nikon"), ("GoPro2", "Nikon"), ("Phone1", "anchor"), ("Phone1", "Nikon")]
NAME = {"anchor": "GoPro1"}
MAXLAG = int(0.040 * SR)
WIN, HOP = 2 * SR, SR
WORKERS = 56


def load(num, k):
    sr, x = wavfile.read(os.path.join(STD, f"{num}-{k}.wav"))
    return x.mean(1) if x.ndim == 2 else x


def gcc_avg(args):
    a, b, lo, hi = args
    sos = butter(4, [lo, hi], "bandpass", fs=SR, output="sos")
    a, b = sosfiltfilt(sos, a), sosfiltfilt(sos, b)
    tw = windows.tukey(WIN, 0.2)
    acc, n = np.zeros(2 * MAXLAG + 1), 0
    for s in range(0, len(a) - WIN, HOP):
        x, y = a[s:s + WIN], b[s:s + WIN]
        if np.abs(x).max() < 1e-4 or np.abs(y).max() < 1e-4:       # one mic not recording here
            continue
        X, Y = np.fft.rfft(x * tw, 2 * WIN), np.fft.rfft(y * tw, 2 * WIN)
        P = Y * np.conj(X)
        P /= np.abs(P) + 1e-12
        c = np.fft.irfft(P, 2 * WIN)
        acc += np.concatenate([c[-MAXLAG:], c[:MAXLAG + 1]])
        n += 1
    return acc / max(n, 1), n


def main():
    num = sys.argv[1] if len(sys.argv) > 1 else "15"
    have = {k for k in ("anchor", "GoPro2", "Nikon", "Phone1") if os.path.exists(os.path.join(STD, f"{num}-{k}.wav"))}
    pairs = [p for p in PAIRS if p[0] in have and p[1] in have]
    data = {k: load(num, k) for k in have}
    jobs = [(data[a], data[b], lo, hi) for a, b in pairs for lo, hi in BANDS.values()]
    with ProcessPoolExecutor(min(WORKERS, len(jobs))) as pool:
        res = list(pool.map(gcc_avg, jobs))
    lags = (np.arange(-MAXLAG, MAXLAG + 1)) / SR * 1000
    out, i = {}, 0
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(pairs), 1, figsize=(13, 3.0 * len(pairs)), sharex=True)
    for ax, (a, b) in zip(np.atleast_1d(axes), pairs):
        key = f"{NAME.get(a, a)} -> {NAME.get(b, b)}"
        out[key] = {}
        for (band, _), col in zip(BANDS.items(), ["#c0392b", "#e67e22", "#2e86c1", "#16a085"]):
            c, n = res[i]
            i += 1
            c = c / (np.abs(c).max() + 1e-12)
            pk, pr = find_peaks(c, height=0.25, distance=int(0.0015 * SR))
            top = sorted(zip(pr["peak_heights"], lags[pk]), reverse=True)[:4]
            out[key][band] = {"windows": n, "peaks_ms": [round(float(l), 2) for h, l in top],
                              "heights": [round(float(h), 2) for h, l in top]}
            ax.plot(lags, c, color=col, lw=1.2, label=f"{band}: " + ", ".join(f"{l:+.1f}" for h, l in top) + " ms")
        ax.axvline(0, color="#888", lw=0.6)
        ax.set_title(f"{key}   (lag > 0: sound reaches {NAME.get(b, b)} later)", fontsize=11, loc="left")
        ax.legend(fontsize=8.5, loc="upper right")
        ax.set_ylim(-0.3, 1.05)
    np.atleast_1d(axes)[-1].set_xlabel("lag (ms)   1 ms = 0.34 m")
    fig.suptitle(f"the venue, song {num}: arrival-time structure between mics (GCC-PHAT, averaged over the song)", fontsize=13)
    fig.tight_layout()
    png = os.path.join(ROOT, "_derived", "check", f"arrivals-{num}.png")
    fig.savefig(png, dpi=110)
    json.dump(out, open(png.replace(".png", ".json"), "w"), indent=1)
    for k, v in out.items():
        print(k)
        for band, r in v.items():
            print(f"   {band:16s} peaks {r['peaks_ms']} (heights {r['heights']}, {r['windows']} windows)")
    print("plot:", png)


if __name__ == "__main__":
    main()
