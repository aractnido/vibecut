import subprocess, numpy as np, torch
SR = 22050
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\12\vocals.flac", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
x = torch.from_numpy(np.frombuffer(pcm, np.float32).copy()).cuda()
hop = 220  # 10 ms
S = torch.stft(x, 1024, hop, window=torch.hann_window(1024, device="cuda"), return_complex=True).abs()
f = torch.fft.rfftfreq(1024, 1 / SR).cuda()
S = S[(f > 150) & (f < 5000)]
L = torch.log1p(S * 10)
flux = torch.clamp(L[:, 1:] - L[:, :-1], min=0).sum(0)
rms = S.pow(2).mean(0).sqrt()
flux = flux.cpu().numpy(); rms = rms.cpu().numpy()
rms_db = 20 * np.log10(rms + 1e-6); rms_db -= np.percentile(rms_db, 95)
np.savez("onsets.npz", flux=flux, rms_db=rms_db)
def show(t, w=0.4):
    i0, i1 = int((t - w) * 100), int((t + w) * 100)
    fl = flux[i0:i1]; fl = fl / (fl.max() + 1e-6)
    pk = [(i0 + j) / 100 for j in range(1, len(fl) - 1) if fl[j] > 0.35 and fl[j] >= fl[j - 1] and fl[j] >= fl[j + 1]]
    print(f"{t:7.2f}  peaks {[round(p,2) for p in pk]}  rms_db@t {rms_db[int(t*100)]:.0f}")
import sys
for t in [121.82, 122.30, 122.50, 124.80, 125.14, 125.82, 127.80, 128.10, 128.30, 128.90, 129.50, 129.98, 130.18, 133.02, 137.78, 137.98,
          139.80, 140.14, 140.34, 140.70, 140.82, 144.82, 148.60, 152.80, 153.28, 153.40, 154.51, 204.36, 206.54, 207.73, 210.29, 214.15, 215.35, 217.62, 217.78,
          221.967, 222.32, 222.52, 224.48, 225.50, 226.10, 226.60, 229.10, 229.58, 229.78, 233.38, 237.72, 237.92, 239.68, 240.70, 244.82, 247.42, 252.567, 252.97, 253.11, 253.50]:
    show(t)
