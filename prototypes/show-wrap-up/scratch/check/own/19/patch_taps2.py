p = r"$VIBECUT_SHOW_ROOT\setup\layers\layer_19.py"
s = open(p, encoding="utf-8").read()
old_init = '''        tm = json.load(open(os.path.join(R, "metadata", "timing", f"{song}.json"), encoding="utf-8"))
        self.rows = {r["row"]: r for r in tm["lines"] if r["status"] == "confirmed"}
        fx = json.load(open(os.path.join(R, "metadata", "specs", f"{song}-fx.json"), encoding="utf-8"))
        self.font = {KEY: ImageFont.truetype(fx["font"], KEY), SMALL: ImageFont.truetype(fx["font"], SMALL)}'''
new_init = '''        tm = json.load(open(os.path.join(R, "metadata", "timing", f"{song}.json"), encoding="utf-8"))
        self.lines = tm["lines"]                           # by line index (row 38 is in it twice)
        fx = json.load(open(os.path.join(R, "metadata", "specs", f"{song}-fx.json"), encoding="utf-8"))
        self.font_path = fx["font"]; self.font = {}'''
assert old_init in s; s = s.replace(old_init, new_init)
old_ws = '''        f = self.font[size]; pad = int(size * 0.75); s = 2
        f2 = ImageFont.truetype(f.path, size * s)'''
new_ws = '''        pad = int(size * 0.75); s = 2
        f2 = ImageFont.truetype(self.font_path, size * s)'''
assert old_ws in s; s = s.replace(old_ws, new_ws)
a = s.index("    def build(self):"); b = s.index("    # ---------------------------------------------------------------- the haze (per frame")
BUILD = open(r"$VIBECUT_SHOW_ROOT\_derived\check\own\19\build_taps2.txt", encoding="utf-8").read()
s = s[:a] + BUILD + s[b:]
R = [('dy = -46 * ss(w["t0"] + 0.1, w["t1"] + 0.9, t)', 'dy = -46 * ss(w["ft0"] + 0.1, w["ft1"] + 0.9, t)'),
     ('dy = 40 * ss(w["t0"] + 0.1, w["t1"] + 0.9, t)', 'dy = 40 * ss(w["ft0"] + 0.1, w["ft1"] + 0.9, t)'),
     ('ta = next(v["t0"] for v in b["words"]', 'ta = next(v["ft0"] for v in b["words"]'),
     ('wave = ss(w["t0"], w["t0"] + 0.6, t)', 'wave = ss(w["ft0"], w["ft0"] + 0.6, t)'),
     ('u = max(0.0, t - (w["t0"] + 0.5)); dy', 'u = max(0.0, t - (w["ft0"] + 0.5)); dy'),
     ('tear = ss(w["t0"] + 0.62, w["t0"] + 1.12, t)', 'tear = ss(w["ft0"] + 0.62, w["ft0"] + 1.12, t)'),
     ('u = max(0.0, t - (w["t1"] + 0.25)); dy = -70', 'u = max(0.0, t - (w["ft1"] + 0.25)); dy = -70'),
     ('fl = 1.0 + 2.2 * ss(w["t0"] - 0.05, w["t0"] + 0.25, t) * math.exp(-max(0.0, t - w["t0"] - 0.25) / 0.6)',
      'fl = 1.0 + 2.2 * ss(w["ft0"] - 0.05, w["ft0"] + 0.25, t) * math.exp(-max(0.0, t - w["ft0"] - 0.25) / 0.6)'),
     ('if wm and self.rows[w["key"][0]]["words"][w["key"][1]]["w"].strip().lower().startswith("home"):',
      'if wm and w["txt"].lower().startswith("home"):')]
for o, n in R:
    assert o in s, o
    s = s.replace(o, n)
old_col = '''                c = blur[:, int(max(0, by0 - 120) / LS)'''
new_col = '''                if b["band"]:                                                  # a side band is black: take the light of the picture beside it
                    asp = self.aspect.get(b["s0"], "16:9"); PW = {"4:3": 1920, "9:16": 810}.get(asp, W)
                    bx0, bx1 = ((W - PW) // 2, (W - PW) // 2 + 520) if b["band"] == "L" else ((W + PW) // 2 - 520, (W + PW) // 2)
                c = blur[:, int(max(0, by0 - 120) / LS)'''
assert old_col in s; s = s.replace(old_col, new_col)
open(p, "w", encoding="utf-8").write(s)
print("patched")
