import subprocess, numpy as np, json
import librosa
y, sr = librosa.load(r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\15\vocals.flac", sr=22050, mono=True)
hop = 220
rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=hop)[0]; db = 20*np.log10(rms+1e-9); ref = np.percentile(db,95)
on = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
f0, vf, vp = librosa.pyin(y, fmin=80, fmax=900, sr=sr, frame_length=2048, hop_length=hop*2)
L = json.load(open("resolved.json"))
marks = sorted((st, w) for l in L for w, st, k in l["words"])
def show(a, b):
    print(f"--- {a}-{b}  (dB rel p95 per 0.1s | onset peaks | f0 midi)")
    for t in np.arange(a, b, 0.1):
        i = int(t*sr/hop); j = int((t+0.1)*sr/hop)
        d = db[i:j].max() - ref; o = on[i:j].max()
        k = int(t*sr/(hop*2)); ff = f0[k:k+5]; ff = ff[~np.isnan(ff)]
        midi = f"{librosa.hz_to_midi(np.median(ff)):.1f}" if len(ff) >= 3 else "  - "
        bar = "#" * max(0, int((d + 40) / 2))
        mk = " ".join(w for st, w in marks if t <= st < t + 0.1)
        print(f"{t:7.1f} {d:6.1f} {o:5.1f} {midi:>5} {bar:22} {'<<SHOW ' + mk if mk else ''}")
import sys
for s in sys.argv[1:]:
    a, b = map(float, s.split("-")); show(a, b)
