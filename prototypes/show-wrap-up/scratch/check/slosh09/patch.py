p = r"$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_09.py"
s = open(p, encoding="utf-8").read()


def rep(old, new):
    global s
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new, 1)


rep("from PIL import Image, ImageDraw, ImageFilter", "from PIL import Image, ImageChops, ImageDraw, ImageFilter")

rep('''# ---------------------------------------------------------------- CHEERS: a pint and a wine glass meet on "you"
def glass_poly(''', '''# ---------------------------------------------------------------- CHEERS: a pint and a wine glass meet on "you"
# The liquids slosh (band leader's note 2026-11-26): each surface is a line through the glass axis at its fill height,
# level in the world at rest, tilted by phi = a damped oscillator (tau 0.35 s, 2.2 Hz) driven by the glass's own
# acceleration (so it tilts against the travel while it slides in) plus a sharper kick on the clink, with a small wave
# crest running across and two droplets. Everything is summed from the motion history: still a pure function of t.
SL_TAU, SL_W, SL_DT, SL_GAIN, SL_MAX = 0.35, 2 * math.pi * 2.2, 1 / 240, 0.0, 12.0
SL_KICK = 7.0                                             # degrees, the clink's extra surge toward the other glass


def slosh(xf, t, H):
    """Surface angle (degrees, screen; + = left side high) of a glass whose base x is xf(s), from its last 1.5 s."""
    k1 = math.floor(t / SL_DT)
    s = (k1 - np.arange(int(1.5 / SL_DT))) * SL_DT
    X = np.array([xf(v) for v in np.concatenate(([s[0] + SL_DT], s, [s[-1] - SL_DT]))])
    a = (X[:-2] - 2 * X[1:-1] + X[2:]) / (SL_DT * SL_DT * H)      # acceleration in glass heights / s^2
    u = t - s
    h = np.exp(-u / SL_TAU) * np.sin(SL_W * u) / SL_W
    return SL_GAIN * float((a * h).sum()) * SL_DT


def surface(P, phi, L, crest=None, n=64):
    """A liquid surface through P at phi degrees, +-L px long, with an optional crest (s_c, amp, sigma) riding on it;
    returns (the surface points, the polygon of everything below it)."""
    ph = math.radians(phi)
    dx, dy, ux, uy = math.cos(ph), math.sin(ph), math.sin(ph), -math.cos(ph)
    pts = []
    for i in range(n + 1):
        sv = -L + 2 * L * i / n
        o = crest[1] * math.exp(-((sv - crest[0]) / crest[2]) ** 2) if crest else 0.0
        pts.append((P[0] + sv * dx + o * ux, P[1] + sv * dy + o * uy))
    below = pts + [(pts[-1][0] - 3 * L * ux, pts[-1][1] - 3 * L * uy), (pts[0][0] - 3 * L * ux, pts[0][1] - 3 * L * uy)]
    return pts, below


def on_surface(P, phi, sv, crest=None):
    ph = math.radians(phi)
    o = crest[1] * math.exp(-((sv - crest[0]) / crest[2]) ** 2) if crest else 0.0
    return P[0] + sv * math.cos(ph) + o * math.sin(ph), P[1] + sv * math.sin(ph) - o * math.cos(ph)


def clip_paint(lay, cav, col, below=None, line=None, width=1):
    """Paint col where the glass's inside (cav) meets the region below a surface, or a surface line: clipped to it."""
    xs, ys = [p[0] for p in cav], [p[1] for p in cav]
    bx0, by0 = max(0, int(min(xs)) - 2), max(0, int(min(ys)) - 2)
    bx1, by1 = min(lay.width, int(max(xs)) + 3), min(lay.height, int(max(ys)) + 3)
    if bx1 <= bx0 or by1 <= by0:
        return
    sh = lambda pts: [(x - bx0, y - by0) for x, y in pts]
    m1, m2 = Image.new("L", (bx1 - bx0, by1 - by0), 0), Image.new("L", (bx1 - bx0, by1 - by0), 0)
    ImageDraw.Draw(m1).polygon(sh(cav), fill=255)
    if below is not None:
        ImageDraw.Draw(m2).polygon(sh(below), fill=255)
    else:
        ImageDraw.Draw(m2).line(sh(line), fill=255, width=width, joint="curve")
    lay.paste(Image.new("RGBA", m1.size, col), (bx0, by0), ImageChops.multiply(m1, m2))


def crest_at(sl, w, H):
    """The clink's wave crest: starts at the clink-side wall, runs across the surface and dies out."""
    age = sl.get("age")
    if age is None or age > 0.8:
        return None
    return sl["side"] * (0.45 * w - w * age / 0.5), 0.05 * H * ss(age / 0.04) * math.exp(-age / 0.2), 0.07 * H


def droplets(d, P, phi, crest, w, H, sl, col, alpha):
    """Two droplets hop off the surface on the clink side and fall back in."""
    age = sl.get("age")
    if age is None or age > 0.5:
        return
    for vx, vy, r in ((0.25, 1.1, 0.020), (-0.10, 1.45, 0.015)):
        x0, y0 = on_surface(P, phi, sl["side"] * 0.30 * w, crest)
        x = x0 + sl["side"] * vx * H * age
        y = y0 - vy * H * age + 2.0 * H * age * age
        rr = r * H
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col + (int(235 * alpha * (1 - ss(age / 0.5))),))


def glass_poly(''')

rep('''def draw_glass(lay, gx, gy, H, tilt, alpha, t, t_bub, warm, fill_k=0.78):
    rot, width_at = glass_poly(gx, gy, H, tilt)
    d = ImageDraw.Draw(lay)
    lw = max(2, int(0.035 * H))
    beer = BEER_W if warm else BEER

    def band(f0, f1):
        return [rot(-width_at(f0) / 2 + lw, -f0 * H), rot(width_at(f0) / 2 - lw, -f0 * H),
                rot(width_at(f1) / 2 - lw, -f1 * H), rot(-width_at(f1) / 2 + lw, -f1 * H)]

    d.polygon(band(0.04, fill_k), fill=beer + (int(120 * alpha),))
    d.polygon(band(fill_k, 0.95), fill=FOAM + (int(200 * alpha),))
    for k in range(4):                                    # the foam head's bumps
        fx = -width_at(0.95) / 2 + (k + 0.5) * width_at(0.95) / 4
        cxp, cyp = rot(fx, -0.95 * H)
        r = 0.085 * H
''', '''def draw_glass(lay, gx, gy, H, tilt, alpha, t, t_bub, warm, fill_k=0.78, sl=None):
    rot, width_at = glass_poly(gx, gy, H, tilt)
    d = ImageDraw.Draw(lay)
    lw = max(2, int(0.035 * H))
    beer = BEER_W if warm else BEER
    sl = sl or {"phi": 0.0}

    def band(f0, f1):
        return [rot(-width_at(f0) / 2 + lw, -f0 * H), rot(width_at(f0) / 2 - lw, -f0 * H),
                rot(width_at(f1) / 2 - lw, -f1 * H), rot(-width_at(f1) / 2 + lw, -f1 * H)]

    phi, w95 = sl["phi"], width_at(0.95)                  # world angle: level at rest, plus the slosh
    crest = crest_at(sl, width_at(fill_k), H)
    P_b, P_f = rot(0, -fill_k * H), rot(0, -0.95 * H)
    cav = band(0.04, 0.985)                               # the glass's inside: beer and foam are clipped to it
    clip_paint(lay, cav, FOAM + (int(200 * alpha),), below=surface(P_f, phi, H, crest)[1])
    clip_paint(lay, cav, beer + (int(120 * alpha),), below=surface(P_b, phi, H, crest)[1])
    for k in range(4):                                    # the foam head's bumps ride the tilted surface
        cxp, cyp = on_surface(P_f, phi, -w95 / 2 + (k + 0.5) * w95 / 4, crest)
        r = 0.085 * H
''')

rep('''    d.line(hl, fill=(255, 255, 255, int(150 * alpha)), width=max(1, lw // 2))
    return rot(width_at(1) / 2, -H) if tilt >= 0 else rot(-width_at(1) / 2, -H)
''', '''    d.line(hl, fill=(255, 255, 255, int(150 * alpha)), width=max(1, lw // 2))
    droplets(d, P_b, phi, crest, width_at(fill_k), H, sl, beer, alpha)
    return rot(width_at(1) / 2, -H) if tilt >= 0 else rot(-width_at(1) / 2, -H)
''')

rep('''def draw_wine(lay, gx, gy, H, tilt, alpha, fill_u=0.52):''',
    '''def draw_wine(lay, gx, gy, H, tilt, alpha, fill_u=0.52, sl=None):''')

rep('''    wine = side(0.02, fill_u, -1, lw) + side(0.02, fill_u, 1, lw)[::-1]
    d.polygon(wine, fill=WINE + (int(185 * alpha),))
    d.line([rot(-bw(fill_u) / 2 + lw, -(f_b + fill_u * (1 - f_b)) * H),
            rot(bw(fill_u) / 2 - lw, -(f_b + fill_u * (1 - f_b)) * H)],
           fill=WINE_HI + (int(230 * alpha),), width=max(2, int(0.75 * lw)))
''', '''    sl = sl or {"phi": 0.0}
    phi, w_s = sl["phi"], bw(fill_u)                      # world angle: level at rest, plus the slosh
    crest = crest_at(sl, w_s, H)
    P = rot(0, -(f_b + fill_u * (1 - f_b)) * H)
    cav = side(0.02, 0.99, -1, lw) + side(0.02, 0.99, 1, lw)[::-1]   # the bowl's inside: the wine is clipped to it
    pts, below = surface(P, phi, H, crest)
    clip_paint(lay, cav, WINE + (int(185 * alpha),), below=below)
    clip_paint(lay, cav, WINE_HI + (int(230 * alpha),), line=pts, width=max(2, int(0.75 * lw)))
''')

rep('''    d.line(side(0.25, 0.85, -1, 2.2 * lw, 8), fill=(255, 255, 255, int(150 * alpha)), width=max(1, lw // 2))
    return rot(0.30 * H, -H) if tilt >= 0 else rot(-0.30 * H, -H)
''', '''    d.line(side(0.25, 0.85, -1, 2.2 * lw, 8), fill=(255, 255, 255, int(150 * alpha)), width=max(1, lw // 2))
    droplets(d, P, phi, crest, w_s, H, sl, WINE_HI, alpha)
    return rot(0.30 * H, -H) if tilt >= 0 else rot(-0.30 * H, -H)
''')

rep('''    def pos(t_in, sgn):
        u_in''', '''    def pos(t_in, sgn, t=t):
        u_in''')

rep('''        x, tl, a = pos(t_in, sgn)
        if sgn < 0:                                       # the pint on "me", the wine glass on the next line
            draw_glass(lay, x - lx0, gy - ly0, H, tl, a * a_out, t, tb, warm)
        else:
            draw_wine(lay, x - lx0, gy - ly0, H, tl, a * a_out)
''', '''        x, tl, a = pos(t_in, sgn)
        age = t - clink if t >= clink else None           # the slosh: driven by this glass's motion, kicked on the clink
        kick = 0.0 if age is None else sgn * SL_KICK * (1 - math.exp(-age / 0.025)) * math.exp(-age / SL_TAU) * math.cos(SL_W * age)
        phi = slosh(lambda s_, ti=t_in, sg=sgn: pos(ti, sg, s_)[0], t, H) + kick
        sl = {"phi": max(-SL_MAX, min(SL_MAX, phi)), "age": age, "side": -sgn}
        if sgn < 0:                                       # the pint on "me", the wine glass on the next line
            draw_glass(lay, x - lx0, gy - ly0, H, tl, a * a_out, t, tb, warm, sl=sl)
        else:
            draw_wine(lay, x - lx0, gy - ly0, H, tl, a * a_out, sl=sl)
''')
open(p, "w", encoding="utf-8").write(s)
print("patched")
