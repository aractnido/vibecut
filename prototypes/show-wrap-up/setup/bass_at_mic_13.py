"""Song 13, side camera (GoPro1): when is the bass player at his microphone? (band leader 12-02: on GoPro1 only "where i'm not
in the mic, because i'm reading and i can see my eyes reading"). YOLO11x-pose on GoPro1 at 2 fps (GPU decode, scaled to
1671x940); the bass player is the big person on the right of the frame; his head = nose / eyes / ears. Out:
_derived/check/own/13/bass_head_gopro1.json {t, x, y (source px), h (box height)} per sample. Usage: <gpu python> bass_at_mic_13.py"""
import json, subprocess
import numpy as np
from ultralytics import YOLO
R = "$VIBECUT_SHOW_ROOT"; SRC = R + "/_derived/media/GoPro1/13-Separate Ways.mp4"; OFF = 0.2; W, H, FPS = 1671, 940, 2; SC = 3342 / W
p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", SRC, "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
buf = np.frombuffer(p.stdout, np.uint8); n = len(buf) // (W * H * 3); m = YOLO(R + "/yolo11x-pose.pt"); out = []
for i in range(n):
    f = buf[i * W * H * 3:(i + 1) * W * H * 3].reshape(H, W, 3); r = m(f, imgsz=1280, device=0, verbose=False)[0]; best = None
    if r.keypoints is not None and len(r.boxes):
        for b, k, c in zip(r.boxes.xyxy.cpu().numpy(), r.keypoints.xy.cpu().numpy(), r.keypoints.conf.cpu().numpy()):
            hh = b[3] - b[1]; cx = (b[0] + b[2]) / 2
            if hh > 0.42 * H and cx > 0.66 * W and c[:5].max() > 0.3:                      # the big person on the right = the bass player
                hd = k[:5][c[:5] > 0.3].mean(0)
                if best is None or hh > best[2]:
                    best = (float(hd[0] * SC), float(hd[1] * SC), float(hh * SC))
    out.append(dict(t=round(i / FPS - OFF, 2), x=best and round(best[0]), y=best and round(best[1]), h=best and round(best[2])))
json.dump(out, open(R + "/_derived/check/own/13/bass_head_gopro1.json", "w")); ok = [o for o in out if o["x"]]
print(n, "samples,", len(ok), "with the bass player; head x median", np.median([o["x"] for o in ok]), "y median", np.median([o["y"] for o in ok]))
