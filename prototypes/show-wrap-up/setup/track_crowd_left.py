"""Crowd material for Creep (the band leader 2026-11-27): "use GoPro1's original for the crowd -- cut it vertically by half and
process only the left side where you could zoom and do your work."

Source: _derived/media/GoPro1src/15-Creep.mp4 (byte-identical to The archive Library\\...\\GoPro1\\15-Creep.mp4; the local
copy is used so The archive isn't read). 3840x2160 HEVC, song time = file time (it is the anchor).
GPU: NVDEC -> NV12 -> RGB on CUDA; the LEFT HALF (x 0-1920) goes to YOLO11x-pose + ByteTrack every frame (half, CUDA).
Per frame and person: box + 17 keypoints in FULL-FRAME source px. Per second: people count, faces toward the camera,
motion energy (mean keypoint speed, a dancing/jumping proxy), the crowd's bounding box: what a crowd zoom can frame.
Out: _derived/people_full/GoPro1src_left/15-Creep.npz, _derived/check/crowd15/activity.json + sheet."""
import json, os, subprocess, sys, time
import numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import stage_text as STX
from ultralytics import YOLO

ROOT = r"$VIBECUT_SHOW_ROOT"
SRC = os.path.join(ROOT, "_derived", "media", "GoPro1src", "15-Creep.mp4")
OUT = os.path.join(ROOT, "_derived", "people_full", "GoPro1src_left", "15-Creep.npz")
CHK = os.path.join(ROOT, "_derived", "check", "crowd15")
os.makedirs(os.path.dirname(OUT), exist_ok=True); os.makedirs(CHK, exist_ok=True)
W, H = 3840, 2160
r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate,color_range:format=duration",
                    "-of", "default=nw=1", SRC], capture_output=True, text=True).stdout
d = dict(l.split("=", 1) for l in r.strip().splitlines() if "=" in l)
a, b = d["avg_frame_rate"].split("/"); fps = float(a) / float(b); n = int(float(d["duration"]) * fps)
full = d.get("color_range") in ("pc", "full")
model = YOLO(r"$VIBECUT_REPO\scripts\yolo11x-pose.pt")
rd = STX.NV12Reader(SRC, 0, n, W, H)
FI, TI, BX, KP = [], [], [], []
t0 = time.time()
with torch.inference_mode():
    for k, nv in enumerate(rd):
        rgb = STX.nv12_to_rgb(nv, W, H, full)[:, :, : W // 2]              # left half only
        bgr = (rgb.flip(0).permute(1, 2, 0) * 255).byte().cpu().numpy()
        res = model.track(bgr, persist=True, imgsz=1280, half=True, verbose=False, tracker="bytetrack.yaml", classes=[0], conf=0.25)[0]
        if res.boxes is not None and res.boxes.id is not None and len(res.boxes):
            FI += [k] * len(res.boxes); TI += list(res.boxes.id.int().cpu().numpy())
            BX.append(res.boxes.xyxy.cpu().numpy()); KP.append(res.keypoints.data.cpu().numpy())
        if k % 900 == 0:
            print(f"  {k}/{n} {k / max(1e-6, time.time() - t0):.1f} fps", flush=True)
FI, TI = np.int32(FI), np.int32(TI)
BX = np.float32(np.concatenate(BX)); KP = np.float32(np.concatenate(KP))
np.savez(OUT, fps=fps, frame_w=W, frame_h=H, region=[0, 0, W // 2, H], frame_idx=FI, track_id=TI, box=BX, kp=KP)
# per-second activity
act = []
for s in range(int(n / fps)):
    m = (FI >= s * fps) & (FI < (s + 1) * fps)
    if not m.any():
        act.append({"t": s, "people": 0}); continue
    fr = FI[m]; ids = TI[m]; kp = KP[m]; bx = BX[m]
    cnt = int(np.median(np.bincount(fr - fr.min())))
    faces = float(((kp[:, 1, 2] > 0.3) & (kp[:, 2, 2] > 0.3)).mean())
    sp = []
    for t_ in np.unique(ids):
        mm = ids == t_
        if mm.sum() < 3: continue
        p = kp[mm][:, :, :2]; c = kp[mm][:, :, 2] > 0.3
        dv = np.linalg.norm(np.diff(p, axis=0), axis=2)[c[1:] & c[:-1]]
        hgt = np.median(bx[mm][:, 3] - bx[mm][:, 1])
        if len(dv): sp.append(float(np.median(dv) / max(hgt, 1) * fps))
    act.append({"t": s, "people": cnt, "faces_share": round(faces, 2), "motion": round(float(np.mean(sp)) if sp else 0.0, 3),
                "box": [round(float(v), 0) for v in (bx[:, 0].min(), bx[:, 1].min(), bx[:, 2].max(), bx[:, 3].max())]})
json.dump({"fps": fps, "region": [0, 0, W // 2, H], "per_second": act}, open(os.path.join(CHK, "activity.json"), "w"), indent=0)
print(f"{n} frames, {len(TI)} detections, {len(set(TI))} tracks in {time.time() - t0:.0f} s -> {OUT}")
