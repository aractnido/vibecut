import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
src = r"$VIBECUT_SHOW_ROOT/_derived/ReviewCine/22-Sweet Child O' Mine.lyrics.mp4"
ts = [float(v) for v in sys.argv[1].split(",")]; out = sys.argv[2]; full = sys.argv[3].split(",") if len(sys.argv) > 3 else []
tw, th, cols = 640, 360, 4; ims = []
for t in ts:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (2560, 1440), raw)
    if f"{t:g}" in full: im.save(f"full_{t:.2f}.jpg", quality=90)
    im = im.resize((tw, th), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 92, 26], fill=(0, 0, 0)); d.text((5, 4), f"{t:.2f}", fill=(255, 255, 0), font=ImageFont.truetype("arial.ttf", 18)); ims.append(im)
rows = (len(ims) + cols - 1) // cols; S = Image.new("RGB", (cols * tw, rows * th))
for i, im in enumerate(ims): S.paste(im, ((i % cols) * tw, (i // cols) * th))
S.save(out, quality=88); print(out)
