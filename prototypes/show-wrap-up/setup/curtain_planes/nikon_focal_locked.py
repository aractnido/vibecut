"""Song 13, Nikon: the light-string plane re-fitted with the focal LOCKED (outside review 12-02: "lock focal ... re-fit only yaw, pitch,
roll, x, y, width, aspect"). Evidence, not eye: (1) the wall-horizontal vanishing point from the long straight edges of the song-long median
picture (truss tubes at the top, floor / riser edges at the bottom), RANSAC + least squares; (2) the line of the 8 hanging fixtures (the top
edge); (3) the left edge and the right extent of the band leader's saved quad. The calibrator's own model (a true rectangle seen by a pinhole
camera, stage_plane.project) is then fitted to those four corners with the focal fixed. Saves metadata/planes/13.json truss_lights_nikon_flock
(NOT active). Usage: <gpu python> setup/curtain_planes_13/nikon_focal_locked.py [focal_px ...]   (default 3456 = metadata/cameras/nikon.json)"""
import json, math, sys, itertools
import numpy as np, cv2
from scipy.optimize import least_squares
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/own/13/"; PJ = R + "/metadata/planes/13.json"; W, H = 3840, 2160
S = np.load(O + "vp_segs_nikon.npy"); mid = (S[:, :2] + S[:, 2:4]) / 2; d = S[:, 2:4] - S[:, :2]; d /= np.linalg.norm(d, axis=1, keepdims=True); ln = S[:, 4]
ang = lambda vp: np.degrees(np.arcsin(np.abs(d[:, 0] * (vp[1] - mid[:, 1]) - d[:, 1] * (vp[0] - mid[:, 0])) / np.linalg.norm(vp - mid, axis=1)))   # each edge vs the direction to vp
best = (0, None)
for i, j in itertools.combinations(range(len(S)), 2):
    A = np.array([[-d[i, 1], d[i, 0]], [-d[j, 1], d[j, 0]]]); 
    if abs(np.linalg.det(A)) < 1e-4: continue
    vp = np.linalg.solve(A, [A[0] @ mid[i], A[1] @ mid[j]])
    if not (3000 < vp[0] < 40000): continue
    k = ang(vp) < 0.5; sc = ln[k].sum()
    if sc > best[0]: best = (sc, vp)
vp = best[1]
for _ in range(5):                                                   # refine on the inliers, weighted by length
    k = ang(vp) < 0.5; vp = least_squares(lambda v: (d[k, 0] * (v[1] - mid[k, 1]) - d[k, 1] * (v[0] - mid[k, 0])) / np.linalg.norm(v - mid[k], axis=1) * np.sqrt(ln[k]), vp).x
k = ang(vp) < 0.5; top = k & (mid[:, 1] < 700); bot = k & (mid[:, 1] > 1300)
print("vanishing point of the back wall's horizontals:", np.round(vp).tolist(), "| edges agreeing:", int(k.sum()), "of", len(S), "(top of frame", int(top.sum()), ", bottom", int(bot.sum()), ")")
for nm, kk in (("top edges only", top), ("bottom edges only", bot)):
    if kk.sum() >= 3:
        v2 = least_squares(lambda v: (d[kk, 0] * (v[1] - mid[kk, 1]) - d[kk, 1] * (v[0] - mid[kk, 0])) / np.linalg.norm(v - mid[kk], axis=1), vp).x; print("  ", nm, np.round(v2).tolist())
J = json.load(open(PJ, encoding="utf-8")); P = {p["name"]: p for p in J["planes"]}; his = np.float64(P["truss_lights_nikon"]["quad"]); comp = np.float64(P["truss_lights_nikon_computed"]["quad"])
for nm, q in (("his saved quad", his), ("computed quad (equal fixture spacing)", comp)):
    m1 = (q[1, 1] - q[0, 1]) / (q[1, 0] - q[0, 0]); m2 = (q[2, 1] - q[3, 1]) / (q[2, 0] - q[3, 0]); x = q[0, 0] + (q[3, 1] - q[0, 1]) / (m1 - m2); print("  ", nm, "-> its edges meet at", [round(x), round(q[0, 1] + m1 * (x - q[0, 0]))])
# target corners: his left edge, his right extent, top and bottom edges through the measured vanishing point
vp = np.array([vp[0], his[0, 1] + (his[1, 1] - his[0, 1]) * (vp[0] - his[0, 0]) / (his[1, 0] - his[0, 0])]); print('on the fixture line (the top edge must pass through the fixtures):', np.round(vp).tolist())
TL, BL = his[0], his[3]; xr = his[1, 0]; thr = lambda p, x: p[1] + (vp[1] - p[1]) * (x - p[0]) / (vp[0] - p[0]); tgt = np.array([TL, [xr, thr(TL, xr)], [xr + (his[2, 0] - his[1, 0]), thr(BL, xr)], BL])
print("target quad:", np.round(tgt, 1).tolist(), "| right/left height", round((tgt[2, 1] - tgt[1, 1]) / (tgt[3, 1] - tgt[0, 1]), 3), "(his", round((his[2, 1] - his[1, 1]) / (his[3, 1] - his[0, 1]), 3), ")")


def project(p):
    yaw, pitch, roll = (math.radians(p[k]) for k in ("yaw", "pitch", "roll")); cy_, sy_, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Rm = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]) @ np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); f = p["focal"]; w = p["width"]; h = w * p["aspect"]
    C = np.array([p["x"] - W / 2, p["y"] - H / 2, f]); out = []
    for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
        q = Rm @ np.array([(u - 0.5) * w, (v - 0.5) * h, 0.0]) + C; out.append((W / 2 + f * q[0] / max(q[2], 1e-3), H / 2 + f * q[1] / max(q[2], 1e-3)))
    return np.array(out)


keys = ("x", "y", "width", "yaw", "pitch", "roll", "aspect"); res = {}
for f in [float(a) for a in sys.argv[1:]] or [3456.0]:
    fun = lambda v: (project(dict(zip(keys, v), focal=f)) - tgt).ravel(); bestr = None
    for yaw0 in (-10, -20, -30, -45):
        r = least_squares(fun, [1300, 450, 2600, yaw0, 0, 0, 0.06], x_scale=[100, 100, 300, 5, 2, 2, 0.01])
        if bestr is None or r.cost < bestr.cost: bestr = r
    p = dict(zip(keys, [round(float(v), 3) for v in bestr.x]), focal=f, cells=7); q = project(p); res[f] = (p, q)
    print(f"focal locked {f:.0f} px ({f / 3840 * 36:.0f} mm on full frame): yaw {p['yaw']:.1f}  pitch {p['pitch']:.1f}  roll {p['roll']:.1f}  x {p['x']:.0f}  y {p['y']:.0f}  width {p['width']:.0f}  aspect {p['aspect']:.3f} | worst corner error px {np.abs(q - tgt).max():.2f}")
    print("   quad", np.round(q, 1).tolist(), "| vs his quad, px:", np.round(q - his, 1).tolist())
f0 = list(res)[0]; p, q = res[f0]; Hm = cv2.getPerspectiveTransform(np.float32([[0, 0], [7, 0], [7, 1], [0, 1]]), np.float32(q)).astype(float)
J["planes"] = [x for x in J["planes"] if x["name"] != "truss_lights_nikon_flock"] + [dict(name="truss_lights_nikon_flock", camera_file=P["truss_lights_nikon"]["camera_file"], size=[W, H], t=104.617, mode="3d", quad=np.round(q, 1).tolist(), H=Hm.tolist(), params=p,
    vanishing_point=np.round(vp).tolist(), note="NOT active. Focal locked (%d px); a true rectangle fitted to: the fixture line and left edge of the saved quad, top and bottom edges through the vanishing point measured from the picture's long edges (nikon_focal_locked.py)" % f0)]
json.dump(J, open(PJ, "w", encoding="utf-8"), indent=1); print("saved truss_lights_nikon_flock")
