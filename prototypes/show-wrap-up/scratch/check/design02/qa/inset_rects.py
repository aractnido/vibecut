"""Measure the GoPro1 inset picture rectangle per sampled frame (GPU decode, 3 fps, gray), report vs the safe rect."""
import subprocess, numpy as np, json, sys
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\02-Hit Me With Your Best Shot.mp4"
W, H, FPS_S = 2560, 1440, 3
cmd = ["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", V, "-vf", f"fps={FPS_S},format=gray", "-f", "rawvideo", "-"]
p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
out = []
k = 0
while True:
    b = p.stdout.read(W * H)
    if len(b) < W * H:
        break
    a = np.frombuffer(b, np.uint8).reshape(H, W).astype(np.float32)
    t = k / FPS_S
    k += 1
    gy = np.abs(np.diff(a, axis=0))[:, 900:2000].mean(1)
    gx = np.abs(np.diff(a, axis=1))[300:1100].mean(0)
    top = int(np.argmax(gy[20:400])) + 20
    left = int(np.argmax(gx[20:1000])) + 20
    right = int(np.argmax(gx[1500:2540])) + 1500
    out.append((round(t, 2), top, float(gy[top]), left, float(gx[left]), right, float(gx[right])))
json.dump(out, open(sys.argv[1], "w"))
print(len(out))
