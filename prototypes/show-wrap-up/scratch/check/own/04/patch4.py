import re
p = r"$VIBECUT_SHOW_ROOT\setup\layers\layer_04.py"
s = open(p, encoding="utf-8").read()
# 1. load_rows: the file as it is (taps); spread rows shown whole
a = s.index("HELD_WHEN = {31, 32}"); b = s.index("\n\nclass Layer:")
s = s[:a] + '''def load_rows():
    """Rows of metadata/timing/04.json exactly as given (source "taps": the band leader tapped the whole song, 2026-12-01).
    A row with words_spread has no real word times: all its words get the row's first time, so it appears whole."""
    import json
    T = json.load(open(r"$VIBECUT_SHOW_ROOT\\metadata\\timing\\04.json", encoding="utf-8"))
    rows = {}
    for r in T["lines"]:
        ws = [dict(w=w["w"], t0=w["start"], t1=w["end"]) for w in r["words"]]
        if r.get("words_spread"):
            for w in ws:
                w["t0"] = ws[0]["t0"]
        rows[r["row"]] = dict(ws=ws, start=r["start"], end=r["end"], spread=bool(r.get("words_spread")))
    return rows''' + s[b:]
# 2. the drawn moments read their rows from the file
old1 = s[s.index("        self.e1 = Words("):s.index("        lw = self.e1.item(\"loud\")")]
s = s.replace(old1, '''        R_ = load_rows(); r0, r7, r12, r26, r27 = (R_[k]["ws"] for k in (0, 7, 12, 26, 27))
        wt = lambda w, size: (w["w"], size, w["t0"], w["t1"])
        self.e1 = Words([[wt(w, SMALL) for w in r0[:4]], [wt(r0[4], KEY)]], (150, 46, 700, 300))
''')
s = s.replace("self.t_r1 = (22.05, 24.95); self.end1 = 25.42", "self.t_r1 = (r0[4][\"t1\"], 24.95); self.end1 = 25.42; self.start1 = 20.53     # row 0 starts 0.15 s before this shot: written from its cut (20.533)")
old2 = s[s.index("        self.e2 = Words("):s.index("        rw = self.e2.item(\"roaming\")")]
s = s.replace(old2, '''        self.e2 = Words([[wt(w, SMALL) for w in r7[:2]], [wt(r7[2], KEY)], [wt(w, SMALL) for w in r7[3:]]], (120, 640, 830, 1000))
''')
s = s.replace("self.t_r2 = (49.45, 51.55)", "self.t_r2 = (r7[2][\"t0\"] + 0.1, 51.55)")
old3 = s[s.index("        self.e3 = Words("):s.index("        aw, cw = self.e3.item(\"around\")")]
s = s.replace(old3, '''        self.e3 = Words([[wt(w, SMALL) for w in r12[:2]], [wt(r12[2], KEY)], [wt(r12[3], KEY)]],
                        (1830, 690, 2470, 1200), ghost=0.35); self.e3.ghost_t = r12[0]["t0"] - 0.05
''')
s = s.replace("self.t_r3 = (68.31, 68.90)", "self.t_r3 = (r12[2][\"t0\"], 68.90)")
old4 = s[s.index("        self.e4 = Words("):s.index("        NW = 560;")]
s = s.replace(old4, '''        self.e4 = Words([[wt(w, SMALL) for w in r26[:3]], [wt(r26[3], KEY)], [wt(w, SMALL) for w in r26[4:6]] + [wt(r26[6], KEY)]], (1830, 650, 2470, 1200))
''')
s = s.replace("self.t_r4 = (123.80, 124.60); self.t_x4 = (124.63, 124.85); self.t_lab = (125.52, 125.75);",
              "self.t_r4 = (123.76, r26[3][\"t0\"]); self.t_x4 = (r26[3][\"t0\"], r26[3][\"t0\"] + 0.22); self.t_lab = (r26[6][\"t0\"], r26[6][\"t0\"] + 0.23);")
old5 = s[s.index("        r27 = load_rows()[27][\"ws\"]"):s.index("        # ---- the lines, each in the free space")]
s = s.replace(old5, '''        self.e4b = Words([[wt(w, SMALL) for w in r27[:2]], [wt(w, KEY) for w in r27[2:]]], (1830, 1000, 2470, 1300))   # row 27: words_spread, appears whole
''')
s = s.replace("        if 20.9 <= t < self.end1:", "        if self.start1 <= t < self.end1:")
s = s.replace("        if 48.8 <= t < self.off2[1]:", "        if 48.6 <= t < self.off2[1]:")
s = s.replace("(20.9, self.end1, (100, 0, 2560, 330)), (48.8, self.off2[1]", "(20.5, self.end1, (100, 0, 2560, 330)), (48.6, self.off2[1]")
# docstring
a = s.index("LINES below carries the rest"); b = s.index("Lettering: Permanent Marker")
s = s[:a] + '''LINES below carries the rest the lyricist keeps (never row 17, never the whining / ditching words). Times: the file
as it is (the band leader's taps); rows with words_spread (18, 27) appear whole. Each line is placed per shot in free
space (people map; in verticals the side bands), re-set at a cut, never left on a new shot after its last word.
''' + s[b:]
s = s.replace("A leading word parked\nby the aligner > 0.9 s before the next is moved up to it (load_rows). Row 26's first word stays at 123.80 (the file's\n123.31 is before the shot and the stem is silent there). ", "")
open(p, "w", encoding="utf-8").write(s)
print("ok", "123.80" in s, "HELD_WHEN" in s)
