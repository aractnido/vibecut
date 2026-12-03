# person boxes at 2 fps on raw GoPro files (GPU decode, scaled 1920x1080, boxes reported in raw 3840x2160 px), song time
import subprocess, json, sys, numpy as np
from ultralytics import YOLO
R = r"$VIBECUT_SHOW_ROOT"
cams = {"GoPro1": (R + r"\_derived\media\GoPro1\07-Talk Dirty To Me.mp4", 0.0),
        "GoPro2": (R + r"\_derived\media\GoPro2\07-Talk Dirty To Me.mp4", -4.874)}
m = YOLO("$VIBECUT_SHOW_ROOT/yolo11x-pose.pt")
out = {}
for cam, (f, off) in cams.items():
    ss = max(0.0, -off)  # file time of song 0
    cmd = ["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", str(ss), "-i", f, "-vf", "fps=2,scale=1920:1080",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = 0; res = []
    while True:
        b = p.stdout.read(1920 * 1080 * 3)
        if len(b) < 1920 * 1080 * 3: break
        img = np.frombuffer(b, np.uint8).reshape(1080, 1920, 3)
        r = m.predict(img, classes=[0], conf=0.25, verbose=False, device=0, imgsz=1920)[0]
        bx = [[round(float(v) * 2) for v in x] + [round(float(c), 2)] for x, c in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist())]
        res.append({"t": round(n / 2, 2), "boxes": bx}); n += 1
        if n % 100 == 0: print(cam, n, flush=True)
    out[cam] = res
json.dump(out, open(R + r"\_derived\check\director\07_work\boxes.json", "w"))
print("done")
