# Song 12 concept B "Red Hot Chrome" mockups. Frames from ReviewCine-nolyrics (render time = song time).
import math
import sys
ONLY = set(sys.argv[1:]) or {"1", "2", "3"}  # e.g. `mock.py 2` renders only mockup 2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

D = "$VIBECUT_SHOW_ROOT/_derived/check/concept12b/"
F = "C:/Windows/Fonts/"
HEAVY = F + "FRAHVIT.TTF"      # Franklin Gothic Heavy Italic: forward-leaning swagger caps
LABEL = F + "bahnschrift.ttf"
RED, EMBER, CORE = (255, 46, 24), (255, 140, 30), (255, 236, 190)


def font(p, s):
    return ImageFont.truetype(p, s)


def text_mask(size, txt, fnt, xy, skew=0.0):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).text(xy, txt, font=fnt, fill=255)
    if skew:
        m = m.transform(size, Image.AFFINE, (1, skew, -skew * xy[1], 0, 1, 0), Image.BICUBIC)
    return m


def vgrad(size, box, stops):
    """vertical gradient over box (y0,y1) with stops [(t,(r,g,b))]"""
    w, h = size
    g = Image.new("RGB", (1, h))
    y0, y1 = box
    for y in range(h):
        t = min(1, max(0, (y - y0) / max(1, y1 - y0)))
        for i in range(len(stops) - 1):
            ta, ca = stops[i]; tb, cb = stops[i + 1]
            if ta <= t <= tb:
                k = (t - ta) / max(1e-6, tb - ta)
                g.putpixel((0, y), tuple(int(ca[j] + (cb[j] - ca[j]) * k) for j in range(3)))
                break
    return g.resize((w, h))


def chrome(base, txt, fnt, xy):
    """80s chrome caps: white top, steel body, dark horizon, bright lower lip; dark stroke."""
    m = text_mask(base.size, txt, fnt, xy)
    bb = m.getbbox()
    stroke = m.filter(ImageFilter.MaxFilter(9))
    shadow = stroke.filter(ImageFilter.GaussianBlur(14))
    base.paste((0, 0, 0), (0, 0), shadow.point(lambda v: int(v * 0.8)))
    base.paste((20, 20, 26), (0, 0), stroke)
    g = vgrad(base.size, (bb[1], bb[3]), [(0, (255, 255, 255)), (0.42, (176, 186, 200)), (0.52, (46, 50, 62)),
                                           (0.62, (120, 130, 150)), (1, (240, 244, 255))])
    base.paste(g, (0, 0), m)
    return bb


def redhot(base, txt, fnt, xy, heat=1.0):
    """heated-metal type: white-gold core, orange body, red edge, glow bleeding into the haze."""
    m = text_mask(base.size, txt, fnt, xy)
    bb = m.getbbox()
    glow = m.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(40))
    base.paste(RED, (0, 0), glow.point(lambda v: int(v * 0.75 * heat)))
    base.paste((70, 6, 0), (0, 0), m.filter(ImageFilter.MaxFilter(7)))
    g = vgrad(base.size, (bb[1], bb[3]), [(0, RED), (0.35, EMBER), (0.55, CORE), (0.75, EMBER), (1, RED)])
    base.paste(g, (0, 0), m)
    return bb


def label(base, txt, xy, size=34, fill=(235, 235, 235), anchor="la"):
    d = ImageDraw.Draw(base)
    d.text(xy, txt, font=font(LABEL, size), fill=fill, anchor=anchor)


def frame(t):
    return Image.open(D + f"frames/f_{t}.png").convert("RGB")


def tag(im, s):
    label(im, s, (im.width - 24, im.height - 24), 28, (255, 255, 255), "rd")


# 1. Chorus 1, "Here I am" downbeat (76 s): chrome arrival top-left, HURRICANE red-hot on the right curtain.
im = frame(76)
chrome(im, "HERE I AM", font(HEAVY, 190), (70, 150))
redhot(im, "HURRICANE", font(HEAVY, 150), (1530, 330), heat=0.6)
label(im, "CHORUS 1  ·  HEAT 1 OF 3", (1545, 300), 26, (255, 170, 120))
tag(im, "song 76.0 s  chorus 1, 'Here I am' downbeat")
if "1" in ONLY:
    im.save(D + "1.png")

# 2. Verse 2 "'til the storm breaks loose" (98.5 s): LUST IN CAGES sits behind small chrome bars in the left haze;
#    on "breaks loose" the bars bow and snap outward, chrome fragments fly, BREAKS / LOOSE burst out red-hot.
#    The cage holds only the words: clear of faces, bodies and the BAND sign.
im = frame(98.5)
d = ImageDraw.Draw(im)


def bar(pts, w=10):
    d.line(pts, fill=(14, 14, 20), width=w + 6, joint="curve")
    d.line(pts, fill=(150, 160, 178), width=w, joint="curve")
    d.line([(x - w * 0.25, y) for x, y in pts], fill=(250, 252, 255), width=max(2, w // 3), joint="curve")


cx0, cx1, cy0, cy1 = 90, 590, 300, 470          # cage box (full-res px)
label(im, "LUST  IN CAGES", ((cx0 + cx1) // 2, (cy0 + cy1) // 2), 50, (215, 215, 225), "mm")
xs = [cx0 + 20 + i * (cx1 - cx0 - 40) / 6 for i in range(7)]   # 7 bars
for i, x in enumerate(xs):
    if i < 3:                                    # left bars still straight
        bar([(x, cy0), (x, cy1)])
    elif i < 5:                                  # bowed outward, still attached
        k = (i - 2) * 38
        bar([(x, cy0), (x + k * 0.7, cy0 + 50), (x + k, (cy0 + cy1) / 2), (x + k * 0.7, cy1 - 50), (x, cy1)])
    else:                                        # snapped: two stubs bent out and up
        k = (i - 4) * 55
        bar([(x, cy0), (x + k * 0.6, cy0 + 40), (x + k, cy0 + 60)])
        bar([(x, cy1), (x + k * 0.8, cy1 - 30), (x + k * 1.3, cy1 - 40)])
bar([(cx0, cy0), (cx1, cy0)], 14)                # top rail
bar([(cx0, cy1), (cx1, cy1)], 14)                # bottom rail
# chrome fragments flying up-right toward the words
for fx, fy, a, ln in [(700, 330, 30, 40), (760, 270, -20, 30), (690, 420, 60, 26), (820, 360, 10, 22),
                      (740, 220, 45, 18), (860, 300, -35, 16)]:
    r = math.radians(a)
    bar([(fx, fy), (fx + ln * math.cos(r), fy - ln * math.sin(r))], 7)
for a in (5, 20, 35, 50):                        # burst streaks from the break
    r = math.radians(a)
    d.line((cx1 + 60 + 30 * math.cos(r), (cy0 + cy1) / 2 - 30 * math.sin(r),
            cx1 + 60 + 130 * math.cos(r), (cy0 + cy1) / 2 - 130 * math.sin(r)), fill=CORE, width=5)
big = font(HEAVY, 170)
redhot(im, "BREAKS", big, (660, 120), heat=0.85)
redhot(im, "LOOSE", big, (1520, 300), heat=0.85)
tag(im, "song 98.5 s  verse 2, 'breaks loose'")
if "2" in ONLY:
    im.save(D + "2.png")

# 3. Touch: "time for a show" (66.5 s): a hotel door hanger hangs on the right curtain,
#    DO NOT DISTURB (verse 1, the morning after) flips over to TIME FOR A SHOW.
im = frame(66.5)
W, H = 330, 640
card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
c = ImageDraw.Draw(card)
c.rounded_rectangle((0, 0, W - 1, H - 1), 34, fill=(18, 16, 20, 255), outline=(255, 46, 24, 255), width=8)
c.ellipse((W / 2 - 70, 52, W / 2 + 70, 192), fill=(0, 0, 0, 0))          # door-knob hole
c.rectangle((W / 2 - 14, 0, W / 2 + 14, 122), fill=(0, 0, 0, 0))          # slit
c.ellipse((W / 2 - 70, 52, W / 2 + 70, 192), outline=(255, 46, 24, 255), width=6)
c.text((W / 2, 290), "TIME", font=font(HEAVY, 110), fill=(255, 236, 190, 255), anchor="mm")
c.text((W / 2, 385), "FOR A", font=font(LABEL, 64), fill=(255, 140, 30, 255), anchor="mm")
c.text((W / 2, 480), "SHOW", font=font(HEAVY, 110), fill=(255, 236, 190, 255), anchor="mm")
c.line((50, 530, W - 50, 530), fill=(255, 46, 24, 255), width=3)
c.text((W / 2, 565), "THE VENUE  ·  CITY", font=font(LABEL, 28), fill=(220, 220, 220, 255), anchor="mm")
c.text((W / 2, 600), "10 · 10 · 26   7 PM", font=font(LABEL, 28), fill=(220, 220, 220, 255), anchor="mm")
card = card.resize((264, 512), Image.LANCZOS)
card = card.rotate(-7, resample=Image.BICUBIC, expand=True)
gl = card.split()[3].filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(30))
x0, y0 = 2160, 100
im.paste(RED, (x0, y0), gl.point(lambda v: int(v * 0.5)))
im.paste(card, (x0, y0), card)
# ghost of the side it just flipped from
ghost = Image.new("RGBA", im.size, (0, 0, 0, 0))
gd = ImageDraw.Draw(ghost)
gd.text((2140, 300), "DO NOT", font=font(LABEL, 34), fill=(255, 255, 255, 80), anchor="rm")
gd.text((2140, 342), "DISTURB", font=font(LABEL, 34), fill=(255, 255, 255, 80), anchor="rm")
for k in range(3):  # flip motion arcs
    gd.arc((2100 - k * 22, 120, 2260 - k * 22, 600), 110, 160, fill=(255, 255, 255, 80 - k * 25), width=4)
im.paste(ghost, (0, 0), ghost)
tag(im, "song 66.5 s  verse 1 end, 'time for a show' (touch 1 of 4)")
if "3" in ONLY:
    im.save(D + "3.png")
print("ok")
