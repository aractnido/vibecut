p = '$VIBECUT_SHOW_ROOT/setup/layers/layer_18.py'; s = open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert old in s, old[:80]
    s = s.replace(old, new)


def cut(a_mark, b_mark, new=""):
    global s
    a = s.index(a_mark); b = s.index(b_mark); s = s[:a] + new + s[b:]


# ---- blocks
cut("BLOCKS = [", "T_CATCH = ", '''BLOCKS = [
    dict(shot=28, lines=[[(14, 0), (14, 1), (14, 2), (14, 3)], [(15, 0)]], a=74.15, b=77.04, k={(15, 0): KEY}),
    dict(shot=29, lines=[[(15, 0), (15, 1)]], a=77.04, b=78.42, pre=[(15, 0)], c={(15, 1): "lime"}, k={(15, 0): KEY, (15, 1): KEY}),
    dict(shot=29, lines=[[(16, 0), (16, 1)], [(16, 2)]], a=78.49, b=79.08, k={(16, 2): KEY}, fx={(16, 2): "snow"}),
    dict(shot=30, lines=[[(16, 0), (16, 1)], [(16, 2)]], a=79.08, b=80.36, pre=[(16, 0), (16, 1), (16, 2)], k={(16, 2): KEY}, fx={(16, 2): "snow"}),
    dict(shot=30, lines=[[(17, 0)], [(17, 1)]], a=80.39, b=81.11, fx={(17, 1): "catch"}, k={(17, 1): KEY}),
    dict(shot=31, lines=[[(17, 0)], [(17, 1)]], a=81.11, b=82.25, pre=[(17, 0), (17, 1)], fx={(17, 1): "catch", (17, 0): "caught"}, k={(17, 1): KEY}),
    dict(shot=56, lines=[[(38, 0), (38, 1)], [(38, 2)]], a=146.07, b=148.0, c={(38, 0): "red", (38, 1): "red", (38, 2): "red"},
         k={(38, 2): KEY}, fx={(38, 2): "tremble"}),
    dict(shot=58, lines=[[(41, 0), (41, 1)], [(41, 2)]], a=152.37, b=152.95, k={(41, 2): KEY}, fx={(41, 2): "snow"}),
    dict(shot=59, lines=[[(41, 0), (41, 1)], [(41, 2)]], a=152.95, b=154.10, pre=[(41, 0), (41, 1), (41, 2)], k={(41, 2): KEY}, fx={(41, 2): "snow"}),
    dict(shot=60, lines=[[(43, 0), (43, 1), (43, 2), (43, 3)]], a=156.19, b=156.99, k={(43, i): 1.3 for i in range(4)}),
    dict(shot=61, lines=[[(43, 0), (43, 1), (43, 2), (43, 3)]], a=156.99, b=159.0, pre=[(43, 0), (43, 1), (43, 2)], k={(43, i): 1.3 for i in range(4)}),
]
''')
rep("# text blocks: shot, lines of (row, word index), start, end, per-word options",
    "# text blocks: shot, lines of (row, word index), start, end, per-word options. Modest lettering (the band leader's size\n"
    "# reference, 2026-12-01): small words about 60 px tall, key words about 100 px, in the 1440-high frame.\n"
    "BASE, KEY = 85, 1.68          # font size of a small word (cap height = 0.71 x size); a key word is KEY times that")
rep('base = bl.get("base", 150)', 'base = BASE')
rep("            for q in (1.0, 0.92, 0.85, 0.78, 0.72):                             # above the band first, as big as it fits; else anywhere",
    "            for q in (1.0, 0.94):                                               # above the band first; else anywhere")
rep("            for q in (0.9, 0.78, 0.66):\n", "            for q in (1.0, 0.92):\n")
rep("out.alpha_composite(glow_of(edge, size * 0.22, glow, 0.70)); out.alpha_composite(glow_of(edge, size * 0.06, glow, 0.85))",
    "out.alpha_composite(glow_of(edge, size * 0.20, glow, 0.38)); out.alpha_composite(glow_of(edge, size * 0.06, glow, 0.55))")
# ---- schedule constants
cut("CLICKS = [", "# text blocks:", '''ON_JOLT = [(76.27, 10), (150.05, 9), (256.25, 10)]             # the set snaps back on, on the entertain line: picture jolt (time, px)
DENY = [274.74, 276.78, 278.83, 280.87, 282.91, 284.96, 287.01, 289.06]     # bar lines of the outro yells: the picture drops out
LAST = (291.11, 295.32)                 # the held yell: the snow sinks, then the set is switched off for good
SOLO = (177.26, 209.65)
TV_SHOTS = [12, 13, 15, 27, 28, 29, 30, 31, 43, 45, 55, 56, 57, 58, 61, 71, 77, 81, 87, 92, 102, 103, 105, 107,
            114, 117, 119, 121, 122, 123]
''')
rep("# tv off just after each chorus downbeat .. on with the remote click", "# tv off just after each chorus downbeat .. back on, on the entertain line")
# ---- build: tv scales, remove remote + bar
rep("for sc in (1.0, 0.86, 0.74):\n                for drop in (70, 150, 230):", "for sc in (0.72, 0.62):\n                for drop in (70, 150, 230):")
cut("        # remote: beside the action for each click", "        for tb in DENY:\n            self.jolts.append((tb, 5))")
rep("        for tb in DENY:\n            self.jolts.append((tb, 5))\n        self.jolts += [(LAST[0], 8), (LAST[1], 12), (71.04, 6), (144.91, 6), (250.69, 6)]",
    "        self.jolts += ON_JOLT + [(LAST[1], 8), (71.04, 6), (144.91, 6), (250.69, 6)]")
rep("self.tvs = []; self.vols = []; self.rems = []; self.texts = []; self.jolts = []", "self.tvs = []; self.texts = []; self.jolts = []")
rep('''        for vb in self.vols:
            if vb["a"] <= t < vb["b"]:
                x = self.draw_vol(x, vb, t)
''', "")
rep('''        for rm in self.rems:
            if rm["a"] <= t < rm["b"]:
                x = self.draw_remote(x, rm, t)
''', "")
cut("    def draw_remote(self, x, rm, t):", "    def draw_text(self, x, tx, t):")
cut("def cross_img():", "class Layer:")
rep("        self.cross = to_sp(cross_img())\n", "")
# ---- screen: channels, refusal
cut("    def channel(self, t):", "    def screen(self, t):", '''    def channel(self, t):
        """Which picture the set shows: 0 colour bars, 1 snow, 3 bars rolling (lost vertical hold); and when it last changed."""
        if SOLO[0] <= t < SOLO[1]:
            i = int(np.searchsorted(self.beats, t + 1e-4)); return (3, 1, 3, 0)[(i // 2) % 4], float(self.beats[max(0, i - 1 - (i - 1) % 2)])
        quiet = (29.68 <= t < 70.94) or (108.69 <= t < 144.8) or (211.7 <= t < 250.59)
        if quiet or t >= DENY[0] - 0.4 or (78.49 <= t < 80.39) or (152.59 <= t < 154.15):
            return 1, -9.0
        if t < 29.68 or (76.27 <= t < 78.49):
            return 0, -9.0
        i = int(np.searchsorted(self.bars, t + 1e-4)) - 1
        return (0, 1, 3, 1)[i % 4], float(self.bars[i])

''')
cut("        # refusal: the red cross", "        # its own volume read-out while the level moves", '''        # refusal: on every yell of the outro the picture drops out (squeezed to a line and back); in the held yell the snow sinks
        for tb in DENY:
            d = t - tb
            if 0 <= d < 0.42:
                hh = max(1.5, GH / 2 * (1 - ss(0, 0.06, d) + ss(0.26, 0.42, d)))
                c = c * (torch.clamp(1 - (self.gy - GH / 2).abs() / hh, 0, 1) * hh).clamp(0, 1)[None] * (1.0 + 0.6 * (hh < GH / 4))
        if LAST[0] <= t < LAST[1]:
            c = c * (1 - 0.55 * ss(LAST[0], LAST[1], t))
''')
cut("    def tv_motion(self, tv, t):", "    def draw_tv(self, x, tv, t):", '''    def tv_motion(self, tv, t):
        """The set only twitches when it is switched back on."""
        on = self.on_since(t)
        return 0.0, (1.2 * math.sin(on * 40) * (1 - on / 0.3) if on < 0.3 else 0.0)

''')
rep("fill=(182, 186, 198, 255))                 # light rim: reads on a dark stage", "fill=(84, 86, 96, 255))                    # a thin edge, just enough to part it from a dark stage")
cut("# ---- placements fixed by eye", "\x00" if False else s[-1:] + "", "") if False else None
a = s.index("# ---- placements fixed by eye")
s = s[:a] + '''# ---- placements fixed by eye after looking at the frames; everything else is found per shot
TV_FIX = {105: (190, 70, 0.72)}          # shot: (x, drop, scale); 105: the blurred side band of a vertical shot
TV_SKIP = set()
TEXT_FIX = {}        # (shot, first key): (x, y, q)
'''
open(p, 'w', encoding='utf-8').write(s)
print("patched")
