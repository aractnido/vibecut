"""The two light strings on the shared curtain plane of every camera, one still per camera at the same song moment,
people in front (YOLO11x-seg). Height rule (band leader 12-02): the line under the letters passes through the band sign
a quarter of the sign's height above its middle. GoPro1 is the reference and is left as fitted; GoPro2 and the Nikon are
moved down the plane until their line does that. The line is drawn so the rule can be checked by eye.
Usage: <gpu python> three_cams.py"""
import json, random, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"; PJ = R + r"\metadata\planes\13.json"
J = json.load(open(PJ, encoding="utf-8")); PL = {p["name"]: p for p in J["planes"]}
CAMS = [("GoPro1", "curtain_gopro1_x", 98.583), ("GoPro2", "curtain_gopro2_x", 98.383), ("Nikon", "curtain_nikon_x", 103.0)]   # one song moment (98.383 s): file t = song + 0.2 | song | song + 4.617
SIGN_ROI = dict(GoPro1=(2540, 700, 2760, 960), GoPro2=(650, 360, 810, 520), Nikon=(1350, 420, 1750, 760))   # where to look for the lit sign
UP = 0.25                                                                                                # the line: this share of the sign's height above its middle
GAP = json.load(open(D + r"\sign_gap.json"))
COLS = [(255, 70, 60), (255, 190, 40), (70, 200, 90), (70, 130, 255), (255, 110, 200), (255, 150, 40)]
SW, SH = 3200, 480; FONT = ImageFont.truetype(R + r"\fonts\04\PermanentMarker-Regular.ttf", 250)
px = lambda v: v[:2] / v[2]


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


from ultralytics import YOLO
seg = YOLO(R + r"\yolo11x-seg.pt"); out = []; SRC = np.float32([[0, 0], [SW, 0], [SW, SH], [0, SH]])
for cam, name, t in CAMS:
    P = PL[name]; W, H = P["size"]; Q = np.float32(P["quad"]); g0, g1 = GAP[cam]; L, G = sprite(["WORLDS", "APART"], [(0.03, g0), (g1, 0.95)])
    vb = (np.nonzero(np.asarray(L)[..., 3].max(1) > 128)[0].max() + 1) / SH                                # the letters' lowest row, as a share of the rectangle's height
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", str(t), "-i", P["camera_file"], "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
    x0, y0, x1, y1 = SIGN_ROI[cam]; gr = cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_RGB2GRAY); n, lab, st, cen = cv2.connectedComponentsWithStats((gr > 185).astype(np.uint8))
    k = 1 + int(np.argmax(st[1:, 4])); sx0, sy0, sw, sh = st[k, :4]; sx0 += x0; sy0 += y0; sxc = sx0 + sw / 2; target = sy0 + (0.5 - UP) * sh    # the sign and the point the line must pass
    if "H" in P:                                                                                         # move the rectangle down the plane until the letters' line passes that point
        Hk = np.float64(P["H"]); X0, X1, Yt, Yb = P["rect"]; Ys = px(np.linalg.inv(Hk) @ np.array([sxc, target, 1.0]))[1]; dY = Ys - (Yt + vb * (Yb - Yt)); Yt += dY; Yb += dY
        Q = np.float32([px(Hk @ np.array([x, y, 1.0])) for x, y in ((X0, Yt), (X1, Yt), (X1, Yb), (X0, Yb))])
        P["quad"] = Q.round(1).tolist(); P["rect"] = [X0, X1, Yt, Yb]; P["height_rule"] = f"letters' line through the sign {UP:.2f} of its height above its middle (three_cams.py)"
    Hm = cv2.getPerspectiveTransform(SRC, Q)
    r = seg(f[..., ::-1], classes=[0], imgsz=1920, device=0, verbose=False)[0]; m = np.zeros((H, W), np.float32)
    if r.masks is not None:
        for kk in r.masks.data.cpu().numpy():
            m = np.maximum(m, cv2.resize(kk, (W, H)))
    m = cv2.GaussianBlur(m, (0, 0), 3)
    l = cv2.warpPerspective(np.asarray(L), Hm, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    g = cv2.warpPerspective(np.asarray(G), Hm, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    keep = (1 - m)[..., None]; x = f.astype(np.float32) / 255 + g[..., :3] * g[..., 3:4] * 0.85 * keep
    a = l[..., 3:4] * keep; f = np.clip((x * (1 - a) + l[..., :3] * a) * 255, 0, 255).astype(np.uint8)
    ln = cv2.perspectiveTransform(np.float32([[[u * SW, vb * SH] for u in np.linspace(-0.25, 1.45, 60)]]), Hm)[0]; th = max(2, W // 900)
    cv2.polylines(f, [np.int32(ln)], False, (0, 255, 255), th)                                           # the line under the letters, carried on through the sign
    cv2.rectangle(f, (int(sx0), int(sy0)), (int(sx0 + sw), int(sy0 + sh)), (255, 255, 0), max(1, th // 2))
    cv2.line(f, (int(sx0 - sw * 0.4), int(sy0 + sh / 2)), (int(sx0 + sw * 1.4), int(sy0 + sh / 2)), (255, 255, 0), max(1, th // 2))   # the sign's middle
    yl = float(np.interp(sxc, ln[:, 0], ln[:, 1])); print(f"{cam}: sign box x {sx0}-{sx0 + sw}, y {sy0}-{sy0 + sh}; the line crosses it {100 * (yl - sy0) / sh:.0f} % down from its top"
                                                             f" ({100 * (0.5 - (yl - sy0) / sh):.0f} % above its middle)")
    bx0, by0, bx1, by1 = Q[:, 0].min(), Q[:, 1].min(), Q[:, 0].max(), Q[:, 1].max(); cw = (bx1 - bx0) * 1.5; ch = cw * 9 / 16   # a crop around the curtain
    cx = (bx0 + bx1) / 2; cy = (by0 + by1) / 2 + ch * 0.18; bx = int(np.clip(cx - cw / 2, 0, W - cw)); by = int(np.clip(cy - ch / 2, 0, H - ch))
    full = Image.fromarray(f).resize((960, 540), Image.LANCZOS); crop = Image.fromarray(f[by:by + int(ch), bx:bx + int(cw)]).resize((960, 540), Image.LANCZOS)
    row = Image.new("RGB", (1920, 540)); row.paste(full, (0, 0)); row.paste(crop, (960, 0)); dd = ImageDraw.Draw(row)
    dd.rectangle([0, 0, 330, 40], fill=(0, 0, 0)); dd.text((10, 4), f"{len(out) + 1}  {cam}  wide | zoom", font=ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 26), fill=(255, 220, 0)); out.append(row)
sh_ = Image.new("RGB", (1920, 540 * len(out)))
for k, r_ in enumerate(out):
    sh_.paste(r_, (0, 540 * k))
sh_.save(D + r"\three_cams.jpg", quality=90); json.dump(J, open(PJ, "w", encoding="utf-8"), indent=1); print("ok")
