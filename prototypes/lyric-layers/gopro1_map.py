"""Map points and framings from the OLD GoPro1 picture (the October-straightened archival copy, 3840x2160, which every plan
up to 2026-11-30 was drawn on) to the CORRECTED GoPro1 picture (_derived/media/GoPro1, 3342x1880, the band leader's
calibration of 2026-11-30). Exact composition, no fitting of the lens: old -> original is a similarity (the October copy was
only rotated and scaled; measured once by feature matching, calib/gopro1_old_to_orig.json), original -> corrected is the
calibrator's own math inverted (undistort k1/k2, rotate, crop). The camera never moved during the show, so one mapping
serves every song. API: old_to_new(x, y) -> (x, y); rect_old_to_new([x0,y0,x1,y1]) keeps the rect's aspect."""
import json, math, os, sys
import numpy as np
sys.path[:0] = [r"D:\tmp\vibecut\scripts"]
import cv2, lens_calibrator as LC

R = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"")
CAL = dict(k1=-0.200, k2=0.060, angle=-2.17, crop=(0.100, 0.030, 0.030, 0.000))
W, H = 3840, 2160
X0, Y0, X1, Y1 = LC.crop_box(W, H, *CAL["crop"], W / H, True)
S = json.load(open(os.path.join(R, "calib", "gopro1_old_to_orig.json")))["M"]       # 2x3, old px -> original px
_M = cv2.getRotationMatrix2D((W / 2.0, H / 2.0), -CAL["angle"], 1.0)                # undistorted -> rotated (forward)


def orig_to_undist(x, y):
    """Inverse of build_remap: the undistorted pixel u whose sample point is the original pixel (x, y)."""
    cx, cy = W / 2.0, H / 2.0; tx, ty = (x - cx) / cx, (y - cy) / cy; nx, ny = tx, ty
    for _ in range(40):
        r2 = nx * nx + ny * ny; f = max(0.05, 1 + CAL["k1"] * r2 + CAL["k2"] * r2 * r2)
        nx, ny = tx / f, ty / f
    return nx * cx + cx, ny * cy + cy


def old_to_new(x, y):
    ox = S[0][0] * x + S[0][1] * y + S[0][2]; oy = S[1][0] * x + S[1][1] * y + S[1][2]
    ux, uy = orig_to_undist(ox, oy)
    rx = _M[0, 0] * ux + _M[0, 1] * uy + _M[0, 2]; ry = _M[1, 0] * ux + _M[1, 1] * uy + _M[1, 2]
    return rx - X0, ry - Y0


def rect_old_to_new(r):
    x0, y0, x1, y1 = [float(v) for v in r]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ncx, ncy = old_to_new(cx, cy)
    a = old_to_new(x0, cy); b = old_to_new(x1, cy); c = old_to_new(cx, y0); d = old_to_new(cx, y1)
    sx = math.hypot(b[0] - a[0], b[1] - a[1]) / max(1e-6, x1 - x0); sy = math.hypot(d[0] - c[0], d[1] - c[1]) / max(1e-6, y1 - y0)
    s = (sx + sy) / 2; w, h = (x1 - x0) * s, (y1 - y0) * s
    return [round(ncx - w / 2), round(ncy - h / 2), round(ncx + w / 2), round(ncy + h / 2)]
