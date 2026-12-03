p = r'$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_02.py'
s = open(p, encoding='utf-8').read()
a = '''    for ln in lines:
        draw_line(can, ln, t)
    shine(can, t)
    return can'''
b = '''    for ln in lines:
        draw_line(can, ln, t)
    keep_heads(can, t)                                     # safety net: transient frames (a flying word at 1.9x, a
    shine(can, t)                                          # shake) never reach anyone's head
    return can


def keep_heads(can, t):
    """Clear the overlay from every other person's head region (top 22 % of their box, feathered 8 px). The layout
    already avoids them; this only touches transient frames. The boxes themselves are never drawn."""
    boxes = occ_boxes(t)
    bb = can.getbbox()
    if not boxes or not bb:
        return
    hit = False
    for bx0, by0, bx1, by1 in boxes:
        hy = by0 + 0.22 * (by1 - by0)
        if bx0 - 8 < bb[2] and bx1 + 8 > bb[0] and by0 - 8 < bb[3] and hy + 8 > bb[1]:
            hit = True
    if not hit:
        return
    crop = can.crop(bb)
    a = np.asarray(crop.getchannel("A"), np.float32) * head_keep(t, bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1])
    crop.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    can.paste(crop, (bb[0], bb[1]))'''
assert a in s
s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('ok')
