"""Person masks for one clip (YOLO11x-seg + ByteTrack), GPU decode, display orientation. The renderer's silhouette-aware
vignette reads these (ref_look_render.py: the WHOLE audience sinks to black, performers are subtracted last).
Out (.npz): fps, frame_w, frame_h (analysis size), mask_w, mask_h (= 1/4), frame_idx, track_id, box [N,4] (analysis px),
mask (bit-packed [mask_h*mask_w] per instance).
Usage: python seg_people.py <clip> <out.npz> <W> <H> [--fps 30] [--model yolo11x-seg.pt]   (W, H = display size to analyse at)"""
import argparse, os, subprocess
import numpy as np, torch
from ultralytics import YOLO
ap = argparse.ArgumentParser()
ap.add_argument("clip"); ap.add_argument("out"); ap.add_argument("W", type=int); ap.add_argument("H", type=int)
ap.add_argument("--fps", type=float, default=None, help="resample to this rate (default: the clip's own)")
ap.add_argument("--model", default="yolo11x-seg.pt")
a = ap.parse_args()
W, H = a.W, a.H; MW, MH = W // 4, H // 4
if a.fps:
    FPS = a.fps
else:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", a.clip],
                       capture_output=True, text=True).stdout.split()[0].strip(",").split("/")
    FPS = float(r[0]) / float(r[1])
model = YOLO(a.model)
vf = (f"fps={FPS}," if a.fps else "") + f"scale={W}:{H}"
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", a.clip, "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                       stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
F_, T, B, M = [], [], [], []; k = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    img = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    res = model.track(img, persist=True, classes=[0], conf=0.25, imgsz=1280, retina_masks=False, verbose=False, tracker="bytetrack.yaml", half=True)[0]
    if res.boxes is not None and res.boxes.id is not None and res.masks is not None:
        mk = (torch.nn.functional.interpolate(res.masks.data[:, None].float(), size=(MH, MW), mode="bilinear")[:, 0] > 0.5).cpu().numpy()
        for j in range(len(res.boxes)):
            F_.append(k); T.append(int(res.boxes.id[j])); B.append(res.boxes.xyxy[j].cpu().numpy()); M.append(np.packbits(mk[j]))
    k += 1
    if k % 600 == 0:
        print(f"  {k} frames", flush=True)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
np.savez_compressed(a.out, fps=FPS, frame_w=W, frame_h=H, mask_w=MW, mask_h=MH, frame_idx=np.array(F_), track_id=np.array(T),
                    box=np.array(B), mask=np.array(M))
print(k, "frames", len(F_), "instances ->", a.out)
