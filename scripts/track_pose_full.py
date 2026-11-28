"""Every-frame pose tracks for one clip (YOLO11x-pose + ByteTrack), all on the GPU, boxes and keypoints in SOURCE pixels.

extract_people.py samples 10 fps at 1080p for the director's statistics; a renderer that follows a performer's head
through a zoom needs EVERY frame at full precision. This is that pass.
GPU: NVDEC (+ scale_cuda for sources wider than --max-width) -> NV12 -> RGB on CUDA (stage_text helpers) -> optional
display rotation (phones store portrait video sideways; hwaccel decode skips autorotate, so rotate here) -> optional
region (e.g. only the left half of a wide camera, where a crowd zoom can work) -> YOLO11x-pose + ByteTrack (half).
Out (.npz): fps, frame_w, frame_h (display px), rotation, region, frame_idx, track_id, box [N,4], kp [N,17,3] -- all
tracks; picking a performer is head_track.py's job.
Usage: python track_pose_full.py <clip> <out.npz> [--rotation -90] [--region x0,y0,x1,y1] [--max-width 1920] [--model yolo11x-pose.pt]"""
import argparse, os, queue, subprocess, sys, threading, time
import numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_text as STX
from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("clip"); ap.add_argument("out")
ap.add_argument("--rotation", type=int, default=0, help="display rotation of the file (e.g. -90 for a sideways phone clip)")
ap.add_argument("--region", default=None, help="x0,y0,x1,y1 in display px: only this part is analysed")
ap.add_argument("--max-width", type=int, default=1920, help="decode-side downscale for wide sources (boxes are scaled back)")
ap.add_argument("--model", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "yolo11x-pose.pt"))
a = ap.parse_args()
r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                    "stream=width,height,avg_frame_rate,color_range:format=duration", "-of", "default=nw=1", a.clip],
                   capture_output=True, text=True).stdout
d = dict(l.split("=", 1) for l in r.strip().splitlines() if "=" in l)
W, H = int(d["width"]), int(d["height"]); n_, d_ = d["avg_frame_rate"].split("/"); fps = float(n_) / float(d_)
n = int(float(d["duration"]) * fps); full = d.get("color_range") in ("pc", "full")
w = min(W, a.max_width); w -= w % 2; h = int(round(H * w / W / 2)) * 2; sx = W / w
k_rot = {-90: -1, 90: 1, 180: 2, -180: 2}.get(a.rotation, 0)
rd = STX.NV12Reader.__new__(STX.NV12Reader)               # the stage_text reader, scaled on the GPU by scale_cuda
rd.W, rd.H, rd.n, rd.size = w, h, n, w * h * 3 // 2
rd.p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-noautorotate", "-i", a.clip,
                         "-vf", f"scale_cuda={w}:{h}:format=nv12,hwdownload,format=nv12", "-f", "rawvideo", "-"],
                        stdout=subprocess.PIPE, bufsize=0)
rd.free, rd.full = queue.Queue(), queue.Queue(8)
for _ in range(9):
    rd.free.put(torch.empty(rd.size, dtype=torch.uint8).pin_memory())
rd.th = threading.Thread(target=rd._run, daemon=True); rd.th.start()
model = YOLO(a.model)
FI, TI, BX, KP = [], [], [], []; t0 = time.time(); DW = DH = None; k = -1
reg = [int(v) for v in a.region.split(",")] if a.region else None
with torch.inference_mode():
    for k, nv in enumerate(rd):
        rgb = torch.rot90(STX.nv12_to_rgb(nv, w, h, full), k_rot, dims=(1, 2)) if k_rot else STX.nv12_to_rgb(nv, w, h, full)
        DH, DW = int(rgb.shape[1] * sx), int(rgb.shape[2] * sx)
        ox = oy = 0
        if reg:
            x0, y0, x1, y1 = [int(round(v / sx)) for v in reg]; rgb = rgb[:, y0:y1, x0:x1]; ox, oy = x0, y0
        bgr = (rgb.flip(0).permute(1, 2, 0) * 255).byte().cpu().numpy()
        res = model.track(bgr, persist=True, imgsz=1280, half=True, verbose=False, tracker="bytetrack.yaml", classes=[0], conf=0.25)[0]
        if res.boxes is not None and res.boxes.id is not None and len(res.boxes):
            FI += [k] * len(res.boxes); TI += list(res.boxes.id.int().cpu().numpy())
            BX.append((res.boxes.xyxy.cpu().numpy() + [ox, oy, ox, oy]) * sx)
            KP.append((res.keypoints.data.cpu().numpy() + [ox, oy, 0]) * [sx, sx, 1])
        if k % 600 == 0:
            print(f"  {k}/{n} {k / max(time.time() - t0, 1e-6):.1f} fps", flush=True)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
np.savez(a.out, fps=fps, frame_w=DW, frame_h=DH, rotation=a.rotation, region=reg or [0, 0, DW, DH],
         frame_idx=np.int32(FI), track_id=np.int32(TI),
         box=np.float32(np.concatenate(BX)) if BX else np.zeros((0, 4), np.float32),
         kp=np.float32(np.concatenate(KP)) if KP else np.zeros((0, 17, 3), np.float32))
print(f"{k + 1} frames, {len(TI)} detections, {len(set(TI))} tracks, {(k + 1) / (time.time() - t0):.1f} fps -> {a.out}")
