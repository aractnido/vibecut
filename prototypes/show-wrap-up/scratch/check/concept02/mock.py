"""Rough concept mockups for 02 Hit Me With Your Best Shot at the venue: 'The Oche' (electronic dartboard).
Rev 2: heart replaces the bull and explodes on the signature hit; lipstick kisses count the choruses;
board ~77% of the first draft's diameter."""
import math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
W, H = 2560, 1440
VENUE, LIMEHOT, RED, WHITE, INK = (134, 188, 77), (201, 242, 75), (232, 32, 46), (247, 247, 242), (10, 10, 10)
LIPSTICK = (214, 18, 40)
IMPACT = "C:/Windows/Fonts/impact.ttf"
BAHN = "C:/Windows/Fonts/bahnschrift.ttf"
SC = 0.77  # board diameter vs. first draft


def font(p, s):
    return ImageFont.truetype(p, s)


def base(t):
    return Image.open(f"{D}/src/f{t}.png").convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")


def glow(img, layer, r=18, k=2):
    g = layer.filter(ImageFilter.GaussianBlur(r))
    for _ in range(k):
        img = Image.alpha_composite(img, g)
    return Image.alpha_composite(img, layer)


def heart_pts(cx, cy, r, n=90):
    """Classic heart curve; r ~ half-width."""
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * r / 16, cy - y * r / 16 - r * .1))
    return pts


def board(cx, cy, R, lit=(), heart=True, alpha=215):
    """Electronic dartboard; the bullseye is replaced by a red LED heart (the target)."""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    d.ellipse([cx - R * 1.12, cy - R * 1.12, cx + R * 1.12, cy + R * 1.12], fill=(14, 14, 14, alpha))
    rings = [(1.0, "c"), (0.93, "s"), (0.62, "c"), (0.56, "s")]
    for i in range(20):
        a0, a1 = -99 + i * 18, -81 + i * 18
        col = VENUE if i % 2 else RED
        on = i in lit
        for ro, kind in rings:
            c = (col if kind == "c" else ((40, 40, 40) if i % 2 else (22, 22, 22)))
            if on:
                c = LIMEHOT if kind == "c" and i % 2 else ((255, 90, 90) if kind == "c" else (70, 70, 60))
            d.pieslice([cx - R * ro, cy - R * ro, cx + R * ro, cy + R * ro], a0, a1, fill=c + (alpha,))
    for ro in (0.93, 0.62, 0.56):
        d.ellipse([cx - R * ro, cy - R * ro, cx + R * ro, cy + R * ro], outline=(0, 0, 0, alpha), width=4)
    if heart:  # the heart IS the bull: lime rim, red fill
        d.polygon(heart_pts(cx, cy, R * .28), fill=VENUE + (255,))
        d.polygon(heart_pts(cx, cy, R * .22), fill=RED + (255,))
    else:  # blown out: black hole where the heart was
        d.polygon(heart_pts(cx, cy, R * .25), fill=(8, 8, 8, 255))
    nf = font(BAHN, int(R * .12))
    nums = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]
    for i, n in enumerate(nums):
        a = math.radians(-90 + i * 18)
        x, y = cx + math.cos(a) * R * 1.06, cy + math.sin(a) * R * 1.06
        d.text((x, y), str(n), font=nf, fill=WHITE + (alpha,), anchor="mm")
    return L


def dart(d, tip, ang, ln=230, sc=1.0, col=WHITE):
    """Dart stuck at tip, barrel going back along angle (deg, 0 = pointing right)."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    tx, ty = tip
    p = lambda k, s=0: (tx - ux * k * sc + px * s * sc, ty - uy * k * sc + py * s * sc)
    d.line([p(0), p(40)], fill=(200, 200, 200, 255), width=int(5 * sc))
    d.polygon([p(40, -9), p(40, 9), p(120, 11), p(120, -11)], fill=(60, 60, 60, 255))
    d.line([p(120), p(ln - 40)], fill=(30, 30, 30, 255), width=int(8 * sc))
    d.polygon([p(ln - 60), p(ln, -38), p(ln + 8, -38), p(ln - 20)], fill=VENUE + (255,))
    d.polygon([p(ln - 60), p(ln, 38), p(ln + 8, 38), p(ln - 20)], fill=RED + (255,))


def harsh_text(img, xy, txt, size, fill=WHITE, stroke=RED, skew=-0.12, anchor="la", sw=6, glowc=None):
    f = font(IMPACT, size)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    d.text((xy[0] + 10, xy[1] + 10), txt, font=f, fill=(0, 0, 0, 200), anchor=anchor)
    d.text(xy, txt, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=stroke + (255,), anchor=anchor)
    L = L.transform(L.size, Image.AFFINE, (1, skew, -skew * xy[1], 0, 1, 0), Image.BICUBIC)
    if glowc:
        g = Image.new("RGBA", L.size, glowc + (0,))
        g.putalpha(L.getchannel("A"))
        img = Image.alpha_composite(img, g.filter(ImageFilter.GaussianBlur(22)))
    return Image.alpha_composite(img, L)


def streak(d, a, b, col, w):
    for k in range(12):
        t = k / 12
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        d.line([(x, y), (x + (b[0] - a[0]) / 12, y + (b[1] - a[1]) / 12)], fill=col + (int(255 * t),), width=w)


def explode(img, cx, cy, R, seed=7):
    """Heart burst: white flash, red/lime/white shards and spark streaks flying outward."""
    rnd = random.Random(seed)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    d.polygon(heart_pts(cx, cy, R * .45), fill=(255, 235, 225, 235))
    for k in range(54):
        a = rnd.uniform(0, 2 * math.pi)
        ux, uy = math.cos(a), math.sin(a)
        if cy + uy * R * 2 > H * .33:  # keep debris above the band's heads
            uy *= .35
        r0, r1 = R * rnd.uniform(.3, .5), R * rnd.uniform(1.0, 2.1)
        col = rnd.choice([RED, RED, LIPSTICK, LIMEHOT, WHITE])
        if k % 3 == 0:
            streak(d, (cx + ux * r0, cy + uy * r0), (cx + ux * r1, cy + uy * r1), col, 5)
        else:
            m = r1 * rnd.uniform(.5, 1.0)
            px, py = -uy, ux
            sz = R * rnd.uniform(.07, .17)
            p0 = (cx + ux * m, cy + uy * m)
            d.polygon([(p0[0] + ux * sz * 1.7, p0[1] + uy * sz * 1.7),
                       (p0[0] + px * sz * .6, p0[1] + py * sz * .6),
                       (p0[0] - px * sz * .4 - ux * sz * .5, p0[1] - py * sz * .4 - uy * sz * .5)],
                      fill=col + (255,))
    return glow(img, L, 26, 2)


def kiss(img, cx, cy, s=1.0, rot=0):
    """Lipstick kiss print: two lips with lip-print creases."""
    w, h = int(160 * s), int(110 * s)
    L = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    ox, oy = w // 2, h // 2
    up = [(ox + w * x, oy + h * y) for x, y in [(0, .5), (.12, .26), (.3, .14), (.45, .26), (.5, .3), (.55, .26),
                                                   (.7, .14), (.88, .26), (1, .5), (.5, .47)]]
    lo = [(ox + w * x, oy + h * y) for x, y in [(0, .5), (.5, .55), (1, .5), (.86, .74), (.66, .9), (.5, .92),
                                                   (.34, .9), (.14, .74)]]
    d.polygon(up, fill=LIPSTICK + (250,))
    d.polygon(lo, fill=LIPSTICK + (250,))
    lw = max(2, int(3 * s))
    for k in range(9):
        x = ox + w * (.18 + k * .08)
        d.line([(x, oy + h * .27), (x + 3, oy + h * .44)], fill=(110, 0, 18, 210), width=lw)
        d.line([(x, oy + h * .6), (x - 3, oy + h * .84)], fill=(110, 0, 18, 210), width=lw)
    d.line([(ox + w * .04, oy + h * .5), (ox + w * .96, oy + h * .5)], fill=(80, 0, 12, 255), width=max(3, int(5 * s)))
    L = L.filter(ImageFilter.GaussianBlur(1.1)).rotate(rot, resample=Image.BICUBIC)
    sh = Image.new("RGBA", L.size, (0, 0, 0, 0))
    sh.putalpha(L.getchannel("A").point(lambda v: v * 0.6))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), (int(cx - w + 6), int(cy - h + 6)))
    img.alpha_composite(L, (int(cx - w), int(cy - h)))
    return img


def kiss_row(img, x, y, n, s=0.75, gap=140):
    rots = [-8, 11, -15, 6]
    for k in range(n):
        img = kiss(img, x + k * gap, y + (14 if k % 2 else 0), s, rots[k % 4])
    return img


def phone3_kp(frame_idx):
    """Phone3 (lead vocal, the only consenting performer) = track 1 in the GoPro1 pose file; scaled to W x H."""
    import numpy as np
    z = np.load(r"$VIBECUT_SHOW_ROOT\_derived\people\GoPro1\02-Hit Me With Your Best Shot.npz")
    m = (z["frame_idx"] == frame_idx) & (z["track_id"] == 1)
    kp = z["kp"][m][0].copy()
    kp[:, 0] *= W / int(z["frame_w"])
    kp[:, 1] *= H / int(z["frame_h"])
    return kp


def phone3_shine(img, kp, seed=3):
    """Red/lime rim light hugging Phone3's silhouette (from pose) + sparks rising off her shoulders.
    Effects stay outside her body mask, never on her face, and only around her."""
    from PIL import ImageChops
    P = lambda i: (float(kp[i, 0]), float(kp[i, 1]))
    M = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(M)
    d.polygon([P(5), P(6), P(12), P(11)], fill=255)  # torso
    for a, b, w in [(5, 7, 46), (7, 9, 38), (6, 8, 46), (8, 10, 38), (11, 13, 62), (13, 15, 52),
                    (12, 14, 62), (14, 16, 52), (5, 6, 60), (11, 12, 70)]:
        d.line([P(a), P(b)], fill=255, width=w)
        d.ellipse([P(b)[0] - w / 2, P(b)[1] - w / 2, P(b)[0] + w / 2, P(b)[1] + w / 2], fill=255)
    hx, hy = (P(3)[0] + P(2)[0]) / 2, P(0)[1] - 18
    d.ellipse([hx - 55, hy - 62, hx + 55, hy + 62], fill=255)  # head
    d.polygon([(hx - 55, hy), (hx + 55, hy), (P(5)[0] + 15, P(5)[1] + 60), (P(6)[0] - 25, P(6)[1] + 80)], fill=255)  # hair
    M = M.filter(ImageFilter.GaussianBlur(6)).point(lambda v: 255 if v > 90 else 0)
    outer = M.filter(ImageFilter.MaxFilter(31))
    inner = M.filter(ImageFilter.MaxFilter(13))
    ring_r = ImageChops.subtract(outer, inner)
    ring_l = ImageChops.subtract(inner, M)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    L.paste(Image.new("RGBA", (W, H), RED + (255,)), (0, 0), ring_r.filter(ImageFilter.GaussianBlur(4)))
    L.paste(Image.new("RGBA", (W, H), LIMEHOT + (255,)), (0, 0), ring_l.filter(ImageFilter.GaussianBlur(2)))
    rnd = random.Random(seed)
    sd = ImageDraw.Draw(L)
    x0, x1 = min(P(7)[0], P(8)[0]) - 35, max(P(7)[0], P(8)[0]) + 35
    for k in range(40):  # sparks rising around her sides and shoulders
        side = rnd.choice([-1, 1])
        x = (x0 + rnd.uniform(-30, 40)) if side < 0 else (x1 + rnd.uniform(-40, 30))
        y = rnd.uniform(P(5)[1] - 40, P(13)[1])
        ln = rnd.uniform(18, 60)
        col = rnd.choice([RED, LIMEHOT, LIMEHOT, WHITE])
        streak(sd, (x, y + ln), (x + side * rnd.uniform(0, 8), y), col, rnd.choice([3, 4, 5]))
    for k in range(18):  # embers lifting off the shoulders, kept wide of the face
        side = rnd.choice([-1, 1])
        x = (P(6)[0] - rnd.uniform(40, 120)) if side < 0 else (P(5)[0] + rnd.uniform(40, 120))
        y = P(5)[1] - rnd.uniform(0, 140)
        r = rnd.uniform(3, 7)
        sd.ellipse([x - r, y - r, x + r, y + r], fill=rnd.choice([RED, LIMEHOT, WHITE]) + (255,))
    L.putalpha(ImageChops.subtract(L.getchannel("A"), M))  # never paint over her
    return glow(img, L, 20, 2)


def label(img, txt, xy, col=LIMEHOT):
    d = ImageDraw.Draw(img)
    d.text(xy, txt, font=font(BAHN, 34), fill=col + (230,))


# 1: first chorus. Smaller board high on the empty upper wall, heart as the bull; title lands as darts; kiss 1.
img = base(30)
cx, cy, R = int(W * .60), int(H * .17), int(205 * SC)
img = glow(img, board(cx, cy, R, lit=(0, 1)), 25, 1)
img = harsh_text(img, (int(W * .33), int(H * .045)), "HIT ME", 190, glowc=RED)
img = harsh_text(img, (int(W * .35), int(H * .195)), "WITH YOUR", 72, fill=LIMEHOT, stroke=INK, sw=4)
img = harsh_text(img, (int(W * .68), int(H * .06)), "BEST", 150, glowc=VENUE)
img = harsh_text(img, (int(W * .68), int(H * .17)), "SHOT", 150, glowc=VENUE)
d = ImageDraw.Draw(img)
dart(d, (cx + 70, cy - 40), 200, 220, 0.8)
img = kiss_row(img, int(W * .53), int(H * .315), 1)
label(img, "1  chorus: title lands as darts; the heart is the bull; kiss 1", (int(W * .33), int(H * .965) - 40))
img.convert("RGB").save(f"{D}/1.png")

# 2: FIRE AWAY, darts 1 and 2 land beside the heart; dart 3 in flight. Kiss 2.
img = base(60)
cx, cy, R = int(W * .77), int(H * .155), int(185 * SC)
img = glow(img, board(cx, cy, R, lit=(0, 5)), 30, 2)
L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
streak(ImageDraw.Draw(L), (W * .47, H * .35), (W * .63, H * .27), WHITE, 6)
img = Image.alpha_composite(img, L)
d = ImageDraw.Draw(img)
dart(d, (cx - 50, cy - 45), 200, 200, 0.7)
dart(d, (cx + 45, cy + 50), 215, 200, 0.7)
dart(d, (W * .63, H * .27), math.degrees(math.atan2(H * .27 - H * .35, W * .63 - W * .47)), 230, 0.9)
img = harsh_text(img, (int(W * .34), int(H * .035)), "FIRE", 210, fill=WHITE, stroke=RED, glowc=RED)
img = harsh_text(img, (int(W * .49), int(H * .045)), "AWAY", 210, fill=LIMEHOT, stroke=INK, glowc=VENUE)
img = kiss_row(img, int(W * .37), int(H * .29), 2)
label(img, "2  'fire away': darts 1, 2 miss the heart; dart 3 in flight; kiss 2", (int(W * .33), int(H * .965) - 40))
img.convert("RGB").save(f"{D}/2.png")

# 3: final chorus. Third FIRE AWAY dart hits: the heart EXPLODES into red/lime shards. Four kisses.
img = base(150)
cx, cy, R = int(W * .58), int(H * .17), int(215 * SC)
img = glow(img, board(cx, cy, R, lit=tuple(range(20)), heart=False), 30, 2)
img = explode(img, cx, cy, R)
img = phone3_shine(img, phone3_kp(1500))  # f150 = t 150 s = pose frame 1500
d = ImageDraw.Draw(img)
for tip, ang in [((cx - 45, cy - 70), 190), ((cx + 70, cy + 50), 215), ((cx - 80, cy + 45), 170)]:
    dart(d, tip, ang, 200, 0.6)
dart(d, (cx + 4, cy + 2), 205, 220, 0.8)
img = harsh_text(img, (int(W * .33), int(H * .035)), "FIRE", 170, fill=WHITE, stroke=RED, glowc=RED)
img = harsh_text(img, (int(W * .34), int(H * .16)), "AWAY", 170, fill=LIMEHOT, stroke=INK, glowc=VENUE)
img = harsh_text(img, (int(W * .72), int(H * .045)), "BACK ON", 120, glowc=VENUE)
img = harsh_text(img, (int(W * .72), int(H * .135)), "MY FEET", 150, fill=LIMEHOT, stroke=INK, glowc=VENUE)
img = kiss_row(img, int(W * .715), int(H * .28), 4, 0.6, 100)
label(img, "3  final 'fire away': heart explodes, Phone3 rim-lit + sparks; 4 kisses = 4 choruses",
      (int(W * .33), int(H * .965) - 40))
img.convert("RGB").save(f"{D}/3.png")
print("ok")
