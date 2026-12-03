"""Detailed body tracking on one Nikon clip (the band leader 2026-11-27: "can you track more of the body? ... take your time to
process more from the nikon"). YOLO11x-seg person masks + ByteTrack on every frame (30 fps), GPU decode, so a
split-screen panel can be checked against the other members' real silhouettes, not their boxes.
Out: _derived/people_seg/Nikon/<name>.npz  frame_idx, track_id, box (1920x1080 space), conf, mask (bit-packed 480x270).
Usage: nikon_seg.py <clip> [fps=30]"""
import os, subprocess, sys, time
import numpy as np
import torch
from ultralytics import YOLO

clip = sys.argv[1]
FPS = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
W, H = 1920, 1080              # inference frame (the pose data's space); masks stored at 1/4
MW, MH = 480, 270
out = os.path.join(r"$VIBECUT_SHOW_ROOT\_derived\people_seg\Nikon", os.path.splitext(os.path.basename(clip))[0] + ".npz")
os.makedirs(os.path.dirname(out), exist_ok=True)
model = YOLO(os.path.join(os.path.dirname(out), "yolo11x-seg.pt") if os.path.exists(
    os.path.join(os.path.dirname(out), "yolo11x-seg.pt")) else "yolo11x-seg.pt")
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", clip, "-vf", f"fps={FPS},scale={W}:{H}",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
F, T, B, C, M = [], [], [], [], []
k, t0 = 0, time.time()
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    img = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    r = model.track(img, persist=True, classes=[0], conf=0.25, imgsz=1280, retina_masks=False, verbose=False,
                    tracker="bytetrack.yaml", half=True)[0]
    if r.boxes is not None and r.boxes.id is not None and r.masks is not None:
        mk = torch.nn.functional.interpolate(r.masks.data[:, None].float(), size=(MH, MW), mode="bilinear")[:, 0] > 0.5
        mk = mk.cpu().numpy()
        for j in range(len(r.boxes)):
            F.append(k); T.append(int(r.boxes.id[j])); B.append(r.boxes.xyxy[j].cpu().numpy())
            C.append(float(r.boxes.conf[j])); M.append(np.packbits(mk[j]))
    k += 1
    if k % 600 == 0:
        print(f"{k} frames ({k / FPS:.0f} s of video) at {k / (time.time() - t0):.1f} fps", flush=True)
np.savez_compressed(out, fps=FPS, frame_w=W, frame_h=H, mask_w=MW, mask_h=MH, frame_idx=np.array(F),
                    track_id=np.array(T), box=np.array(B), conf=np.array(C), mask=np.array(M))
print(f"done: {k} frames, {len(F)} detections, {len(set(T))} tracks -> {out} in {time.time() - t0:.0f} s")
