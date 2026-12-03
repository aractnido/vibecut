"""Song 13, GoPro1: the microphone on its stand that stands in front of the left word of the light string, as a fixed mask (the same method
as setup/mic_mask_13.py for the Nikon: SAM 2.1 large with points along it, on a 3x enlarged crop, on 6 moments of the song + the song-long
median; a pixel belongs to the mic when most agree). Out: setup/layers/assets_13/occluder_gopro1_mic.png (3342x1880) and a check picture.
Usage: <gpu python> setup/mic_mask_13_gopro1.py"""
import subprocess
import numpy as np, cv2
from ultralytics import SAM
R = r"$VIBECUT_SHOW_ROOT"; SRC = R + r"\_derived\media\GoPro1\13-Separate Ways.mp4"; O = R + r"\_derived\check\own\13"; WC, HC = 3342, 1880
X0, Y0, X1, Y1, S = 2240, 740, 2500, 1100, 3
POS = [(2366, 822), (2372, 850), (2374, 880), (2367, 920), (2358, 960), (2350, 1000), (2344, 1030)]   # capsule, clip, stand
NEG = [(2290, 850), (2450, 850), (2320, 770), (2430, 960), (2280, 1000), (2420, 780)]
sam = SAM(R + r"\_derived\people_seg\models\sam2.1_l.pt"); frames = []
for t in (30, 90, 150, 210, 270, 320):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t + 0.2:.2f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    frames.append(np.frombuffer(raw, np.uint8).reshape(HC, WC, 3))
frames.append(cv2.imread(O + r"\st\fit_curtain_gopro1_med.png")); votes = np.zeros(((Y1 - Y0) * S, (X1 - X0) * S), np.float32)
pts = [[(x - X0) * S, (y - Y0) * S] for x, y in POS + NEG]; lab = [1] * len(POS) + [0] * len(NEG)
for f in frames:
    c = cv2.resize(f[Y0:Y1, X0:X1], None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
    r = sam(c, points=[pts], labels=[lab], device=0, verbose=False)[0]
    if r.masks is not None:
        votes += r.masks.data[0].cpu().numpy().astype(np.float32)
core = (votes >= 0.5 * len(frames)).astype(np.uint8); core = cv2.morphologyEx(core, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
small = cv2.resize(core * 255, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA); mask = np.zeros((HC, WC), np.uint8); mask[Y0:Y1, X0:X1] = small
mask = cv2.GaussianBlur(cv2.dilate(mask, np.ones((3, 3), np.uint8)), (0, 0), 1.0); cv2.imwrite(R + r"\setup\layers\assets_13\occluder_gopro1_mic.png", mask)
c = cv2.convertScaleAbs(cv2.resize(frames[-1][Y0:Y1, X0:X1], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), alpha=1.7, beta=18); c2 = c.copy()
e = cv2.Canny(cv2.resize(mask[Y0:Y1, X0:X1], None, fx=2, fy=2), 60, 160); c2[e > 0] = (0, 255, 255)
cv2.imwrite(O + r"\mic_mask_check_gopro1.jpg", np.hstack([c, c2]), [cv2.IMWRITE_JPEG_QUALITY, 88]); ys, xs = np.nonzero(mask > 128)
print("ok: mic mask", int((mask > 128).sum()), "px; x", int(xs.min()), "-", int(xs.max()), "y", int(ys.min()), "-", int(ys.max()), "| votes per picture area", [int((votes >= k).sum() / S / S) for k in (1, 4, 7)])
