p = r"$VIBECUT_SHOW_ROOT\setup\layers\layer_04.py"
s = open(p, encoding="utf-8").read()
a = s.index("        for n_, (row, ws) in enumerate(plan_l):")
b = s.index("    def block(self, ws, maxw):")
new = '''        for n_, (row, ws) in enumerate(plan_l):
            on = ws[0]["t0"] - 0.03; last = ws[-1]
            nxt = plan_l[n_ + 1][1][0]["t0"] - 0.10 if n_ + 1 < len(plan_l) else 999
            off = min(max(last["t1"], last["t0"] + 0.35) + 0.7, nxt)
            cut_after = [c for c in self.cuts if last["t0"] + 0.05 < c < off]
            if cut_after:
                off = cut_after[0] - 0.02                                   # never left hanging over a new shot after its last word
            # one placement per shot: at a cut the line is re-set in the next shot's free space (words already sung stay written)
            edges = [on] + [c for c in self.cuts if on < c < off] + [off]
            segs = [(edges[k], edges[k + 1]) for k in range(len(edges) - 1)]
            if len(segs) > 1 and segs[0][1] - segs[0][0] < 0.35:              # a flash before a cut: start in the next shot
                segs = segs[1:]
            if len(segs) > 1 and segs[-1][1] - segs[-1][0] < 0.35 and last["t0"] < segs[-1][0]:
                segs = segs[:-1]
            for k, (a0, a1) in enumerate(segs):
                sh = [s_ for s_ in self.shots if s_[0] < a1 - 0.01 and s_[1] > a0 + 0.01]
                vertical = all(s_[2] == "9:16" or "VERTICAL" in s_[3] or "ONE_PANEL" in s_[3] for s_ in sh)
                res = [bb for (r0, r1, bb) in reserved if r0 < a1 and r1 > a0]
                placed = None
                for maxw in ((700, 520) if vertical else (1150, 800, 560)):
                    blk = self.block(ws, maxw)
                    bx0, by0, bx1, by1 = blk.bbox(); bw, bh = bx1 - bx0, by1 - by0
                    prefs = [(440, 1000), (2120, 1000)] if vertical else [(1280, 200), (640, 240), (1920, 240), (1280, 1240)]
                    for pf in prefs:
                        pos = self.free(a0, a1, bw + 30, bh + 30, pf, "people", res, vertical)
                        if pos:
                            placed = (blk, pos, bx0, by0, bw, bh); break
                    if placed:
                        break
                if placed is None:
                    self.log.append(f"row {row} seg {a0:.2f}-{a1:.2f}: no free box, not shown"); continue
                blk, pos, bx0, by0, bw, bh = placed
                blk.shift(pos[0] + 15 - bx0, pos[1] + 15 - by0)
                fade = k == len(segs) - 1
                self.lines.append(dict(row=row, on=a0, off=a1, blk=blk, fade=fade, box=(pos[0], pos[1], pos[0] + bw + 30, pos[1] + bh + 30)))
                self.log.append(f"row {row}: {a0:.2f}-{a1:.2f} box {[int(v) for v in self.lines[-1]['box']]} {'vertical' if vertical else ''}")

'''
s = s[:a] + new + s[b:]
s = s.replace('''    def free(self, t0, t1, w, h, prefer, avoid, reserved, margin=40, step=20):
        boxes = self.pm._sel(t0, t1, avoid) + list(reserved)
        if avoid == "heads":                                                 # bodies are allowed then, faces never: pad the heads
            boxes = [(b[0] - 30, b[1] - 30, b[2] + 30, b[3] + 30) for b in boxes]''', '''    def free(self, t0, t1, w, h, prefer, avoid, reserved, vertical=False, margin=40, step=20):
        boxes = self.pm._sel(t0, t1, avoid)
        if vertical:                                                         # the side bands are the same picture blurred: no one to cover there
            boxes = [b for b in boxes if b[2] > 875 and b[0] < 1685]
            boxes.append((875, 0, 1685, 1440))                               # and the sharp slice itself stays clean
        boxes = [(b[0] - 20, b[1] - 20, b[2] + 20, b[3] + 20) for b in boxes] + list(reserved)''')
s = s.replace('''                x = L_["blk"].draw(x, t, 1 - ss(L_["off"] - 0.2, L_["off"], t))''', '''                x = L_["blk"].draw(x, t, 1 - ss(L_["off"] - 0.2, L_["off"], t) if L_["fade"] else 1.0)''')
open(p, "w", encoding="utf-8").write(s)
print("ok")
