"""Song 13: the curtain's pleats as a profile along the light string's canvas, for EACH camera, read from that camera's song-long median
picture through its LETTERS plane (metadata/planes/13.json string13_<cam>_letters). The painted words bend with the cloth (setup/layers/
layer_13.py). Out: setup/layers/assets_13/fold_letters_<cam>.npy (2 x CW: height z, slope dz/dx, both -1..1).
Usage: <gpu python> setup/fold_profiles_13.py"""
import json
import numpy as np, cv2
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/own/13/"; PXL, PADX, PADY, SH = 702.5012, 300, 220, 480; CW, CH = int(PADX * 2 + 7 * PXL), SH + 2 * PADY
Sp = np.array([[1 / PXL, 0, -PADX / PXL], [0, 1 / SH, -PADY / SH], [0, 0, 1.0]]); P = {p["name"]: p for p in json.load(open(R + "/metadata/planes/13.json", encoding="utf-8"))["planes"]}
g = lambda x, s: cv2.GaussianBlur(x.reshape(1, -1), (0, 0), s).ravel()
for cam in ("nikon", "gopro1", "gopro2"):
    med = cv2.imread(O + f"st/fit_curtain_{cam}_med.png"); Hc = np.float64(P[f"string13_{cam}_letters"]["H"]) @ Sp          # the median pictures are in the planes' own pixel space
    gx, gy = np.meshgrid(np.arange(CW) + 0.5, np.arange(CH) + 0.5); q = Hc @ np.stack([gx.ravel(), gy.ravel(), np.ones(CW * CH)])
    can = cv2.remap(med, (q[0] / q[2]).reshape(CH, CW).astype(np.float32), (q[1] / q[2]).reshape(CH, CW).astype(np.float32), cv2.INTER_LINEAR)
    pr = np.median(cv2.cvtColor(can, cv2.COLOR_BGR2GRAY).astype(np.float32)[430:820] / 255, 0)
    lp = np.log(pr + 0.02); z = g(lp, 4.0) - g(lp, 22.0); z = np.clip(z / (1.8 * np.sqrt(g(z * z, 70.0)) + 0.01), -1, 1); z[pr > np.percentile(pr, 96)] *= 0.3
    z = g(z, 7.0); z = np.clip(z / (np.percentile(np.abs(z), 97) + 1e-6), -1, 1); dz = np.gradient(z); dz = np.clip(dz / (np.percentile(np.abs(dz), 97) + 1e-6), -1, 1)
    np.save(R + f"/setup/layers/assets_13/fold_letters_{cam}.npy", np.stack([z, dz]).astype(np.float32)); print(cam, "ok", z.shape)
