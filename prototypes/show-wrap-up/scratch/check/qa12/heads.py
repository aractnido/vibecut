"""Person boxes + keypoints on the no-lyrics render (GPU decode + YOLO pose on GPU), 4 fps, full-res px."""
import subprocess, json, numpy as np
from ultralytics import YOLO
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\12-Rock you like a Hurricane.mp4"
W, H, R, S = 1280, 720, 4, 2.0
m = YOLO(r"$VIBECUT_SHOW_ROOT\yolo11x-pose.pt")
p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", V, "-vf",
                      f"fps={R},scale_cuda={W}:{H}:format=yuv420p,hwdownload,format=yuv420p,format=bgr24", "-f", "rawvideo", "-"],
                     stdout=subprocess.PIPE)
out, batch, i = [], [], 0
def run(batch):
    rs = m.predict([b for _, b in batch], device=0, verbose=False, conf=0.25, imgsz=1280)
    for (k, _), r in zip(batch, rs):
        kp = r.keypoints.data.cpu().numpy() if r.keypoints is not None else np.zeros((0, 17, 3))
        bx = r.boxes.xyxy.cpu().numpy() if r.boxes is not None else np.zeros((0, 4))
        out.append({"t": k / R, "people": [{"box": [round(float(v * S), 1) for v in b],
                                            "kp": [[round(float(x * S), 1), round(float(y * S), 1), round(float(c), 2)] for x, y, c in k_]}
                                           for b, k_ in zip(bx, kp)]})
while True:
    buf = p.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    batch.append((i, np.frombuffer(buf, np.uint8).reshape(H, W, 3))); i += 1
    if len(batch) == 16:
        run(batch); batch = []
if batch:
    run(batch)
json.dump(out, open("pose.json", "w"))
print(len(out))
