"""Audio sync check of a phone clip vs the song file: GPU FFT cross-correlation (onset envelope), whole clip and each half.
Usage: xsync.py SONG CLIPFILE"""
import sys, subprocess, numpy as np, torch, json
R = r"$VIBECUT_SHOW_ROOT"; n, clip = sys.argv[1], sys.argv[2]
cams = json.load(open(R + rf"\_derived\overnight\cams_{n}.json", encoding="utf-8"))
SR = 8000
def pcm(p):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return torch.from_numpy(np.frombuffer(b, np.float32).copy()).cuda()
def env(x):
    hop = 80; f = torch.stft(x, 512, hop, window=torch.hann_window(512, device="cuda"), return_complex=True).abs()
    f = torch.log1p(100 * f); d = (f[:, 1:] - f[:, :-1]).clamp(min=0).sum(0)
    d = d - d.mean(); return d / (d.std() + 1e-9)          # 100 Hz
s = env(pcm(cams["audio"])); c = env(pcm(clip))
def best(cc):
    L = len(s) + len(cc); F = torch.fft.rfft(s, L) * torch.conj(torch.fft.rfft(cc, L)); r = torch.fft.irfft(F, L)
    r = torch.cat([r[-len(cc):], r[:len(s)]]); lag = int(r.argmax()) - len(cc)
    top = r.max().item() / len(cc); srt = torch.sort(r, descending=True).values
    return lag / 100.0, top, (srt[0] / srt[50]).item()
h = len(c) // 2
for nm, cc, sh in [("whole", c, 0), ("first half", c[:h], 0), ("second half", c[h:], h / 100)]:
    t, sc, pk = best(cc); print(f"{nm:12s} clip start = song {t - sh:+.3f} s  score {sc:.3f}  peak/50th {pk:.2f}")
