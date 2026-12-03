"""Person masks (YOLO11x-seg + ByteTrack) for one span of a finished no-lyrics video, in the OUTPUT frame's space, so a
lyric layer can cut its drawings with the people in front of them (08 row 5: the TV on the stage, 2026-12-01).
GPU decode (frames chosen by index n = t * 30 of the 30 fps no-lyrics video, the same k as overlay_lyrics.py), GPU
inference. Out: _derived/people_seg/<name>.npz  frame_idx (n of the video), track_id, box (2560x1440 space), conf,
mask (bit-packed MW x MH = 1280x720).
Usage: seg_shot.py <video> <t0> <t1> <out.npz>"""
import os, subprocess, sys, time
import numpy as np, torch
from ultralytics import YOLO

src, T0, T1, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
FPS, OW, OH, MW, MH = 30, 2560, 1440, 1280, 720
n0, n1 = int(round(T0 * FPS)), int(round(T1 * FPS))
model = YOLO(r"$VIBECUT_SHOW_ROOT\yolo11x-seg.pt")
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", src,
                        "-vf", f"select='between(n\\,{n0}\\,{n1})',scale_cuda={MW}:{MH},hwdownload,format=nv12",
                        "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=MW * MH * 3 * 4)
Fi, T, B, C, M = [], [], [], [], []
k, t0 = 0, time.time()
while True:
    buf = dec.stdout.read(MW * MH * 3)
    if len(buf) < MW * MH * 3:
        break
    img = np.frombuffer(buf, np.uint8).reshape(MH, MW, 3); n = n0 + k
    r = model.track(img, persist=True, classes=[0], conf=0.20, imgsz=1280, retina_masks=True, verbose=False,
                    tracker="bytetrack.yaml", half=True)[0]
    if r.boxes is not None and r.masks is not None and len(r.boxes):
        mk = (r.masks.data > 0.5).cpu().numpy()
        ids = r.boxes.id.cpu().numpy().astype(int) if r.boxes.id is not None else -np.ones(len(r.boxes), int)
        for j in range(len(r.boxes)):
            Fi.append(n); T.append(int(ids[j])); B.append(r.boxes.xyxy[j].cpu().numpy() * (OW / MW))
            C.append(float(r.boxes.conf[j])); M.append(np.packbits(mk[j]))
    k += 1
dec.wait()
os.makedirs(os.path.dirname(out), exist_ok=True)
np.savez_compressed(out, fps=FPS, frame_w=OW, frame_h=OH, mask_w=MW, mask_h=MH, frame_idx=np.array(Fi),
                    track_id=np.array(T), box=np.array(B), conf=np.array(C), mask=np.array(M))
print(f"done: frames {n0}..{n0 + k - 1} ({k}), {len(Fi)} detections, tracks {sorted(set(T))} -> {out} in {time.time() - t0:.0f} s")
