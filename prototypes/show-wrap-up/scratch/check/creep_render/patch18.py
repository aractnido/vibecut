"""Cut 10 (QA round 5 on cut 9): match SHOT by shot, not only camera by camera (the phone's auto-exposure moves during the
song): per-shot black level and exposure from the shot's first frame; one colour-cast rule for every camera; GoPro1
opened up; the haze shot and Phone1-01's silhouettes fixed."""
q = "$VIBECUT_SHOW_ROOT/setup/creep_look.py"; t = open(q, encoding="utf-8").read()
old = '''       "gopro1": (0.0657, 2.5, (0.758, 1.058, 1.058), 0.30, 0.87),
       "gopro2": (0.1436, 1.6, (0.997, 1.531, 2.189), 0.30, 0.78),
       "phone1": (0.016, 1.6, (1.588, 2.257, 2.222), 0.30, 0.88),
       "crowd": (0.0657, 2.5, (0.758, 1.058, 1.058), 0.30, 0.87)}'''
assert old in t
t = t.replace(old, '''       "gopro1": (0.0657, 2.0, (0.758, 1.058, 1.058), 0.30, 1.0),
       "gopro2": (0.1436, 1.6, (0.997, 1.531, 1.65), 0.30, 0.78),      # blue gain 2.19 -> 1.65: it turned the verses violet
       "phone1": (0.016, 1.6, (1.11, 1.58, 1.56), 0.30, 0.88),        # colour balance kept, exposure now set per shot
       "crowd": (0.0657, 2.5, (0.80, 1.058, 0.98), 0.30, 0.70)}        # a little toward gold, less saturated''')
t = t.replace('KNEE = {"gopro1": 0.70}', 'KNEE = {"gopro1": 0.80, "crowd": 0.80}')
old = "    x = ((x - floor) / (1 - floor)).clamp(0, 1)"
assert old in t
t = t.replace(old, '''    floor = sec.get("floor", floor)                               # per-shot black level when the renderer measured one
    x = ((x - floor) / (1 - floor)).clamp(0, 1)''')
old = "    if cam in GAMMA:"
assert old in t
t = t.replace(old, '''    lin = lin * sec.get("gain", 1.0)                              # per-shot exposure match
    if cam in GAMMA:''')
open(q, "w", encoding="utf-8").write(t)

p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
# per-shot match, measured on the shot's first frame (constant for the whole shot: no pumping)
old = '''                x = crop(img, x0, y0, w, h)
                if not a.plain:'''
new = '''                x = crop(img, x0, y0, w, h)
                if not a.plain and shot_fix is None:
                    Ys = LK.luma(x)[0].flatten()[::7]
                    cf = LK.CAM[lcam][0]
                    fl_s = float(min(max(torch.quantile(Ys, 0.005) - 0.004, cf * 0.5), cf + 0.12))
                    lit = ((Ys - fl_s) / (1 - fl_s)).clamp(0, 1); lit = lit[lit > 0.10]
                    med = float(lit.median()) if lit.numel() > 2000 else 0.30
                    g_s = min(max((0.30 / max(med, 0.05)) ** 0.7, 0.60), 1.9)       # 70 % of the way to a common level
                    if "haze" in sp:
                        g_s = min(g_s, 0.8)
                    shot_fix = dict(floor=fl_s, gain=g_s)
                    sec = dict(sec, **shot_fix)
                if not a.plain:'''
assert old in s; s = s.replace(old, new)
old = '''            last_out = None
            for k, nv in enumerate(rd):'''
assert old in s; s = s.replace(old, '''            last_out = None
            shot_fix = None
            for k, nv in enumerate(rd):''')
# one cast rule for every camera
a = s.index('                    if lcam in ("crowd", "gopro1"):                   # QA: hard mint / violet patches')
b = s.index("                    fl = flash.get(f, 0.0)", a)
s = s[:a] + '''                    # one cast rule for every camera (QA round 5): green/yellow-green goes almost neutral everywhere; blue-violet
                    # only in the darker half (the bright rose/gold remap of the stage light stays)
                    hh, ss_, vv = LK.rgb2hsv(x)
                    Yg = LK.luma(x)[0]
                    kk = 1 - 0.85 * torch.maximum(LK.band(hh, 80, 200, 25), LK.band(hh, 200, 290, 20) * (1 - LK.ss(0.30, 0.45, Yg)))
                    Y = LK.luma(x); x = (Y + (x - Y) * kk[None]).clamp(0, 1)
''' + s[b:]
old = '''                    if lcam in ("phone1", "gopro1"):                 # QA: blue-violet chroma noise in the shadows
                        Cc = Cc * LK.ss(0.05, 0.30 if lcam == "gopro1" else 0.20, Y)'''
assert old in s
s = s.replace(old, '''                    Cc = Cc * LK.ss(0.06, 0.30 if lcam in ("gopro1", "phone1") else 0.18, Y)   # no colour in the deep shadows (lifted noise)''')
old = '''                        x = (0.6 * x + 0.4 * LK.gblur(x, 5)) * 1.2 + (0.55 - 0.2 * u) * veil * 1.6 * warm'''
assert old in s
s = s.replace(old, '''                        x = (0.6 * x + 0.4 * LK.gblur(x, 5)) * 1.1 + (0.36 - 0.13 * u) * veil * 1.6 * warm''')
old = '''                        k_s = 0.95 if "silhouette" in sp else 0.80'''
assert old in s
s = s.replace(old, '''                        k_s = 0.95 if ("silhouette" in sp or cam == "Phone1-01") else 0.80''')
open(p, "w", encoding="utf-8").write(s); print("patched")
