import subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\12-Rock you like a Hurricane.mp4"
W, H, R = 640, 360, 4
p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", V,
                    "-vf", f"fps={R},scale_cuda={W}:{H}:format=yuv420p,hwdownload,format=yuv420p,format=rgb24", "-f", "rawvideo", "-"],
                   capture_output=True)
a = np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W, 3)
np.save("lowres.npy", a)
print(a.shape)
