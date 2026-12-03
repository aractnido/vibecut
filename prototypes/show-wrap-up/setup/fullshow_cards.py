"""Opening and closing cards of the full show (the band leader 12-01: "start with a 2 sec or so image that shows the venue
logo ... with BAND live in City, WA oct 10 2026, like when NPR Tiny Desk starts" and "think about how we end").
Opening (2.7 s, silent, on black like the reference): the venue's logo fades in, then the line under it; it fades to
black and the first song starts from its own beginning (no music under the card).
Closing (6 s, silent, after the last song's own fade-out): the band's logo, a thank-you line, venue and date (no credit line: band leader 12-01).
Bookends: the show opens on WHERE (the venue) and closes on WHO (the band).
The cards are drawn once with PIL (typography; tiny CPU job) and encoded with NVENC at the songs' format.
Usage: py setup/fullshow_cards.py            -> _derived/fullshow/intro.mp4, outro.mp4 (+ still previews)"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R = r"$VIBECUT_SHOW_ROOT"; OUT = os.path.join(R, "_derived", "fullshow"); A = os.path.join(OUT, "assets"); os.makedirs(OUT, exist_ok=True)
W, H, FPS = 2560, 1440, 30
BG = (9, 9, 11); VENUE = (134, 188, 77); INK = (232, 232, 228); GREY = (150, 152, 150)
LIGHT, SEMI = r"C:\Windows\Fonts\segoeuil.ttf", r"C:\Windows\Fonts\seguisb.ttf"


def crisp(im, k):
    """Upscale a small flat-colour logo k times and re-sharpen its edge (alpha passed through a steep ramp)."""
    big = im.resize((im.width * k, im.height * k), Image.LANCZOS); r, g, b, a = big.split()
    a = a.point(lambda v: int(255 * min(1.0, max(0.0, (v / 255 - 0.36) / 0.28))))
    return Image.merge("RGBA", (r, g, b, a))


def spaced(d, xy, text, font, fill, track, anchor_center=True):
    """Letter-spaced text, centred on xy[0]."""
    ws = [d.textlength(c, font=font) for c in text]; total = sum(ws) + track * (len(text) - 1)
    x = xy[0] - total / 2 if anchor_center else xy[0]
    for c, w in zip(text, ws):
        d.text((x, xy[1]), c, font=font, fill=fill); x += w + track
    return total


def intro_layers():
    logo = Image.open(os.path.join(A, "lime_logo.png")).convert("RGBA"); logo = logo.crop(logo.getbbox())
    logo = crisp(logo, 3); s = 1150 / logo.width; logo = logo.resize((1150, int(logo.height * s)), Image.LANCZOS)
    L1 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); L1.alpha_composite(logo, ((W - logo.width) // 2, 330))
    L2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L2); y = 330 + logo.height + 95
    d.line([(W // 2 - 60, y), (W // 2 + 60, y)], fill=VENUE + (255,), width=3)
    spaced(d, (W // 2, y + 42), "THE BAND  ·  LIVE", ImageFont.truetype(SEMI, 64), INK + (255,), 14)
    spaced(d, (W // 2, y + 150), "CITY, WA  ·  OCTOBER 10, 2026", ImageFont.truetype(LIGHT, 44), GREY + (255,), 10)
    return L1, L2


def outro_layers():
    logo = Image.open(os.path.join(A, "BAND-Logo-Transparent-1920x1080.png")).convert("RGBA"); logo = logo.crop(logo.getbbox())
    hh = 760; logo = logo.resize((int(logo.width * hh / logo.height), hh), Image.LANCZOS)
    L1 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); L1.alpha_composite(logo, ((W - logo.width) // 2, 150))
    L2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L2); y = 150 + hh + 70
    spaced(d, (W // 2, y), "THANK YOU, CITY", ImageFont.truetype(SEMI, 60), INK + (255,), 14)
    d.line([(W // 2 - 60, y + 112), (W // 2 + 60, y + 112)], fill=VENUE + (255,), width=3)
    spaced(d, (W // 2, y + 140), "LIVE AT THE VENUE  ·  OCTOBER 10, 2026", ImageFont.truetype(LIGHT, 42), GREY + (255,), 10)
    spaced(d, (W // 2, y + 215), "RECORDED LIVE, NO OVERDUBS", ImageFont.truetype(LIGHT, 34), (112, 114, 112, 255), 8)   # band leader 12-01
    return L1, L2


def ramp(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a))); return u * u * (3 - 2 * u)


def render(name, layers, dur, times):
    """times: per layer (in0, in1); all fade out together over the last 0.45 s; a slow 2 % push on the logo layer."""
    path = os.path.join(OUT, name + ".mp4"); n = int(round(dur * FPS))
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{dur:.3f}",
                            "-c:v", "av1_nvenc", "-preset", "p7", "-rc", "vbr", "-cq", "23", "-b:v", "0", "-pix_fmt", "yuv420p",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", path],
                           stdin=subprocess.PIPE)
    base = Image.new("RGBA", (W, H), BG + (255,))
    for k in range(n):
        t = k / FPS; out_a = 1 - ramp(t, dur - 0.45, dur - 0.03); fr = base.copy()
        for j, (L, (a, b)) in enumerate(zip(layers, times)):
            al = ramp(t, a, b) * out_a
            if al <= 0:
                continue
            if j == 0:                                              # the logo breathes in: 98 % -> 100 % over the card
                z = 0.98 + 0.02 * ramp(t, 0, dur); wz, hz = int(W * z), int(H * z)
                Lz = Image.new("RGBA", (W, H), (0, 0, 0, 0)); Lz.alpha_composite(L.resize((wz, hz), Image.LANCZOS), ((W - wz) // 2, (H - hz) // 2))
            else:
                Lz = L
            r, g, b_, a_ = Lz.split(); fr.alpha_composite(Image.merge("RGBA", (r, g, b_, a_.point(lambda v, al=al: int(v * al)))))
        enc.stdin.write(fr.convert("RGB").tobytes())
        if k == int(n * 0.62):
            fr.convert("RGB").save(os.path.join(OUT, name + "_still.jpg"), quality=92)
    enc.stdin.close(); enc.wait(); print(path, f"{dur:.2f} s", "rc", enc.returncode, flush=True)


if __name__ == "__main__":
    render("intro", intro_layers(), 2.7, [(0.10, 0.60), (0.45, 0.95)])
    render("outro", outro_layers(), 6.0, [(0.20, 1.00), (0.80, 1.60)])
