"""Rough concept mockups for 12 Rock You Like a Hurricane at the venue: 'Storm Track' (weather radar over Lake
Washington). One motif: a radar scope on the dark stage-right curtain; the storm's forecast track curls like a scorpion
tail and lands on City. Category number in the eye grows 1 -> 3 -> 5. Chrome HURRICANE on the upper-left curtain.
Frames: Nikon file time = song t - 37.434 (src/f<t>.png, song seconds)."""
import math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

D = os.path.dirname(os.path.abspath(__file__))
W, H = 2560, 1440
GRN, YEL, ORG, RED, MAG = (57, 255, 106), (255, 225, 74), (255, 140, 30), (255, 59, 48), (255, 43, 214)
WHITE, SCOPE, RING = (240, 246, 250), (6, 18, 30), (60, 140, 120)
IMPACT = "C:/Windows/Fonts/impact.ttf"
BAHN = "C:/Windows/Fonts/bahnschrift.ttf"

# Lake Washington, simplified, in scope units (-1..1, north up). City = east shore, north-middle.
LAKE = [(-.10, -.95), (.05, -.92), (.12, -.70), (.18, -.45), (.22, -.30), (.17, -.10), (.20, .10), (.22, .35),
        (.15, .60), (.10, .85), (.00, .95), (-.12, .85), (-.15, .55), (-.22, .30), (-.18, .05), (-.25, -.20),
        (-.20, -.50), (-.18, -.75)]
MERCER = [(-.02, .15), (.06, .18), (.07, .40), (.02, .55), (-.05, .45), (-.06, .25)]
KIRK = (.30, -.32)


def font(p, s):
    return ImageFont.truetype(p, s)


def base(t):
    return Image.open(f"{D}/src/f{t}.png").convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")


def glow(img, layer, r=18, k=2):
    g = layer.filter(ImageFilter.GaussianBlur(r))
    for _ in range(k):
        img = Image.alpha_composite(img, g)
    return Image.alpha_composite(img, layer)


def scope(cx, cy, R, sweep_deg, cat, track_pts, cells, struck=False, flood=0.0, seed=1):
    """Radar scope: rings, Lake Washington outline, rain cells, sweep wedge, storm track, City pin, CAT number."""
    P = lambda u, v: (cx + u * R, cy + v * R)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=SCOPE + (200,))
    # rain cells (radar reflectivity blobs), clipped to the scope
    C = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(C)
    rnd = random.Random(seed)
    for (u, v, s) in cells:
        for col, k in [(GRN, 1.0), (YEL, .62), (RED, .36), (MAG, .16)]:
            if s * k < .05:
                continue
            for _ in range(5):
                ju, jv = rnd.uniform(-.05, .05), rnd.uniform(-.05, .05)
                rr = s * k * R * rnd.uniform(.7, 1.0)
                x, y = P(u + ju, v + jv)
                cd.ellipse([x - rr, y - rr * .8, x + rr, y + rr * .8], fill=col + (150,))
    if flood:
        cd.ellipse([cx - R, cy - R, cx + R, cy + R], fill=RED + (int(110 * flood),))
    C = C.filter(ImageFilter.GaussianBlur(R * .05))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse([cx - R, cy - R, cx + R, cy + R], fill=255)
    C.putalpha(ImageChops.multiply(C.getchannel("A"), mask))
    L = Image.alpha_composite(L, C)
    d = ImageDraw.Draw(L)
    for k in (1, .66, .33):
        d.ellipse([cx - R * k, cy - R * k, cx + R * k, cy + R * k], outline=RING + (200,), width=3)
    d.line([P(-1, 0), P(1, 0)], fill=RING + (120,), width=2)
    d.line([P(0, -1), P(0, 1)], fill=RING + (120,), width=2)
    d.polygon([P(*p) for p in LAKE], outline=(150, 210, 255, 230), fill=(20, 60, 110, 120))
    d.polygon([P(*p) for p in MERCER], outline=(150, 210, 255, 230), fill=SCOPE + (220,))
    # sweep wedge with fading trail
    for k in range(30):
        a = sweep_deg - k * 1.5
        d.pieslice([cx - R, cy - R, cx + R, cy + R], a - 1.5, a, fill=GRN + (int(120 * (1 - k / 30)),))
    a = math.radians(sweep_deg)
    d.line([P(0, 0), P(math.cos(a), math.sin(a))], fill=GRN + (255,), width=4)
    # storm track: dotted forecast path that curls like a scorpion tail; the stinger lands on City
    pts = [P(*p) for p in track_pts]
    n = len(pts)
    tc = (RED if struck else WHITE)
    for i in range(n - 1):
        w = int(R * (.075 - .045 * i / n))
        d.line([pts[i], pts[i + 1]], fill=tc + (225,), width=w)
    for i in range(1, n - 1, 3):  # tail segments
        x, y = pts[i]
        rr = R * (.05 - .025 * i / n)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=SCOPE + (255,), width=3)
    tx, ty = pts[-1]
    px, py = pts[-2]
    ang = math.atan2(ty - py, tx - px)
    ux, uy, nx, ny = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
    s = R * .13
    d.polygon([(tx + ux * s, ty + uy * s), (tx - ux * s * .4 + nx * s * .5, ty - uy * s * .4 + ny * s * .5),
               (tx - ux * s * .1, ty - uy * s * .1), (tx - ux * s * .4 - nx * s * .5, ty - uy * s * .4 - ny * s * .5)],
              fill=(RED if struck else WHITE) + (255,))
    # City pin
    kx, ky = P(*KIRK)
    d.ellipse([kx - 11, ky - 11, kx + 11, ky + 11], fill=(RED if struck else YEL) + (255,))
    d.text((kx + 18, ky - 4), "CITY", font=font(BAHN, int(R * .10)), fill=WHITE + (255,), anchor="lm")
    d.text(P(0, -1.06), "LAKE WA  DOPPLER  OCT 10", font=font(BAHN, int(R * .085)), fill=(150, 210, 255, 230),
           anchor="md")
    out = glow(Image.new("RGBA", (W, H), (0, 0, 0, 0)), L, 14, 1)
    # category number in the storm eye (the head of the track)
    ex, ey = pts[0]
    E = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ed = ImageDraw.Draw(E)
    ed.text((ex, ey - R * .02), str(cat), font=font(IMPACT, int(R * .42)), fill=WHITE + (255,),
            stroke_width=5, stroke_fill=(RED if cat >= 3 else ORG) + (255,), anchor="mm")
    ed.text((ex, ey + R * .24), "CAT", font=font(BAHN, int(R * .10)), fill=WHITE + (255,), anchor="mm")
    return glow(out, E, 16, 1)


def track(head=(-.55, .55)):
    """Path from the storm eye (SW) north up the lake, then a scorpion-tail curl over the top, stinger down on City."""
    pts = []
    for k in range(16):
        t = k / 15
        pts.append((head[0] + (.05 - head[0]) * t + .10 * math.sin(t * 3.1), head[1] + (-.70 - head[1]) * t))
    cx, cy, r = .25, -.70, .20
    for k in range(1, 12):
        a = math.radians(180 + k / 11 * 235)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(KIRK)
    return pts


def chrome_text(img, xy, txt, size, sting=False, skew=-0.10):
    """80s airbrushed chrome caps: white top, steel body, dark horizon line, bright lower lip. Own lettering."""
    f = font(IMPACT, size)
    M = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(M)
    md.text(xy, txt, font=f, fill=255, anchor="la")
    x0, y0, x1, y1 = md.textbbox(xy, txt, font=f, anchor="la")
    if sting:  # a curled sting tip off the last letter's top-right (evokes, does not copy, the wordmark)
        md.arc([x1 - size * .30, y0 - size * .38, x1 + size * .12, y0 + size * .04], 200, 400, fill=255,
               width=int(size * .07))
        md.polygon([(x1 + size * .12, y0 - size * .17), (x1 + size * .02, y0 - size * .05),
                    (x1 + size * .20, y0 - size * .02)], fill=255)
        y0 -= int(size * .38)
    G = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(G)
    hgt = max(1, y1 - y0)
    for y in range(y0, y1 + 1):
        t = (y - y0) / hgt
        if t < .45:
            c = tuple(int(255 - (255 - 150) * t / .45) for _ in range(3))
            c = (c[0], c[1], min(255, c[2] + 15))
        elif t < .52:
            c = (25, 30, 45)
        elif t < .85:
            k = (t - .52) / .33
            c = (int(70 + 120 * k), int(80 + 120 * k), int(100 + 130 * k))
        else:
            c = (250, 250, 255)
        gd.line([(x0 - 40, y), (x1 + size, y)], fill=c + (255,))
    G.putalpha(M)
    O = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    O.paste(Image.new("RGBA", (W, H), (10, 10, 18, 255)), (0, 0), M.filter(ImageFilter.MaxFilter(9)))
    O = Image.alpha_composite(O, G)
    O = O.transform(O.size, Image.AFFINE, (1, skew, -skew * xy[1], 0, 1, 0), Image.BICUBIC)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(O.getchannel("A").point(lambda v: v * .7))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (10, 12))
    return Image.alpha_composite(img, O)


def bolt_text(img, xy, txt, size, col=WHITE, glowc=(140, 200, 255)):
    f = font(IMPACT, size)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(L).text(xy, txt, font=f, fill=col + (255,), anchor="la", stroke_width=3,
                           stroke_fill=(20, 40, 90, 255))
    g = Image.new("RGBA", (W, H), glowc + (0,))
    g.putalpha(L.getchannel("A").point(lambda v: v * .55))
    img = Image.alpha_composite(img, g.filter(ImageFilter.GaussianBlur(24)))
    return Image.alpha_composite(img, L)


def bolt(img, a, b, seed=2, w=6):
    rnd = random.Random(seed)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    pts = [a]
    for k in range(1, 9):
        t = k / 9
        pts.append((a[0] + (b[0] - a[0]) * t + rnd.uniform(-40, 40), a[1] + (b[1] - a[1]) * t))
    pts.append(b)
    d.line(pts, fill=WHITE + (255,), width=w)
    return glow(img, L, 18, 2)


def bars(img, x0, y0, x1, y1, n=7, bent=0.0, seed=4):
    """Isobar 'cage': pressure lines drawn as bars; bent > 0 bows them outward and snaps the middle ones."""
    rnd = random.Random(seed)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    for k in range(n):
        x = x0 + (x1 - x0) * k / (n - 1)
        off = bent * (k - (n - 1) / 2) * 30
        if bent and 2 <= k <= n - 3:
            gap = rnd.uniform(.40, .55)
            d.line([(x, y0), (x + off * .6, y0 + (y1 - y0) * gap - 30)], fill=(170, 220, 255, 230), width=8)
            d.line([(x + off * .6, y0 + (y1 - y0) * gap + 30), (x, y1)], fill=(170, 220, 255, 230), width=8)
        else:
            d.line([(x, y0), (x + off * .3, (y0 + y1) / 2), (x, y1)], fill=(170, 220, 255, 230), width=8)
    d.line([(x0 - 20, y0), (x1 + 20, y0)], fill=(170, 220, 255, 230), width=8)
    d.line([(x0 - 20, y1), (x1 + 20, y1)], fill=(170, 220, 255, 230), width=8)
    d.text(((x0 + x1) / 2, y1 + 26), "1004 mb  >  968 mb", font=font(BAHN, 30), fill=(170, 220, 255, 230),
           anchor="mt")
    return glow(img, L, 12, 1)


def label(img, txt, xy):
    ImageDraw.Draw(img).text(xy, txt, font=font(BAHN, 34), fill=YEL + (230,))


SC = (2335, 470, 185)  # scope on the dark stage-right curtain, clear of faces and the bass headstock

# 1: chorus 1, first landfall. CAT 1; the track's stinger touches City; HERE I AM on the downbeat with a bolt.
img = base(76)
img = Image.alpha_composite(img, scope(*SC, 40, 1, track(), [(-.5, .5, .32), (-.2, .1, .18)]))
img = chrome_text(img, (60, 235), "HURRICANE", 165)
img = bolt(img, (2060, 20), (2180, 330), seed=3)
img = bolt_text(img, (70, 455), "HERE I AM", 110)
label(img, "1  chorus 1: landfall on City, CAT 1; HERE I AM = bolt on the downbeat", (760, 1440 - 70))
img.convert("RGB").save(f"{D}/1.png")

# 2: verse 2, pressure. Isobar cage on the left curtain bows and snaps on 'breaks loose'; storm spins up, CAT 3.
img = base(98)
img = Image.alpha_composite(img, scope(*SC, 205, 3, track(), [(-.5, .5, .42), (-.1, -.1, .30), (.25, -.5, .15)], seed=5))
img = bars(img, 90, 190, 520, 480, bent=1.0)
img = bolt_text(img, (560, 440), "CAGES", 60, col=(170, 220, 255))
img = chrome_text(img, (570, 215), "BREAKS", 92, skew=-0.16)
img = chrome_text(img, (570, 322), "LOOSE", 92, skew=-0.16)
label(img, "2  verse 2: isobar cage snaps on 'breaks loose'; storm spins up to CAT 3; sting at 116.5", (760, 1440 - 70))
img.convert("RGB").save(f"{D}/2.png")

# 3: final chorus, held hurricane ~245-252.7. CAT 5, radar floods red/magenta, stinger struck (red), sting HURRICANE.
img = base(247)
img = Image.alpha_composite(img, scope(*SC, 320, 5, track(), [(-.5, .5, .55), (-.1, 0, .5), (.25, -.45, .4), (.4, .3, .3)], struck=True,
            flood=.6, seed=9))
img = chrome_text(img, (60, 225), "HURRICANE", 175, sting=True)
img = bolt(img, (1000, 10), (900, 200), seed=8)
img = bolt(img, (2050, 20), (2190, 330), seed=11)
label(img, "3  final chorus: CAT 5, radar floods red, the sting lands; HURRICANE grows its sting", (760, 1440 - 70))
img.convert("RGB").save(f"{D}/3.png")
print("ok")
