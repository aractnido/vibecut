import subprocess, sys, io
from PIL import Image, ImageDraw, ImageFont
# args: out cols item... ; item = label|file|time
out, cols = sys.argv[1], int(sys.argv[2]); items = [a.split("|") for a in sys.argv[3:]]
ims = []
for lab, f, t in items:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", t, "-i", f, "-frames:v", "1", "-vf", "scale=640:360", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    im = Image.open(io.BytesIO(r.stdout)).convert("RGB"); d = ImageDraw.Draw(im)
    d.text((8, 6), lab, fill=(255, 255, 0), font=ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 22)); ims.append(im)
rows = (len(ims) + cols - 1) // cols; S = Image.new("RGB", (640 * cols, 360 * rows))
for k, im in enumerate(ims): S.paste(im, (640 * (k % cols), 360 * (k // cols)))
S.save(out, quality=88); print(out)
