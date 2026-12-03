"""grab song-time frames from a camera (cams_NN offsets), optional crop rect, tile with labels. usage: grab.py NN out.jpg cols cam:t[:x0,y0,x1,y1][:label] ..."""
import json, subprocess, sys, io
from PIL import Image, ImageDraw, ImageFont
NN, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3])
C = json.load(open(rf"$VIBECUT_SHOW_ROOT\_derived\overnight\cams_{NN}.json"))["cams"]
ims = []
for it in sys.argv[4:]:
    parts = it.split(":"); cam, t = parts[0], float(parts[1]); rect = parts[2] if len(parts) > 2 and parts[2] else None
    lab = parts[3] if len(parts) > 3 else f"{cam} {t}"
    segs = C[cam]; p, off = segs[-1][0], segs[-1][1]
    for q, o, a, b in segs:
        if a <= t < b: p, off = q, o; break
    vf = "scale=640:-2"
    if rect:
        x0, y0, x1, y1 = map(int, rect.split(",")); vf = f"crop={x1-x0}:{y1-y0}:{x0}:{y0},scale=-2:360"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t - off:.3f}", "-i", p, "-frames:v", "1", "-vf", vf, "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    im = Image.open(io.BytesIO(r.stdout)).convert("RGB")
    im = im.resize((int(im.width * 360 / im.height), 360)) if im.height != 360 else im
    ImageDraw.Draw(im).text((6, 4), lab, fill=(255, 255, 0), font=ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 20)); ims.append(im)
w = max(i.width for i in ims); rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (w * cols, 360 * rows))
for k, im in enumerate(ims): S.paste(im, (w * (k % cols), 360 * (k // cols)))
S.save(out, quality=85); print(out, S.size)
