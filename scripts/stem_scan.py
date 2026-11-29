"""A spectral timeline of one stem over a range, to find a musician's moment by ear-like numbers: level, spectral centroid,
flatness (noise-like scrapes / slides), high band (3-9 kHz) share, every --hop seconds; plus, optionally, beats from the
dynamics map. Used to find a guitarist's bright, noisy pick moment (centroid and high band up, flatness up, for ~2 s) and
when a riff comes back after a dip (level). GPU STFT.
Note: separating kick from toms/flams/bass bleed on a drum stem is NOT reliable this way (a double-kick hunt failed even
after re-separating with htdemucs_ft); ask the user to point at the moment instead.
Usage: python stem_scan.py stem.flac t0 t1 [--hop 0.1] [--dynamics dynamics.json]"""
import argparse, json
import numpy as np, soundfile as sf, torch
ap = argparse.ArgumentParser()
ap.add_argument("stem"); ap.add_argument("t0", type=float); ap.add_argument("t1", type=float)
ap.add_argument("--hop", type=float, default=0.1); ap.add_argument("--dynamics")
a = ap.parse_args()
x, sr = sf.read(a.stem); x = x.mean(1) if x.ndim > 1 else x
ref = np.percentile(20 * np.log10(np.abs(x[::max(1, sr // 100)]) + 1e-9), 99)
y = torch.tensor(x[int(a.t0 * sr):int(a.t1 * sr)], dtype=torch.float32, device="cuda"); n = 2048; h = int(a.hop * sr / 2)
S = torch.stft(y, n, h, window=torch.hann_window(n, device="cuda"), return_complex=True).abs() ** 2
f = torch.fft.rfftfreq(n, 1 / sr).cuda(); Pw = S.sum(0)
db = 10 * torch.log10(Pw + 1e-12); db = db - db.max()
cen = (S * f[:, None]).sum(0) / (Pw + 1e-12); b = (f > 300) & (f < 10000)
flat = torch.exp(torch.log(S[b] + 1e-12).mean(0)) / (S[b].mean(0) + 1e-12)
hi = 10 * torch.log10(S[(f > 3000) & (f < 9000)].sum(0) / (Pw + 1e-12) + 1e-12)
B = [round(t, 2) for t in json.load(open(a.dynamics, encoding="utf-8"))["beats"] if a.t0 <= t <= a.t1] if a.dynamics else []
if B: print("beats:", B)
for i in range(0, db.numel(), 2):
    t = a.t0 + i * h / sr
    print("%7.2f %2d:%05.2f  level %6.1f  centroid %5.0f  flat %.3f  high %6.1f" % (t, int(t // 60), t % 60, db[i], cen[i], flat[i], hi[i]))
