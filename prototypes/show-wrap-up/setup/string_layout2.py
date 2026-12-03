"""Song 13: the light string as a real run of bulbs (band leader 2026-12-02: "come up with a number of bulbs that look nice on stage, my
only requirement was not to cover BAND sign; for the number of letters, you can have the number of letters you want"). Two strings, one
each side of the band sign, tied up at their ends and at every truss fixture between, hanging in swags; a bulb about every third of a
fixture gap (11 left, 8 right; the right string ends AT the last fixture: past it a bulb has nothing to hang from and reads as floating). Letters are no longer one per bulb: words are painted under the string and lit by the bulbs.
Writes setup/layers/assets_13/string_layout2.json (canvas pixels, same canvas as the first layout). Usage: py setup/string_layout2.py"""
import json, random
import numpy as np
PXL, PADX, PADY, SH = 702.5012, 300, 220, 480; CW, CH = int(PADX * 2 + 7 * PXL), SH + 2 * PADY
NAMES = ["red", "amber", "green", "blue", "pink", "orange"]; RGB = [(255, 70, 60), (255, 190, 40), (70, 200, 90), (70, 130, 255), (255, 110, 200), (255, 150, 40)]
rnd = random.Random(21); pos = {}; color = {}; cable = []; k = 0; strings = []
for lo, hi, n, ties in ((-0.10, 3.30, 11, [-0.28, 1.0, 2.0, 3.46]), (4.45, 6.84, 8, [4.29, 5.0, 6.0, 7.0])):      # in fixture numbers: bulbs from lo to hi; the cable is tied at `ties`
    ids = []; pts = []
    for X in np.linspace(lo, hi, n):
        j = max(i for i in range(len(ties) - 1) if ties[i] <= X); q = (X - ties[j]) / (ties[j + 1] - ties[j])
        x = PADX + X * PXL; y = PADY + 52 + 62 * 4 * q * (1 - q) + rnd.uniform(-5, 5); pos[k] = [float(x), float(y)]; color[k] = NAMES[k % 6]; ids.append(k); pts.append((X, x, y)); k += 1
    path = []
    for j in range(len(ties) - 1):                                                  # the cable swags from tie to tie; bulbs hang from it
        for q in np.linspace(0, 1, 26):
            X = ties[j] + (ties[j + 1] - ties[j]) * q; path.append([float(PADX + X * PXL), float(PADY + 52 - 92 + 62 * 4 * q * (1 - q))])
    path = [[path[0][0] - 60, PADY - 215.0]] + path + [[path[-1][0] + 60, PADY - 215.0]]; cable.append(path); strings.append(ids)
json.dump(dict(canvas=[CW, CH], px_per_unit=172.5 / 2.01, slots=list(range(k)), strings=strings, pos={str(i): p for i, p in pos.items()}, color={str(i): c for i, c in color.items()},
               rgb=dict(zip(NAMES, [list(c) for c in RGB])), socket_top_dy=-75.0, cable=cable, drop=[-92.0, -74.0], region=0.10,
               note="canvas pixels, y down; socket top hangs at pos.y + socket_top_dy; bulbs every 0.34 fixture gaps; the sign's gap (fixture numbers 3.46-4.29) stays empty"),
          open(r"$VIBECUT_SHOW_ROOT\setup\layers\assets_13\string_layout2.json", "w"), indent=1); print(k, "bulbs", [len(s) for s in strings])
