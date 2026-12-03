import subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont
src = sys.argv[1]; out = sys.argv[2]; ts = [float(v) for v in sys.argv[3].split(",")]; cols = int(sys.argv[4]) if len(sys.argv) > 4 else 4
tw, th = 640, 360; ims = []
for t in ts:
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-vf", f"scale={tw}:{th}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    im = Image.frombytes("RGB", (tw, th), p.stdout); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 92, 26], fill=(0, 0, 0)); d.text((5, 4), f"{t:.2f}", fill=(255, 255, 0), font=ImageFont.truetype("arial.ttf", 18)); ims.append(im)
rows = (len(ims) + cols - 1) // cols; S = Image.new("RGB", (cols * tw, rows * th))
for i, im in enumerate(ims): S.paste(im, ((i % cols) * tw, (i // cols) * th))
S.save(out, quality=88); print(out)
