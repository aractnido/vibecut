"""Check sheet v2: the two light strings on the approved curtain planes, the second string lengthened to the right so
both are about the same length. The string is laid out once on the curtain (X in column spacings from column A) and
every camera shows the part it can see: on GoPro1 the right end runs behind the black side curtain / out of frame.
Letters keep the approved size (same pixels per column spacing as the approved sheet). Fixed things in front of the
curtain (GoPro1 side curtain, GoPro2 hanging speaker and the camera on the tripod) are hand-read polygons; people come
from YOLO11x-seg. Small yellow letters mark the lit curtain columns, to compare where the strings sit in each camera.
Usage: <gpu python> strings_sheet.py"""
import json, random, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"
J = json.load(open(R + r"\metadata\planes\13.json", encoding="utf-8")); PL = {p["name"]: p for p in J["planes"]}
CAMS = [("GoPro1", "curtain_gopro1_x", 98.583), ("GoPro2", "curtain_gopro2_x", 98.383), ("Nikon", "curtain_nikon_x", 103.0)]   # song 98.383 s
X0, X1 = 0.17507, 3.33926                                 # the approved rectangle on the curtain, in column spacings
PXU = 3200 / (X1 - X0); SH = 480                          # sprite pixels per column spacing (as approved), rectangle height in sprite pixels
STRINGS = [("WORLDS", X0 + 0.03 * (X1 - X0), X0 + 0.51 * (X1 - X0)), ("APART", X0 + 0.797 * (X1 - X0), 4.22)]   # word, X of its first and last letter
PADX, PADY = 260, 220; SWC = int((STRINGS[-1][2] - X0) * PXU) + 2 * PADX                                 # padded canvas, so the glow is never clipped
COLS = [(255, 70, 60), (255, 190, 40), (70, 200, 90), (70, 130, 255), (255, 110, 200), (255, 150, 40)]
FONT = ImageFont.truetype(R + r"\fonts\04\PermanentMarker-Regular.ttf", 250); px = lambda v: v[:2] / v[2]
OCC = dict(GoPro1=[[(3198, 250), (3342, 250), (3342, 1150), (3280, 1150)]],                             # the black side curtain
           GoPro2=[[(230, 150), (478, 150), (470, 200), (452, 290), (440, 331), (428, 337), (240, 320)],  # the hanging speaker
                   [(0, 240), (245, 255), (251, 300), (251, 390), (236, 420), (200, 446), (0, 450)]],    # the camera on the tripod
           Nikon=[])
COLTOP = dict(GoPro1=dict(B=(2368, 637), C=(2622, 565), D=(3052, 470)))                                  # GoPro1: read from the frame; the others come from H


def sprite(seed=7):
    rnd = random.Random(seed); L = Image.new("RGBA", (SWC, SH + 2 * PADY), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    G = Image.new("RGBA", L.size, (0, 0, 0, 0)); dg = ImageDraw.Draw(G); ci = 0
    for word, xa, xb in STRINGS:
        n = len(word); a, b = PADX + (xa - X0) * PXU, PADX + (xb - X0) * PXU
        pts = [(a + (b - a) * i / (n - 1), PADY + 70 + 60 * 4 * (i / (n - 1)) * (1 - i / (n - 1)) + rnd.uniform(-8, 8)) for i in range(n)]
        d.line([(pts[0][0] - 60, PADY + 40)] + pts + [(pts[-1][0] + 60, PADY + 40)], fill=(12, 12, 12, 255), width=8, joint="curve")
        for c, (x, y) in zip(word, pts):
            col = COLS[ci % len(COLS)]; ci += 1
            d.rectangle([x - 12, y - 20, x + 12, y], fill=(30, 70, 30, 255)); d.ellipse([x - 22, y - 4, x + 22, y + 70], fill=col + (255,))
            dg.ellipse([x - 120, y - 80, x + 120, y + 170], fill=col + (235,))
            d.text((x, y + 255 + rnd.uniform(-12, 12)), c, font=FONT, fill=(240, 234, 220, 255), anchor="mm")
    return np.asarray(L), np.asarray(G.filter(ImageFilter.GaussianBlur(55)))


from ultralytics import YOLO
seg = YOLO(R + r"\yolo11x-seg.pt"); out = []; L, G = sprite()
for cam, name, t in CAMS:
    P = PL[name]; W, H = P["size"]; Q = np.float32(P["quad"])
    Hq = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), Q).astype(np.float64)   # the approved rectangle -> pixels; carried on to the right
    M = Hq @ np.diag([1 / 3200, 1 / SH, 1.0]) @ np.array([[1, 0, -PADX], [0, 1, -PADY], [0, 0, 1.0]])
    cn = np.array([M @ np.array([x, y, 1.0]) for x, y in ((PADX, PADY), (SWC - PADX, PADY), (SWC - PADX, PADY + SH), (PADX, PADY + SH))])
    assert (cn[:, 2] > 0).all(), "the plane crosses the camera"; cn = cn[:, :2] / cn[:, 2:]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", str(t), "-i", P["camera_file"], "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
    r = seg(f[..., ::-1], classes=[0], imgsz=1920, device=0, verbose=False)[0]; m = np.zeros((H, W), np.float32)
    if r.masks is not None:
        for kk in r.masks.data.cpu().numpy():
            m = np.maximum(m, cv2.resize(kk, (W, H)))
    for poly in OCC[cam]:
        cv2.fillPoly(m, [np.int32(poly)], 1.0)
    m = cv2.GaussianBlur(m, (0, 0), 3)
    l = cv2.warpPerspective(L, M, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    g = cv2.warpPerspective(G, M, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    keep = (1 - m)[..., None]; x = f.astype(np.float32) / 255 + g[..., :3] * g[..., 3:4] * 0.85 * keep
    a = l[..., 3:4] * keep; f = np.clip((x * (1 - a) + l[..., :3] * a) * 255, 0, 255).astype(np.uint8)
    tops = COLTOP.get(cam) or {k: tuple(px(np.float64(P["H"]) @ np.array([i, 0.0, 1.0]))) for i, k in enumerate("ABCDE")}
    fs = W / 1500
    for k, (cx_, cy_) in tops.items():                                                                   # the lit curtain columns
        if 0 <= cx_ < W:
            cv2.putText(f, k, (int(cx_ - 11 * fs), int(cy_ - 14 * fs)), cv2.FONT_HERSHEY_SIMPLEX, fs, (0, 0, 0), int(5 * fs) + 1); cv2.putText(f, k, (int(cx_ - 11 * fs), int(cy_ - 14 * fs)), cv2.FONT_HERSHEY_SIMPLEX, fs, (255, 230, 0), int(2 * fs) + 1)
    vis = [(cam_x, cam_y) for cam_x, cam_y in cn if 0 <= cam_x < W]; print(f"{cam}: string corners {np.round(cn).astype(int).tolist()} (frame {W} wide)")
    bx0, bx1 = max(0, cn[:, 0].min()), min(W, cn[:, 0].max()); by0, by1 = cn[:, 1].min(), cn[:, 1].max(); cw = min(W, (bx1 - bx0) * 1.3); ch = cw * 9 / 16   # a crop around the strings
    cx = (bx0 + bx1) / 2; cy = (by0 + by1) / 2 + ch * 0.16; bx = int(np.clip(cx - cw / 2, 0, W - cw)); by = int(np.clip(cy - ch / 2, 0, H - ch))
    full = Image.fromarray(f).resize((960, 540), Image.LANCZOS); crop = Image.fromarray(f[by:by + int(ch), bx:bx + int(cw)]).resize((960, 540), Image.LANCZOS)
    row = Image.new("RGB", (1920, 540)); row.paste(full, (0, 0)); row.paste(crop, (960, 0)); dd = ImageDraw.Draw(row)
    dd.rectangle([0, 0, 330, 40], fill=(0, 0, 0)); dd.text((10, 4), f"{len(out) + 1}  {cam}  wide | zoom", font=ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 26), fill=(255, 220, 0)); out.append(row)
    Image.fromarray(f[by:by + int(ch), bx:bx + int(cw)]).save(D + rf"\strings_v2_{cam}.jpg", quality=92)
sh_ = Image.new("RGB", (1920, 540 * len(out)))
for k, r_ in enumerate(out):
    sh_.paste(r_, (0, 540 * k))
sh_.save(D + r"\strings_v2.jpg", quality=90)
json.dump(dict(unit="column spacings from curtain column A", rect_x=[X0, X1], px_per_unit=PXU, strings=[dict(word=w, x_first=a, x_last=b) for w, a, b in STRINGS], occluders=OCC),
          open(D + r"\string_layout.json", "w"), indent=1); print("ok")
