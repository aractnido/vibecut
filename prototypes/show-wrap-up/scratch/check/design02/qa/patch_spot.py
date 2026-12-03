p = r'$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_02.py'
s = open(p, encoding='utf-8').read()


def rep(a, b):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b, 1)


rep('''    keep = box_keep(t, x0, 0, w, h)                        # never on anyone else''',
    '''    keep = box_keep(t, x0, 0, w, h)                        # never on anyone else
    # QA 2026-11-26 (blocker): no haze over her face or hair (it read as a white beard). The beam and the halo are
    # suppressed over her head ellipse (x 1.35) and hair; the brightest light falls on her body and the floor.
    fm = Image.new("L", (w, h), 0)
    if head is not None:
        hxx, hyy, hw, hh = head
        df = ImageDraw.Draw(fm)
        df.ellipse([hxx - 1.35 * hw, hyy - 1.30 * hh, hxx + 1.35 * hw, hyy + 1.45 * hh], fill=255)
        if ok(5) and ok(6):
            P5, P6 = (kp[5, 0] - x0, kp[5, 1]), (kp[6, 0] - x0, kp[6, 1])
            df.polygon([(hxx - 1.2 * hw, hyy), (hxx + 1.2 * hw, hyy), (P5[0] + 0.10 * S, P5[1] + 0.28 * S),
                        (P6[0] - 0.13 * S, P6[1] + 0.34 * S)], fill=255)
    face = 1.0 - np.asarray(fm.filter(ImageFilter.GaussianBlur(0.05 * S)), np.float32) / 255.0''')
rep('''    for lay_a, col in ((outer, WARM), (core, mix(WARM, LIMEHOT, 0.65)), (pool, mix(WARM, LIMEHOT, 0.5)), (halo, WARM)):
        la = lay_a * keep''', '''    for lay_a, col, fk in ((outer, WARM, True), (core, mix(WARM, LIMEHOT, 0.65), True),
                           (pool, mix(WARM, LIMEHOT, 0.5), False), (halo, WARM, True)):
        la = lay_a * keep * (face if fk else 1.0)''')
rep('''    grad = np.linspace(0.55, 1.0, h, dtype=np.float32)[:, None]   # brighter toward the floor''',
    '''    grad = np.linspace(0.30, 1.0, h, dtype=np.float32)[:, None] ** 1.4   # brightest on her body and the floor''')
rep('''    lay = Image.fromarray(out, "RGBA")
    d = ImageDraw.Draw(lay)
    rnd = random.Random(137)                               # slow dust motes drifting in the beam''',
    '''    lay = Image.fromarray(out, "RGBA")
    motes = Image.new("RGBA", (w, h), (0, 0, 0, 0))        # light dust on its own layer (QA: no dark specks)
    d = ImageDraw.Draw(motes)
    rnd = random.Random(137)                               # slow dust motes drifting in the beam''')
rep('''        if not (0 <= xi < w and 0 <= yi < h) or keep[yi, xi] < 0.5:
            continue
        d.ellipse([x - x0 - r, y - r, x - x0 + r, y + r], fill=WARM + (int(220 * k * tw),))
    can.alpha_composite(lay, (x0, 0))''', '''        if not (0 <= xi < w and 0 <= yi < h) or keep[yi, xi] < 0.5 or face[yi, xi] < 0.5:
            continue
        d.ellipse([x - x0 - r, y - r, x - x0 + r, y + r], fill=(255, 252, 236, int(230 * k * tw)))
    lay.alpha_composite(motes.filter(ImageFilter.GaussianBlur(1.2)))
    lay.alpha_composite(motes)
    can.alpha_composite(lay, (x0, 0))''')
rep('''# no rim, no sparks), and the red/lime rim light + sparks at the climax (178.92 to the end). Nothing else on her.''',
    '''# no rim, no sparks), and the red/lime rim light + sparks at the climax (builds from 150.0, white-hot on the last
# "Fire" 151.24, fades by 155). Nothing else on her.''')
open(p, 'w', encoding='utf-8').write(s)
print('ok')
