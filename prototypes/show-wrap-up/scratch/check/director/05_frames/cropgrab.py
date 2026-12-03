import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
R = r"$VIBECUT_SHOW_ROOT"; OFF = {"GoPro1": 0.0, "GoPro2": 1.142}
cam, ts, box, od = sys.argv[1], [float(x) for x in sys.argv[2].split(",")], [int(v) for v in sys.argv[3].split(",")], sys.argv[4]
x0, y0, x1, y1 = box
src = R + rf"\_derived\media\{cam}\05-You Shook Me All Night Long.mp4"
os.makedirs(od, exist_ok=True)
def g(t):
    out = os.path.join(od, f"{cam}_{t:07.2f}.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t-OFF[cam]:.3f}", "-i", src, "-frames:v", "1",
                    "-vf", f"crop={x1-x0}:{y1-y0}:{x0}:{y0},scale=720:-1", "-q:v", "3", out], check=True)
with ThreadPoolExecutor(8) as ex: list(ex.map(g, ts))
