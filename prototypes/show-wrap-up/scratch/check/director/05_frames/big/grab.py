"""grab.py cam t1,t2,... [w] -> 05_frames/<cam>_<t>.jpg (GPU decode, raw media, song time)."""
import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
R = r"$VIBECUT_SHOW_ROOT"; O = R + r"\_derived\check\director\05_frames\big"
OFF = {"GoPro1": 0.0, "GoPro2": 1.142}
cam = sys.argv[1]; ts = [float(x) for x in sys.argv[2].split(",")]; w = int(sys.argv[3]) if len(sys.argv) > 3 else 1920
src = R + rf"\_derived\media\{cam}\05-You Shook Me All Night Long.mp4"
def g(t):
    out = O + rf"\{cam}_{t:07.2f}.jpg"
    if os.path.exists(out): return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t-OFF[cam]:.3f}", "-i", src, "-frames:v", "1",
                    "-vf", f"scale={w}:-1", "-q:v", "3", out], check=True)
with ThreadPoolExecutor(8) as ex: list(ex.map(g, ts))
