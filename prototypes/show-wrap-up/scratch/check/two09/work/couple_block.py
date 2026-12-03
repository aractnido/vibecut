# ---------------------------------------------------------------- COUPLE: the 2 is the two of them
def _two_path():
    """The numeral 2 as one hand-drawn stroke in a unit box (height 1, y down): ball terminal, the hook over the top,
    the downstroke, the base. Returns [(x, y, width)] and the arc-length fraction at each point."""
    pts = []
    for k in range(46):                                   # the hook: from the ball, up over the top, round to the right
        a = math.radians(155 + 245 * k / 45)
        pts.append((0.40 + 0.28 * math.cos(a), 0.30 + 0.28 * math.sin(a), 0.050 + 0.008 * k / 45))
    a_end = math.radians(400)
    p0, p1, p2 = (0.40 + 0.28 * math.cos(a_end), 0.30 + 0.28 * math.sin(a_end)), (0.50, 0.72), (0.06, 0.97)
    for k in range(1, 50):                                # the downstroke, thickening like a brush pressed down
        u = k / 49
        pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
                    (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1],
                    0.058 + 0.030 * math.sin(math.pi * u * 0.8)))
    q0, q1, q2 = p2, (0.40, 0.89), (0.86, 0.94)
    for k in range(1, 45):                                # the base: the floor they stand on, tapering out
        u = k / 44
        pts.append(((1 - u) ** 2 * q0[0] + 2 * (1 - u) * u * q1[0] + u * u * q2[0],
                    (1 - u) ** 2 * q0[1] + 2 * (1 - u) * u * q1[1] + u * u * q2[1], 0.062 - 0.040 * u))
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return pts, [v / L[-1] for v in L]


TWO_PATH = _two_path()
TWO_BASE0 = 46 + 49                                       # index where the base starts


def _figure(d, fx, fy, S, lean, col, alpha, scale=1.0):
    """A small standing figure of light (head and a soft A-line body), feet at (fx, fy), leaning by lean degrees."""
    if alpha <= 0.01:
        return
    th = math.radians(lean)
    co, si = math.cos(th), math.sin(th)
    h, k = 0.27 * S * scale, S * scale

    def rot(x, y):                                        # y up is negative; positive lean tips the head right
        return fx + x * co - y * si, fy + x * si + y * co

    body = []
    for i in range(13):                                   # rounded shoulders down to a wider hem
        a = math.pi + math.pi * i / 12
        body.append(rot(0.036 * k * math.cos(a), -0.70 * h + 0.030 * k * math.sin(a)))
    body += [rot(0.056 * k, -0.02 * h), rot(-0.056 * k, -0.02 * h)]
    d.polygon(body, fill=col + (int(240 * alpha),))
    hx_, hy_ = rot(0, -0.70 * h - 0.090 * k)
    r = 0.046 * k
    d.ellipse([hx_ - r, hy_ - r, hx_ + r, hy_ + r], fill=col + (int(240 * alpha),))


def couple(can, e, side_px, tier, t):
    """The 2 is the couple: a lime script numeral drawn as one line around two small figures of light, the base
    closing under both on the number word while they lean together into an amber warmth. Pure function of t."""
    cp = e["cfg"]["couple"]
    wt = {norm(w): ts for w, ts in e["words"]}
    t_one = wt.get(norm(cp["alone"]), e["start"])
    t_two = wt.get(norm(cp["word"]), t_one + 0.8)
    c_prev, c_next = shot_span(t_two)                     # lives in the shot of the number word
    t_off = min(cp.get("off", t_two + 3.5), c_next - 0.7)
    if t < max(t_one - 0.05, c_prev) or t > t_off + 0.62 or t >= c_next:
        return
    if tier == "panel":                                   # the lower half of the line's side panel
        x0, y0, x1, y1 = region(cp.get("side", "L"), "TL", side_px, tier)
        S = min(0.62 * (x1 - x0), 0.30 * OH)
        ox, oy = (x0 + x1) / 2 - 0.46 * S, 0.50 * OH
    else:                                                 # under the line, on the dark wall, clear of every face
        ox, oy, S = cp["at"]
    a_out = 1 - ss((t - t_off) / 0.6)
    pad = int(0.25 * S)
    W_, H_ = int(1.0 * S) + 2 * pad, int(1.05 * S) + 2 * pad
    lx0, ly0 = int(ox) - pad, int(oy) - pad
    lime = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    figs = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))

    def P(x, y):
        return pad + x * S, pad + y * S

    pts, fr = TWO_PATH
    # the line draws from just after the alone-word and closes its base exactly on the number word
    t_draw0 = t_one + 0.15
    v = ss(cl((t - t_draw0) / max(0.2, t_two - t_draw0)))
    if v > 0.005:
        d = ImageDraw.Draw(lime)
        bx, by = P(pts[0][0], pts[0][1])                   # the ball terminal, as in the jersey script
        rb = 0.062 * S * ss(v / 0.08)
        d.ellipse([bx - rb, by - rb, bx + rb, by + rb], fill=VENUE + (255,))
        for (xa, ya, _), (xb, yb, wb), fb in zip(pts, pts[1:], fr[1:]):
            if fb > v:
                break
            (ax, ay), (bx2, by2) = P(xa, ya), P(xb, yb)
            d.line([(ax, ay), (bx2, by2)], fill=VENUE + (255,), width=max(2, int(wb * S)))
            r = wb * S / 2
            d.ellipse([bx2 - r, by2 - r, bx2 + r, by2 + r], fill=VENUE + (255,))

    def floor(x):                                         # the top of the base under x: they stand on the 2
        p = min(pts[TWO_BASE0:], key=lambda q: abs(q[0] - x))
        return p[1] - p[2] / 2

    dg = ImageDraw.Draw(figs)
    lean_k = ss((t - (t_two - 0.22)) / 0.30)              # they lean together, landing on the number word
    f1x = 0.50                                            # one: alone on the alone-word, in the 2's shelter
    _figure(dg, *P(f1x, floor(f1x)), S, 9.0 * lean_k, FOAM, ss((t - t_one) * FPS / 9), 1.0)
    t2_in = t_one + 0.35                                  # two: walks in from the right while the line draws
    if t >= t2_in:
        u2 = ss((t - t2_in) / max(0.2, t_two - 0.1 - t2_in))
        f2x = 0.73 + 0.10 * (1 - u2)
        _figure(dg, *P(f2x, floor(min(f2x, 0.84))), S, -9.0 * lean_k, FOAM, ss((t - t2_in) / 0.25), 0.93)
    if t >= t_two - 0.15:                                 # the amber warmth blooms where they touch, breathing per bar
        bloom = ss((t - (t_two - 0.15)) / 0.6)
        breathe = 0.88 + 0.12 * math.cos(2 * math.pi * bars_since(t_two, t))
        warm = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
        cxw, cyw = P(0.615, 0.74)
        rw = 0.30 * S
        ImageDraw.Draw(warm).ellipse([cxw - rw, cyw - rw, cxw + rw, cyw + rw],
                                     fill=AMBER + (int(150 * bloom * breathe * a_out),))
        can.alpha_composite(warm.filter(ImageFilter.GaussianBlur(0.12 * S)), (lx0, ly0))
    if lime.getbbox():
        glow_paste(can, fade_alpha(lime, a_out), (lx0, ly0), max(3, int(0.05 * S)), k=0.8)
    fg = Image.new("RGBA", figs.size, AMBER_G + (0,))
    fg.putalpha(figs.getchannel("A"))
    can.alpha_composite(fade_alpha(fg.filter(ImageFilter.GaussianBlur(max(3, int(0.035 * S)))), 0.8 * a_out), (lx0, ly0))
    can.alpha_composite(fade_alpha(figs, a_out), (lx0, ly0))
