"""Song 13: does the Nikon correction carry to the GoPros? For each camera: the back wall's horizontal vanishing point MEASURED from the long
straight edges of its song-long median picture (LSD, RANSAC, least squares), against the vanishing point of (a) its saved truss-lights plane
and (b) that plane with the Nikon correction carried over, T = inv(H_nikon_computed) . H_nikon_saved (a re-spacing of the light numbers).
If (b) lands on the measured point and (a) does not, the fixtures are unevenly spaced and T belongs to every camera.
Usage: <gpu python> setup/curtain_planes_13/vp_check.py"""
import json, itertools
import numpy as np, cv2
from scipy.optimize import least_squares
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/own/13/"; P = {p["name"]: p for p in json.load(open(R + "/metadata/planes/13.json", encoding="utf-8"))["planes"]}
T = np.linalg.inv(np.float64(P["truss_lights_nikon_computed"]["H"])) @ np.float64(P["truss_lights_nikon"]["H"])
vpx = lambda Hm: (Hm[:2, 0] / Hm[2, 0])
for cam in ("nikon", "gopro2", "gopro1"):
    im = cv2.imread(O + f"st/fit_curtain_{cam}_med.png"); Hh, Ww = im.shape[:2]; g = cv2.createCLAHE(3.0, (8, 8)).apply(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
    S = cv2.createLineSegmentDetector(cv2.LSD_REFINE_ADV).detect(g)[0].reshape(-1, 4); d = S[:, 2:4] - S[:, :2]; ln = np.linalg.norm(d, axis=1); k = (ln > Ww * 0.03) & (np.abs(d[:, 1]) < 0.6 * np.abs(d[:, 0]))
    S, ln = S[k], ln[k]; d = d[k] / ln[:, None]; mid = (S[:, :2] + S[:, 2:4]) / 2
    Hg = np.float64(P["truss_lights_" + cam + ("_computed" if cam == "nikon" else "")]["H"]); a, b = vpx(Hg), vpx(Hg @ T)
    ang = lambda vp: np.degrees(np.arcsin(np.clip(np.abs(d[:, 0] * (vp[1] - mid[:, 1]) - d[:, 1] * (vp[0] - mid[:, 0])) / np.linalg.norm(vp - mid, axis=1), 0, 1)))
    side = np.sign(a[0] - Ww / 2); best = (0, None)                   # the wall's point lies on the same side as the plane's
    for i, j in itertools.combinations(range(len(S)), 2):
        A = np.array([[-d[i, 1], d[i, 0]], [-d[j, 1], d[j, 0]]])
        if abs(np.linalg.det(A)) < 1e-4: continue
        vp = np.linalg.solve(A, [A[0] @ mid[i], A[1] @ mid[j]])
        if (vp[0] - Ww / 2) * side < Ww * 0.3 or abs(vp[0]) > 60 * Ww: continue
        sc = ln[ang(vp) < 0.5].sum()
        if sc > best[0]: best = (sc, vp)
    vp = best[1]
    for _ in range(5):
        kk = ang(vp) < 0.5; vp = least_squares(lambda v: (d[kk, 0] * (v[1] - mid[kk, 1]) - d[kk, 1] * (v[0] - mid[kk, 0])) / np.linalg.norm(v - mid[kk], axis=1) * np.sqrt(ln[kk]), vp).x
    kk = ang(vp) < 0.5; c = np.array([Ww / 2, Hh / 2]); dirang = lambda v: np.degrees(np.arctan2(v[1] - c[1], v[0] - c[0]))
    # compare as the direction of the wall's horizontals at the plane's own middle (a far vanishing point is only meaningful as a direction)
    m = (Hg @ [3.5, 0.5, 1.0]); m = m[:2] / m[2]; sl = lambda v: np.degrees(np.arctan((v[1] - m[1]) / (v[0] - m[0])))
    conv = lambda v: Ww / abs(v[0] - m[0])                            # convergence: frame widths per distance to the point (0 = parallel)
    print(f"{cam:7s} {Ww}x{Hh} | measured {np.round(vp).tolist()} from {int(kk.sum())} edges of {len(S)} | saved plane {np.round(a).tolist()} | with the Nikon correction {np.round(b).tolist()}")
    print(f"         convergence (frame widths / distance): measured {conv(vp):.3f}  saved {conv(a):.3f}  corrected {conv(b):.3f} | slope at the plane's middle, deg: measured {sl(vp):.2f}  saved {sl(a):.2f}  corrected {sl(b):.2f}")
    vis = im.copy()
    for s in S[kk]:
        cv2.line(vis, (int(s[0]), int(s[1])), (int(s[2]), int(s[3])), (0, 255, 255), 3)
    cv2.imwrite(O + f"vp_lines_{cam}.jpg", cv2.resize(vis, (1600, int(1600 * Hh / Ww))), [cv2.IMWRITE_JPEG_QUALITY, 85])
