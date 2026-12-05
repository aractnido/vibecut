"""The lyrics version's thumbnail: the published square thumbnail plus a 'WITH LYRICS' tag (venue green pill, right side, above the
venue logo). Usage: python setup/thumb_tag.py <in.jpg> <out.jpg>"""
import sys
from PIL import Image, ImageDraw, ImageFont
im = Image.open(sys.argv[1]).convert("RGB"); N = im.size[0]; d = ImageDraw.Draw(im)
f = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 58)
try:
    f.set_variation_by_name("Bold Condensed")
except Exception:
    pass
txt = "WITH LYRICS"; sp = 5; tw = sum(d.textlength(c, font=f) for c in txt) + sp * (len(txt) - 1); px, py = 30, 14; h = 58 + 2 * py
x1 = N - 48; x0 = x1 - tw - 2 * px; y0 = 1040; d.rounded_rectangle((x0, y0, x1, y0 + h), 14, fill=(167, 203, 68))
x = x0 + px
for c in txt:
    d.text((x, y0 + h / 2 + 2), c, font=f, fill=(8, 12, 6), anchor="lm"); x += d.textlength(c, font=f) + sp
im.save(sys.argv[2], quality=93)
