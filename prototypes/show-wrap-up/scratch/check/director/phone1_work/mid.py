"""mid.py NN t1 t2 ... : frames of the rendered no-lyrics video at those song times -> one strip (for checking a shot's start/mid/end)."""
import sys, glob, subprocess, io, json
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; n = sys.argv[1]; ts = [float(x) for x in sys.argv[2:]]
vid = sorted(glob.glob(R + rf"\_derived\ReviewCine-nolyrics\{n}-*.mp4"), key=len)[0]
S0 = json.load(open(R + rf"\_derived\check\director\{n}-plan.json", encoding="utf-8")).get("start_at", 0)
ims = []
for t in ts:
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t - S0:.3f}", "-i", vid, "-frames:v", "1", "-vf", "scale=640:-2", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True)
    ims.append(Image.open(io.BytesIO(r.stdout)).convert("RGB"))
cols = 4; rows = (len(ims) + 3) // 4; S = Image.new("RGB", (640 * cols, 360 * rows)); d = ImageDraw.Draw(S); f = ImageFont.truetype("arial.ttf", 22)
for i, (t, im) in enumerate(zip(ts, ims)):
    S.paste(im, ((i % 4) * 640, (i // 4) * 360)); d.text(((i % 4) * 640 + 6, (i // 4) * 360 + 6), f"{t:.2f}", fill=(255, 255, 0), font=f)
S.save(R + rf"\_derived\check\director\phone1_work\mid_{n}.jpg", quality=85); print("ok")
