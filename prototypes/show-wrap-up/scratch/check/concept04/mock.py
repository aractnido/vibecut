"""Rough concept mockups for 04 When I Come Around at the venue: 'Napkin Map' (kinetic-typography concept, 2026-11-29).
Marker phrases written on the picture's lower third; feature words land on paper (a napkin, a name tag); a wobbly dashed
lime path that always ends at the same X. Drawn on real GoPro1 frames (GoPro2 is blocked by a man near the camera here)."""
import math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
W, H = 2560, 1440
NAPKIN, SHARPIE, VENUE, AMBER, PHRASE, EMBOSS = (241, 237, 226), (20, 20, 20), (134, 188, 77), (211, 146, 48), (244, 241, 230), (217, 211, 195)
PRINT, BAHN = "C:/Windows/Fonts/segoeprb.ttf", "C:/Windows/Fonts/bahnschrift.ttf"
F = lambda p, s: ImageFont.truetype(p, s)


def base(t):
    return Image.open(f"{D}/src/g1_{t}.png").convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")


def shadowed(img, layer, off=(4, 6), alpha=120, blur=6):
    a = layer.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0)); sh.putalpha(a); sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(sh, off); img.alpha_composite(layer); return img


def marker_text(size, text, font_size, rot=0, wave=0, track=0):
    """Phrase-white marker text with a Sharpie stroke; optional sine baseline and tracking, rotated."""
    f = F(PRINT, font_size); L = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    x = 40
    for k, ch in enumerate(text):
        y = 40 + (wave * math.sin(2 * math.pi * k / max(1, len(text) - 1)) if wave else 0)
        d.text((x, y), ch, font=f, fill=PHRASE + (255,), stroke_width=4, stroke_fill=SHARPIE + (255,))
        x += f.getlength(ch) + track
    bb = L.getbbox(); L = L.crop(bb)
    return L.rotate(rot, resample=Image.BICUBIC, expand=True)


def dashed_path(d, pts, on=28, off=18, w=7):
    seg, acc, drawing = [], 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0); t = 0.0
        while t < L:
            step = min((on if drawing else off) - acc, L - t)
            if drawing:
                a = (x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L); b = (x0 + (x1 - x0) * (t + step) / L, y0 + (y1 - y0) * (t + step) / L)
                d.line([a, b], fill=SHARPIE + (255,), width=w + 4); d.line([a, b], fill=VENUE + (255,), width=w)
            t += step; acc += step
            if acc >= (on if drawing else off) - 1e-6:
                acc, drawing = 0.0, not drawing


def wobble(x0, y0, x1, y1, amp, n=120, seed=4):
    r = random.Random(seed); p1, p2 = r.uniform(0, 6), r.uniform(0, 6)
    return [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n + amp * (0.6 * math.sin(i / n * 6.3 + p1) + 0.4 * math.sin(i / n * 17 + p2))) for i in range(n + 1)]


def doodle(d, cx, ground):
    """Generic stick figure in a striped sweater, hands in pockets (not a band member)."""
    top = ground - 64
    d.ellipse([cx - 9, top, cx + 9, top + 18], outline=SHARPIE, width=3, fill=NAPKIN)
    for k in range(4):
        d.rectangle([cx - 11, top + 19 + k * 7.5, cx + 11, top + 26.5 + k * 7.5], fill=SHARPIE if k % 2 == 0 else NAPKIN)
    d.rectangle([cx - 11, top + 19, cx + 11, top + 49], outline=SHARPIE, width=2)
    d.line([cx - 5, top + 49, cx - 9, ground], fill=SHARPIE, width=3); d.line([cx + 5, top + 49, cx + 10, ground], fill=SHARPIE, width=3)
    d.line([cx - 11, top + 24, cx - 13, top + 42], fill=SHARPIE, width=3); d.line([cx + 11, top + 24, cx + 13, top + 42], fill=SHARPIE, width=3)


def mock_a():
    img = base("48.0")
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    pts = wobble(120, 1340, 2440, 1310, 22); dashed_path(d, pts)
    gx = 1050; gy = min(pts, key=lambda p: abs(p[0] - gx))[1]; doodle(d, gx, gy - 4)
    img.alpha_composite(L)
    a = marker_text((900, 260), "I'm just", 64, rot=3); shadowed(img, _place(a, 600, 1080 - a.height + 20))
    b = marker_text((1700, 420), "ROAMING", 150, wave=14, track=12); shadowed(img, _place(b, 1280 - b.width // 2, 1240 - b.height + 30))
    return img


def _place(layer, x, y):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); c.alpha_composite(layer, (int(x), int(y))); return c


def napkin(w, h, rot, seed=7):
    r = random.Random(seed); N = Image.new("RGBA", (w, h), NAPKIN + (255,)); px = N.load()
    for _ in range(w * h // 6):
        x, y = r.randrange(w), r.randrange(h); v = r.randint(-6, 6); c = px[x, y]
        px[x, y] = (c[0] + v, c[1] + v, c[2] + v, 255)
    d = ImageDraw.Draw(N); d.rounded_rectangle([24, 24, w - 24, h - 24], 18, outline=EMBOSS, width=3); d.rounded_rectangle([34, 34, w - 34, h - 34], 14, outline=EMBOSS, width=2)
    return N, d


def mock_b():
    img = base("65.4")
    w, h = 1040, 400; N, d = napkin(w, h, -3)
    for k in range(5):                                                       # wobbly street grid
        y = 150 + k * 50; d.line(wobble(90, y, w - 90, y + 6, 3, 40, k)[::1], fill=SHARPIE, width=5)
    for k in range(6):
        x = 170 + k * 140; d.line([(x, 120), (x + 8, 360)], fill=SHARPIE, width=5)
    d.polygon([(110, 300), (150, 260), (190, 300)], outline=SHARPIE, width=4); d.rectangle([120, 300, 180, 345], outline=SHARPIE, width=4)
    d.text((95, 350), "YOUR PLACE", font=F(BAHN, 28), fill=SHARPIE)
    dashed_path(d, wobble(190, 320, 860, 205, 18, 60, 2), on=22, off=14, w=6)
    d.line([(830, 175), (900, 245)], fill=VENUE, width=9); d.line([(900, 175), (830, 245)], fill=VENUE, width=9)
    d.ellipse([815, 160, 915, 260], outline=SHARPIE, width=3)
    f = F(PRINT, 78); tw = f.getlength("you know where"); d.text(((w - tw) / 2, 30), "you know where", font=f, fill=SHARPIE)
    N = N.rotate(3, resample=Image.BICUBIC, expand=True)
    shadowed(img, _place(N, 760, 930), off=(8, 10), alpha=140, blur=14)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(L)
    box = [600, 1180, 1960, 1410]
    d2.arc(box, 200, 520 - 360 + 360, fill=SHARPIE, width=14); d2.arc(box, 200, 520 - 360 + 360, fill=VENUE, width=10)
    ang = math.radians(160); cx, cy, rx, ry = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
    ex, ey = cx + rx * math.cos(ang), cy + ry * math.sin(ang)
    d2.polygon([(ex - 30, ey - 22), (ex + 10, ey + 6), (ex - 28, ey + 24)], fill=VENUE, outline=SHARPIE)
    img.alpha_composite(L)
    c = marker_text((2000, 420), "COME AROUND", 170); shadowed(img, _place(c, 1280 - c.width // 2, 1370 - c.height + 40))
    return img


def mock_c():
    img = base("75.0")
    w, h = 720, 420; T = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(T)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 28, fill=PHRASE)
    d.rounded_rectangle([0, 0, w - 1, 150], 28, fill=AMBER); d.rectangle([0, 120, w - 1, 150], fill=AMBER)
    fb = F(BAHN, 96); tw = fb.getlength("HELLO"); d.text(((w - tw) / 2, 4), "HELLO", font=fb, fill=PHRASE)
    fs = F(BAHN, 38); tw = fs.getlength("my name is"); d.text(((w - tw) / 2, 104), "my name is", font=fs, fill=PHRASE)
    fl = F(PRINT, 140); tw = fl.getlength("LOSER"); d.text(((w - tw) / 2, 150), "LOSER", font=fl, fill=SHARPIE)
    U = Image.new("RGBA", (520, 160), (0, 0, 0, 0)); ImageDraw.Draw(U).text((10, 0), "& USER", font=F(PRINT, 96), fill=SHARPIE)
    U = U.rotate(4, resample=Image.BICUBIC, expand=True); T.alpha_composite(U, (150, 285))
    d.polygon([(w - 60, 0), (w - 1, 0), (w - 1, 60)], fill=EMBOSS)
    T = T.rotate(-10, resample=Image.BICUBIC, expand=True)                   # after the shrug (+5 -> +10 deg)
    shadowed(img, _place(T, 150, H - T.height - 40), off=(6, 8), alpha=130, blur=10)
    return img


if __name__ == "__main__":
    out = []
    for n, fn in (("1", mock_a), ("2", mock_b), ("3", mock_c)):
        im = fn().convert("RGB"); im.save(f"{D}/{n}.png"); out.append(im)
    S = Image.new("RGB", (W, H), (16, 16, 16)); th = [o.resize((W // 2, H // 2), Image.LANCZOS) for o in out]
    for k, t in enumerate(th):
        S.paste(t, ((k % 2) * W // 2, (k // 2) * H // 2))
    dd = ImageDraw.Draw(S); fnt = F(BAHN, 40)
    txt = ["Napkin Map", "", "A slacker at the bar draws you a map on a napkin:", "Sharpie + lime marker, East Bay zine scrawl.",
           "Phrases written on the picture's lower third;", "feature words land on paper (napkin, name tag).",
           "A wobbly dashed path wanders through the song", "and always ends at the same X: he shows up.", "",
           "1  across town 0:22 - the path crosses the frame", "2  prowl / roaming 0:30, 0:47 - a doodle strolls", "3  chorus 1:03 - the napkin map, X on 'where'",
           "4  loser / & user 1:09, 1:14 - HELLO tag + shrug", "5  2:34 - the X gets its label: THE VENUE 10.10.26", "6  outro 2:46 - three napkins, the loop closes"]
    for k, line in enumerate(txt):
        dd.text((W // 2 + 40, H // 2 + 40 + k * 46), line, font=F(BAHN, 50 if k == 0 else 34), fill=(240, 237, 226))
    for k, lab in enumerate(["1  ROAMING (0:48)", "2  the napkin map, chorus (1:05)", "3  LOSER / & USER (1:15)"]):
        dd.text(((k % 2) * W // 2 + 20, (k // 2) * H // 2 + 16), lab, font=fnt, fill=(255, 230, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    S.save(f"{D}/sheet.jpg", quality=92); print("ok", D)
