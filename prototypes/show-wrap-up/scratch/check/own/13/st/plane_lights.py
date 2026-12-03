"""Prototype (song 13): the Christmas-light alphabet on the band leader's calibrated plane for GoPro1
(metadata/planes/13.json "lights_gopro1": the audience-facing stage plane, yaw 74 deg seen from the side camera).
Draws a light string + painted letters as a sprite and warps it onto planes with that orientation. Still images first.
Usage: <gpu python> plane_lights.py"""
import json, math, random, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import stage_text as STX
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"
P = json.load(open(R + r"\metadata\planes\13.json", encoding="utf-8"))["planes"][0]; pr = P["params"]
W, H = P["size"]; cam = dict(W=W, H=H, f=pr["focal"], yaw=pr["yaw"], pitch=pr["pitch"], roll=pr["roll"])
COLS = [(255, 70, 60), (255, 190, 40), (70, 200, 90), (70, 130, 255), (255, 110, 200), (255, 150, 40)]
PAINT = R + r"\fonts\04\PermanentMarker-Regular.ttf"


def sprite(text, lit, sw=3200, sh=800, seed=7):
    """(rgba sprite, additive glow) of the string: wire, bulbs, a painted letter under each bulb; `lit` = set of lit indices."""
    rnd = random.Random(seed); L = Image.new("RGBA", (sw, sh), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    G = Image.new("RGBA", (sw, sh), (0, 0, 0, 0)); dg = ImageDraw.Draw(G); n = len(text); pts = []
    for i in range(n):
        u = i / (n - 1); pts.append((140 + (sw - 280) * u, 110 + 150 * 4 * u * (1 - u) + rnd.uniform(-14, 14)))
    d.line(pts, fill=(14, 14, 14, 255), width=10, joint="curve"); f = ImageFont.truetype(PAINT, 330)
    for i, (c, (x, y)) in enumerate(zip(text, pts)):
        if c == " ":
            continue
        col = COLS[i % len(COLS)]; on = i in lit
        d.rectangle([x - 16, y - 26, x + 16, y], fill=(30, 70, 30, 255))
        d.ellipse([x - 30, y - 6, x + 30, y + 96], fill=(col if on else tuple(int(v * 0.2) for v in col)) + (255,))
        if on:
            dg.ellipse([x - 150, y - 110, x + 150, y + 200], fill=col + (230,))
        d.text((x, y + 400 + rnd.uniform(-20, 20)), c, font=f, fill=((240, 234, 220, 255) if on else (150, 146, 138, 90)), anchor="mm")
    return L, G.filter(ImageFilter.GaussianBlur(70))


def warp(img, quad):
    sw, sh = img.size; Hm = cv2.getPerspectiveTransform(np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]]), np.float32(quad))
    return cv2.warpPerspective(np.asarray(img), Hm, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def put(frame, text, lit, x, y, width, aspect=0.25, mask=None):
    quad = STX.plane_quad(cam, x, y, width, aspect); L, G = sprite(text, lit)
    l = warp(L, quad).astype(np.float32) / 255; g = warp(G, quad).astype(np.float32) / 255
    keep = 1.0 if mask is None else (1 - mask)[..., None]
    f = frame.astype(np.float32) / 255
    f = f + g[..., :3] * g[..., 3:4] * 0.9 * keep                           # the bulbs' glow lights the wall (additive)
    a = l[..., 3:4] * keep; f = f * (1 - a) + l[..., :3] * a
    return np.clip(f * 255, 0, 255).astype(np.uint8), quad


if __name__ == "__main__":
    frame = np.asarray(Image.open(D + r"\g1_100.png").convert("RGB"))
    from ultralytics import YOLO
    r = YOLO(R + r"\yolo11x-seg.pt")(frame[..., ::-1], classes=[0], imgsz=1920, device=0, verbose=False)[0]
    m = np.zeros((H, W), np.float32)
    if r.masks is not None:
        for k in r.masks.data.cpu().numpy():
            m = np.maximum(m, cv2.resize(k, (W, H)))
    m = cv2.GaussianBlur(m, (0, 0), 3)
    text = "WORLDS APART"; lit = set(range(8))
    out = []
    a, qa = put(frame, text, lit, pr["x"], pr["y"], pr["width"], pr["aspect"], m)          # exactly his plane (stage front)
    out.append(("A  his plane as saved (stage front)", a))
    for nm, (x, y, w) in (("B  same plane, on the back curtain", (2780, 930, 5200)), ("C  curtain, smaller and higher", (2880, 820, 3600))):
        b, qb = put(frame, text, lit, x, y, w, 0.25, m); out.append((nm, b)); print(nm, np.round(qb).tolist())
    sh = Image.new("RGB", (1671, 940 * 3))
    for k, (nm, im) in enumerate(out):
        t = Image.fromarray(im).resize((1671, 940), Image.LANCZOS); dd = ImageDraw.Draw(t)
        dd.rectangle([0, 0, 1671, 46], fill=(0, 0, 0)); dd.text((14, 6), nm, font=ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 30), fill=(255, 220, 0)); sh.paste(t, (0, 940 * k))
    sh.save(D + r"\plane_test.jpg", quality=88); print("ok")
