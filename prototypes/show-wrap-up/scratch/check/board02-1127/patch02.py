import sys
p = r"$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_02.py"
s = open(p, encoding="utf-8").read()


def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:80])
    s = s.replace(a, b)


# 1. constants
rep('''SPOT = (136.63, 138.67)
WARM = (255, 246, 222)
''', '''SPOT = (136.63, 138.67)
WARM = (255, 246, 222)

# Board only on TITLE8 (the band leader 2026-11-27: "draw the dart board and kisses ... just to the right below of the word SHOT.
# Get rid of the constant dartboard"; kinetic-typography spec in metadata/specs/02-revision-1127.md section 6). The
# all-song board and the burned GoPro1 copy are gone; the board is drawn flat, on every camera, at 0.60 scale just
# right of and below SHOT (TITLE8, lands 149.76): in 2 frames after SHOT, the kisses press in on the next eighths,
# DART-X + explosion as before (scaled), it leaves over 10 frames at the drum build (163.51), before Phone3 walks left.
BS = 0.60                                                 # board scale: R 95, disc 1.12R = 106 px
LATE_C = (1095.0, 430.0)                                  # board centre (disc x 989-1201, y 324-536)
LATE_FROM = (1065.0, 410.0)                               # entrance: slides out of SHOT to LATE_C (ease-out)
LATE_ON_T = 149.76                                        # TITLE8 SHOT lands; the board starts 2 frames later
LATE_IN = {0: (0.55, 0.35, 4.0), 1: (0.85, 0.70, 3.0), 2: (1.08, 1.0, 2.0), 3: (1.02, 1.0, 1.0)}  # scale, alpha, blur
LATE_OFF_T = 163.51                                       # exit: the drum build
LATE_OFF_N = 10                                           # alpha 1 -> 0, scale 1 -> 0.85, blur 0 -> 6 over 10 frames
LATE_SHARD_Y0 = 520                                       # shards / the falling dart fade below this
PHONE3_ZONE = (1150, 480)                                  # no shard right of x 1150 below y 480 (Phone3's head)
''')

# 2. draw_board with the late state
rep('''def draw_board(can, t):
    L = board_layer(t)
    dx, dy, sc, fl = board_offset(t)
    fl *= BOARD_FLASH_K''', '''def late_on_f():
    return F(LATE_ON_T) + 2


def late_state(t):
    """(centre x, centre y, scale, alpha, blur) of the board at t, or None when it is not on screen."""
    fr = F(t) - late_on_f()
    fo = F(t) - F(LATE_OFF_T)
    if fr < 0 or fo >= LATE_OFF_N:
        return None
    if fr in LATE_IN:
        u = 1 - (1 - fr / 4.0) ** 2
        sc, al, bl = LATE_IN[fr]
        return (LATE_FROM[0] + (LATE_C[0] - LATE_FROM[0]) * u, LATE_FROM[1] + (LATE_C[1] - LATE_FROM[1]) * u,
                sc, al, bl)
    if fo >= 0:
        u = fo / float(LATE_OFF_N)
        return LATE_C[0], LATE_C[1], 1.0 - 0.15 * u, 1.0 - u, 6.0 * u
    return LATE_C[0], LATE_C[1], 1.0, 1.0, 0.0


def draw_board(can, t, st):
    L = board_layer(t)
    dx, dy, sc, fl = board_offset(t)
    _, _, k_in, al_in, bl_in = st
    sc *= k_in * BS
    fl *= BOARD_FLASH_K''')
rep('''    if sc != 1.0:
        L = L.resize((int(LS * sc), int(LS * sc)), Image.BICUBIC)
    sh = Image.new("RGBA", L.size, (0, 0, 0, 0))''', '''    if sc != 1.0:
        L = L.resize((int(LS * sc), int(LS * sc)), Image.LANCZOS)
    if bl_in > 0.05:
        L = L.convert("RGBa").filter(ImageFilter.GaussianBlur(bl_in)).convert("RGBA")
    if al_in < 0.999:
        L.putalpha(L.getchannel("A").point(lambda v: int(v * al_in)))
    sh = Image.new("RGBA", L.size, (0, 0, 0, 0))''')
rep('''    can.alpha_composite(sh, (ox + 6, oy + 8))''', '''    can.alpha_composite(sh, (ox + 4, oy + 5))''')

# 3. shake scaled
rep('''            dx, dy = [(10, -6), (-6, 4), (3, -2)][fr]''', '''            dx, dy = [(6, -4), (-4, 2), (2, -1)][fr]     # x BS (0.60)''')

# 4. explosion scaled
rep('''    tau = t - EXPLODE
    if tau < 0:
        return
    E = int(2.6 * R) + 60''', '''    tau = t - EXPLODE
    if tau < 0:
        return
    R = BS * globals()["R"]                               # the board's scale: every radius x BS
    E = int(2.6 * R) + 60''')
rep('''        r0, r1 = R * rnd.uniform(.3, .5), R * rnd.uniform(1.0, 2.1)''',
    '''        r0, r1 = R * rnd.uniform(.3, .5), R * min(1.6, rnd.uniform(1.0, 2.1))   # reach capped at 1.6R''')
rep('''        al = fade * cl(1 - (y + ey0 - SHARD_Y0) / 40)''', '''        al = fade * cl(1 - (y + ey0 - SHARD_Y0) / 40)
        if x + ex0 > PHONE3_ZONE[0]:                        # Phone3's head: no shard right of x 1150 below y 480
            al *= cl(1 - (y + ey0 - PHONE3_ZONE[1]) / 20)''')
rep('''            streak(d, (cx_ + ux * tail, cy_ + uy * tail), (x, y), col, 5, al)''',
    '''            streak(d, (cx_ + ux * tail, cy_ + uy * tail), (x, y), col, 3, al)''')
rep('''    g = lay.filter(ImageFilter.GaussianBlur(26))''', '''    g = lay.filter(ImageFilter.GaussianBlur(16))''')

# 5. dart scaled
rep('''    return ((1 - u) * k * (-1.5 * R), k * math.sin(math.pi * u) * (-0.174 * R)), 1.0 / z''',
    '''    return ((1 - u) * k * (-1.5 * R * BS), k * math.sin(math.pi * u) * (-0.174 * R * BS)), BS / z''')
rep('''        sh, stip = dart_pose_sprite(f, deg + 12.0, 1.15, 0.45 * shadow_k * alpha, 2.5, shadow=True)
        put_tip(can, sh, stip, at)
    spr, tip = dart_pose_sprite(f, deg, 1.0, alpha)''', '''        sh, stip = dart_pose_sprite(f, deg + 12.0, 1.15 * BS, 0.45 * shadow_k * alpha, 2.5 * BS, shadow=True)
        put_tip(can, sh, stip, at)
    spr, tip = dart_pose_sprite(f, deg, BS, alpha)''')
rep('''        at = (c0[0], c0[1] + 700 * te * te)''', '''        at = (c0[0], c0[1] + 700 * BS * te * te)''')
rep('''        bx = at[0] + math.cos(a) * DX_LEN * f * 0.36 + math.sin(a) * 0.012 * DX_LEN
        by = at[1] + math.sin(a) * DX_LEN * f * 0.36 - abs(math.cos(a)) * 0.012 * DX_LEN''',
    '''        bx = at[0] + (math.cos(a) * DX_LEN * f * 0.36 + math.sin(a) * 0.012 * DX_LEN) * BS
        by = at[1] + (math.sin(a) * DX_LEN * f * 0.36 - abs(math.cos(a)) * 0.012 * DX_LEN) * BS''')

# 6. kisses
rep('''def kiss_times():
    return [Bq(18, 0), Bq(34, 0), Bq(66, 0), Bq(74, 0)]''', '''def kiss_times():
    """K1-K4 press in on eighths after the board lands (frames on+5, +12, +19, +26: f4500/4507/4514/4521)."""
    f0 = late_on_f()
    return [(f0 + 5 + 7 * k) / float(FPS) for k in range(4)]''')
rep('''    kt = kiss_times()
    notch = notch_times()''', '''    kt = kiss_times()
    notch = None                                          # the bridge notch (118.97) is long before the board''')
rep('''        sc, al = (1.30, 0.6) if fr == 0 else ((0.96, 1.0) if fr == 1 else (1.0, 1.0))''',
    '''        sc, al = (1.35, 0.5) if fr == 0 else ((1.1, 1.0) if fr == 1 else (1.0, 1.0))''')

# 7. draw()
rep('''    spotlight(can, t)                                      # behind the board and the words
    if shot_source(t) != "gopro1":                         # GoPro1: the board group is burned into the picture
        draw_board(can, t)
        if t >= EXPLODE:
            explosion(can, t)                              # shards behind the text
        dart_x(can, t)                                     # the one dart: after the explosion, before the text''',
'''    spotlight(can, t)                                      # behind the board and the words
    st = late_state(t)                                     # the board: only from TITLE8's SHOT to the drum build
    if st is not None:
        global BCX, BCY, SHARD_Y0
        BCX, BCY = st[0], st[1]
        SHARD_Y0 = LATE_SHARD_Y0
        draw_board(can, t, st)
        if t >= EXPLODE:
            explosion(can, t)                              # shards behind the text
        dart_x(can, t)                                     # the one dart: after the explosion, before the text''')

rep('''# Burned board (2026-11-27): on GoPro1 shots the board group (board, explosion, DART-X) is burned into the picture on
# the band leader's 3D plane (setup/burn_plane_02.py -> _derived/burned/GoPro1, show.json "burned"), so draw() skips the flat
# copy while the current shot is a GoPro1 shot; other cameras keep it.''', '''# Burned board: removed 2026-11-27 (show.json "burned" no longer lists 02; the burned file is kept, unused). The shot
# list below is no longer used by draw().''')
rep('''One electronic dartboard hangs fixed on the dark wall from the first downbeat (5.39) to the end (180.0), a beating LED
heart where the bull should be.''', '''The dartboard (a beating LED heart where the bull should be) appears only on the last chorus (TITLE8, 149.83-163.84,
just right of and below SHOT; the band leader 2026-11-27).''')
open(p, "w", encoding="utf-8").write(s)
print("ok")
