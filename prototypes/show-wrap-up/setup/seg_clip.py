"""Person masks (YOLO11x-seg + ByteTrack) for any clip, display orientation, GPU decode. Same output format as
nikon_seg.py. Usage: python setup/seg_clip.py <clip> <out.npz> <W> <H>  (W, H = display size to analyse at)"""
import os, subprocess, sys, numpy as np, torch
from ultralytics import YOLO
clip, out, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
MW, MH = W // 4, H // 4
r = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=avg_frame_rate","-of","csv=p=0",clip],capture_output=True,text=True).stdout.split()[0].strip(",").split("/")
FPS = float(r[0]) / float(r[1])
model = YOLO(r"$VIBECUT_SHOW_ROOT\_derived\people_seg\Nikon\yolo11x-seg.pt" if os.path.exists(r"$VIBECUT_SHOW_ROOT\_derived\people_seg\Nikon\yolo11x-seg.pt") else "yolo11x-seg.pt")
dec = subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-i",clip,"-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE,bufsize=W*H*3*4)
F_, T, B, M = [], [], [], []; k = 0
while True:
    buf = dec.stdout.read(W*H*3)
    if len(buf) < W*H*3: break
    img = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    res = model.track(img, persist=True, classes=[0], conf=0.25, imgsz=1280, retina_masks=False, verbose=False, tracker="bytetrack.yaml", half=True)[0]
    if res.boxes is not None and res.boxes.id is not None and res.masks is not None:
        mk = (torch.nn.functional.interpolate(res.masks.data[:, None].float(), size=(MH, MW), mode="bilinear")[:, 0] > 0.5).cpu().numpy()
        for j in range(len(res.boxes)):
            F_.append(k); T.append(int(res.boxes.id[j])); B.append(res.boxes.xyxy[j].cpu().numpy()); M.append(np.packbits(mk[j]))
    k += 1
os.makedirs(os.path.dirname(out), exist_ok=True)
np.savez_compressed(out, fps=FPS, frame_w=W, frame_h=H, mask_w=MW, mask_h=MH, frame_idx=np.array(F_), track_id=np.array(T), box=np.array(B), mask=np.array(M))
print(k, "frames", len(F_), "instances ->", out)
