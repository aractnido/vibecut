"""Square YouTube thumbnail in the look of the earlier show's thumbnail the band leader liked (glowing band mark + three text lines
over a dark fade at the top, venue logo at the right): a candidate frame (thumb_sheet.py) tightened on the band.
Usage: python setup/thumb_make.py"""
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/thumb"; N = 1440; BAHN = "C:/Windows/Fonts/bahnschrift.ttf"; NEON = (90, 150, 255); VENUE_C = (167, 203, 68)
MARK = Image.open(R + "/_derived/fullshow/assets/BAND-Logo-Letters.png").convert("RGBA"); MARK = MARK.crop(MARK.getchannel("A").point(lambda a: 255 if a > 20 else 0).getbbox())
VENUE = Image.open(R + "/_derived/fullshow/assets/venue_logo.png").convert("RGBA"); VENUE = VENUE.crop(VENUE.getchannel("A").getbbox())


def font(size, var):
    f = ImageFont.truetype(BAHN, size)
    try:
        f.set_variation_by_name(var)
    except Exception:
        pass
    return f


def spaced(d, xy, text, f, fill, sp):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill, anchor="ls"); x += d.textlength(ch, font=f) + sp


def grade(im):
    im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.10)).enhance(1.08); a = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:N, 0:N]; r = np.sqrt(((xx - N / 2) / (N / 2)) ** 2 + ((yy - N / 2) / (N / 2)) ** 2)
    return Image.fromarray(np.clip(a * np.clip(1.06 - 0.30 * r ** 2, 0.4, 1)[..., None], 0, 255).astype(np.uint8))


# (candidate, zoom, centre x, centre y of the kept square as fractions of the candidate square)
for k, (i, z, cx, cy) in enumerate([(7, 0.80, 0.52, 0.56), (8, 0.80, 0.50, 0.56), (6, 0.90, 0.50, 0.46)], 1):
    im = Image.open(f"{O}/sq_{i:02d}.png").convert("RGB"); S = im.size[0]; s = int(S * z)
    l = int(min(max(cx * S - s / 2, 0), S - s)); t = int(min(max(cy * S - s / 2, 0), S - s))
    c = grade(im.crop((l, t, l + s, t + s)).resize((N, N), Image.LANCZOS))
    top = Image.linear_gradient("L").resize((N, N)).point(lambda y: int(max(0, (105 - y) / 105) ** 1.4 * 225))        # 0..255 over the height: dark to ~41 %
    c = Image.composite(Image.new("RGB", (N, N), (6, 7, 14)), c, top)
    mh = 250; mark = MARK.resize((int(MARK.width * mh / MARK.height), mh), Image.LANCZOS); al = mark.getchannel("A"); x0, y0 = 52, 44
    glow = Image.new("RGB", (N, N), "black"); glow.paste(Image.new("RGB", mark.size, NEON), (x0, y0), al)
    for r in (30, 11):
        c = ImageChops.screen(c, glow.filter(ImageFilter.GaussianBlur(r)))
    c.paste(Image.new("RGB", mark.size, (238, 243, 255)), (x0, y0), al)
    d = ImageDraw.Draw(c); tx = x0 + mark.width + 44
    d.text((tx, y0 + 104), "THE BAND", font=font(96, "Bold Condensed"), fill=(240, 244, 255), anchor="ls")
    spaced(d, (tx + 3, y0 + 166), "LIVE AT THE VENUE", font(42, "SemiBold"), VENUE_C, 10)
    spaced(d, (tx + 3, y0 + 224), "CITY  ·  MON DD, YYYY", font(36, "SemiLight"), (215, 215, 222), 6)
    lw = 330; lg = VENUE.resize((lw, int(VENUE.height * lw / VENUE.width)), Image.LANCZOS); c.paste(lg, (N - lw - 48, y0 + 36), lg)
    c.save(f"{O}/thumb_{k}.jpg", quality=93)
sh = Image.new("RGB", (3 * 720, 720)); [sh.paste(Image.open(f"{O}/thumb_{k}.jpg").resize((720, 720), Image.LANCZOS), ((k - 1) * 720, 0)) for k in (1, 2, 3)]; sh.save(O + "/thumbs.jpg", quality=90)
