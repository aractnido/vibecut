"""Check sheet v3: one letter (and its bulb) under each real light of the back truss (band leader 12-02: "create 1
letter for each light"; "gopro2 won't show a few, that is fine, you have the PA"). The 8 hanging lights were matched
between the cameras by their colour at the same instant (green/purple alternate; the green one above the band sign is
light 5). Per camera: the lights give the position along the truss (a 1-D projective fit over the light number, so
hidden lights are extrapolated), the approved curtain quad gives the vertical direction, the letter height and the
line under the letters at the sign. The light above the sign gets no letter (the sign is there): two strings.
Usage: <gpu python> lights_letters.py"""
import json, random, subprocess
import numpy as np, cv2
from scipy.optimize import brentq
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"; PJ = R + r"\metadata\planes\13.json"
J = json.load(open(PJ, encoding="utf-8")); PL = {p["name"]: p for p in J["planes"]}
CAMS = [("GoPro1", "curtain_gopro1_x", 98.583), ("GoPro2", "curtain_gopro2_x", 98.383), ("Nikon", "curtain_nikon_x", 103.0)]   # song 98.383 s
LIGHTS = dict(                                             # light number (0 = leftmost) -> lens centre read from the frame; snapped to the bright blob below
    GoPro1={0: (2041, 746), 1: (2157, 724), 2: (2305, 689), 3: (2480, 650), 4: (2692, 605), 5: (2950, 552)},
    GoPro2={2: (463, 302), 3: (611, 314), 4: (738, 325), 5: (858, 337), 6: (982, 352), 7: (1101, 361)},
    Nikon={2: (860, 238), 3: (1239, 280), 4: (1563, 327), 5: (1859, 370), 6: (2164, 408), 7: (2454, 441)})
SIGNX = dict(GoPro1=2652, GoPro2=721, Nikon=1513)          # the sign's centre (three_cams.py)
GROUPS = [("SOME", 0), ("DAY", 5)]                         # word, number of the light over its first letter; light 4 (over the sign) stays empty
OCC = dict(GoPro1=[[(3198, 250), (3342, 250), (3342, 1150), (3280, 1150)]],                             # the black side curtain
           GoPro2=[[(230, 150), (478, 150), (470, 200), (452, 290), (440, 331), (428, 337), (240, 320)],  # the hanging speaker
                   [(0, 240), (245, 255), (251, 300), (251, 390), (236, 420), (200, 446), (0, 450)]],    # the camera on the tripod
           Nikon=[[(120, 0), (965, 0), (962, 90), (842, 268), (750, 274), (135, 207)]])                  # the hanging speaker
PXU = 3200 / (3.33926 - 0.17507); SH = 480; PADX, PADY = 300, 220                                        # approved: sprite pixels per curtain-column spacing; rectangle height
COLS = [(255, 70, 60), (255, 190, 40), (70, 200, 90), (70, 130, 255), (255, 110, 200), (255, 150, 40)]
FONT = ImageFont.truetype(R + r"\fonts\04\PermanentMarker-Regular.ttf", 250); px = lambda v: v[:2] / v[2]; hom = lambda p: np.array([p[0], p[1], 1.0])


def sprite(items, width, pady, seed=7):
    """items: (word, x of the first letter, x of the last letter) in canvas pixels"""
    rnd = random.Random(seed); L = Image.new("RGBA", (int(width), SH + 2 * pady), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    G = Image.new("RGBA", L.size, (0, 0, 0, 0)); dg = ImageDraw.Draw(G); ci = 0
    for word, a, b in items:
        n = len(word); pts = [(a + (b - a) * i / (n - 1), pady + 70 + 60 * 4 * (i / (n - 1)) * (1 - i / (n - 1)) + rnd.uniform(-8, 8)) for i in range(n)]
        d.line([(pts[0][0] - 60, pady + 40)] + pts + [(pts[-1][0] + 60, pady + 40)], fill=(12, 12, 12, 255), width=8, joint="curve")
        for c, (x, y) in zip(word, pts):
            col = COLS[ci % len(COLS)]; ci += 1
            d.rectangle([x - 12, y - 20, x + 12, y], fill=(30, 70, 30, 255)); d.ellipse([x - 22, y - 4, x + 22, y + 70], fill=col + (255,))
            dg.ellipse([x - 120, y - 80, x + 120, y + 170], fill=col + (235,))
            d.text((x, y + 255 + rnd.uniform(-12, 12)), c, font=FONT, fill=(240, 234, 220, 255), anchor="mm")
    return np.asarray(L), np.asarray(G.filter(ImageFilter.GaussianBlur(55)))


def low_row(L, pady):
    return (np.nonzero(L[..., 3].max(1) > 128)[0].max() + 1 - pady) / SH


VB_OLD = low_row(sprite([("WORLDS", 96, 1632), ("APART", 2550, 3040)], 3200, 0)[0], 0)                 # the approved sheet's line under the letters
frames = {}; fits = {}
for cam, name, t in CAMS:                                                                               # ---- the lights of each camera
    P = PL[name]; W, H = P["size"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", str(t), "-i", P["camera_file"], "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy(); frames[cam] = f; mxc = f.max(2); ks = sorted(LIGHTS[cam]); pts = {}
    sp = float(np.median([np.hypot(*np.subtract(LIGHTS[cam][b], LIGHTS[cam][a])) for a, b in zip(ks, ks[1:])])); r = int(0.3 * sp)
    for k in ks:
        x, y = LIGHTS[cam][k]; roi = mxc[y - r:y + r, x - r:x + r]; n, lab, st, cen = cv2.connectedComponentsWithStats((roi > max(170, 0.8 * roi.max())).astype(np.uint8))
        best = max(range(1, n), key=lambda j: st[j, 4] - 4 * np.hypot(cen[j][0] - r, cen[j][1] - r)) if n > 1 else None
        pts[k] = np.array([x - r + cen[best][0], y - r + cen[best][1]]) if best else np.array([x, y], float)
    A = np.array([pts[k] for k in ks]); o = A.mean(0); d = np.linalg.svd(A - o)[2][0]; d = d if d[0] > 0 else -d; tt = (A - o) @ d
    al, be, ga = np.linalg.lstsq(np.array([[k, 1.0, -t_ * k] for k, t_ in zip(ks, tt)]), tt, rcond=None)[0]   # t = (al i + be) / (ga i + 1)
    a = ga * hom(o) + al * np.array([d[0], d[1], 0.0]); c0 = hom(o) + be * np.array([d[0], d[1], 0.0]); Pi = lambda i, a=a, c0=c0: px(a * i + c0)
    err = [float(np.hypot(*(Pi(k) - pts[k]))) for k in ks]
    fits[cam] = dict(a=a, c0=c0, o=o, d=d, al=al, be=be, ga=ga, Pi=Pi, ks=ks)
    print(f"{cam}: lights {ks}, snapped by px {[round(float(np.hypot(*(pts[k] - LIGHTS[cam][k])))) for k in ks]}, fit error px {np.round(err, 1).tolist()}, all 8 at x {[int(Pi(i)[0]) for i in range(8)]}")
# the light spacing in curtain-column spacings (frontal cameras), so the letters keep the approved size
sL = float(np.mean([np.mean(np.diff([px(np.linalg.inv(np.float64(PL[n]["H"])) @ hom(fits[c]["Pi"](i)))[0] for i in fits[c]["ks"]])) for c, n in (("GoPro2", "curtain_gopro2_x"), ("Nikon", "curtain_nikon_x"))]))
PXL = PXU * sL; SWC = int(7 * PXL) + 2 * PADX; items = [(w, PADX + i0 * PXL, PADX + (i0 + len(w) - 1) * PXL) for w, i0 in GROUPS]
L, G = sprite(items, SWC, PADY); VB = low_row(L, PADY); print(f"light spacing = {sL:.3f} column spacings; sprite {PXL:.0f} px per light; line under the letters at {VB:.3f} (approved {VB_OLD:.3f}) of the rectangle")
from ultralytics import YOLO
seg = YOLO(R + r"\yolo11x-seg.pt"); out = []; saved = {}
for cam, name, t in CAMS:
    P = PL[name]; W, H = P["size"]; Q = np.float64(P["quad"]); F = fits[cam]; f = frames[cam]
    Hq = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), np.float32(Q)).astype(np.float64)
    w = np.cross(np.cross(hom(Q[0]), hom(Q[3])), np.cross(hom(Q[1]), hom(Q[2]))); w /= np.linalg.norm(w)                 # vertical vanishing point
    us = np.linspace(-0.5, 1.5, 4001); xs = np.array([px(Hq @ np.array([u, VB_OLD, 1.0]))[0] for u in us]); u_s = float(np.interp(SIGNX[cam], xs, us))
    B = px(Hq @ np.array([u_s, VB_OLD, 1.0])); h_s = float(np.hypot(*(px(Hq @ np.array([u_s, 1.0, 1.0])) - px(Hq @ np.array([u_s, 0.0, 1.0])))))  # approved line point and letter-rectangle height at the sign
    old_scale = float(np.hypot(*(px(Hq @ np.array([u_s + 0.01, VB_OLD, 1.0])) - px(Hq @ np.array([u_s - 0.01, VB_OLD, 1.0]))))) / (0.02 * 3200)
    pt = px(np.cross(np.cross(hom(B), w), np.cross(hom(F["o"]), hom(F["o"] + F["d"])))); t_s = float((pt - F["o"]) @ F["d"]); i_s = (t_s - F["be"]) / (F["al"] - F["ga"] * t_s)
    new_scale = float(np.hypot(*(F["Pi"](i_s + 0.05) - F["Pi"](i_s - 0.05)))) / (0.1 * PXL); h_new = h_s * new_scale / old_scale       # nearer plane -> a little bigger, same letter shape
    Rh = F["a"] * i_s + F["c0"]; s = Rh[2]; Rn = Rh / s
    if px(Rn + 1e-3 * w)[1] < Rn[1]:
        w = -w
    g = lambda mu: px(Rn + mu * w); k_ = int(np.argmax(np.abs(w[:2]))); mu_b = (B[k_] - Rn[k_]) / (w[k_] - B[k_] * w[2])
    sp_ = float(np.hypot(*(g(mu_b + 1e-4) - g(mu_b)))) / 1e-4; lam = brentq(lambda la: np.hypot(*(g(mu_b + la * (1 - VB)) - g(mu_b - la * VB))) - h_new, 1e-9, 3 * h_new / sp_)
    mu0 = mu_b - lam * VB; Hl = np.stack([F["a"], s * lam * w, F["c0"] + s * mu0 * w], 1)                                # (light number, rectangle height) -> pixels
    M = Hl @ np.array([[1 / PXL, 0, -PADX / PXL], [0, 1 / SH, -PADY / SH], [0, 0, 1.0]])
    cn = np.array([M @ np.array([x, y, 1.0]) for x, y in ((PADX, PADY), (SWC - PADX, PADY), (SWC - PADX, PADY + SH), (PADX, PADY + SH))]); assert (cn[:, 2] > 0).all(); cn = cn[:, :2] / cn[:, 2:]
    r = seg(f[..., ::-1], classes=[0], imgsz=1920, device=0, verbose=False)[0]; m = np.zeros((H, W), np.float32)
    if r.masks is not None:
        for kk in r.masks.data.cpu().numpy():
            m = np.maximum(m, cv2.resize(kk, (W, H)))
    for poly in OCC[cam]:
        cv2.fillPoly(m, [np.int32(poly)], 1.0)
    m = cv2.GaussianBlur(m, (0, 0), 3)
    l = cv2.warpPerspective(L, M, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255; gl = cv2.warpPerspective(G, M, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    keep = (1 - m)[..., None]; x = f.astype(np.float32) / 255 + gl[..., :3] * gl[..., 3:4] * 0.85 * keep
    al_ = l[..., 3:4] * keep; f = np.clip((x * (1 - al_) + l[..., :3] * al_) * 255, 0, 255).astype(np.uint8); fs = W / 1700
    for i in range(8):                                                                                   # the lights, numbered, to check the matching by colour
        p = F["Pi"](i) - np.array([0, 0.33 * np.hypot(*(F["Pi"](i + 0.5) - F["Pi"](i - 0.5)))])
        if 0 <= p[0] < W:
            for colr, th in (((0, 0, 0), int(5 * fs) + 1), ((255, 230, 0), int(2 * fs) + 1)):
                cv2.putText(f, str(i + 1), (int(p[0] - 10 * fs), int(p[1])), cv2.FONT_HERSHEY_SIMPLEX, fs, colr, th)
    print(f"{cam}: sign at light {i_s + 1:.2f}; letter rectangle {h_new:.0f} px high at the sign (approved {h_s:.0f}); string corners {np.round(cn).astype(int).tolist()}")
    saved[cam] = dict(H_lights=Hl.tolist(), quad_all_lights=cn.round(1).tolist())
    bx0, bx1 = max(0, cn[:, 0].min()), min(W, cn[:, 0].max()); by0, by1 = cn[:, 1].min(), cn[:, 1].max(); cw = min(W, (bx1 - bx0) * 1.25); ch = cw * 9 / 16
    cx = (bx0 + bx1) / 2; cy = (by0 + by1) / 2 + ch * 0.12; bx = int(np.clip(cx - cw / 2, 0, W - cw)); by = int(np.clip(cy - ch / 2, 0, H - ch))
    full = Image.fromarray(f).resize((960, 540), Image.LANCZOS); crop = Image.fromarray(f[by:by + int(ch), bx:bx + int(cw)]).resize((960, 540), Image.LANCZOS)
    row = Image.new("RGB", (1920, 540)); row.paste(full, (0, 0)); row.paste(crop, (960, 0)); dd = ImageDraw.Draw(row)
    dd.rectangle([0, 0, 330, 40], fill=(0, 0, 0)); dd.text((10, 4), f"{len(out) + 1}  {cam}  wide | zoom", font=ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 26), fill=(255, 220, 0)); out.append(row)
sh_ = Image.new("RGB", (1920, 540 * len(out)))
for k, r_ in enumerate(out):
    sh_.paste(r_, (0, 540 * k))
sh_.save(D + r"\lights_v3.jpg", quality=90)
json.dump(dict(note="one letter under each back-truss light; plane = (light number 0..7, letter-rectangle height 0..1) -> camera pixels", song_t=98.383, groups=GROUPS,
               px_per_light=PXL, pad=[PADX, PADY], cameras=saved, occluders=OCC), open(D + r"\lights_layout.json", "w"), indent=1); print("ok")
