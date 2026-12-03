p = r'$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_02.py'
s = open(p, encoding='utf-8').read()
i = s.index('def spotlight(can, t):')
j = s.index('# ---------------------------------------------------------------- the frame')
spot = r'''def spotlight(can, t):
    """The held "away": a clearly visible warm white beam with a lime tint, from off the top of the frame down to a pool
    at Phone3's feet, a halo ring behind her head and slow dust in the beam. Placed from her pose only; light may fall on
    her (she consented); it is kept off every other person's box. Fades in and out over 0.3 s."""
    if not (SPOT[0] <= t < SPOT[1] + 0.3):
        return
    kp, pres = pose_at(t)
    if kp is None or pres <= 0.01:
        return
    S = torso_S(kp)
    if not S:
        return
    k = cl((t - SPOT[0]) / 0.3) * (1 - cl((t - SPOT[1]) / 0.3)) * pres
    if k <= 0.01:
        return
    ok = lambda i: kp[i, 2] >= 0.3
    xs = [kp[i, 0] for i in range(17) if ok(i)]
    cx = float(kp[0, 0]) if ok(0) else float(np.mean(xs))
    feet = [kp[i, 1] for i in (15, 16) if ok(i)] or [kp[i, 1] for i in (13, 14) if ok(i)]
    fy = float(max(feet)) if feet else float(max(kp[i, 1] for i in range(17) if ok(i))) + 0.5 * S
    fx = float(np.mean([kp[i, 0] for i in (15, 16) if ok(i)])) if any(ok(i) for i in (15, 16)) else cx
    fy = min(fy, OH - 150.0)                               # her feet sit below the GoPro1 inset: the pool stays on the picture
    ew, eh = 0.62 * S, 0.12 * S                            # the pool of light at her feet
    top_w = 0.20 * S
    x0, x1 = int(min(cx, fx) - ew - 0.4 * S), int(max(cx, fx) + ew + 0.4 * S)
    x0, x1 = max(0, x0), min(OW, x1)
    y1 = min(OH, int(fy + eh + 0.2 * S))
    w, h = x1 - x0, y1
    if w < 8 or h < 8:
        return

    def cone(tw, bw, blur):
        m = Image.new("L", (w, h), 0)
        dc = ImageDraw.Draw(m)
        dc.polygon([(cx - x0 - tw, 0), (cx - x0 + tw, 0), (fx - x0 + bw, fy), (fx - x0 - bw, fy)], fill=255)
        dc.ellipse([fx - x0 - bw, fy - eh * bw / ew, fx - x0 + bw, fy + eh * bw / ew], fill=255)
        return np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255.0
    grad = np.linspace(0.55, 1.0, h, dtype=np.float32)[:, None]   # brighter toward the floor
    breath = 0.92 + 0.08 * math.cos(2 * math.pi * qpos(t) / 4)  # it breathes once per bar
    outer = cone(top_w, ew, 0.10 * S) * grad * 0.42 * k * breath  # warm white
    core = cone(0.45 * top_w, 0.45 * ew, 0.08 * S) * grad * 0.30 * k * breath   # lime-tinted core
    pm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(pm).ellipse([fx - x0 - ew, fy - eh, fx - x0 + ew, fy + eh], fill=255)
    pool = np.asarray(pm.filter(ImageFilter.GaussianBlur(0.05 * S)), np.float32) / 255.0 * 0.50 * k
    halo = np.zeros((h, w), np.float32)
    _, head = body_mask(kp, S, x0, 0, w, h)
    if head is not None:                                   # a halo ring behind her head (her face stays clear)
        hxx, hyy, hw, hh = head
        hm = Image.new("L", (w, h), 0)
        r_o, r_i = 1.75 * max(hw, hh), 1.12 * max(hw, hh)
        dh = ImageDraw.Draw(hm)
        dh.ellipse([hxx - r_o, hyy - r_o, hxx + r_o, hyy + r_o], fill=255)
        dh.ellipse([hxx - r_i, hyy - r_i, hxx + r_i, hyy + r_i], fill=0)
        halo = np.asarray(hm.filter(ImageFilter.GaussianBlur(0.06 * S)), np.float32) / 255.0 * 0.55 * k
    keep = box_keep(t, x0, 0, w, h)                        # never on anyone else
    rgb = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)
    for lay_a, col in ((outer, WARM), (core, mix(WARM, LIMEHOT, 0.65)), (pool, mix(WARM, LIMEHOT, 0.5)), (halo, WARM)):
        la = lay_a * keep
        rgb = rgb * (1 - la[..., None]) + np.array(col, np.float32) * la[..., None]
        a = a + la * (1 - a)
    rgb = rgb / np.maximum(a[..., None], 1e-4)
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(a * 255, 0, 255)]).astype(np.uint8)
    lay = Image.fromarray(out, "RGBA")
    d = ImageDraw.Draw(lay)
    rnd = random.Random(137)                               # slow dust motes drifting in the beam
    for i in range(60):
        v = rnd.uniform(0.05, 0.95)
        y = (v * fy + (t - SPOT[0]) * rnd.uniform(-0.05, 0.06) * S) % max(1.0, fy)
        u = y / max(1.0, fy)
        half = top_w + (ew - top_w) * u
        xc = cx + (fx - cx) * u
        x = xc + rnd.uniform(-0.85, 0.85) * half + 0.04 * S * math.sin(1.3 * (t - SPOT[0]) + rnd.uniform(0, 6.28))
        r = rnd.uniform(0.007, 0.015) * S
        tw = 0.55 + 0.45 * math.sin(2.1 * (t - SPOT[0]) + i)
        xi, yi = int(x - x0), int(y)
        if not (0 <= xi < w and 0 <= yi < h) or keep[yi, xi] < 0.5:
            continue
        d.ellipse([x - x0 - r, y - r, x - x0 + r, y + r], fill=WARM + (int(220 * k * tw),))
    can.alpha_composite(lay, (x0, 0))


'''
s = s[:i] + spot + s[j:]
old = 'def odd(v):'
new = r'''def occ_db():
    if "occ" not in _C:
        d = json.load(open(os.path.join(T.W_, "_derived", "people_out", "02-Phone3.json"), encoding="utf-8"))
        _C["occ"] = {int(k): v for k, v in (d.get("occluders") or {}).items() if v}
    return _C["occ"]


def occ_boxes(t):
    """Everyone else's boxes (output px) at t: only for keeping clear, never drawn."""
    db = occ_db()
    f = F(t)
    for o in (0, -1, 1, -2, 2):
        if f + o in db:
            return db[f + o]
    return []


def box_keep(t, x0, y0, w, h, feather=6):
    """1 outside every occluder box, 0 inside (feathered a little outward), on a crop."""
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for bx0, by0, bx1, by1 in occ_boxes(t):
        d.rectangle([bx0 - x0 - feather, by0 - y0 - feather, bx1 - x0 + feather, by1 - y0 + feather], fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(feather / 2)), np.float32) / 255.0
    a = np.maximum(a, np.asarray(m, np.float32) / 255.0)
    return 1.0 - a


def visible_n(f):
    filled, have, shot = pose_db()
    if f < 0 or f >= len(have) or not have[f]:
        return 0
    boxes = occ_db().get(f, [])
    n = 0
    for x, y, c in filled[f]:
        if c < 0.3:
            continue
        if any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes):
            continue
        n += 1
    return n


def vis_alpha(t, need=6, fade=4):
    """1 while at least `need` of her keypoints are visible (conf >= 0.3, outside every other person's box); fades
    out over `fade` frames when she gets mostly hidden, and back in over `fade` frames."""
    f = F(t)
    bad = 0
    while bad < fade and visible_n(f - bad) < need:
        bad += 1
    if bad:
        return 1.0 - bad / float(fade)
    good = 0
    while good < fade and visible_n(f - good) >= need:
        good += 1
    if good < fade and visible_n(f - good) < need:
        return good / float(fade)
    return 1.0


def odd(v):'''
assert old in s
s = s.replace(old, new, 1)
old = '''    ride = 0.85 + 0.15 * vocal(t)                           # after the white-hot frames the glow rides the vocal'''
new = '''    va = vis_alpha(t)                                      # mostly hidden: fade out instead of outlining a fragment
    if va <= 0.01:
        return
    pres *= va
''' + old
assert old in s
s = s.replace(old, new)
old = '''    a = a * (1 - Mk.astype(np.float32) / 255.0) * pres     # nothing is ever painted on her'''
new = old + '''
    a = a * box_keep(t, x0, y0, w, h)                       # and nothing on anyone else's box'''
assert old in s
s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print("ok")
