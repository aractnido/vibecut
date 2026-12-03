import sys, subprocess, os
from PIL import Image, ImageDraw, ImageFont
src, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]); ts = [float(v) for v in sys.argv[4:]]
tw, th = 2560 // cols, 1440 // cols; f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 30)
im = Image.new("RGB", (tw * cols, th * ((len(ts) + cols - 1) // cols)))
for i, t in enumerate(ts):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-vf", f"scale={tw}:{th}", "$VIBECUT_SHOW_ROOT/_derived/check/own/11/_g.jpg"], check=True)
    g = Image.open("$VIBECUT_SHOW_ROOT/_derived/check/own/11/_g.jpg"); d = ImageDraw.Draw(g); lab = f"{int(t // 60)}:{t % 60:05.2f}"
    d.rectangle([0, th - 40, 14 + f.getlength(lab), th], fill=(0, 0, 0)); d.text((7, th - 37), lab, font=f, fill=(255, 230, 0))
    im.paste(g, ((i % cols) * tw, (i // cols) * th))
im.save(out, quality=88); os.remove("$VIBECUT_SHOW_ROOT/_derived/check/own/11/_g.jpg")
