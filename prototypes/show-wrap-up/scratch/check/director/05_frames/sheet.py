import sys, glob
from PIL import Image, ImageDraw, ImageFont
pat, out, cols, tw = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
fs = sorted(glob.glob(pat))
ims = [Image.open(f) for f in fs]
th = int(tw * ims[0].height / ims[0].width)
rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (cols * tw, rows * th), "black"); d = ImageDraw.Draw(S)
f = ImageFont.truetype("arial.ttf", 22)
for i, (p, im) in enumerate(zip(fs, ims)):
    x, y = (i % cols) * tw, (i // cols) * th
    S.paste(im.resize((tw, th)), (x, y)); d.text((x + 6, y + 4), p.split("\\")[-1].split("/")[-1][:-4], fill="yellow", font=f)
S.save(out, quality=85)
