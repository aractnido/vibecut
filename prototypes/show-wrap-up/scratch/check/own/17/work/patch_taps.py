p = '$VIBECUT_SHOW_ROOT/setup/layers/layer_17.py'; s = open(p, encoding='utf-8').read()
# 1. docstring words paragraph
i0 = s.index('Words: only rows of metadata/timing/17.json'); i1 = s.index('API: L = Layer("17")')
s = s[:i0] + '''Words: metadata/timing/17.json is now the band leader's own taps (every listed row confirmed). The song carries its
lyrics, but not all of them: SHOW below lists the rows that matter (each chorus's title line, the girls line once per
chorus, every WILD tag with real word times, each verse charge and its retort, one shrug per verse, the shout
section's calls); repeats, the long shrug rows and the four rows without real word times are left to the picture.
Every word comes in on its tapped time. A row that crosses a cut is split at the cut and each part is laid out in the
free space of its own shot (people map; SEG_AT holds the hand corrections made on frames). The first two words of
the title line always appear together. Lyric text is never written here: rows and word positions only.
''' + s[i1:]
# 2. constants block
i0 = s.index('# stem-checked word onsets'); i1 = s.index("# the picture's own motion")
s = s[:i0] + '''# Lettering: the band leader's reference of 2026-12-01 (song 03): key words about 95 to 105 px tall, small about 62 px.
KEY_SIZE, SMALL_SIZE = 140, 90
VENUE = (134, 188, 77)
# The rows shown: row -> (kind, key word indices). kind sets colour and act:
#   title  the hook (its "feel" pumps with the kick in row 0, the last word takes the title spelling, gold)
#   girls  the crowd's second line (key word in the venue lime)        wild   every key word is a fault hit
#   charge what they say about the singer: pale, at the bottom of the scale     retort the answer: bone, key in gold
#   shrug  the "don't know why" line, once per verse, pale             call   the shout section (key in red)
SHOW = {0: ("title", [2, 4]), 1: ("girls", [1]), 2: ("wild", [2, 3, 4]), 3: ("wild", [0, 1, 2]),
        4: ("charge", [6, 7]), 5: ("retort", [3]), 7: ("charge", [5, 6, 7]), 8: ("retort", [3]), 10: ("shrug", [3]),
        12: ("title", [3, 5]), 13: ("girls", [1]), 14: ("wild", [2, 3, 4]), 15: ("wild", [0, 1, 2]),
        18: ("wild", [2, 3, 4]), 19: ("retort", [0]),
        20: ("charge", [6, 7]), 21: ("retort", [3]), 23: ("charge", [6]), 24: ("retort", [3]), 26: ("shrug", [3]),
        28: ("title", [2, 4]), 29: ("girls", [1]), 31: ("title", [2, 4]),
        34: ("charge", [6, 7]), 35: ("retort", [2, 3]), 37: ("charge", [6, 7]), 38: ("retort", [2, 3]),
        41: ("title", [2, 4]), 42: ("girls", [1]), 43: ("wild", [2, 3, 4]), 44: ("wild", [0, 1, 2]),
        47: ("wild", [2, 3, 4]),
        49: ("call", [4, 5]), 51: ("wild", [2, 3, 4]), 52: ("call", [3]), 55: ("wild", [2, 3, 4]), 56: ("call", [1])}
ONLY_WORDS = {52: [0, 1, 2, 3]}                 # row 52: its bracketed echo has no usable word times
ACTS = {(7, 5): "late", (7, 6): "late", (7, 7): "late", (8, 3): "pop", (21, 3): "float", (49, 4): "pump", (49, 5): "pump"}
SEG_AT = {}                                     # hand corrections: (row, part) -> (x, y) of the block's top-left corner
SEG_SKIP = set()                                # (row, part) not shown (no clean space in that shot)
''' + s[i1:]
a = 'PIC = [(4.52, 0.24, "jolt", 6), (5.49, 0.24, "jolt", 8), (7.57, 0.85, "quake", 9), (8.89, 0.8, "quake", 7),'
assert a in s; s = s.replace(a, 'PIC = [(4.52, 0.24, "jolt", 6), (5.49, 0.24, "jolt", 8), (7.57, 0.85, "quake", 9),')
# 3. init section
a = '        self.words = self.build_words()\n        self.pic = list(PIC)'
i0 = s.index(a); i1 = s.index('        self.build_rig()')
s = s[:i0] + '''        sys.path.insert(0, R + "/setup")
        import people_map as PM
        self.pm = PM.load(song)
        self.rig_pos = self.place_rigs(song)
        self.words = self.build_words()
        self.pic = list(PIC)
        for wd in self.words:                                      # every fault hit jolts the picture, harder each time
            if wd["act"] and wd["act"].startswith("fault"):
                k = int(wd["act"][-1]); self.pic.append((wd["on"], 0.24, "jolt", (3 + 2.5 * k) * (1.4 if wd["row"] >= 41 else 1.0)))
            if wd["act"] == "quake" and wd["row"] == 0:
                self.pic.append((wd["on"], 0.8, "quake", 7))
''' + s[i1:]
# 4. build_words replaced
i0 = s.index('    def build_words(self):'); i1 = s.index('    # ---------------------------------------------------------------- where the instrument sits')
s = s[:i0] + '''    def shot_idx(self, t):
        for i, (a, b) in enumerate(self.shots):
            if a <= t < b:
                return i
        return len(self.shots) - 1

    def free_spot(self, t0, t1, w, h, extra):
        """Top-left of a w x h block that is clear of everybody for [t0, t1] (else clear of every head, in the top band
        only, so a fallback never lands on a body), nearest to the upper middle; None if there is none."""
        for avoid, ymax in (("people", H - 60 - h), ("heads", 330 - min(h, 280))):
            boxes = self.pm._sel(t0, t1, avoid) + extra; best = None
            for y in range(60, int(max(61, ymax)) + 1, 20):
                for x in range(60, int(W - 60 - w) + 1, 20):
                    if any(x < b[2] + 24 and x + w > b[0] - 24 and y < b[3] + 24 and y + h > b[1] - 24 for b in boxes):
                        continue
                    d = (x + w / 2 - 1280) ** 2 + 2.5 * (y + h / 2 - 300) ** 2
                    if best is None or d < best[0]:
                        best = (d, x, y)
            if best:
                return best[1], best[2]
        return None

    def build_words(self):
        """Tokens of the shown rows, split at the cuts, each part laid out in the free space of its own shot."""
        segs = []
        for row in sorted(SHOW):
            kind, keys = SHOW[row]; r = self.rows[row]; assert r["status"] == "confirmed", row
            toks = []; ws = r["words"]; j = 0; nw = 0
            while j < len(ws):
                raw = ws[j]["w"].upper().replace(chr(0xfffd), "'").replace(chr(0x2019), "'")
                txt = "".join(ch for ch in raw if ch.isalnum() or ch in "'-")
                if (ONLY_WORDS.get(row) and j not in ONLY_WORDS[row]) or txt in ("", "-"):
                    j += 1; continue
                key = j in keys; t = ws[j]["start"]; j0 = j
                if txt == "COME" and j + 1 < len(ws) and ws[j + 1]["w"].upper().strip("(),!") == "ON":   # never alone
                    txt = "COME ON"; j += 1
                if kind == "title" and key and j == len(ws) - 1:
                    txt = "NOIZE"                                   # the title's own spelling
                wild = kind == "wild" and key
                if wild:
                    nw += 1
                act = ACTS.get((row, j0)) or ("fault%d" % min(nw, 3) if wild else "pump" if (row == 0 and key and txt != "NOIZE") else "quake" if txt == "NOIZE" else "pop" if key else None)
                col = {"title": GOLD if txt == "NOIZE" else BONE, "girls": VENUE if key else BONE, "wild": (RED if row >= 41 else ORANGE) if key else BONE,
                       "charge": CALM, "retort": GOLD if key else BONE, "shrug": CALM, "call": RED if key else BONE}[kind]
                toks.append(dict(row=row, j=j0, text=txt, size=KEY_SIZE if key else SMALL_SIZE, col=col, on=t, act=act)); j += 1
            parts = []                                             # split at the cuts
            for tk in toks:
                si = self.shot_idx(tk["on"])
                if parts and parts[-1]["shot"] == si:
                    parts[-1]["toks"].append(tk)
                else:
                    parts.append(dict(shot=si, toks=[tk]))
            k = 0
            while k < len(parts) - 1:                              # a part with under half a second left in its shot waits for the cut
                if self.shots[parts[k]["shot"]][1] - parts[k]["toks"][0]["on"] < 0.5:
                    nxt = parts[k + 1]; t0 = self.shots[nxt["shot"]][0] + 0.02
                    for tk in parts[k]["toks"]:
                        tk["on"] = t0
                    nxt["toks"] = parts[k]["toks"] + nxt["toks"]; parts.pop(k)
                else:
                    k += 1
            for pi, pt in enumerate(parts):
                segs.append(dict(row=row, part=pi, shot=pt["shot"], toks=pt["toks"], on=pt["toks"][0]["on"], end=max(r["end"], pt["toks"][-1]["on"])))
        segs.sort(key=lambda g: g["on"]); out = []; self.seg_log = []
        for gi, g in enumerate(segs):
            a, b = self.shots[g["shot"]]
            g["off"] = min(b - 0.04, max(g["toks"][-1]["on"] + 1.1, g["end"] + 0.7), segs[gi + 1]["on"] - 0.02 if gi + 1 < len(segs) else 1e9)
            if (g["row"], g["part"]) in SEG_SKIP or g["off"] - g["on"] < 0.3:
                self.seg_log.append((g["row"], g["part"], g["shot"], "skipped")); continue
            lines = [[]]; wsum = 0.0                               # greedy wrap, at most about 1000 px wide
            for tk in g["toks"]:
                tk["w"] = font(tk["size"]).getlength(tk["text"]); gap = 0.30 * SMALL_SIZE
                if lines[-1] and wsum + gap + tk["w"] > 1000:
                    lines.append([]); wsum = 0.0
                wsum += (gap if lines[-1] else 0) + tk["w"]; lines[-1].append(tk)
            bw = 0.0; y = 0.0; rel = []
            for ln in lines:
                mx = max(tk["size"] for tk in ln); lh = 0.70 * mx; lw = sum(tk["w"] for tk in ln) + 0.30 * SMALL_SIZE * (len(ln) - 1); bw = max(bw, lw)
                rel.append((ln, lw, y, lh)); y += lh + 36
            bh = y - 36
            rig = self.rig_pos.get(g["shot"]); extra = [[rig[0] - 30, rig[1] - 30, rig[0] + RW + 40, rig[1] + RH + 30]] if rig else []
            pos = SEG_AT.get((g["row"], g["part"])) or self.free_spot(g["on"], g["off"], bw, bh, extra)
            if not pos:
                self.seg_log.append((g["row"], g["part"], g["shot"], "no space")); continue
            self.seg_log.append((g["row"], g["part"], g["shot"], round(g["on"], 2), round(g["off"], 2), pos, (round(bw), round(bh))))
            for ln, lw, ly, lh in rel:
                x = pos[0] + (bw - lw) / 2
                for tk in ln:
                    tk["cx"] = x + tk["w"] / 2; tk["cy"] = pos[1] + ly + lh - 0.35 * tk["size"]; tk["off"] = g["off"]
                    x += tk["w"] + 0.30 * SMALL_SIZE; out.append(tk)
        return out

''' + s[i1:]
a = '''        sys.path.insert(0, R + "/setup")
        import people_map as PM
        pm = PM.load(song); pos = {}'''
assert a in s; s = s.replace(a, '        pm = self.pm; pos = {}')
open(p, 'w', encoding='utf-8').write(s)
print('patched')
