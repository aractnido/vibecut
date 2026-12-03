"""Refine the hand-drawn curtain quad from the picture's own lines, then draw TWO light strings (one each side of the
band sign, which hangs crooked and turns). Band leader 12-02: "like taps refined by FA"; "one before and another one
after the sign". Wall-horizontal vanishing point = intersection of the back truss, the row of hanging fixtures and the
drum riser's long edge (all parallel to the back wall); verticals from near-vertical segments on the curtain.
The hand quad keeps its place (edge midpoints, left/right extent); only its edge directions are corrected.
Usage: <gpu python> fit_apply.py"""
import json, random, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"; NAME = "curtain_gopro1"
PJ = R + r"\metadata\planes\13.json"; J = json.load(open(PJ, encoding="utf-8"))
P = next(p for p in J["planes"] if p["name"] == NAME); W, H = P["size"]; SRC = P["camera_file"]; Q = np.float64(P["quad"])
FT = json.load(open(D + rf"\fit_{NAME}_features.json")); segs = np.float64([s[:4] for s in FT["segs"]]); blobs = np.float64(FT["blobs"])
sl = (segs[:, 3] - segs[:, 1]) / (segs[:, 2] - segs[:, 0] + 1e-9); ln = np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1])
mx_ = (segs[:, 0] + segs[:, 2]) / 2; my_ = (segs[:, 1] + segs[:, 3]) / 2


def fit(pts, w=None):
    """total least squares line through points -> (point, unit direction)"""
    pts = np.float64(pts); w = np.ones(len(pts)) if w is None else np.float64(w); c = (pts * w[:, None]).sum(0) / w.sum()
    u, s, vt = np.linalg.svd((pts - c) * np.sqrt(w)[:, None]); return c, vt[0]


lines = []
k = (sl < -0.15) & (sl > -0.45) & (mx_ > 1950) & (my_ < 760) & (ln > 300)                      # the back truss chords
tr = fit(np.concatenate([segs[k][:, :2], segs[k][:, 2:]]), np.concatenate([ln[k], ln[k]])); lines.append(("truss", tr, int(k.sum())))
b = blobs[(blobs[:, 0] > 2000) & (blobs[:, 1] > 480) & (blobs[:, 1] < 800) & (blobs[:, 2] > 1500)]      # the hanging fixtures under it
best = None
for i in range(len(b)):                                                                          # RANSAC over fixture pairs
    for j in range(i + 1, len(b)):
        d = b[j, :2] - b[i, :2]; n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-9); r = np.abs((b[:, :2] - b[i, :2]) @ n) < 22
        if -0.4 < d[1] / (d[0] + 1e-9) < -0.08 and (best is None or r.sum() > best.sum()):
            best = r
fx = fit(b[best][:, :2]); lines.append(("fixtures", fx, int(best.sum())))
k = (sl > 0.4) & (sl < 0.95) & (mx_ > 1750) & (mx_ < 2400) & (my_ > 1450) & (ln > 250)          # the long edge of the riser
rs = fit(np.concatenate([segs[k][:, :2], segs[k][:, 2:]]), np.concatenate([ln[k], ln[k]])); lines.append(("riser", rs, int(k.sum())))
A = []; B = []
for nm, (c, d), n in lines:                                                                      # least-squares vanishing point
    nrm = np.array([-d[1], d[0]]); A.append(nrm); B.append(nrm @ c)
VP = np.linalg.lstsq(np.float64(A), np.float64(B), rcond=None)[0]
res = [abs(np.array([-d[1], d[0]]) @ (VP - c)) for _, (c, d), _ in lines]
k = (np.abs(segs[:, 2] - segs[:, 0]) < 0.12 * np.abs(segs[:, 3] - segs[:, 1])) & (mx_ > 2000) & (my_ < 1200) & (ln > 220)   # verticals on the curtain
vdx = float(np.median((segs[k][:, 2] - segs[k][:, 0]) / (segs[k][:, 3] - segs[k][:, 1]))) if k.any() else 0.0
print("lines:", [(nm, n) for nm, _, n in lines], "| VP", np.round(VP).tolist(), "| residual px", np.round(res, 1).tolist(), "| vertical tilt dx/dy", round(vdx, 4))


def through_vp(pt):                                                                              # line from the VP through a point: y(x)
    m = (pt[1] - VP[1]) / (pt[0] - VP[0]); return lambda x: pt[1] + m * (x - pt[0])


top = through_vp((Q[0] + Q[1]) / 2); bot = through_vp((Q[3] + Q[2]) / 2); xl = (Q[0, 0] + Q[3, 0]) / 2; xr = (Q[1, 0] + Q[2, 0]) / 2
ymid = lambda x: (top(x) + bot(x)) / 2
def corner(x, f):                                                                                # a (tilted) vertical through (x, mid height) meeting an edge
    xx = x
    for _ in range(4):
        xx = x + vdx * (f(xx) - ymid(x))
    return [xx, f(xx)]
QF = np.float64([corner(xl, top), corner(xr, top), corner(xr, bot), corner(xl, bot)])
print("hand quad", np.round(Q).tolist()); print("fit quad ", np.round(QF).tolist(), "| corner moves px", np.round(np.hypot(*(QF - Q).T)).tolist())
J["planes"] = [p for p in J["planes"] if p["name"] != NAME + "_fit"] + [dict(P, name=NAME + "_fit", mode="free", quad=QF.round(1).tolist(),
    note="hand quad refined from the truss, the fixture row and the riser edge (vanishing point %s); fit_apply.py" % np.round(VP).tolist())]
json.dump(J, open(PJ, "w", encoding="utf-8"), indent=1)

# ---- draw: two strings, one each side of the sign
COLS = [(255, 70, 60), (255, 190, 40), (70, 200, 90), (70, 130, 255), (255, 110, 200), (255, 150, 40)]
PAINT = R + r"\fonts\04\PermanentMarker-Regular.ttf"; SW, SH = 3200, 480; FONT = ImageFont.truetype(PAINT, 250)


def sprite(words, spans, seed=7):
    rnd = random.Random(seed); L = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    G = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); dg = ImageDraw.Draw(G); ci = 0
    for word, (u0, u1) in zip(words, spans):
        n = len(word); pts = [(SW * (u0 + (u1 - u0) * i / (n - 1)), 70 + 60 * 4 * (i / (n - 1)) * (1 - i / (n - 1)) + rnd.uniform(-8, 8)) for i in range(n)]
        d.line([(pts[0][0] - 60, 40)] + pts + [(pts[-1][0] + 60, 40)], fill=(12, 12, 12, 255), width=8, joint="curve")
        for c, (x, y) in zip(word, pts):
            col = COLS[ci % len(COLS)]; ci += 1
            d.rectangle([x - 12, y - 20, x + 12, y], fill=(30, 70, 30, 255)); d.ellipse([x - 22, y - 4, x + 22, y + 70], fill=col + (255,))
            dg.ellipse([x - 120, y - 80, x + 120, y + 170], fill=col + (235,))
            d.text((x, y + 255 + rnd.uniform(-12, 12)), c, font=FONT, fill=(240, 234, 220, 255), anchor="mm")
    return L, G.filter(ImageFilter.GaussianBlur(55))


def comp(frame, quad, words, spans, mask):
    Hm = cv2.getPerspectiveTransform(np.float32([[0, 0], [SW, 0], [SW, SH], [0, SH]]), np.float32(quad)); L, G = sprite(words, spans)
    l = cv2.warpPerspective(np.asarray(L), Hm, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    g = cv2.warpPerspective(np.asarray(G), Hm, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    keep = (1 - mask)[..., None]; f = frame.astype(np.float32) / 255; f = f + g[..., :3] * g[..., 3:4] * 0.85 * keep
    a = l[..., 3:4] * keep; return np.clip((f * (1 - a) + l[..., :3] * a) * 255, 0, 255).astype(np.uint8)


raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", "103", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
frame = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
from ultralytics import YOLO
r = YOLO(R + r"\yolo11x-seg.pt")(frame[..., ::-1], classes=[0], imgsz=1920, device=0, verbose=False)[0]; m = np.zeros((H, W), np.float32)
if r.masks is not None:
    for kk in r.masks.data.cpu().numpy():
        m = np.maximum(m, cv2.resize(kk, (W, H)))
m = cv2.GaussianBlur(m, (0, 0), 3)
# the sign: where it sits along the quad (u), from its bright pixels in the max-composite, below the string band
Hinv = cv2.getPerspectiveTransform(np.float32(QF), np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]))
gg = cv2.cvtColor(cv2.imread(D + rf"\fit_{NAME}_max.png"), cv2.COLOR_BGR2GRAY)
y0 = int(QF[:, 1].min()); ys, xs = np.nonzero(gg[y0:y0 + 700, int(xl):int(xr)] > 235); u_sign = None
if len(xs):
    uv = cv2.perspectiveTransform(np.float32(np.stack([xs + int(xl), ys + y0], 1))[None], Hinv)[0]
    ins = uv[(uv[:, 1] > 1.0) & (uv[:, 1] < 3.5) & (uv[:, 0] > 0.1) & (uv[:, 0] < 0.9)]
    if len(ins) > 200:
        h, e = np.histogram(ins[:, 0], bins=40, range=(0, 1)); c = int(np.argmax(np.convolve(h, np.ones(3), "same")))
        u_sign = (float(e[max(0, c - 2)]), float(e[min(40, c + 3)]))
print("sign along the quad (u):", u_sign)
g0, g1 = (u_sign[0] - 0.03, u_sign[1] + 0.03) if u_sign else (0.42, 0.56)
before = comp(frame, Q, ["WORLDSAPART"], [(0.04, 0.96)], m)
after = comp(frame, QF, ["WORLDS", "APART"], [(0.03, max(0.2, g0)), (min(0.8, g1), 0.97)], m)
cv2.polylines(before, [np.int32(Q)], True, (255, 255, 0), 3); cv2.polylines(after, [np.int32(QF)], True, (0, 255, 120), 3)
cv2.polylines(after, [np.int32(Q)], True, (255, 255, 0), 1)
sh = Image.new("RGB", (1671, 940 * 2))
for kx, (nm, im) in enumerate((("BEFORE  your hand-drawn quad (yellow), one string", before),
                               ("AFTER  quad fitted to the truss / fixtures / riser lines (green), two strings around the sign", after))):
    t = Image.fromarray(im).resize((1671, 940), Image.LANCZOS); dd = ImageDraw.Draw(t); dd.rectangle([0, 0, 1671, 46], fill=(0, 0, 0))
    dd.text((14, 6), nm, font=ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 30), fill=(255, 220, 0)); sh.paste(t, (0, 940 * kx))
sh.save(D + r"\fit_before_after.jpg", quality=90); print("ok")
