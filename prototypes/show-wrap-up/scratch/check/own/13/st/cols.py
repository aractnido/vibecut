import json, numpy as np, cv2
from scipy.signal import find_peaks
R = r"$VIBECUT_SHOW_ROOT"; J = json.load(open(R + r"\metadata\planes\13.json", encoding="utf-8")); PL = {p["name"]: p for p in J["planes"]}
for cam, name in (("gopro1", "curtain_gopro1_fit"), ("gopro2", "curtain_gopro2"), ("nikon", "curtain_nikon")):
    Q = np.float32(PL[name]["quad"]); mx = cv2.imread(f"fit_curtain_{cam}_max.png"); H, W = mx.shape[:2]
    Hm = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), Q)
    us = np.linspace(-0.6, 1.6, 2200); vis = mx.copy()
    for v in (1.3, 2.2, 3.2):
        p = cv2.perspectiveTransform(np.float32(np.stack([us, np.full_like(us, v)], 1))[None], Hm)[0]
        ok = (p[:, 0] >= 0) & (p[:, 0] < W - 1) & (p[:, 1] >= 0) & (p[:, 1] < H - 1); val = np.zeros(len(us))
        hsv = cv2.cvtColor(mx, cv2.COLOR_BGR2HSV).astype(np.float32)
        val[ok] = hsv[p[ok, 1].astype(int), p[ok, 0].astype(int), 2]; s = np.convolve(val, np.ones(15) / 15, "same")
        pk, pr = find_peaks(s, prominence=18, width=6)
        print(cam, "v", v, "peaks u:", [(round(float(us[i]), 3), int(s[i]), [int(x) for x in p[i]]) for i in pk])
        for i in pk: cv2.circle(vis, tuple(int(x) for x in p[i]), max(6, W // 300), (0, 255, 0), -1)
    x0, x1 = int(max(0, Q[:, 0].min() - 0.5 * np.ptp(Q[:, 0]))), int(min(W, Q[:, 0].max() + 0.5 * np.ptp(Q[:, 0])))
    c = vis[int(max(0, Q[:, 1].min() - 300 * W / 3342)):int(Q[:, 1].max() + 900 * W / 3342), x0:x1]; cv2.imwrite(f"cols_{cam}.jpg", cv2.resize(c, (1500, int(c.shape[0] * 1500 / c.shape[1]))))
