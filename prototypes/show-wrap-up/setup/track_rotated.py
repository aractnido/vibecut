"""Every-frame pose tracks for a phone clip stored sideways (display rotation flag), rotated on the GPU.
Usage: python setup/track_rotated.py <clip> <out.npz> <rotation_deg>  (rotation = the file's display_matrix value)"""
import os, subprocess, sys, time, queue, threading
import numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import stage_text as STX
from ultralytics import YOLO
src, out, rot = sys.argv[1], sys.argv[2], int(sys.argv[3])
r = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,avg_frame_rate,color_range:format=duration","-of","default=nw=1",src],capture_output=True,text=True).stdout
d = dict(l.split("=",1) for l in r.strip().splitlines() if "=" in l)
W, H = int(d["width"]), int(d["height"]); a, b = d["avg_frame_rate"].split("/"); fps = float(a)/float(b); n = int(float(d["duration"])*fps)
full = d.get("color_range") in ("pc","full")
k_rot = -1 if rot == -90 else 1 if rot == 90 else 2 if abs(rot) == 180 else 0       # torch.rot90 k (-1 = clockwise)
model = YOLO(r"$VIBECUT_REPO\scripts\yolo11x-pose.pt")
rd = STX.NV12Reader(src, 0, n, W, H)
FI, TI, BX, KP = [], [], [], []; t0 = time.time(); OW = OH = None
with torch.inference_mode():
    for k, nv in enumerate(rd):
        rgb = torch.rot90(STX.nv12_to_rgb(nv, W, H, full), k_rot, dims=(1, 2))
        OH, OW = rgb.shape[1:]
        bgr = (rgb.flip(0).permute(1,2,0)*255).byte().cpu().numpy()
        res = model.track(bgr, persist=True, imgsz=1280, half=True, verbose=False, tracker="bytetrack.yaml", classes=[0], conf=0.25)[0]
        if res.boxes is not None and res.boxes.id is not None and len(res.boxes):
            FI += [k]*len(res.boxes); TI += list(res.boxes.id.int().cpu().numpy())
            BX.append(res.boxes.xyxy.cpu().numpy()); KP.append(res.keypoints.data.cpu().numpy())
        if k == 30:
            from PIL import Image; Image.fromarray((rgb.permute(1,2,0)*255).byte().cpu().numpy()).resize((OW//6, OH//6)).save(out.replace(".npz","_check.jpg"))
os.makedirs(os.path.dirname(out), exist_ok=True)
np.savez(out, fps=fps, frame_w=OW, frame_h=OH, rotation=rot, frame_idx=np.int32(FI), track_id=np.int32(TI), box=np.float32(np.concatenate(BX)), kp=np.float32(np.concatenate(KP)))
print(f"{k+1} frames {len(TI)} detections {len(set(TI))} tracks {OW}x{OH} in {time.time()-t0:.0f}s -> {out}")
