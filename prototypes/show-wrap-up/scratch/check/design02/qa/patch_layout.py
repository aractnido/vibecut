p = r'$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_02.py'
s = open(p, encoding='utf-8').read()
a = s[s.index('    toks = []\n    for r in rows:\n        z = r["z"]'):s.index('    if not toks:\n        return None\n    n = 0')]
b = '''    toks = []
    built = []
    for r in rows:
        z = r["z"]
        x0, y0, x1, y1 = ZONES[z]
        items = []
        prev = -1e9
        for tk in r["t"]:
            if isinstance(tk, str):
                tk = {"s": tk}
            src = _C["by"].get(tk["ev"]) if tk.get("ev") else e
            w0 = tk.get("w") or tk["s"].split()[0]
            ts = word_time(src, w0, prev if src is e else -1e9) if src else None
            if ts is None:
                ts = word_time(src, w0) if src else None
            if ts is None:
                continue
            prev = ts
            kind = tk.get("k", r.get("k", "feat"))
            size = tk.get("px", r.get("px", SIZES.get(kind, 120)))
            items.append({"s": tk["s"], "ts": ts, "kind": kind, "size": float(size), "fx": tk.get("fx"),
                          "track": float(tk.get("track", 0.0)), "row_z": z})
        if items:
            built.append((z, items))

    def width(items, k):
        tot = 0.0
        for j, it in enumerate(items):
            f = font_for(it["kind"], it["size"] * k)
            tot += f.getlength(it["s"]) + it["track"] * it["size"] * k * max(0, len(it["s"]) - 1)
            if j:
                tot += f.getlength(" ")
        return tot

    def fit_w(items, wmax):                               # every word fitted to its zone width - 20
        k = min(1.0, wmax / max(1.0, width(items, 1.0)))
        for _ in range(3):
            if width(items, k) > wmax:
                k *= wmax / width(items, k)
        for it in items:
            it["size"] *= k

    def row_h(items):                                     # cap height + a small gap
        return max((0.62 if it["kind"] in ("lead", "leadlime") else 0.80) * it["size"] for it in items) + \
            0.16 * max(it["size"] for it in items)
    for z in sorted({z for z, _ in built}):
        x0, y0, x1, y1 = ZONES[z]
        zr = [items for zz, items in built if zz == z]
        for items in zr:
            fit_w(items, x1 - x0 - 20)
        tot = sum(row_h(items) for items in zr)
        if tot > (y1 - y0):                               # and the stack fitted to the zone height
            k = (y1 - y0) / tot
            for items in zr:
                for it in items:
                    it["size"] *= k
            tot = sum(row_h(items) for items in zr)
        y = y0 if c.get("valign") == "top" else (y0 + y1) / 2 - tot / 2
        for items in zr:
            h = row_h(items)
            cy = y + h / 2
            y += h
            x = (x0 + x1) / 2 - width(items, 1.0) / 2
            for j, it in enumerate(items):
                f = font_for(it["kind"], it["size"])
                if j:
                    x += f.getlength(" ")
                wd = f.getlength(it["s"]) + it["track"] * it["size"] * max(0, len(it["s"]) - 1)
                it["cx"], it["cy"], it["w"] = x + wd / 2, float(cy), wd
                x += wd
                toks.append(it)
'''
s = s.replace(a, b)
a = '''    BCX, BCY = 1536 + DX, 255 + DY
    ZONES = {"L": (840 + DX, 80 + DY, 1335 + DX, 440 + DY), "R": (1745 + DX, 80 + DY, 2115 + DX, 380 + DY)}
    LAUNCH = (840 + DX, 440 + DY)
    FLOOR_Y = 430 + DY                                    # the knocked-down letters lie here
    SHARD_Y0 = 430 + DY                                   # shards fade out below this (nothing reaches the heads)'''
b = '''    # Re-layout from the people boxes of every GoPro1 frame (union of head regions, top 22 % of each box): above
    # y ~370 the band's heads leave x 600-1120 free, Phone3's column x 1140-1300 is free down to her head (>= ~440), and
    # right of x 1320 the free band rises to y ~220-260. The board (disc 1.12R = 177) sits over Phone3's column; its
    # top cap reaches into the soft border above the GoPro1 inset (y 86-147), the words stay inside the picture.
    BCX, BCY = 1185 + DX, 222 + DY
    ZONES = {"L": (600 + DX, 150 + DY, 985 + DX, 362 + DY), "R": (600 + DX, 150 + DY, 985 + DX, 362 + DY)}
    LAUNCH = (610 + DX, 352 + DY)
    FLOOR_Y = 364 + DY                                    # the knocked-down letters lie here
    SHARD_Y0 = 320 + DY                                   # shards fade out below this (nothing reaches the heads)'''
assert a in s
s = s.replace(a, b)
# fall landing: letter centre on the floor
s = s.replace('''        y_land = FLOOR_Y - 0.36 * size''', '''        y_land = FLOOR_Y - 0.42 * size''')
open(p, 'w', encoding='utf-8').write(s)
print('ok')
