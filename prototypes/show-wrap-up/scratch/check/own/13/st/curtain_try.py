"""Prototype (song 13): the light string on the band leader's hand-drawn curtain quad for GoPro1 (planes/13.json
"curtain_gopro1", free quad). A still and a 5 s clip (100-105 s): bulbs light letter by letter, flicker, the band
passes in front (YOLO11x-seg per frame, GPU). Usage: <gpu python> curtain_try.py"""
import json, math, random, subprocess, sys
import numpy as np, cv2, torch
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"
P = next(p for p in json.load(open(R + r"\metadata\planes\13.json", encoding="utf-8"))["planes"] if p["name"] == "curtain_gopro1")
W, H = P["size"]; QUAD = np.float32(P["quad"]); SRC = P["camera_file"]
COLS = [(255, 70, 60), (255, 190, 40), (70, 200, 90), (70, 130, 255), (255, 110, 200), (255, 150, 40)]
PAINT = R + r"\fonts\04\PermanentMarker-Regular.ttf"; SW, SH = 3200, 480
TEXT = "WORLDS APART"; rnd = random.Random(7); N = len(TEXT)
PTS = [(120 + (SW - 240) * i / (N - 1), 70 + 70 * 4 * (i / (N - 1)) * (1 - i / (N - 1)) + rnd.uniform(-8, 8)) for i in range(N)]
JIT = [rnd.uniform(-12, 12) for _ in range(N)]; FONT = ImageFont.truetype(PAINT, 250)
HM = cv2.getPerspectiveTransform(np.float32([[0, 0], [SW, 0], [SW, SH], [0, SH]]), QUAD)


def sprite(level):
    """level[i] in 0..1 = how lit bulb i is. Returns (rgba layer, glow layer)."""
    L = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); d = ImageDraw.Draw(L); G = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); dg = ImageDraw.Draw(G)
    d.line(PTS, fill=(12, 12, 12, 255), width=8, joint="curve")
    for i, (c, (x, y)) in enumerate(zip(TEXT, PTS)):
        if c == " ":
            continue
        col = COLS[i % len(COLS)]; v = level[i]
        d.rectangle([x - 12, y - 20, x + 12, y], fill=(30, 70, 30, 255))
        d.ellipse([x - 22, y - 4, x + 22, y + 70], fill=tuple(int(c_ * (0.18 + 0.82 * v)) for c_ in col) + (255,))
        if v > 0.02:
            dg.ellipse([x - 120, y - 80, x + 120, y + 170], fill=col + (int(235 * v),))
        d.text((x, y + 255 + JIT[i]), c, font=FONT, fill=(240, 234, 220, int(60 + 195 * v)), anchor="mm")
    return L, G.filter(ImageFilter.GaussianBlur(55))


def comp(frame, level, mask):
    L, G = sprite(level)
    l = cv2.warpPerspective(np.asarray(L), HM, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    g = cv2.warpPerspective(np.asarray(G), HM, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    keep = (1 - mask)[..., None]; f = frame.astype(np.float32) / 255
    f = f + g[..., :3] * g[..., 3:4] * 0.85 * keep
    a = l[..., 3:4] * keep; f = f * (1 - a) + l[..., :3] * a
    return np.clip(f * 255, 0, 255).astype(np.uint8)


from ultralytics import YOLO
yolo = YOLO(R + r"\yolo11x-seg.pt")
def people(frame):
    r = yolo(frame[..., ::-1], classes=[0], imgsz=1920, device=0, verbose=False)[0]; m = np.zeros((H, W), np.float32)
    if r.masks is not None:
        for k in r.masks.data.cpu().numpy():
            m = np.maximum(m, cv2.resize(k, (W, H)))
    return cv2.GaussianBlur(m, (0, 0), 3)


T0, DUR, FPS = 100.0, 5.0, 30; n = int(DUR * FPS)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{T0}", "-i", SRC, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
out = D + r"\curtain_try.mp4"
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-ss", f"{T0}", "-t", f"{DUR}", "-i", SRC, "-map", "0:v", "-map", "1:a?", "-vf", "scale=2560:-2",
                        "-c:v", "av1_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "26", "-b:v", "0", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
fl = random.Random(3)
for k in range(n):
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    frame = np.frombuffer(buf, np.uint8).reshape(H, W, 3); t = k / FPS
    level = []
    for i in range(N):                                           # letters arrive one by one from 0.5 s, 0.18 s apart
        on = 0.5 + 0.18 * i; v = min(1.0, max(0.0, (t - on) / 0.08))
        if v > 0 and (3.4 < t < 4.2) and fl.random() < 0.35:       # the lights fight to stay on
            v *= fl.choice([0.0, 0.15, 0.5])
        level.append(v)
    o = comp(frame, level, people(frame))
    enc.stdin.write(o.tobytes())
    if k == int(3.0 * FPS):
        Image.fromarray(o).resize((1671, 940), Image.LANCZOS).save(D + r"\curtain_try.jpg", quality=90)
    if k % 30 == 0:
        print(f"{t:.1f} s", flush=True)
enc.stdin.close(); enc.wait(); print("ok", out)
