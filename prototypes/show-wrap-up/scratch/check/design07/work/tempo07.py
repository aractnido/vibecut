# quick GPU tempo estimate from the drum stem (preview only; the real bars grid comes from song_map)
import soundfile as sf, numpy as np, torch
a, sr = sf.read(r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\07\drums.flac", dtype="float32")
if a.ndim > 1: a = a.mean(1)
x = torch.from_numpy(a).cuda()
hop = 441 if sr == 44100 else sr // 100
S = torch.stft(x, 2048, hop, window=torch.hann_window(2048, device="cuda"), return_complex=True).abs()
L = torch.log1p(100 * S)
on = torch.clamp(L[:, 1:] - L[:, :-1], min=0).sum(0)
on = on - on.mean()
fps = sr / hop
for (t0, t1) in [(20, 90), (90, 140), (170, 230)]:
    seg = on[int(t0 * fps):int(t1 * fps)]
    ac = torch.fft.irfft(torch.abs(torch.fft.rfft(seg, n=2 * len(seg))) ** 2)[:len(seg)].cpu().numpy()
    lags = np.arange(len(ac)) / fps
    m = (lags > 60 / 220) & (lags < 60 / 70)
    i = np.argmax(ac * m)
    print(t0, t1, "beat", round(lags[i], 4), "bpm", round(60 / lags[i], 1))
# phase: best beat offset for 70-90 s
