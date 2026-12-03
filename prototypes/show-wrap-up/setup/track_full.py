"""Every-frame pose tracks for one song on every camera (the band leader 2026-11-27, Creep: "one file per camera with your head
and body per frame in source pixels ... run it in GPU").

GPU: NVDEC + scale_cuda -> NV12 (1920 wide for 4K sources), YUV->RGB on the GPU (stage_text helpers), YOLO11x-pose +
ByteTrack (ultralytics, CUDA, half) on every frame. Output keeps ALL tracks; picking the band leader is a second step.
Out: _derived/people_full/<Cam>/<clip>.npz: fps, frame_w, frame_h (source px), frame_idx, track_id, box [N,4],
kp [N,17,3] -- boxes and keypoints in SOURCE pixels.
Usage: python setup/track_full.py 15"""
import glob, os, subprocess, sys, time
import numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import stage_text as STX
from ultralytics import YOLO

ROOT = r"$VIBECUT_SHOW_ROOT"
NUM = sys.argv[1]
CAMS = {"GoPro1": "media",   # 2026-11-30: corrected GoPro1 lives in _derived/media/GoPro1
         "GoPro2": "corrected", "Nikon": "media", "Phone1": "stabilized", "Phone2": "stabilized",
        "Phone3": "stabilized"}
OUT = os.path.join(ROOT, "_derived", "people_full")
MODEL = r"$VIBECUT_REPO\scripts\yolo11x-pose.pt"


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,avg_frame_rate,color_range:format=duration", "-of", "default=nw=1", p],
                       capture_output=True, text=True).stdout
    d = dict(l.split("=", 1) for l in r.strip().splitlines() if "=" in l)
    a, b = d["avg_frame_rate"].split("/")
    return int(d["width"]), int(d["height"]), float(a) / float(b), float(d["duration"]), d.get("color_range") in ("pc", "full")


def run(path, out):
    W, H, fps, dur, full = probe(path)
    w = min(W, 1920)
    w -= w % 2
    h = int(round(H * w / W / 2)) * 2
    n = int(dur * fps)
    sx, sy = W / w, H / h
    model = YOLO(MODEL)
    rd = STX.NV12Reader.__new__(STX.NV12Reader)            # same reader, but scaled on the GPU by scale_cuda
    import queue, threading
    rd.W, rd.H, rd.n, rd.size = w, h, n, w * h * 3 // 2
    rd.p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", path,
                             "-vf", f"scale_cuda={w}:{h}:format=nv12,hwdownload,format=nv12", "-f", "rawvideo", "-"],
                            stdout=subprocess.PIPE, bufsize=0)
    rd.free, rd.full = queue.Queue(), queue.Queue(8)
    for _ in range(9):
        rd.free.put(torch.empty(rd.size, dtype=torch.uint8).pin_memory())
    rd.th = threading.Thread(target=rd._run, daemon=True)
    rd.th.start()
    FI, TI, BX, KP = [], [], [], []
    t0 = time.time()
    k = -1
    for k, nv in enumerate(rd):
        rgb = STX.nv12_to_rgb(nv, w, h, full)
        bgr = (rgb.flip(0).permute(1, 2, 0) * 255).byte().cpu().numpy()
        r = model.track(bgr, persist=True, imgsz=1280, half=True, verbose=False, tracker="bytetrack.yaml",
                        classes=[0], conf=0.25)[0]
        if r.boxes is not None and r.boxes.id is not None and len(r.boxes):
            ids = r.boxes.id.int().cpu().numpy()
            bx = r.boxes.xyxy.cpu().numpy() * [sx, sy, sx, sy]
            kp = r.keypoints.data.cpu().numpy() * [sx, sy, 1]
            FI += [k] * len(ids)
            TI += list(ids)
            BX.append(bx)
            KP.append(kp)
        if k % 600 == 0:
            print(f"  {os.path.basename(path)} {k}/{n} {k / max(time.time() - t0, 1e-6):.1f} fps", flush=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    np.savez(out, fps=fps, frame_w=W, frame_h=H, frame_idx=np.int32(FI), track_id=np.int32(TI),
             box=np.float32(np.concatenate(BX)) if BX else np.zeros((0, 4), np.float32),
             kp=np.float32(np.concatenate(KP)) if KP else np.zeros((0, 17, 3), np.float32))
    print(f"{os.path.basename(path)}: {k + 1} frames, {len(TI)} detections, {len(set(TI))} tracks, "
          f"{(k + 1) / (time.time() - t0):.1f} fps -> {out}", flush=True)


ONLY = sys.argv[2:]                                          # optional camera filter, e.g. GoPro1
for cam, kind in CAMS.items():
    if ONLY and cam not in ONLY:
        continue
    for p in sorted(glob.glob(os.path.join(ROOT, "_derived", kind, cam, f"{NUM}-*"))):
        out = os.path.join(OUT, cam, os.path.splitext(os.path.basename(p))[0] + ".npz")
        if os.path.exists(out):
            print("exists", out)
            continue
        run(p, out)
