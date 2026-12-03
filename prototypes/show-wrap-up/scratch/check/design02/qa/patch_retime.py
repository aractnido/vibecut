import re
p = r'$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_02.py'
s = open(p, encoding='utf-8').read()


def rep(a, b, cnt=1):
    global s
    n = s.count(a)
    assert n >= 1, a[:70]
    s = s.replace(a, b) if cnt == 0 else s.replace(a, b, cnt)


# ---------------------------------------------------------------- times
rep('''FREEZE = (174.0, 178.92)                                  # QA 3 measured: drums out at ~174.0 (spec said 170.94)
BOARD_FULL = 169.68
BOARD_FULL_OFF = 170.94
EXPLODE = 178.92
D5_LAUNCH = 178.75''', '''FREEZE = (174.0, 177.25)                                  # QA 3 measured: drums out at ~174.0 (spec said 170.94)
# Re-time 2026-11-26 (corrected lyrics): the last sung "fire away" is 151.24; nothing is sung after it. D4 on that
# "Fire" explodes the heart; 152-177 is aftermath only (shards settle, the board smoulders, the "Hey!" shout is one small
# board flash, the drum build lights segments, the band's final hit gets one board-wide flash before the fade-out).
EXPLODE = 151.24
STROBE_END = 151.24 + 1.88                                # the segments strobe for one bar after the explosion
HEY = 154.86
FINAL_HIT = 177.25''')

# ---------------------------------------------------------------- darts: D1-D3 stick, D3 cracks, D4 explodes
rep('''    """[(land time, r (fraction of R), angle deg)] D1-D5."""
    global DARTS
    if DARTS is None:
        fin = by_id("FIN")
        t5 = (word_time(fin["e"], "fire") if fin else None) or EXPLODE
        DARTS = [(Bq(22, 0), 0.40, 15.0), (Bq(38, 2), 0.75, 21.0), (Bq(70, 0), 0.45, -90.0),
                 (Bq(80, 0), 0.27, -50.0), (t5, 0.0, 0.0)]
    return DARTS''', '''    """[(land time, r (fraction of R), angle deg)] D1-D4: one per sung "fire away". D3 grazes the heart rim and cracks
    it; D4 lands dead centre on the last "Fire" and explodes it."""
    global DARTS
    if DARTS is None:
        DARTS = [(Bq(22, 0), 0.40, 15.0), (Bq(38, 0), 0.75, 21.0), (Bq(70, 0), 0.27, -50.0), (EXPLODE, 0.0, 0.0)]
    return DARTS''')
rep('''        t_launch = D5_LAUNCH if k == 4 else tl - 5 / FPS''', '''        t_launch = tl - 5 / FPS''')
rep('''    for k, (tl, r, a) in enumerate(darts()[:4]):
        sg = seg_of_angle(a)''', '''    for k, (tl, r, a) in enumerate(darts()[:3]):
        sg = seg_of_angle(a)''')
rep('''        p0 = dart_tip(3)''', '''        p0 = dart_tip(2)''')
rep('''        t4 = darts()[3][0]''', '''        t4 = darts()[2][0]''')
rep('''    for k in range(5):
        tl = darts()[k][0]''', '''    for k in range(4):
        tl = darts()[k][0]''')
rep('''        if k < 4 and t >= EXPLODE:''', '''        if k < 3 and t >= EXPLODE:''')
rep('''    for tl, _, _ in darts()[:4]:
        fr = frames_since(t, tl)''', '''    for tl, _, _ in darts()[:3]:
        fr = frames_since(t, tl)''')

# darts that read: longer, lighter metal, a dark edge
rep('''def draw_dart(d, tip, tail_deg, length=0.42 * R, sc=1.0, alpha=1.0):
    """The mock's dart: tip at `tip`, its body going back toward tail_deg (screen degrees), drawn length `length`."""
    k_ = length * sc / 238.0''', '''def draw_dart(d, tip, tail_deg, length=0.62 * R, sc=1.0, alpha=1.0):
    """The mock's dart: tip at `tip`, its body going back toward tail_deg (screen degrees), drawn length `length`.
    QA 2026-11-26 ("thin and faint"): longer (0.62R), light steel with a dark edge so it reads on the black board."""
    k_ = length * sc / 238.0''')
rep('''    ln = 230
    d.line([p(0), p(40)], fill=D_TIP + (A,), width=max(2, int(5 * k_)))
    d.polygon([p(40, -9), p(40, 9), p(120, 11), p(120, -11)], fill=D_BARREL + (A,))
    d.line([p(120), p(ln - 40)], fill=D_SHAFT + (A,), width=max(2, int(8 * k_)))
    d.polygon([p(ln - 60), p(ln, -38), p(ln + 8, -38), p(ln - 20)], fill=VENUE + (A,))
    d.polygon([p(ln - 60), p(ln, 38), p(ln + 8, 38), p(ln - 20)], fill=RED + (A,))''', '''    ln = 230
    E = (0, 0, 0, A)
    d.line([p(0), p(40)], fill=E, width=max(5, int(9 * k_)))
    d.polygon([p(36, -13), p(36, 13), p(124, 15), p(124, -15)], fill=E)
    d.line([p(120), p(ln - 40)], fill=E, width=max(6, int(14 * k_)))
    d.polygon([p(ln - 64), p(ln + 3, -42), p(ln + 12, -42), p(ln - 20)], fill=E)
    d.polygon([p(ln - 64), p(ln + 3, 42), p(ln + 12, 42), p(ln - 20)], fill=E)
    d.line([p(0), p(40)], fill=(235, 235, 235, A), width=max(3, int(5 * k_)))
    d.polygon([p(40, -9), p(40, 9), p(120, 11), p(120, -11)], fill=(150, 152, 158, A))
    d.line([p(44, -4), p(116, -5)], fill=(225, 228, 235, A), width=max(1, int(3 * k_)))
    d.line([p(120), p(ln - 40)], fill=(110, 112, 118, A), width=max(3, int(8 * k_)))
    d.polygon([p(ln - 60), p(ln, -38), p(ln + 8, -38), p(ln - 20)], fill=LIMEHOT + (A,))
    d.polygon([p(ln - 60), p(ln, 38), p(ln + 8, 38), p(ln - 20)], fill=LED + (A,))''')

# ---------------------------------------------------------------- what is lit after the explosion; no board-full sweep
rep('''    if t >= EXPLODE:                                      # all segments strobe on eighths: red rings, then lime rings
        n = int((t - EXPLODE) / (qlen(t) / 2))
        for i in range(20):
            if i % 2 == n % 2:
                on(i, 1.0)
        return lit, nums''', '''    if EXPLODE <= t < STROBE_END:                         # one bar of strobe on eighths: red rings, then lime rings
        n = int((t - EXPLODE) / (qlen(t) / 2))
        for i in range(20):
            if i % 2 == n % 2:
                on(i, 1.0)
        return lit, nums
    if t >= FINAL_HIT:                                     # the band's final hit: one board-wide flash
        fr = frames_since(t, FINAL_HIT)
        k = math.exp(-(t - FINAL_HIT) / 0.35)
        for i in range(20):
            on(i, k, 1.0 if fr < 2 else 0.0, True)
        return lit, nums''')
rep('''    if BOARD_FULL <= t < BOARD_FULL_OFF + beat:            # all 20 light in one clockwise sweep over 1 beat
        k_out = 1 - cl((t - BOARD_FULL_OFF) / beat)
        start = seg_of_angle(-90)
        for j in range(20):
            if t >= BOARD_FULL + j / 20.0 * qlen(BOARD_FULL):
                on((start + j) % 20, k_out, beds=True)
    return lit, nums''', '''    return lit, nums''')

# the smouldering hole
rep('''        tau = t - EXPLODE
        rim = mix(LED, CREASE, tau / 0.6)
        hp = heart_pts(LC, LC, R * .28)
        d.polygon(hp, fill=HOLE + (255,))
        d.line(hp + [hp[0]], fill=rim + (255,), width=4)''', '''        tau = t - EXPLODE
        hp = heart_pts(LC, LC, R * .28)
        d.polygon(hp, fill=HOLE + (255,))
        if tau < 0.6:
            rim = mix(LED, CREASE, tau / 0.6)
            ember = 0.0
        else:                                              # it smoulders: the rim breathes with each bar
            t0, bl = last_bar(t)
            ember = 0.30 + 0.35 * math.exp(-(t - t0) / 0.5)
            if t >= FINAL_HIT:
                ember = max(ember, math.exp(-(t - FINAL_HIT) / 0.4))
            rim = mix(CREASE, LED, ember)
        if ember > 0:
            em = Image.new("RGBA", L.size, LED + (0,))
            m = Image.new("L", L.size, 0)
            ImageDraw.Draw(m).line(hp + [hp[0]], fill=int(255 * ember), width=10)
            em.putalpha(m.filter(ImageFilter.GaussianBlur(6)))
            L.alpha_composite(em)
        d.line(hp + [hp[0]], fill=rim + (255,), width=4)''')

# board flashes: the "Hey!" (small) and the final hit
rep('''    dx = dy = 0
    if t >= EXPLODE:
        fr = frames_since(t, EXPLODE)
        if fr < 3:
            dx, dy = [(10, -6), (-6, 4), (3, -2)][fr]
        return dx, dy, sc, fl''', '''    dx = dy = 0
    fh = frames_since(t, HEY)                              # the "Hey!" shout: one small board flash
    if 0 <= fh < 3:
        fl = max(fl, (0.30, 0.18, 0.08)[fh])
    ff = frames_since(t, FINAL_HIT)                        # the band's final hit: one board-wide flash
    if 0 <= ff < 4:
        fl = max(fl, (0.70, 0.45, 0.25, 0.10)[ff])
    if t >= EXPLODE:
        fr = frames_since(t, EXPLODE)
        if fr < 3:
            dx, dy = [(10, -6), (-6, 4), (3, -2)][fr]
        return dx, dy, sc, fl''')

# shards: stay inside the frame at the top, settle and fade over ~2.4 s
rep('''        r0, r1 = R * rnd.uniform(.3, .5), R * rnd.uniform(1.0, 2.1)''', '''        r0, r1 = R * rnd.uniform(.3, .5), R * rnd.uniform(1.0, 2.1)
        if uy < 0:                                         # QA: never cut by the top edge of the frame
            r1 = min(r1, max(r0 + 10, (BCY - 30) / max(1e-3, -uy)))''')
rep('''    fade = 1.0 if tau <= 0.6 else 1 - cl((t - (EXPLODE + 0.6)) / (179.97 - EXPLODE - 0.6))''',
    '''    fade = 1.0 if tau <= 0.6 else 1 - cl((tau - 0.6) / 1.8)   # the shards settle and fade by 2.4 s''')
rep('''        x, y = cx_ + ux * rr, cy_ + uy * rr''', '''        x, y = cx_ + ux * rr, cy_ + uy * rr + (25 * (tau - 0.6) ** 2 if tau > 0.6 else 0.0)''')

# kisses: K4 on the 143.87 "Why don't you" (B(74,0))
rep('''def kiss_times():
    return [Bq(18, 0), Bq(34, 0), Bq(66, 0), Bq(76, 0)]''', '''def kiss_times():
    return [Bq(18, 0), Bq(34, 0), Bq(66, 0), Bq(74, 0)]''')

# ---------------------------------------------------------------- Phone3's climax: 150.0 -> 151.24 burst -> fade by 155
rep('''CLIMAX0, CLIMAX_FULL = 177.70, 178.80                     # the climax rim builds over the held chord, bursts at 178.92''',
    '''CLIMAX0, CLIMAX_FULL = 150.00, 151.10                     # the climax rim builds, bursts white-hot on the last "Fire"
SHINE_END, SHINE_OFF = 154.40, 155.00                      # about 3 s of shine, faded out by 155''')
rep('''    if CLIMAX0 <= t:                                      # a few early sparks over the held chord
        wins.append((CLIMAX0, EXPLODE, 4.0, 0, 13))
    if t >= EXPLODE:
        wins.append((EXPLODE, END, 30.0, 24, 12))''', '''    if CLIMAX0 <= t:                                      # a few early sparks while it builds
        wins.append((CLIMAX0, EXPLODE, 4.0, 0, 13))
    if t >= EXPLODE:
        wins.append((EXPLODE, SHINE_END, 30.0, 24, 12))''')
rep('''    climax = t >= CLIMAX0                                  # her one climax effect (plus the earlier spotlight)
    if not climax:
        return''', '''    climax = CLIMAX0 <= t < SHINE_OFF                      # her one climax effect (plus the earlier spotlight)
    if not climax:
        return''')
rep('''    lime_a, red_a = ride, ride
    if t < EXPLODE:''', '''    lime_a, red_a = ride, ride
    pres *= 1 - cl((t - SHINE_END) / (SHINE_OFF - SHINE_END))
    if t < EXPLODE:''')
# a clear, thicker rim (QA: "too thin")
rep('''    inner = dilate(Mk, odd(0.043 * S))
    outer = dilate(Mk, odd(0.10 * S))''', '''    inner = dilate(Mk, odd(0.065 * S))                     # QA: a clear rim (was 0.043 / 0.10 S)
    outer = dilate(Mk, odd(0.16 * S))''')
rep('''            r = rnd.uniform(0.012, 0.025) * Sb''', '''            r = rnd.uniform(0.018, 0.036) * Sb''')
rep('''        A = int(255 * a * spark_k)
        sd.ellipse([x - x0 - r, y - y0 - r, x - x0 + r, y - y0 + r], fill=col + (A,))''', '''        A = int(255 * a * spark_k)
        sd.ellipse([x - x0 - r, y - y0 - r, x - x0 + r, y - y0 + r], fill=col + (A,))
        rc = 0.45 * r                                      # a white-hot core: they read as sparks
        sd.ellipse([x - x0 - rc, y - y0 - rc, x - x0 + rc, y - y0 + rc], fill=(255, 255, 255, A))''')

open(p, 'w', encoding='utf-8').write(s)
print("ok")
