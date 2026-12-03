"""One-time patch of setup/render_song.py (2026-12-02, song 13): title_style keys "upper", "outline" (hollow letters), "rules"
(a line above and below), "center" (a title card in the middle), "drift" [start scale, seconds] (the card drifts in and locks)."""
import io
p = r"$VIBECUT_SHOW_ROOT/setup/render_song.py"; s = io.open(p, encoding="utf-8").read(); n0 = len(s)


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)


rep('''    px, py_ = TITLE_STYLE.get("pos", (110, OH - 330))
    d.text((px, py_), TITLE, font=ImageFont.truetype(f1, s1), fill=255)
    if not TITLE_STYLE.get("no_year"):
        d.text((px + 8, py_ + int(s1 * 1.46)), YEAR, font=ImageFont.truetype(f2, s2), fill=255)
''', '''    px, py_ = TITLE_STYLE.get("pos", (110, OH - 330))
    txt = TITLE.upper() if TITLE_STYLE.get("upper") else TITLE; ol = int(TITLE_STYLE.get("outline", 0))
    kw = dict(fill=0, stroke_width=ol, stroke_fill=255) if ol else dict(fill=255)         # "outline": hollow letters (song 13's 80s title card)
    if TITLE_STYLE.get("center"):                                                        # a title card in the middle of the picture, year under it, optional rules
        F1, F2 = ImageFont.truetype(f1, s1), ImageFont.truetype(f2, s2); b1 = d.textbbox((0, 0), txt, font=F1, stroke_width=ol); b2 = d.textbbox((0, 0), YEAR, font=F2, stroke_width=ol)
        w1, h1, w2 = b1[2] - b1[0], b1[3] - b1[1], b2[2] - b2[0]; y1 = int(OH * 0.40) - h1 // 2; gap = int(s1 * 0.32)
        d.text(((OW - w1) // 2 - b1[0], y1 - b1[1]), txt, font=F1, **kw)
        yb = y1 + h1
        if not TITLE_STYLE.get("no_year"):
            d.text(((OW - w2) // 2 - b2[0], y1 + h1 + gap - b2[1]), YEAR, font=F2, **kw); yb = y1 + h1 + gap + (b2[3] - b2[1])
        if TITLE_STYLE.get("rules"):
            for yy in (y1 - gap, yb + gap):
                d.rectangle([(OW - w1) // 2 - 30, yy - 3, (OW + w1) // 2 + 30, yy + 3], fill=255)
    else:
        d.text((px, py_), txt, font=ImageFont.truetype(f1, s1), **kw)
        if not TITLE_STYLE.get("no_year"):
            d.text((px + 8, py_ + int(s1 * 1.46)), YEAR, font=ImageFont.truetype(f2, s2), **kw)
''')
rep('''            if al > 0:
                if TITLE_STYLE.get("box"):''', '''            if al > 0:
                TTL_, TTL_S_ = TTL, TTL_S
                if TITLE_STYLE.get("drift"):                                   # the card drifts in (a little larger) and locks
                    z0, zt = TITLE_STYLE["drift"]; q_ = min(1.0, tt / zt); z_ = 1 + (z0 - 1) * (1 - q_ * q_ * (3 - 2 * q_))
                    if z_ > 1.0005:
                        hh_, ww_ = int(round(OH * z_)), int(round(OW * z_)); y0_, x0_ = (hh_ - OH) // 2, (ww_ - OW) // 2
                        TTL_ = F.interpolate(TTL[None], size=(hh_, ww_), mode="bilinear", align_corners=False)[0][:, y0_:y0_ + OH, x0_:x0_ + OW]
                        TTL_S_ = F.interpolate(TTL_S[None], size=(hh_, ww_), mode="bilinear", align_corners=False)[0][:, y0_:y0_ + OH, x0_:x0_ + OW]
                if TITLE_STYLE.get("box"):''')
rep('''                    frame = frame * (1 - 0.7 * al * TTL_S)
                frame = frame + al * TTL * (TTL_COL - frame)''', '''                    frame = frame * (1 - 0.7 * al * TTL_S_)
                frame = frame + al * TTL_ * (TTL_COL - frame)''')
io.open(p, "w", encoding="utf-8").write(s); print("patched", n0, "->", len(s))
