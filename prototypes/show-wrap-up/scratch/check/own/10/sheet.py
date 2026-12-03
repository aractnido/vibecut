"""Contact sheet of real frames of the lyrics render: sheet.py OUT.jpg [--w 640] t1 t2 ... (4 columns, time labels)."""
import sys, subprocess, io
from PIL import Image, ImageDraw
V = "$VIBECUT_SHOW_ROOT/_derived/ReviewCine/10-You Give Love A Bad Name.lyrics.mp4"
a = sys.argv[1:]; out = a.pop(0); w = 640
if a[0] == "--w":
    w = int(a[1]); a = a[2:]
ts = [float(x) for x in a]; h = w * 9 // 16; cols = 4; rows = (len(ts) + cols - 1) // cols
sheet = Image.new("RGB", (cols * w, rows * (h + 20)), (16, 16, 16)); d = ImageDraw.Draw(sheet)
for i, t in enumerate(ts):
    b = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    im = Image.open(io.BytesIO(b)).convert("RGB").resize((w, h), Image.LANCZOS)
    x, y = (i % cols) * w, (i // cols) * (h + 20); sheet.paste(im, (x, y)); d.text((x + 4, y + h + 4), f"{t:.2f}", fill=(255, 255, 0))
sheet.save(out, quality=88)
