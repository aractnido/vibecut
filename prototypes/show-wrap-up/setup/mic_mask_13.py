"""Song 13, Nikon: the microphone on its boom stand right of the band sign, as a fixed mask in front of the light string and letters
(band leader 12-02: "do the same for the mic ... if we mask the mic, then we will be able to use more space and make the letters
slightly taller and also start drawing next to where the mic is"). Too thin for depth: SAM 2.1 (large) with points along it, on a
3x enlarged crop, on 6 moments of the song + the song-long median; a pixel belongs to the mic when most agree (it does not move).
Out: setup/layers/assets_13/occluder_nikon_mic.png and a check picture. Usage: <gpu python> setup/mic_mask_13.py"""
import subprocess
import numpy as np, cv2
from ultralytics import SAM
R = r"$VIBECUT_SHOW_ROOT"; SRC = R + r"\_derived\media\Nikon\13-Separate Ways.mp4"; O = R + r"\_derived\check\own\13"
X0, Y0, X1, Y1, S = 1700, 520, 2080, 1120, 3                 # the crop around the mic (Nikon source pixels) and its enlargement
POS = [(1778, 600), (1772, 660), (1800, 665), (1850, 722), (1900, 775), (1945, 822), (1985, 868), (1935, 900), (1936, 980), (1937, 1060)]   # capsule, boom, counterweight end, stand
NEG = [(1730, 760), (1850, 600), (2020, 700), (1870, 900), (2010, 1000), (1760, 900), (1720, 560), (1960, 600)]
sam = SAM(R + r"\_derived\people_seg\models\sam2.1_l.pt"); frames = []
for t in (30, 90, 150, 210, 270, 320):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t + 4.617:.2f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    frames.append(np.frombuffer(raw, np.uint8).reshape(2160, 3840, 3))
frames.append(cv2.imread(O + r"\st\fit_curtain_nikon_med.png")); votes = np.zeros(((Y1 - Y0) * S, (X1 - X0) * S), np.float32)
pts = [[(x - X0) * S, (y - Y0) * S] for x, y in POS + NEG]; lab = [1] * len(POS) + [0] * len(NEG)
for f in frames:
    c = cv2.resize(f[Y0:Y1, X0:X1], None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
    r = sam(c, points=[pts], labels=[lab], device=0, verbose=False)[0]
    if r.masks is not None:
        votes += r.masks.data[0].cpu().numpy().astype(np.float32)
core = (votes >= 0.5 * len(frames)).astype(np.uint8); core = cv2.morphologyEx(core, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
small = cv2.resize(core * 255, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA); mask = np.zeros((2160, 3840), np.uint8); mask[Y0:Y1, X0:X1] = small
mask = cv2.GaussianBlur(cv2.dilate(mask, np.ones((3, 3), np.uint8)), (0, 0), 1.0); cv2.imwrite(R + r"\setup\layers\assets_13\occluder_nikon_mic.png", mask)
im = cv2.imread(O + r"\st\at_nikon.png")[Y0:Y1, X0:X1]; c = cv2.convertScaleAbs(cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), alpha=1.7, beta=18); c2 = c.copy()
e = cv2.Canny(cv2.resize(mask[Y0:Y1, X0:X1], None, fx=2, fy=2), 60, 160); c2[e > 0] = (0, 255, 255)
cv2.imwrite(O + r"\mic_mask_check.jpg", np.hstack([c, c2]), [cv2.IMWRITE_JPEG_QUALITY, 88]); ys, xs = np.nonzero(mask > 128)
print("ok: mic mask", int((mask > 128).sum()), "px; x", int(xs.min()), "-", int(xs.max()), "y", int(ys.min()), "-", int(ys.max()), "| votes per picture area", [int((votes >= k).sum() / S / S) for k in (1, 4, 7)])
