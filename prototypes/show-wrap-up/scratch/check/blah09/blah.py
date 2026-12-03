from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
src = Image.open(r"$VIBECUT_SHOW_ROOT\_derived\check\design09\05-bah-71.60-g2.png").convert("RGB")
raw = Image.open(r"$VIBECUT_SHOW_ROOT\_derived\check\design09\work\05-bah-71.60-g2.jpg").convert("RGB").resize(src.size)
W, H = src.size
img = src.copy()
img.paste(img.crop((900, H - 190, 1700, H - 95)), (900, H - 95))   # drop the QA label (copy the dark strip above it)
F = r"C:\Windows\Fonts\comicbd.ttf"
lay = Image.new("RGBA", img.size, (0, 0, 0, 0))

def word(text, cx, cy, size, ang, fill):
    f = ImageFont.truetype(F, size)
    b = f.getbbox(text)
    w, h = b[2] - b[0] + 40, b[3] - b[1] + 40
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    d.text((20 - b[0], 20 - b[1]), text, font=f, fill=fill, stroke_width=max(4, size // 12), stroke_fill=(20, 12, 30, 255))
    t = t.rotate(ang, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", t.size, (0, 0, 0, 0)); sh.putalpha(t.split()[3].filter(ImageFilter.GaussianBlur(8)).point(lambda a: a * 0.6))
    lay.alpha_composite(sh, (int(cx - t.width / 2 + 6), int(cy - t.height / 2 + 8)))
    lay.alpha_composite(t, (int(cx - t.width / 2), int(cy - t.height / 2)))

def puff(x, y, r, col):
    d = ImageDraw.Draw(lay)
    d.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=(20, 12, 30, 255), width=3)

VENUE, AMBER, WHITE = (201, 242, 75, 255), (255, 176, 40, 255), (250, 250, 245, 255)
# left friend: mouth ~ (1035, 905), facing right -> words drift up-right
L = [(1150, 855, 66, 10, WHITE, "blah"), (1250, 700, 88, 14, VENUE, "blah"), (1320, 560, 110, 8, AMBER, "blah!")]
# right friend: mouth ~ (1930, 990), facing left -> words drift up-left
R = [(1790, 960, 66, -10, WHITE, "blah"), (1745, 830, 84, -14, VENUE, "blah")]
for x, y, s, a, c, t in L:
    word(t, x, y, s, a, c)
for x, y, s, a, c, t in R[:2]:
    word(t, x, y, s, a, c)
word("blah blah", 1690, 705, 90, -8, AMBER)
for x, y, r in [(1062, 892, 7), (1085, 878, 10)]:
    puff(x, y, r, WHITE)
for x, y, r in [(1897, 982, 7), (1874, 968, 10)]:
    puff(x, y, r, WHITE)
img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
img.save(r"$VIBECUT_SHOW_ROOT\_derived\check\blah09\blah-blah-09-v2.png")
print(img.size)
