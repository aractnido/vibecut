"""Square thumbnail, title block at the BOTTOM (the dark fade there covers whoever stands in front of the camera): frames from
thumb_around.py. Usage: python setup/thumb_make_b.py 6 2,10,12"""
import sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
sys.argv = sys.argv[:1] + sys.argv[1:]; import importlib.util
O = "$VIBECUT_SHOW_ROOT/_derived/check/thumb"; cand = int(sys.argv[1]); frames = [int(x) for x in sys.argv[2].split(",")]
sp = importlib.util.spec_from_file_location("tm", "$VIBECUT_SHOW_ROOT/setup/thumb_make.py"); src = open(sp.origin, encoding="utf-8").read().split("# (candidate")[0]
G = {}; exec(src, G); N, MARK, VENUE, NEON, VENUE_C, font, spaced, grade = (G[k] for k in ("N", "MARK", "VENUE", "NEON", "VENUE_C", "font", "spaced", "grade"))
outs = []
for fr in frames:
    im = Image.open(f"{O}/around_{cand:02d}/f_{fr:02d}.png").convert("RGB"); S = im.size[0]; s = int(S * 0.90); l = int(S * 0.05); t = int(S * 0.02)
    c = grade(im.crop((l, t, l + s, t + s)).resize((N, N), Image.LANCZOS))
    bot = Image.linear_gradient("L").resize((N, N)).point(lambda y: int(min(1, max(0, (y - 158) / 34)) ** 1.2 * 246))      # 0..255 over the height: from 62 % down, near black by 75 %
    c = Image.composite(Image.new("RGB", (N, N), (6, 7, 14)), c, bot)
    mh = 250; mark = MARK.resize((int(MARK.width * mh / MARK.height), mh), Image.LANCZOS); al = mark.getchannel("A"); x0, y0 = 52, N - mh - 70
    glow = Image.new("RGB", (N, N), "black"); glow.paste(Image.new("RGB", mark.size, NEON), (x0, y0), al)
    for r in (30, 11):
        c = ImageChops.screen(c, glow.filter(ImageFilter.GaussianBlur(r)))
    c.paste(Image.new("RGB", mark.size, (238, 243, 255)), (x0, y0), al)
    d = ImageDraw.Draw(c); tx = x0 + mark.width + 44
    d.text((tx, y0 + 104), "THE BAND", font=font(96, "Bold Condensed"), fill=(240, 244, 255), anchor="ls")
    spaced(d, (tx + 3, y0 + 166), "LIVE AT THE VENUE", font(42, "SemiBold"), VENUE_C, 10)
    spaced(d, (tx + 3, y0 + 224), "CITY  ·  MON DD, YYYY", font(36, "SemiLight"), (215, 215, 222), 6)
    lw = 330; lg = VENUE.resize((lw, int(VENUE.height * lw / VENUE.width)), Image.LANCZOS); c.paste(lg, (N - lw - 48, y0 + 36), lg)
    o = f"{O}/thumb_3b_f{fr:02d}.jpg"; c.save(o, quality=93); outs.append(o)
sh = Image.new("RGB", (len(outs) * 720, 720)); [sh.paste(Image.open(o).resize((720, 720), Image.LANCZOS), (k * 720, 0)) for k, o in enumerate(outs)]; sh.save(O + "/thumbs_3b.jpg", quality=90)
