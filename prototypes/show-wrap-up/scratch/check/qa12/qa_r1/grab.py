import subprocess, sys, os, json
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\12-Rock you like a Hurricane.mp4"
OUT = r"$VIBECUT_SHOW_ROOT\_derived\check\qa12\qa_r1"
FR = os.path.join(OUT, "frames"); os.makedirs(FR, exist_ok=True)
W, H = 960, 540
def grab(t):
    p = os.path.join(FR, f"f{t:07.3f}.jpg")
    if not os.path.exists(p):
        txt = f"{t:.2f}".replace(":", r"\:")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1", "-vf",
                        f"scale={W}:{H},drawtext=fontfile='C\:/Windows/Fonts/segoeuib.ttf':text='{txt}':fontsize=30:fontcolor=yellow:borderw=3:x=10:y=10",
                        "-q:v", "3", p], check=True)
    return p
def sheet(name, times, cols=4):
    with ThreadPoolExecutor(8) as ex: ps = list(ex.map(grab, times))
    rows = (len(ps) + cols - 1) // cols
    S = Image.new("RGB", (cols * W, rows * H))
    for i, p in enumerate(ps):
        S.paste(Image.open(p), ((i % cols) * W, (i // cols) * H))
    S.save(os.path.join(OUT, name + ".jpg"), quality=85)
    print(name, len(ps))
if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    for name, ts in spec.items(): sheet(name, ts)
