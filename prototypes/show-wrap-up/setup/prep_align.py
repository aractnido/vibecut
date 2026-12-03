"""Inputs for lyrics_align_show.py from the L2 vocal stems: _derived\\scratch\\fa\\NN.wav (16 kHz mono) and
metadata\\song_map\\NN.json {"vocal_intervals": [[s, e], ...]} (seconds where the vocal stem is clearly active:
RMS per 0.25 s above the song's 35th percentile + 6 dB, gaps < 0.8 s bridged, pieces < 0.6 s dropped)."""
import json, os
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = r"$VIBECUT_SHOW_ROOT"
ST = os.path.join(ROOT, "_derived", "scratch", "lyrics")
FA = os.path.join(ROOT, "_derived", "scratch", "fa")
SM = os.path.join(ROOT, "metadata", "song_map")
os.makedirs(FA, exist_ok=True)
os.makedirs(SM, exist_ok=True)
for num in sorted(os.listdir(ST)):
    v, sr = sf.read(os.path.join(ST, num, "vocals.wav"), dtype="float32")
    m = v.mean(1) if v.ndim == 2 else v
    sf.write(os.path.join(FA, num + ".wav"), resample_poly(m, 16000, sr).astype(np.float32), 16000, subtype="FLOAT")
    hop = int(0.25 * sr)
    n = len(m) // hop
    rms = 20 * np.log10(np.sqrt(np.mean(m[:n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9)
    on = rms > np.percentile(rms, 35) + 6
    iv, start = [], None
    for i, o in enumerate(np.append(on, False)):
        if o and start is None:
            start = i
        elif not o and start is not None:
            iv.append([start * 0.25, i * 0.25]); start = None
    merged = []
    for a, b in iv:
        if merged and a - merged[-1][1] < 0.8:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    merged = [[round(a, 2), round(b, 2)] for a, b in merged if b - a >= 0.6]
    json.dump({"song": num, "vocal_intervals": merged, "source": "L2 vocal stem RMS (prep_align.py)"},
              open(os.path.join(SM, num + ".json"), "w"), indent=1)
    print(num, f"{sum(b - a for a, b in merged):6.1f}s sung in {len(merged)} stretches")
