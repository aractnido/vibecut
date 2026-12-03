"""One physical curtain for every camera. GoPro1's fitted quad is the reference (its focal is calibrated, so its plane
is metric). The four lit curtain columns (A..D) and the line of their top fixtures are seen by every camera: they give
each camera's plane-to-image homography (columns = verticals at known X, top-fixture line = Y 0, vertical scale from
equal-norm rotation columns with a nominal focal). The string's rectangle is then the same physical rectangle in all.
Landmarks were read from the song-median composites (grid_<cam>.jpg). Writes curtain_<cam>_x planes + sign_gap.json.
Usage: py plane_xcam.py"""
import json
import numpy as np, cv2
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"; PJ = R + r"\metadata\planes\13.json"
J = json.load(open(PJ, encoding="utf-8")); PL = {p["name"]: p for p in J["planes"]}
# columns: two pixels on each (top first); top fixtures of the columns whose fixture is visible; the sign's left/right edge
LM = dict(
    gopro1=dict(cols=dict(A=[(2137, 760), (2131, 1000)], B=[(2368, 637), (2361, 950)], C=[(2622, 565), (2619, 720)], D=[(3052, 470), (3044, 850)]),
                tops=["B", "C", "D"], sign=[(2600, 800), (2690, 800)], f=3007.8),
    gopro2=dict(cols=dict(A=[(196, 450), (196, 520)], B=[(447, 310), (445, 500)], C=[(655, 287), (652, 500)], D=[(840, 320), (838, 450)], E=[(1012, 327), (1010, 550)]),
                tops=["C", "E"], sign=[(688, 440), (772, 440)], f=1935.0),
    nikon=dict(cols=dict(A=[(75, 300), (78, 600)], B=[(770, 200), (775, 480)], C=[(1338, 255), (1350, 700)], D=[(1800, 300), (1806, 640)], E=[(2245, 360), (2262, 900)]),
               tops=["C", "E"], sign=[(1425, 600), (1655, 600)], f=3840.0))
hom = lambda p: np.array([p[0], p[1], 1.0]); line = lambda a, b: np.cross(hom(a), hom(b)); px = lambda v: v[:2] / v[2]

# ---- the reference: GoPro1's metric plane
P1 = PL["curtain_gopro1_fit"]; W1, H1 = P1["size"]; QF = np.float64(P1["quad"]); f1 = LM["gopro1"]["f"]
K1 = np.array([[f1, 0, W1 / 2], [0, f1, H1 / 2], [0, 0, 1.0]]); Ki = np.linalg.inv(K1)
top, bot = line(QF[0], QF[1]), line(QF[3], QF[2]); VPh = px(np.cross(top, bot)); lft, rgt = line(QF[0], QF[3]), line(QF[1], QF[2]); VPv = np.cross(lft, rgt)
r1 = Ki @ hom(VPh); r1 = -r1 / np.linalg.norm(r1); r2 = Ki @ (VPv / np.linalg.norm(VPv)); r2 = r2 - (r2 @ r1) * r1; r2 /= np.linalg.norm(r2); r2 = r2 if r2[1] > 0 else -r2
P0 = Ki @ hom(LM["gopro1"]["cols"]["C"][0]); Href = K1 @ np.stack([r1, r2, P0], 1)                     # (X, Y, 1) -> GoPro1 pixels; origin = C's top fixture
toXY = lambda H, p: px(np.linalg.inv(H) @ hom(p))
X = {k: float(np.mean([toXY(Href, p)[0] for p in v])) for k, v in LM["gopro1"]["cols"].items()}
Ytop = float(np.mean([toXY(Href, LM["gopro1"]["cols"][k][0])[1] for k in LM["gopro1"]["tops"]]))
qxy = np.array([toXY(Href, p) for p in QF]); RECT = [qxy[[0, 3], 0].mean(), qxy[[1, 2], 0].mean(), qxy[[0, 1], 1].mean(), qxy[[2, 3], 1].mean()]
print("columns X:", {k: round(v, 4) for k, v in X.items()}, "| tops Y", round(Ytop, 4), "| string rect X0 X1 Yt Yb:", np.round(RECT, 4).tolist(),
      "| aspect", round((RECT[1] - RECT[0]) / (RECT[3] - RECT[2]), 2))

# the columns are equally spaced (the frontal cameras show it); GoPro1's oblique reading only places the string between them
S = float(np.mean(np.diff([X[k] for k in "ABCD"]))); xs = [X[k] for k in "ABCD"]; idx = lambda x: float(np.interp(x, xs, range(4))) if xs[0] <= x <= xs[-1] else (float((x - xs[0]) / S) if x < xs[0] else 3 + float((x - xs[-1]) / S))
RECT = [idx(RECT[0]), idx(RECT[1]), (RECT[2] - Ytop) / S, (RECT[3] - Ytop) / S]; X = dict(A=0.0, B=1.0, C=2.0, D=3.0, E=4.0); Ytop = 0.0
print("string rect in column units:", np.round(RECT, 3).tolist()); G1 = [0.53, 0.63]   # from the fitted quad (fit_apply.py)
J["planes"] = [p for p in J["planes"] if p["name"] != "curtain_gopro1_x"] + [dict(P1, name="curtain_gopro1_x")]
# ---- every camera: homography from the columns and the top-fixture line
HS = {}; gaps = dict(gopro1=G1)
for cam, L in list(LM.items())[1:]:
    P = PL["curtain_" + cam + ("_fit" if cam == "gopro1" else "")]; W, H = P["size"]; f = L["f"]; K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1.0]])
    cl = {k: line(*v) for k, v in L["cols"].items()}; N = np.array([l / np.linalg.norm(l[:2]) for l in cl.values()])
    w = np.linalg.svd(N)[2][-1]                                                                          # vertical vanishing point (least squares)
    tp = np.float64([L["cols"][k][0] for k in L["tops"]]); c0 = tp.mean(0); d = np.linalg.svd(tp - c0)[2][0]; d = d if d[0] > 0 else -d
    m = line(c0, c0 + d); t = {k: float((px(np.cross(cl[k], m)) - c0) @ d) for k in cl}                  # where each column meets the top line
    A = np.array([[X[k], 1.0, -t[k] * X[k]] for k in cl]); al, be, ga = np.linalg.lstsq(A, np.array([t[k] for k in cl]), rcond=None)[0]   # t = (al X + be) / (ga X + 1)
    o = hom(c0); dd = np.array([d[0], d[1], 0.0]); a = ga * o + al * dd; c = o + be * dd
    Kinv = np.linalg.inv(K); res = {}
    for fs in (0.7, 1.0, 1.4):
        Kf = np.linalg.inv(np.array([[f * fs, 0, W / 2], [0, f * fs, H / 2], [0, 0, 1.0]])); res[fs] = np.linalg.norm(Kf @ a) / np.linalg.norm(Kf @ w)
    lam = res[1.0]; Hk = np.stack([a, lam * w, c], 1)
    if px(Hk @ np.array([X["C"], 1.0, 1]))[1] < px(Hk @ np.array([X["C"], 0.0, 1]))[1]:
        Hk[:, 1] *= -1
    Hk = Hk @ np.array([[1, 0, 0], [0, 1, -Ytop], [0, 0, 1.0]]) if False else Hk @ np.array([[1, 0, 0], [0, 1, -Ytop], [0, 0, 1.0]])   # plane Y = Ytop is the top line
    HS[cam] = Hk; quad = [px(Hk @ np.array([x, y, 1.0])).round(1).tolist() for x, y in ((RECT[0], RECT[2]), (RECT[1], RECT[2]), (RECT[1], RECT[3]), (RECT[0], RECT[3]))]
    err = [abs(t[k] - (al * X[k] + be) / (ga * X[k] + 1)) for k in cl]; sx = [toXY(Hk, p)[0] for p in L["sign"]]
    gaps[cam] = [(s - RECT[0]) / (RECT[1] - RECT[0]) for s in sx]
    print(f"{cam}: column fit error px {np.round(err, 1).tolist()} | v-scale at f x0.7/1/1.4: {[round(res[k] / res[1.0], 3) for k in res]} | sign u {np.round(gaps[cam], 3).tolist()}\n   quad {quad}")
    J["planes"] = [p for p in J["planes"] if p["name"] != f"curtain_{cam}_x"] + [dict(P, name=f"curtain_{cam}_x", mode="free", quad=quad, H=Hk.tolist(), rect=RECT,
        note="same physical rectangle in every camera: from the curtain columns and their top fixtures (plane_xcam.py)")]
    # check picture: the columns and the top line as this homography predicts them
    im = cv2.imread(D + rf"\fit_curtain_{cam}_med.png")
    for k in cl:
        a_, b_ = px(Hk @ np.array([X[k], Ytop - 0.1, 1])), px(Hk @ np.array([X[k], Ytop + 2.5, 1])); cv2.line(im, tuple(np.int32(a_)), tuple(np.int32(b_)), (0, 255, 255), max(2, W // 900))
    cv2.polylines(im, [np.int32(quad)], True, (0, 255, 0), max(2, W // 900))
    q = np.float64(quad); x0, x1 = int(max(0, q[:, 0].min() - 0.25 * np.ptp(q[:, 0]))), int(min(W, q[:, 0].max() + 0.25 * np.ptp(q[:, 0])))
    cr = im[int(max(0, q[:, 1].min() - 0.35 * np.ptp(q[:, 0]))):int(q[:, 1].max() + 0.45 * np.ptp(q[:, 0])), x0:x1]; cv2.imwrite(D + rf"\xcam_{cam}.jpg", cv2.resize(cr, (1500, int(cr.shape[0] * 1500 / cr.shape[1]))))
g0 = min(g[0] for g in gaps.values()); g1 = max(g[1] for g in gaps.values()); print("sign gap (union over cameras, u):", round(g0, 3), round(g1, 3))
json.dump({c: [g0 - 0.02, g1 + 0.02] for c in ("GoPro1", "GoPro2", "Nikon")}, open(D + r"\sign_gap.json", "w")); json.dump(J, open(PJ, "w", encoding="utf-8"), indent=1)
