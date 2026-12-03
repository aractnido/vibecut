import numpy as np, soundfile as sf, librosa
y, sr = sf.read(r'$VIBECUT_SHOW_ROOT\_derived\scratch\stems\04\vocals_roformer.flac')
if y.ndim > 1: y = y.mean(1)
y = librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=22050); sr = 22050
hop = 441  # 20 ms
C = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)
E = librosa.feature.rms(y=y, hop_length=hop)[0]
F = np.vstack([C * np.sqrt(E / E.max())[None], ])
def seg(a, b): return F[:, int(a/0.02):int(b/0.02)]
def find(ref_a, ref_b, s_a, s_b, label):
    R = seg(ref_a, ref_b); R = (R - R.mean()) / (R.std()+1e-9)
    best = []
    for st in np.arange(s_a, s_b, 0.02):
        S = seg(st, st + ref_b - ref_a); S = (S - S.mean()) / (S.std()+1e-9)
        if S.shape != R.shape: continue
        best.append(((R*S).mean(), st))
    best.sort(reverse=True)
    print(label, 'ref', ref_a, '->', [(round(c,3), round(s,2)) for c, s in best[:1]], 'offset', round(best[0][1]-ref_a,2))
# chorus 2 "no time to search [...]" line 118.3-122.2 (whisper 118.56-121.66)
find(118.3, 122.3, 144.0, 152.0, 'ch2 line1 in ch3')
find(58.8, 62.8, 144.0, 152.0, 'ch1 line1 in ch3')
find(58.8, 62.8, 115.0, 122.0, 'ch1 line1 in ch2')
find(123.6, 126.4, 149.0, 156.0, 'ch2 cause-you-know in ch3')
find(64.5, 67.3, 120.0, 127.0, 'ch1 cause-you-know in ch2')
find(64.5, 67.3, 149.0, 156.0, 'ch1 cause-you-know in ch3')
find(20.5, 22.4, 77.0, 82.0, 'v1 line1 in v2')
