"""Song 13, Nikon: the hanging PA speaker's shape, as a fixed mask in front of the light string (band leader 12-02: the depth outline of
one frame was "kind of off, because the smoke made you think the PA is wobbly"). The speaker is rigid and convex, the haze is not:
relative depth (Video Depth Anything, vits) on 12 moments across the song plus the song-long median picture; the speaker = the near
blob in the upper-left; a pixel belongs to it when most moments agree; the result is its convex outline (straight edges).
Out: setup/layers/assets_13/occluder_nikon_pa.png (+ .json polygon) and a check picture. Usage: <gpu python> setup/pa_mask_13.py"""
import json, subprocess, sys
import numpy as np, cv2, torch
VDA = r"$VIBECUT_LIBRARY\.agents\stage-movement-analysis\assets\video-depth-anything"; sys.path.insert(0, VDA)
from video_depth_anything.video_depth import VideoDepthAnything
R = r"$VIBECUT_SHOW_ROOT"; SRC = R + r"\_derived\media\Nikon\13-Separate Ways.mp4"; O = R + r"\_derived\check\own\13"; W, H = 1280, 720
m = VideoDepthAnything(encoder="vits", features=64, out_channels=[48, 96, 192, 384]); m.load_state_dict(torch.load(VDA + r"\checkpoints\video_depth_anything_vits.pth", map_location="cpu"), strict=True); m = m.to("cuda").eval()
frames = []
for t in np.linspace(25, 320, 12):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t + 4.617:.2f}", "-i", SRC, "-frames:v", "1", "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    frames.append(np.frombuffer(raw, np.uint8).reshape(H, W, 3))
frames.append(cv2.cvtColor(cv2.resize(cv2.imread(O + r"\st\fit_curtain_nikon_med.png"), (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)); votes = np.zeros((H, W), np.float32)
for f in frames:
    d, _ = m.infer_video_depth(np.stack([f] * 32), 30, input_size=518, device="cuda", fp32=False); d = np.asarray(d[16], np.float32)
    far = np.median(d[60:200, 760:1200]); roi = d[:260, :720]; b = (d > far + 0.35 * (np.percentile(roi, 99) - far)).astype(np.uint8); b[260:, :] = 0; b[:, 720:] = 0
    n, lab, st, cen = cv2.connectedComponentsWithStats(b)
    if n > 1:
        votes += lab == 1 + int(np.argmax(st[1:, 4]))
core = (votes >= 0.6 * len(frames)).astype(np.uint8); cnt = max(cv2.findContours(core, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0], key=cv2.contourArea)
hull = cv2.convexHull(cnt); poly = cv2.approxPolyDP(hull, 1.5, True)[:, 0, :].astype(float) * (3840 / W)                # straight edges, in Nikon source pixels
mask = np.zeros((2160, 3840), np.uint8); cv2.fillPoly(mask, [np.int32(poly)], 255); mask = cv2.GaussianBlur(mask, (0, 0), 2.0)
cv2.imwrite(R + r"\setup\layers\assets_13\occluder_nikon_pa.png", mask); json.dump(dict(polygon=poly.round(1).tolist(), note="Nikon source pixels; convex outline of the depth votes of 13 pictures"), open(R + r"\setup\layers\assets_13\occluder_nikon_pa.json", "w"))
im = cv2.imread(O + r"\st\at_nikon.png"); c = cv2.convertScaleAbs(im[0:700, 0:1300], alpha=1.6, beta=15); cv2.polylines(c, [np.int32(poly)], True, (0, 255, 255), 2)
c2 = cv2.convertScaleAbs(cv2.imread(O + r"\st\fit_curtain_nikon_med.png")[0:700, 0:1300], alpha=1.6, beta=15); cv2.polylines(c2, [np.int32(poly)], True, (0, 255, 255), 2)
cv2.imwrite(O + r"\pa_mask_check.jpg", np.hstack([c, c2]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print("ok", len(poly), "corners", poly.round().tolist(), "| agreement of the pictures on the blob area:", [int((votes >= k).sum()) for k in (1, 7, 13)])
