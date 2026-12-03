"""Song 13: the light string's planes in the three cameras (band leader 12-02 night, on Nikon frame pitch/8.jpg: "bulbs as in 5, letters as in
4 ... with this information, transform the calibration for gopro1 and 2").
  base     Nikon: his saved plane (truss_lights_nikon). GoPros: their saved plane . T, T = inv(H_nikon_computed) . H_nikon_saved: the 8 hanging
           fixtures are NOT evenly spaced, so "light number" is not a distance along the truss. Checked on the pictures' own long edges
           (vp_check.py): the back wall's vanishing point measured in the Nikon and in GoPro2 lands on the corrected planes, not the old ones.
  bulbs    base tilted FORWARD 5 deg about the string's own line (canvas y 300): the cable and the bulbs.
  letters  base tilted BACK 15 deg about the same line: the painted words and the bulbs' light on the curtain.
The tilts are the same physical tilts in every camera (3D, each camera's own pinhole): Nikon focal 3456 px (metadata/cameras/nikon.json);
each GoPro's focal is the one that gives the plane the same height-to-width scale the Nikon sees (it is one physical rectangle). GoPro2's
plane lives in its lens-corrected picture (k1/k2, render_song.LENS; centre 845,540 in the plane's own pixels); GoPro1 has no lens correction.
Saves metadata/planes/13.json string13_<cam>_base / _bulbs / _letters (H: (corrected light coordinate 0..7, letter-rectangle height 0..1)
-> that camera's plane pixels, same spaces as truss_lights_<cam>). Usage: <gpu python> setup/curtain_planes_13/string_planes.py"""
import json, math
import numpy as np
R = "$VIBECUT_SHOW_ROOT"; PJ = R + "/metadata/planes/13.json"; J = json.load(open(PJ, encoding="utf-8")); P = {p["name"]: p for p in J["planes"]}
PXL, PADX, PADY, SH, YH = 702.5012, 300, 220, 480, 300.0; Sp = np.array([[1 / PXL, 0, -PADX / PXL], [0, 1 / SH, -PADY / SH], [0, 0, 1.0]])
FWD_BULBS, BACK_LETTERS, F_NIKON = 5.0, 15.0, 3456.0
T = np.linalg.inv(np.float64(P["truss_lights_nikon_computed"]["H"])) @ np.float64(P["truss_lights_nikon"]["H"])
BASE = {"nikon": np.float64(P["truss_lights_nikon"]["H"]), "gopro1": np.float64(P["truss_lights_gopro1"]["H"]) @ T, "gopro2": np.float64(P["truss_lights_gopro2"]["H"]) @ T}
CEN = {"nikon": (1920.0, 1080.0), "gopro1": (1671.0, 940.0), "gopro2": (845.0, 540.0)}
Kf = lambda cam, f: np.array([[f, 0, CEN[cam][0]], [0, f, CEN[cam][1]], [0, 0, 1.0]])


def scale(cam, f):                                           # the plane's down / across scale as that camera sees it with focal f
    a, b, _ = (np.linalg.inv(Kf(cam, f)) @ BASE[cam] @ Sp).T; return np.linalg.norm(b) / np.linalg.norm(a)


def tilt(cam, f, deg):                                       # positive = back: the letters' feet come toward the audience (the cameras' side)
    G = BASE[cam] @ Sp; K = Kf(cam, f); a, b, t = (np.linalg.inv(K) @ G).T; s = np.sign(t[2]); a, b, t = a * s, b * s, t * s; ah = a / np.linalg.norm(a)
    n = np.cross(ah, b); n = -n if n @ (t + YH * b) > 0 else n                      # the normal that points from the plane to the camera
    d = math.radians(deg); b2 = b * math.cos(d) + n * math.sin(d) + ah * (ah @ b) * (1 - math.cos(d)); G2 = K @ np.stack([a, b2, t + YH * (b - b2)], 1)
    Hm = G2 @ np.linalg.inv(Sp); return Hm / Hm[2, 2]


target = scale("nikon", F_NIKON); FOC = {"nikon": F_NIKON}
for cam in ("gopro1", "gopro2"):
    lo, hi = 600.0, 9000.0
    for _ in range(60):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if scale(cam, mid) > target else (lo, mid)
    FOC[cam] = round((lo + hi) / 2)
print("plane scale down/across (Nikon, focal 3456):", round(target, 3), "| focal that matches it:", FOC)
out = []
for cam in ("nikon", "gopro1", "gopro2"):
    a, b, t = (np.linalg.inv(Kf(cam, FOC[cam])) @ BASE[cam] @ Sp).T
    print(f"{cam}: yaw {math.degrees(math.atan2(a[2], a[0])):.1f}  wall lean {math.degrees(math.asin(b[2] / np.linalg.norm(b))):.1f}  across/down angle {math.degrees(math.acos(a @ b / np.linalg.norm(a) / np.linalg.norm(b))):.1f}")
    for kind, Hm, why in (("base", BASE[cam] / BASE[cam][2, 2], "upright"), ("bulbs", tilt(cam, FOC[cam], -FWD_BULBS), "tilted forward %g deg" % FWD_BULBS), ("letters", tilt(cam, FOC[cam], BACK_LETTERS), "tilted back %g deg" % BACK_LETTERS)):
        q = (Hm @ np.array([[0, 0, 1.0], [7, 0, 1], [7, 1, 1], [0, 1, 1]]).T).T; q = q[:, :2] / q[:, 2:]; print("   ", kind, np.round(q).astype(int).tolist())
        src = P["truss_lights_" + cam]; out.append(dict(name=f"string13_{cam}_{kind}", camera_file=src["camera_file"], size=src["size"], t=src["t"], mode="free", quad=np.round(q, 1).tolist(), H=Hm.tolist(), focal_px=FOC[cam], centre=CEN[cam],
            coords="H maps (corrected light coordinate 0..7 along the back truss, letter-rectangle height 0..1 downwards) to this camera's plane pixels (same space as truss_lights_%s)" % cam,
            approved="band leader 2026-12-02 night on the Nikon (pitch/8.jpg: bulbs forward 5, letters back 15); the GoPro planes are carried over, check frames pending",
            note="string_planes.py: %s, %s about the string's line (canvas y 300)" % ("his saved Nikon plane" if cam == "nikon" else "saved plane . T (uneven fixture spacing, vp_check.py)", why)))
names = {o["name"] for o in out}; J["planes"] = [p for p in J["planes"] if p["name"] not in names] + out; json.dump(J, open(PJ, "w", encoding="utf-8"), indent=1); print("saved", len(out), "planes")
