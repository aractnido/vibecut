import sys, subprocess, glob, numpy as np, soundfile as sf, os
A = r"$VIBECUT_ARCHIVE\Audio"
song, f, st = sys.argv[1], sys.argv[2], float(sys.argv[3])
SR = 8000
def wav(src):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, np.float32).astype(float); return x - x.mean()
s = wav(glob.glob(os.path.join(A, f"{song}-*.flac"))[0]); c = wav(f)
W = 4 * SR; R = int(1.5 * SR)
for k in range(0, len(c) - W, 2 * SR):
    seg = c[k:k + W]; t_song = st + k / SR; i0 = int(t_song * SR) - R
    if i0 < 0: continue
    ref = s[i0:i0 + W + 2 * R]
    n = 1 << int(np.ceil(np.log2(len(ref) + W)))
    X = np.fft.rfft(ref, n) * np.conj(np.fft.rfft(seg, n)); X /= np.abs(X) + 1e-9; r = np.fft.irfft(X, n)[:2 * R + 1]
    j = int(np.argmax(r)); pk = r[j] / (np.sort(r)[-20:-1].mean() + 1e-9)
    print(f"clip {k/SR:5.1f}s song {t_song:7.2f}: lag {(j - R)/SR:+.3f} s  peak/side {pk:.1f}")
