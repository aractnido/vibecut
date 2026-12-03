"""Mock of calmer dartboard looks for 02 (colorist, 2026-11-27). Monkeypatches lyric_fx_02 in memory only; the module
file is never edited. Darts D1-D3 hidden (already decided), Phone3 effects off (board-only review)."""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import lyric_fx_02 as B

OUT = r"$VIBECUT_SHOW_ROOT/_derived/check/board02"
SRC = OUT + "/src"
TIMES = [(66.6, "chorus 1:06.6"), (53.2, "verse 0:53.2"), (150.9, "lead-in 2:30.9")]
hx = B.hx

# ---------------------------------------------------------------- the original functions
O_board_static, O_seg_cols, O_draw_board, O_board_layer = B.board_static, B.seg_cols, B.draw_board, B.board_layer
O_draw_dart, O_darts_in_flight, O_darts = B.draw_dart, B.darts_in_flight, B.darts

# ---------------------------------------------------------------- decided: only the explosion dart stays
def draw_dart_only_d4(d, tip, tail_deg, **kw):
    for k in range(3):
        p = B.dart_tip(k)
        if abs(p[0] - tip[0]) < 0.5 and abs(p[1] - tip[1]) < 0.5:
            return
    O_draw_dart(d, tip, tail_deg, **kw)

def darts_in_flight_d4(can, t):
    real = O_darts()
    B.darts = lambda: [(1e9, r, a) for (_, r, a) in real[:3]] + [real[3]]
    try:
        O_darts_in_flight(can, t)
    finally:
        B.darts = O_darts

B.draw_dart = draw_dart_only_d4
B.darts_in_flight = darts_in_flight_d4
B.shine = lambda can, t: None
B.spotlight = lambda can, t: None

# ---------------------------------------------------------------- option definitions
OPTS = {
    1: dict(name="Smoked colour", ring=(hx("#5E262B"), hx("#46552F")), hot=(hx("#9C3A40"), hx("#7C9440")),
            beds=(hx("#202020"), hx("#141414")), num_a=0.45, flash_k=0.5),
    2: dict(name="Line art, heart in colour", line=True, back_a=0.70, line_col=hx("#8C8C86"), line_a=0.55,
            num_a=0.40, lit_a=0.45, flash_k=0.5),
    3: dict(name="Unlit LED board", ring=(hx("#34171A"), hx("#232B1B")), hot=(B.RED, B.VENUE),
            beds=(hx("#1A1A1A"), hx("#121212")), num_a=0.40, flash_k=0.5),
    4: dict(name="Sunk into the wall", sunk=(0.55, 0.5), no_shadow=True, flash_k=0.4),
    5: dict(name="Unlit + steps back in verses", ring=(hx("#34171A"), hx("#232B1B")), hot=(B.RED, B.VENUE),
            beds=(hx("#1A1A1A"), hx("#121212")), num_a=0.40, flash_k=0.5, step=(0.40, 0.85)),
}
# verse phrases (song_map section B) and the solo: the board steps back there (option 5)
BACK = [(20.43, 35.46), (50.53, 65.57), (80.62, 110.76), (110.76, 125.85)]
CUR = {}


def step_level(t, lo):
    """1.0 forward, lo back; eased over one beat: it leaves on the downbeat that opens a BACK window and arrives
    back at 1.0 exactly on the downbeat that closes it (smoothstep)."""
    k = 1.0
    for a, b in BACK:
        if a <= t < b:
            qa, qb = B.qlen(a), B.qlen(b - 1e-3)
            u = min(B.cl((t - a) / qa), B.cl((b - t) / qb))
            u = u * u * (3 - 2 * u)
            k = 1.0 + (lo - 1.0) * u
    return k


def seg_cols_v(i, lit=0.0, white=0.0, beds=False):
    o = CUR
    if "ring" not in o:
        return O_seg_cols(i, lit, white, beds)
    col = o["ring"][1] if i % 2 else o["ring"][0]
    hot = o["hot"][1] if i % 2 else o["hot"][0]
    bed = o["beds"][0] if i % 2 else o["beds"][1]
    out = []
    for ro, kind in B.RINGS:
        c_ = B.mix(col, hot, lit) if kind == "c" else B.mix(bed, B.BED_LIT, lit if beds else 0.0)
        out.append(B.mix(c_, B.FLASH, white))
    return out


def board_static_v():
    if "board" in B._C:
        return B._C["board"]
    o = CUR
    LS, LC, R = B.LS, B.LC, B.R
    if not o.get("line"):
        L = O_board_static()
        if "num_a" in o:                                   # re-draw the numbers at the option's alpha
            N = Image.new("RGBA", (LS, LS), (0, 0, 0, 0))
            dn = ImageDraw.Draw(N)
            nf = B._C["nfont"]
            for i, n in enumerate(B.NUMS):
                a = math.radians(-90 + i * 18)
                dn.text((LC + math.cos(a) * R * 1.06, LC + math.sin(a) * R * 1.06), str(n), font=nf,
                        fill=B.NUMC + (int(255 * o["num_a"]),), anchor="mm")
            B._C["nums"] = N
        return L
    # line art: dark disc, thin grey wires and spokes, no ring fills
    L = Image.new("RGBA", (LS, LS), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    rb = 1.12 * R
    d.ellipse([LC - rb, LC - rb, LC + rb, LC + rb], fill=B.BACKING + (int(255 * o["back_a"]),))
    W_ = Image.new("RGBA", (LS, LS), (0, 0, 0, 0))
    dw = ImageDraw.Draw(W_)
    lc = o["line_col"] + (int(255 * o["line_a"]),)
    for ro in (1.0, 0.93, 0.62, 0.56):
        dw.ellipse([LC - R * ro, LC - R * ro, LC + R * ro, LC + R * ro], outline=lc, width=2)
    for i in range(20):
        a = math.radians(-99 + i * 18)
        dw.line([(LC + math.cos(a) * R * 0.56, LC + math.sin(a) * R * 0.56),
                 (LC + math.cos(a) * R, LC + math.sin(a) * R)], fill=lc, width=2)
    L.alpha_composite(W_)
    N = Image.new("RGBA", (LS, LS), (0, 0, 0, 0))
    dn = ImageDraw.Draw(N)
    nf = ImageFont.truetype(os.path.join(B.T.FONTS, "bahnschrift.ttf"), 19)
    for i, n in enumerate(B.NUMS):
        a = math.radians(-90 + i * 18)
        dn.text((LC + math.cos(a) * R * 1.06, LC + math.sin(a) * R * 1.06), str(n), font=nf,
                fill=B.NUMC + (int(255 * o["num_a"]),), anchor="mm")
    B._C["board"], B._C["wires"], B._C["nums"], B._C["nfont"] = L, W_, N, nf
    return L


def board_layer_v(t):
    o = CUR
    if not o.get("line"):
        return O_board_layer(t)
    # line art: lit segments become translucent colour on the double and treble rings only
    real_lit = B.lit_state
    lit, nums = real_lit(t)
    B.lit_state = lambda tt: ({}, nums)
    try:
        L = O_board_layer(t)
    finally:
        B.lit_state = real_lit
    if lit:
        LS, LC, R = B.LS, B.LC, B.R
        lay = Image.new("RGBA", (LS, LS), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for i, (lv, wv, beds) in lit.items():
            if lv <= 0.01 and wv <= 0.01:
                continue
            col = B.VENUE if i % 2 else B.RED
            a0, a1 = -99 + i * 18, -81 + i * 18
            c_ = B.mix(col, B.FLASH, wv) + (int(255 * o["lit_a"] * max(lv, wv)),)
            for ro, ri in ((1.0, 0.93), (0.62, 0.56)):
                m = Image.new("L", (LS, LS), 0)
                dm = ImageDraw.Draw(m)
                dm.pieslice([LC - R * ro, LC - R * ro, LC + R * ro, LC + R * ro], a0, a1, fill=255)
                dm.ellipse([LC - R * ri, LC - R * ri, LC + R * ri, LC + R * ri], fill=0)
                sl = Image.new("RGBA", (LS, LS), c_)
                sl.putalpha(m.point(lambda v: v * c_[3] // 255))
                lay.alpha_composite(sl)
        under = Image.new("RGBA", (LS, LS), (0, 0, 0, 0))
        under.alpha_composite(L)
        under.alpha_composite(lay)
        L = under
    return L


def heart_mask(t):
    s = B.heart_scale(t) if t < B.EXPLODE else 1.0
    m = Image.new("L", (B.LS, B.LS), 0)
    ImageDraw.Draw(m).polygon(B.heart_pts(B.LC, B.LC, B.R * .30 * s), fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255.0


def post(L, t):
    """Sunk / step-back: board alpha x kb and saturation x ks outside the heart; the heart keeps kh alpha."""
    o = CUR
    kb, ks, kh = 1.0, 1.0, 1.0
    if "sunk" in o:
        kb, ks = o["sunk"]
    if "step" in o:
        lo, hk = o["step"]
        lev = step_level(t, lo)
        kb *= lev
        kh *= 1.0 + (hk - 1.0) * (1 - lev) / (1 - lo)
    if kb == 1.0 and ks == 1.0 and kh == 1.0:
        return L
    a = np.asarray(L, np.float32)
    H = heart_mask(t)
    rgb, al = a[..., :3], a[..., 3]
    if ks != 1.0:
        y = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        g = y + (rgb - y) * ks
        rgb = g * (1 - H[..., None]) + rgb * H[..., None]
    al = al * (kb * (1 - H) + kh * H)
    out = np.dstack([rgb, al]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def draw_board_v(can, t):
    o = CUR
    L = B.board_layer(t)
    dx, dy, sc, fl = B.board_offset(t)
    fl *= o.get("flash_k", 1.0)
    if fl > 0:
        wh = Image.new("RGBA", L.size, B.FLASH + (0,))
        wh.putalpha(L.getchannel("A").point(lambda v: int(v * fl)))
        L.alpha_composite(wh)
    L = post(L, t)
    if sc != 1.0:
        L = L.resize((int(B.LS * sc), int(B.LS * sc)), Image.BICUBIC)
    ox, oy = int(B.BCX + B.BOFF[0] - L.width / 2 + dx), int(B.BCY + B.BOFF[1] - L.height / 2 + dy)
    if not o.get("no_shadow"):
        sh = Image.new("RGBA", L.size, (0, 0, 0, 0))
        sh.putalpha(L.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.5)))
        can.alpha_composite(sh, (ox + 6, oy + 8))
    can.alpha_composite(L, (ox, oy))


B.seg_cols = seg_cols_v
B.board_static = board_static_v
B.board_layer = board_layer_v
B.draw_board = draw_board_v


def render(opt, t):
    CUR.clear()
    CUR.update(OPTS[opt])
    for k in ("board", "wires", "nums"):
        B._C.pop(k, None)
    can = B.draw(t, None, 0, 0, 0)
    base = Image.open(f"{SRC}/C_{t}.png").convert("RGBA")
    base.alpha_composite(can)
    return base.convert("RGB")


CROP = (300, 0, 1900, 900)
TW = 800


def tile(img, sub):
    im = img.crop(CROP).resize((TW, TW * 9 // 16), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(os.path.join(B.T.FONTS, "bahnschrift.ttf"), 22)
    d.rectangle([0, im.height - 32, 200, im.height], fill=(0, 0, 0))
    d.text((8, im.height - 29), sub, font=f, fill=(220, 220, 220))
    return im


def main():
    TH = TW * 9 // 16
    LB = 64
    cols, rows = 3, 2
    sheet = Image.new("RGB", (cols * TW + (cols + 1) * 12, rows * (LB + 3 * TH) + (rows + 1) * 12), (24, 24, 24))
    fb = ImageFont.truetype(os.path.join(B.T.FONTS, "bahnschrift.ttf"), 44)
    names = {**{k: v["name"] for k, v in OPTS.items()}, 6: "Original"}
    for n in range(1, 7):
        c, r = (n - 1) % cols, (n - 1) // cols
        x0 = 12 + c * (TW + 12)
        y0 = 12 + r * (LB + 3 * TH + 12)
        ImageDraw.Draw(sheet).text((x0 + 6, y0 + 8), f"{n} {names[n]}", font=fb, fill=(245, 245, 240))
        for j, (t, sub) in enumerate(TIMES):
            img = Image.open(f"{SRC}/L_{t}.png").convert("RGB") if n == 6 else render(n, t)
            if n != 6:
                img.save(f"{OUT}/mock/opt{n}_{t}.png")
            sheet.paste(tile(img, sub), (x0, y0 + LB + j * TH))
        print("done", n, flush=True)
    sheet.save(f"{OUT}/board_options.jpg", quality=90)


if __name__ == "__main__":
    main()
