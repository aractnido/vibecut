"""Person boxes in RAW GoPro1/GoPro2 coords, 2 fps, song time. GPU decode (NVDEC) + YOLO11x-pose on GPU."""
import subprocess, sys, json, numpy as np
from ultralytics import YOLO
R = r"$VIBECUT_SHOW_ROOT"
cam = sys.argv[1]; OFF = {"GoPro1": 0.0, "GoPro2": 1.142}[cam]
src = R + rf"\_derived\media\{cam}\05-You Shook Me All Night Long.mp4"
W, H, FPS = 1920, 1080, 2
p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", src,
                      "-vf", f"fps={FPS},scale_cuda={W}:{H}:format=nv12,hwdownload,format=nv12,format=rgb24", "-f", "rawvideo", "-"],
                     stdout=subprocess.PIPE)
m = YOLO(r"$VIBECUT_REPO\scripts\yolo11x-pose.pt")
out = []; i = 0
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    f = np.frombuffer(b, np.uint8).reshape(H, W, 3)[:, :, ::-1]
    r = m(f, verbose=False, conf=0.35, device=0)[0]
    bx = (r.boxes.xyxy.cpu().numpy() * 2).round().astype(int).tolist()
    kp = (r.keypoints.data.cpu().numpy()) if r.keypoints is not None else None
    heads = []
    for k in (kp if kp is not None else []):
        pts = [(x * 2, y * 2) for x, y, c in k[:5] if c > 0.4]
        heads.append([int(np.mean([q[0] for q in pts])), int(np.mean([q[1] for q in pts]))] if pts else None)
    out.append({"t": round(i / FPS + OFF, 2), "boxes": bx, "heads": heads, "conf": [round(float(c), 2) for c in r.boxes.conf]})
    i += 1
    if i % 60 == 0: print(cam, i / FPS, flush=True)
json.dump(out, open(R + rf"\_derived\check\director\05_track\{cam}.json", "w"))
