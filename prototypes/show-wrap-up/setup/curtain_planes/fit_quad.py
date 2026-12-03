"""Refine a hand-drawn wall quad from the picture (band leader 12-02: like taps refined by forced alignment).
Step 1 (this run): a max-composite of frames over the song (all fixtures lit), bright fixtures and long line segments,
drawn for inspection. Usage: <gpu python> fit_quad.py <plane name>"""
import json, subprocess, sys
import numpy as np, cv2
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"; NAME = sys.argv[1]
P = next(p for p in json.load(open(R + r"\metadata\planes\13.json", encoding="utf-8"))["planes"] if p["name"] == NAME)
W, H = P["size"]; SRC = P["camera_file"]; Q = np.float32(P["quad"])
frames = []
for t in np.linspace(20, 320, 26):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.2f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    if len(raw) == W * H * 3:
        frames.append(np.frombuffer(raw, np.uint8).reshape(H, W, 3))
F = np.stack(frames); mx = F.max(0); med = np.median(F, 0).astype(np.uint8)
cv2.imwrite(D + rf"\fit_{NAME}_max.png", mx); cv2.imwrite(D + rf"\fit_{NAME}_med.png", med)
g = cv2.cvtColor(med, cv2.COLOR_BGR2GRAY); e = cv2.Canny(cv2.GaussianBlur(g, (0, 0), 2), 30, 90)
segs = cv2.HoughLinesP(e, 1, np.pi / 720, 80, minLineLength=220, maxLineGap=25)
vis = mx.copy()
out = []
if segs is not None:
    for x1, y1, x2, y2 in segs.reshape(-1, 4):
        L = float(np.hypot(x2 - x1, y2 - y1)); ang = float(np.degrees(np.arctan2(y2 - y1, x2 - x1)))
        out.append((int(x1), int(y1), int(x2), int(y2), round(L), round(ang, 1)))
        cv2.line(vis, (x1, y1), (x2, y2), (0, 255, 255), 3)
b = cv2.threshold(cv2.cvtColor(mx, cv2.COLOR_BGR2GRAY), 245, 255, cv2.THRESH_BINARY)[1]
n, lab, st, cen = cv2.connectedComponentsWithStats(b)
blobs = [(float(cen[i][0]), float(cen[i][1]), int(st[i][4])) for i in range(1, n) if 400 < st[i][4] < 60000]
for x, y, a in blobs:
    cv2.circle(vis, (int(x), int(y)), 26, (0, 0, 255), 4)
cv2.polylines(vis, [Q.astype(np.int32)], True, (0, 255, 0), 4)
cv2.imwrite(D + rf"\fit_{NAME}_debug.jpg", cv2.resize(vis, (1671, 940)), [cv2.IMWRITE_JPEG_QUALITY, 88])
json.dump(dict(segs=out, blobs=blobs), open(D + rf"\fit_{NAME}_features.json", "w"))
print(len(frames), "frames;", len(out), "segments;", len(blobs), "bright blobs")
