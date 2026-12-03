import numpy as np, json, sys, librosa, warnings
warnings.filterwarnings("ignore")
y, sr = librosa.load(r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\15\vocals.flac", sr=22050, mono=True)
hop = 220
rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=hop)[0]; db = 20*np.log10(rms+1e-9); ref = np.percentile(db,95)
on = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
f0, vf, vp = librosa.pyin(y, fmin=80, fmax=1000, sr=sr, frame_length=2048, hop_length=hop*2)
np.savez("feat.npz", db=db-ref, on=on, f0=f0)
