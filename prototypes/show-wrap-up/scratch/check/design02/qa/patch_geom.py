p = r'$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_02.py'
s = open(p, encoding='utf-8').read()


def rep(a, b):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b, 1)


i = s.index('def set_layout(dx, dy):')
j = s.index('_C = {}\nset_layout(DX, DY)')
s = s[:i] + '''# Two placements, both fixed in screen space for their shots:
# - "main" (every GoPro1 shot): from the people boxes of every GoPro1 frame (union of head regions, top 22 % of each
#   box): above y ~370 the band's heads leave x 600-1120 free, Phone3's column x 1140-1300 is free down to her head
#   (>= ~440), and right of x 1320 the free band rises to y ~220-260. The board (disc 1.12R = 177) sits over Phone3's
#   column; its top cap reaches into the soft border above the GoPro1 inset (y 86-147), the words stay in the picture.
# - "aleja" (Phone2's vertical phone shot, 28.40-43.50, picture x 873-1683, no boxes; checked by eye): QA found the
#   board on the BAND sign and words straddling the inset edge. Board and words sit inside the picture's top, above the
#   truss sign (BAND wanders x ~920-1400, y ~300-470) and the faces (y >= ~480).
GEOMS = {"main": {"b": (1185, 222), "z": (600, 150, 985, 362), "launch": (610, 352), "floor": 364, "shard": 320},
         "aleja": {"b": (1500, 186), "z": (905, 30, 1300, 262), "launch": (910, 262), "floor": 268, "shard": 330}}
ALEJA = (28.40, 43.50)
GEOM_KEY = "main"


def set_geom(key):
    global GEOM_KEY, BCX, BCY, ZONES, LAUNCH, FLOOR_Y, SHARD_Y0
    g = GEOMS[key]
    GEOM_KEY = key
    BCX, BCY = g["b"][0] + DX, g["b"][1] + DY
    x0, y0, x1, y1 = g["z"]
    ZONES = {"L": (x0 + DX, y0 + DY, x1 + DX, y1 + DY), "R": (x0 + DX, y0 + DY, x1 + DX, y1 + DY)}
    LAUNCH = (g["launch"][0] + DX, g["launch"][1] + DY)
    FLOOR_Y = g["floor"] + DY                             # the knocked-down letters lie here
    SHARD_Y0 = g["shard"] + DY                            # shards fade out below this (nothing reaches the heads)


def geom_for(t):
    return "aleja" if ALEJA[0] <= t < ALEJA[1] else "main"


def set_layout(dx, dy):
    """The one constant offset of the whole layout (QA tool)."""
    global DX, DY
    DX, DY = dx, dy
    for k in list(_C):
        if k in ("ev", "by", "pulses") or (isinstance(k, tuple) and k[0] in ("lines", "thuds")):
            _C.pop(k, None)
    set_geom(GEOM_KEY)


''' + s[j:]
rep('''def all_events():
    if "ev" not in _C:
        import lyric_annot as LA
        ev = LA.holds(LA.events(NUM), 0.5)
        _C["ev"] = [e for e in ev if not (e.get("cfg") or {}).get("board")]
        _C["by"] = {e["cfg"]["id"]: e for e in _C["ev"] if (e.get("cfg") or {}).get("id")}
        _C["lines"] = [build_line(e) for e in _C["ev"]]
        _C["lines"] = [x for x in _C["lines"] if x]
        cap_exits(_C["lines"])
    return _C["lines"]''', '''def all_events():
    if "ev" not in _C:
        import lyric_annot as LA
        ev = LA.holds(LA.events(NUM), 0.5)
        _C["ev"] = [e for e in ev if not (e.get("cfg") or {}).get("board")]
        _C["by"] = {e["cfg"]["id"]: e for e in _C["ev"] if (e.get("cfg") or {}).get("id")}
    key = ("lines", GEOM_KEY)                             # laid out per placement
    if key not in _C:
        lines = [x for x in (build_line(e) for e in _C["ev"]) if x]
        cap_exits(lines)
        _C[key] = lines
    return _C[key]''')
rep('''    if "thuds" not in _C:''', '''    if ("thuds", GEOM_KEY) not in _C:''')
rep('''        _C["thuds"] = out
    return _C["thuds"]''', '''        _C[("thuds", GEOM_KEY)] = out
    return _C[("thuds", GEOM_KEY)]''')
rep('''    lines = all_events()
    spotlight(can, t)''', '''    set_geom(geom_for(t))                                  # the placement of this shot
    lines = all_events()
    spotlight(can, t)''')
open(p, 'w', encoding='utf-8').write(s)
print('ok')
