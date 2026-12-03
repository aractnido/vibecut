p = r"$VIBECUT_SHOW_ROOT\setup\layers\layer_04.py"
s = open(p, encoding="utf-8").read()
helpers = '''

# ---------------------------------------------------------------------------------------------------------------
# The lyric lines (2026-12-01, second pass: the band leader confirmed all 34 rows in the review player and asked why so
# few lyrics). Shown: what the lyricist would keep. Never: the crude row (17) and the "whining" / "ditching" words.
# Each entry: (row, word indices shown (None = all), key word indices). Rows 0, 7, 12, 26, 27 belong to the drawn moments.
LINES = [(1, [3, 4], [3, 4]),                 # across town (the route already crossed it)
         (2, None, [3]), (3, None, [6]), (4, None, [5]), (5, None, [3]),
         ("8+9", None, [4]),                  # "so don't get so uptight": the sentence runs across two rows
         (10, None, [3]), (11, None, [3, 6]),
         (13, None, [4, 5]), (14, None, [5]), (15, None, [2, 5]), (16, None, [5]), (18, None, [3, 4]), (19, None, [5]),
         (20, None, [5]), (21, None, [6]), (22, None, [1]), (23, None, [3]), (24, None, [3, 4]),
         (25, None, [3]),
         (28, None, [3]), (29, None, [3, 6]), (30, None, [2, 3]), (31, None, [2, 3]), (32, None, [2, 3]), (33, [2, 3], [2, 3])]
HELD_WHEN = {31, 32}                            # the outro's long held first word (band leader's rows; the stem agrees)


def load_rows():
    """Rows of metadata/timing/04.json with machine leftovers fixed: a leading word sitting more than 0.9 s before the
    next one (the aligner parks it at the row start; the stem shows the line starts later) is moved up to the next word."""
    import json
    T = json.load(open(r"$VIBECUT_SHOW_ROOT\\metadata\\timing\\04.json", encoding="utf-8"))
    rows = {}
    for r in T["lines"]:
        ws = [dict(w=w["w"], t0=w["start"], t1=w["end"]) for w in r["words"]]
        if r["row"] not in HELD_WHEN:
            snapped = False
            for j in range(len(ws) - 2, -1, -1):
                if snapped or ws[j + 1]["t0"] - ws[j]["t0"] > 0.9:
                    if ws[j + 1]["t0"] - ws[j]["t0"] > 0.25:
                        ws[j]["t0"] = ws[j + 1]["t0"] - (0.35 if not snapped else 0.25); snapped = True
        for j, w in enumerate(ws):
            w["t1"] = max(w["t1"], w["t0"] + 0.08)
        rows[r["row"]] = dict(ws=ws, start=r["start"], end=r["end"])
    return rows
'''
s = s.replace("\n\nclass Layer:", helpers + "\n\nclass Layer:")
apply_old = "    def apply(self, x, t):\n        if 20.9 <= t < self.end1:"
build = '''        # ---- 4b. row 27 under row 26 in the same band (the napkin stays to the end of the shot)
        r27 = load_rows()[27]["ws"]
        self.e4b = Words([[(w["w"], SMALL, w["t0"], w["t1"]) for w in r27[:2]], [(w["w"], KEY, w["t0"], w["t1"]) for w in r27[2:]]], (1830, 1000, 2470, 1300))
        # ---- the lines, each in the free space of its shot(s)
        import json, sys
        sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\\setup"); import people_map as PM
        self.pm = PM.load("04")
        plan = json.load(open(r"$VIBECUT_SHOW_ROOT\\_derived\\check\\director\\04-plan.json", encoding="utf-8"))
        self.shots = [(s_["start"], s_["end"], s_.get("aspect"), s_.get("framing", "")) for s_ in plan["shots"]]
        self.cuts = [s_[0] for s_ in self.shots[1:]]
        reserved = [(20.9, self.end1, (100, 0, 2560, 330)), (48.8, self.off2[1], (0, 560, 880, 1440)), (67.6, self.cut3, (1690, 560, 2560, 1300)),
                    (self.win4[0], self.win4[1], (0, 0, 2560, 1440))]
        rows = load_rows(); self.lines = []; self.log = []
        plan_l = []
        for row, idx, keys in LINES:
            if row == "8+9":
                ws = [dict(w, k=False) for w in rows[8]["ws"][4:]] + [dict(w, k=False) for w in rows[9]["ws"][:2]]
                ws[4]["k"] = True
            else:
                src = rows[row]["ws"]; sel = idx if idx is not None else range(len(src)); ws = [dict(src[j], k=(j in keys)) for j in sel]
            plan_l.append((row, ws))
        for n_, (row, ws) in enumerate(plan_l):
            on = ws[0]["t0"] - 0.03; last = ws[-1]
            nxt = plan_l[n_ + 1][1][0]["t0"] - 0.10 if n_ + 1 < len(plan_l) else 999
            off = min(max(last["t1"], last["t0"] + 0.35) + 0.7, nxt)
            cut_after = [c for c in self.cuts if last["t0"] + 0.05 < c < off]
            if cut_after:
                off = cut_after[0] - 0.02                                   # never left hanging over a new shot after its last word
            sh = [s_ for s_ in self.shots if s_[0] < off and s_[1] > on]
            vertical = all(s_[2] == "9:16" or "VERTICAL" in s_[3] or "ONE_PANEL" in s_[3] for s_ in sh)
            maxw = 700 if vertical else 1150
            blk = self.block(ws, maxw)
            bx0, by0, bx1, by1 = blk.bbox(); bw, bh = bx1 - bx0, by1 - by0
            res = [b for (a0, a1, b) in reserved if a0 < off and a1 > on]
            prefs = [(440, 1000), (2120, 1000)] if vertical else [(1280, 210), (640, 260), (1920, 260), (1280, 1240)]
            pos = None
            for avoid in ("people", "heads"):
                for pf in prefs:
                    pos = self.free(on, off, bw + 30, bh + 30, pf, avoid, res)
                    if pos:
                        break
                if pos:
                    break
            if pos is None:
                self.log.append(f"row {row}: no free box, not shown"); continue
            blk.shift(pos[0] + 15 - bx0, pos[1] + 15 - by0)
            self.lines.append(dict(row=row, on=on, off=off, blk=blk, avoid=avoid, box=(pos[0], pos[1], pos[0] + bw + 30, pos[1] + bh + 30)))
            self.log.append(f"row {row}: {on:.2f}-{off:.2f} box {[int(v) for v in self.lines[-1]['box']]} avoid {avoid} {'vertical' if vertical else ''}")

    def block(self, ws, maxw):
        rows_, cur, wid = [], [], 0.0
        for w in ws:
            size = KEY if w["k"] else SMALL; ww = F(size).getlength(w["w"]) + 0.30 * SMALL
            if cur and wid + ww > maxw:
                rows_.append(cur); cur, wid = [], 0.0
            cur.append((w["w"], size, w["t0"], w["t1"])); wid += ww
        rows_.append(cur)
        return Words(rows_, (0, 0, maxw, 600))

    def free(self, t0, t1, w, h, prefer, avoid, reserved, margin=40, step=20):
        boxes = self.pm._sel(t0, t1, avoid) + list(reserved)
        if avoid == "heads":                                                 # bodies are allowed then, faces never: pad the heads
            boxes = [(b[0] - 30, b[1] - 30, b[2] + 30, b[3] + 30) for b in boxes]
        best = None
        for y in range(margin, H - margin - int(h) + 1, step):
            for x in range(margin, W - margin - int(w) + 1, step):
                if any(x < b[2] and x + w > b[0] and y < b[3] and y + h > b[1] for b in boxes):
                    continue
                d = (x + w / 2 - prefer[0]) ** 2 + (y + h / 2 - prefer[1]) ** 2
                if best is None or d < best[0]:
                    best = (d, x, y)
        return (best[1], best[2]) if best else None

'''
assert apply_old in s
s = s.replace(apply_old, build + apply_old)
old_end = '''            x = self.e4.draw(x, t, 1.0)
        return x'''
assert old_end in s
s = s.replace(old_end, '''            x = self.e4.draw(x, t, 1.0)
            x = self.e4b.draw(x, t, 1.0)
        for L_ in self.lines:
            if L_["on"] <= t < L_["off"]:
                x = L_["blk"].draw(x, t, 1 - ss(L_["off"] - 0.2, L_["off"], t))
        return x''')
open(p, "w", encoding="utf-8").write(s)
print("patched")
