p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
old = '''    "Phone1-01": lambda x0, y0, x1, y1, fh: y1 < 0.82 * fh and (y1 - y0) > 0.12 * fh,
}'''
new = '''    "Phone1-01": lambda x0, y0, x1, y1, fh: y1 < 0.82 * fh and y0 < 0.53 * fh and (y1 - y0) > 0.12 * fh,
}
JOIN_Y = {"Nikon": 0.80, "Phone1-01": 0.70}      # a loose detection whose box ends below this line is audience'''
assert old in s; s = s.replace(old, new)
old = "            if n and (int((m & near).sum()) >= 0.15 * n or y1 > 0.80 * fh):"
assert old in s; s = s.replace(old, '            if n and (int((m & near).sum()) >= 0.05 * n or y1 > JOIN_Y[c["cam"]] * fh):')
open(p, "w", encoding="utf-8").write(s); print("patched")
