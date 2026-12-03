"""Where on the stage-front plane is each HERE I AM least hidden by the audience and least over the band?"""
import sys, numpy as np, cv2
sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\setup\layers")
import layer_12 as L12, stage_text as STX
Lr = L12.Layer("12")
z = np.load(L12.SEG); fi, box = z["frame_idx"], z["box"]
spr = Lr.hsp; a = spr["t"][3].cpu().numpy(); sw, sh = spr["w"], spr["h"]
S8 = np.diag([1 / 8, 1 / 8, 1])
def masks(k):
    idx = np.nonzero(fi == k)[0]
    if not len(idx): return np.zeros((270, 480)), np.zeros((270, 480))
    m = np.unpackbits(z["mask"][idx], axis=1)[:, :480 * 270].reshape(-1, 270, 480).astype(np.float32)
    aud = box[idx, 3] > 1000
    A = m[aud].max(0) if aud.any() else np.zeros((270, 480)); B = m[~aud].max(0) if (~aud).any() else np.zeros((270, 480))
    return A, B
for h in Lr.here:
    ts = np.arange(h["t0"], h["t1"], 0.1)
    fr = []
    for t in ts:
        i = Lr.cut.index(t); S = Lr.cut.S(i, t)
        if S is None: continue
        k = int(round((t - Lr.cut.off[i]) * 30)); fr.append((S, masks(k)))
    res = []
    for X in range(1900, 3101, 60):
        for Y in range(1300, 1681, 20):
            q = STX.plane_quad(Lr.cam, X, Y, L12.PLANE_W, sh / sw); Hs = STX.sprite_homography(q, sw, sh)
            M = cv2.warpPerspective(a, S8 @ Hs, (480, 270)); tot = M.sum() + 1e-6
            ok = True; occ = band = 0
            for S, (A, B) in fr:
                c = S @ Hs @ np.float64([[0, sw, sw, 0], [0, 0, sh, sh], [1, 1, 1, 1]]); xs, ys = c[0] / c[2], c[1] / c[2]
                if xs.min() < 20 or xs.max() > 2540 or ys.min() < 20 or ys.max() > 1425: ok = False; break
                occ += (M * A).sum() / tot; band += (M * B).sum() / tot
            if not ok or not fr: continue
            occ /= len(fr); band /= len(fr)
            cost = 3 * occ + band + 0.3 * (abs(X - 2440) / 1000 + abs(Y - 1560) / 500)
            res.append((cost, X, Y, occ, band))
    res.sort()
    d = [r for r in res if r[1] == 2440 - 2440 % 60 + 0 or False]
    print(f"{h['t0']:7.2f} shot {Lr.cut.index(h['t0'] + 0.2):2d} best " + "  ".join(f"({X},{Y}) occ {o:.2f} band {b:.2f}" for c, X, Y, o, b in res[:3]),
          " | default", next((f"occ {o:.2f} band {b:.2f}" for c, X, Y, o, b in res if X == 2440 - 40 and Y == 1560), "n/a"), flush=True)
