"""16:9 YouTube thumbnail (1920x1080), title block at the TOP (the player's controls cover the bottom): the Nikon frame of the square
thumbnail, cropped above the head of whoever stands in front. Writes the plain one and the 'WITH LYRICS' one.
Usage: python setup/thumb_make_169.py [--top 0.0 --h 0.625 --cx 0.5]"""
import argparse, json, os, subprocess
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
ap = argparse.ArgumentParser(); ap.add_argument("--top", type=float, default=0.0); ap.add_argument("--h", type=float, default=0.625); ap.add_argument("--cx", type=float, default=None); ap.add_argument("--frame", type=int, default=12); a = ap.parse_args()
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/thumb"; W, H = 1920, 1080; BAHN = "C:/Windows/Fonts/bahnschrift.ttf"; NEON = (90, 150, 255); VENUE_C = (167, 203, 68)
J = json.load(open(O + "/sq_06.json")); I = json.load(open(O + "/around_06/index.json")); full = O + "/full169.png"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-hwaccel", "cuda", "-ss", f"{I['t0']:.3f}", "-i", J["src"], "-vf", f"fps={1 / I['step']},select='eq(n,{a.frame - 1})'", "-frames:v", "1", full], check=True)
im = Image.open(full).convert("RGB"); FW, FH = im.size; h = a.h * FH; w = h * 16 / 9; cx = (a.cx * FW) if a.cx else J["box"][0] + J["box"][2] / 2
l = int(min(max(cx - w / 2, 0), FW - w)); t = int(a.top * FH); print("crop", l, t, int(w), int(h), "of", FW, FH)
c = im.crop((l, t, int(l + w), int(t + h))).resize((W, H), Image.LANCZOS); c = ImageEnhance.Color(ImageEnhance.Contrast(c).enhance(1.10)).enhance(1.08)
arr = np.asarray(c).astype(np.float32); yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
c = Image.fromarray(np.clip(arr * np.clip(1.06 - 0.28 * r ** 2, 0.4, 1)[..., None], 0, 255).astype(np.uint8))
top = Image.linear_gradient("L").resize((W, H)).point(lambda y: int(max(0, (92 - y) / 92) ** 1.3 * 232)); c = Image.composite(Image.new("RGB", (W, H), (6, 7, 14)), c, top)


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
    return x


MARK = Image.open(R + "/_derived/fullshow/assets/BAND-Logo-Letters.png").convert("RGBA"); MARK = MARK.crop(MARK.getchannel("A").point(lambda q: 255 if q > 20 else 0).getbbox())
VENUE = Image.open(R + "/_derived/fullshow/assets/venue_logo.png").convert("RGBA"); VENUE = VENUE.crop(VENUE.getchannel("A").getbbox())
mh = 236; mark = MARK.resize((int(MARK.width * mh / MARK.height), mh), Image.LANCZOS); al = mark.getchannel("A"); x0, y0 = 60, 40
glow = Image.new("RGB", (W, H), "black"); glow.paste(Image.new("RGB", mark.size, NEON), (x0, y0), al)
for rr in (28, 10):
    c = ImageChops.screen(c, glow.filter(ImageFilter.GaussianBlur(rr)))
c.paste(Image.new("RGB", mark.size, (238, 243, 255)), (x0, y0), al)
d = ImageDraw.Draw(c); tx = x0 + mark.width + 42
d.text((tx, y0 + 98), "THE BAND", font=font(92, "Bold Condensed"), fill=(240, 244, 255), anchor="ls")
spaced(d, (tx + 3, y0 + 158), "LIVE AT THE VENUE", font(40, "SemiBold"), VENUE_C, 10)
spaced(d, (tx + 3, y0 + 212), "CITY  ·  MON DD, YYYY", font(34, "SemiLight"), (215, 215, 222), 6)
lw = 330; lg = VENUE.resize((lw, int(VENUE.height * lw / VENUE.width)), Image.LANCZOS); c.paste(lg, (W - lw - 60, y0 + 22), lg)
c.save(O + "/thumb169.jpg", quality=93)
f = font(54, "Bold Condensed"); txt = "WITH LYRICS"; sp = 5; tw = sum(d.textlength(ch, font=f) for ch in txt) + sp * (len(txt) - 1); px, py = 28, 12; hh = 54 + 2 * py
x1 = W - lw - 60 - 46; xa = x1 - tw - 2 * px; ya = y0 + 22 + (lg.height - hh) // 2; d.rounded_rectangle((xa, ya, x1, ya + hh), 13, fill=VENUE_C); x = xa + px
for ch in txt:
    d.text((x, ya + hh / 2 + 2), ch, font=f, fill=(8, 12, 6), anchor="lm"); x += d.textlength(ch, font=f) + sp
c.save(O + "/thumb169_lyrics.jpg", quality=93); print("ok")
