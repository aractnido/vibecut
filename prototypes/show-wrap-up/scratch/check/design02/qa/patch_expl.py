p = r'$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_02.py'
s = open(p, encoding='utf-8').read()
i = s.index('def explosion(can, t):'); j = s.index('# ---------------------------------------------------------------- the kisses')
body = s[i:j]
body = body.replace('def explosion(can, t):', 'def explosion(can, t):\n    out = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))\n    _explosion(out, t)\n    bb = out.getbbox()\n    if not bb:\n        return\n    crop = out.crop(bb)\n    a = np.asarray(crop.getchannel("A"), np.float32) * head_keep(t, bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1])\n    crop.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))\n    can.alpha_composite(crop, (bb[0], bb[1]))\n\n\ndef _explosion(can, t):', 1)
s = s[:i] + body + s[j:]
a = 'def visible_n(f):'
b = '''def head_keep(t, x0, y0, w, h, feather=8):
    """1 outside every other person's head region (top 22 % of their box), on a crop: the shards never reach a head."""
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for bx0, by0, bx1, by1 in occ_boxes(t):
        hy = by0 + 0.22 * (by1 - by0)
        d.rectangle([bx0 - x0 - feather, by0 - y0 - feather, bx1 - x0 + feather, hy - y0 + feather], fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(feather / 2)), np.float32) / 255.0
    return 1.0 - np.maximum(a, np.asarray(m, np.float32) / 255.0)


def visible_n(f):'''
s = s.replace(a, b, 1)
open(p, 'w', encoding='utf-8').write(s)
print('ok')
