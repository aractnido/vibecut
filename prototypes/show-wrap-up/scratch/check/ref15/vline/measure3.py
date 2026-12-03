import numpy as np, os
D = os.path.dirname(os.path.abspath(__file__))
e = np.load(os.path.join(D, "edge.npz")); rows = e["rows"].astype(np.float32)   # [N, H, 12]
N, H, _ = rows.shape
# vertical structure: per 16 row bands, peak column and peak/col-11 ratio (median over frames)
b = rows.reshape(N, H // 16, 16, 12).mean(2)                                      # [N, 67, 12]
ok = b[..., 11] > 0.06
pk = b[..., :8].argmax(-1).astype(float); amp = b[..., :8].max(-1) / np.maximum(b[..., 11], 1e-3)
pk[~ok] = np.nan; amp[~ok] = np.nan
np.set_printoptions(precision=2, suppress=True, linewidth=220)
print("peak col by row band (top->bottom, every 4th band):", np.nanmedian(pk, 0)[::4])
print("amp by row band:", np.nanmedian(amp, 0)[::4])
# temporal: per frame peak col & amp over whole height
f = rows.mean(1); okf = f[:, 11] > 0.06
print("per-frame peak col distribution:", np.bincount(f[okf, :8].argmax(1), minlength=8))
a = f[okf, :8].max(1) / f[okf, 11]
print("per-frame amp p10/50/90:", np.percentile(a, [10, 50, 90]))
# frame-to-frame change of amp (flicker) vs picture change
da = np.abs(np.diff(a)); print("frame-to-frame |d amp| median", np.median(da))
# row-to-row horizontal jitter: correlation-shift of each row's 12-col profile vs frame mean (sub-pixel via centroid)
w = np.clip(rows[..., :9] - rows[..., 9:10], 0, None); cen = (w * np.arange(9)).sum(-1) / np.maximum(w.sum(-1), 1e-4)
valid = rows[..., 11] > 0.08
c = np.where(valid, cen, np.nan)
print("centroid median", np.nanmedian(c), " row-to-row std within frame (median over frames)", np.nanmedian(np.nanstd(c, 1)))
