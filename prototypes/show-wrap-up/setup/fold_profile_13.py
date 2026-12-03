"""Song 13, Nikon: the back curtain's pleats as a height profile z(x) along the light string's canvas, so the painted letters can bend
with the cloth (outside review 12-02: "curtain-fold geometric displacement ... instead of sitting on a flat plane").
The song-long median picture (no smoke, no people) is sampled into canvas space through the Nikon's plane; over the rows where the
letters sit, each canvas column's brightness is averaged (a pleat's ridge catches the light, its trough does not); light blur across
minus a wide blur across = the pleats alone; normalised to -1..1. Also its slope. Out: setup/layers/assets_13/fold_profile_nikon.npy
(2 x CW: z, dz/dx, both -1..1) + a check picture. Usage: <gpu python> setup/fold_profile_13.py"""
import importlib.util
import numpy as np, cv2
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/own/13/"
sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); L = m.Layer("13")
CW, CH = m.CW, m.CH; med = cv2.imread(O + "st/fit_curtain_nikon_med.png"); Hc = L.Hc["Nikon"]
gx, gy = np.meshgrid(np.arange(CW, dtype=np.float64) + 0.5, np.arange(CH, dtype=np.float64) + 0.5); q = Hc @ np.stack([gx.ravel(), gy.ravel(), np.ones(CW * CH)])
can = cv2.remap(med, (q[0] / q[2]).reshape(CH, CW).astype(np.float32), (q[1] / q[2]).reshape(CH, CW).astype(np.float32), cv2.INTER_LINEAR)      # the curtain as the canvas sees it
lum = cv2.cvtColor(can, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; band = lum[430:820]                                                    # the rows of the letters
prof = np.median(band, 0); g = lambda x, s: cv2.GaussianBlur(x.reshape(1, -1), (0, 0), s).ravel()
# pleat-sized detail only (a band of 4..22 px), on the LOG of the brightness and normalised by the local swing: the lit columns and the sign are
# many times brighter than a pleat and flattened everything else in the first version
lp = np.log(prof + 0.02); z = g(lp, 4.0) - g(lp, 22.0); z = z / (1.8 * np.sqrt(g(z * z, 70.0)) + 0.01); z = np.clip(z, -1, 1)
z[prof > np.percentile(prof, 96)] *= 0.3                                        # the sign and the hottest stripes: little displacement there
z = g(z, 7.0); z = np.clip(z / (np.percentile(np.abs(z), 97) + 1e-6), -1, 1)       # rounded pleats: the sharp-peaked profile tore the letters' edges into steps
dz = np.gradient(z); dz = np.clip(dz / (np.percentile(np.abs(dz), 97) + 1e-6), -1, 1)
np.save(R + "/setup/layers/assets_13/fold_profile_nikon.npy", np.stack([z, dz]).astype(np.float32))
vis = cv2.convertScaleAbs(can[380:860], alpha=2.2, beta=10)
for x in range(1, CW):
    cv2.line(vis, (x - 1, int(240 - 110 * z[x - 1])), (x, int(240 - 110 * z[x])), (0, 255, 255), 2)
cv2.imwrite(O + "fold_profile_check.jpg", cv2.resize(vis, (2760, 240)), [cv2.IMWRITE_JPEG_QUALITY, 88])
pk = np.sum((z[1:-1] > z[:-2]) & (z[1:-1] > z[2:]) & (z[1:-1] > 0.25)); print("ok: pleat ridges found along the string:", int(pk), "| mean spacing canvas px", round(CW / max(pk, 1)))
