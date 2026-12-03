"""Cut 8: brightness rebalanced toward the official video (measured 2026-11-28: ours mean luma 0.130 vs 0.274; loud
sections 2.4-4.3x darker; 62 % near-black pixels vs 36 %), and the GoPro1 overshoot from QA round 4 fixed."""
q = "$VIBECUT_SHOW_ROOT/setup/creep_look.py"; t = open(q, encoding="utf-8").read()
a = t.index("SEC = {"); b = t.index("def palettes(")
t = t[:a] + '''SEC = {"intro": dict(ev=0.1, crush=0.025, pull=0.8, k=0.35, sat=0.8, delta=30),
       "verse": dict(ev=0.7, crush=0.03, pull=1.0, k=0.40, sat=0.85, delta=30),
       "chorus": dict(ev=1.3, crush=0.02, pull=1.0, k=0.55, sat=1.0, delta=40),
       "bridge": dict(ev=1.5, crush=0.02, pull=1.0, k=0.70, sat=1.15, delta=20),
       "peak": dict(ev=1.6, crush=0.02, pull=1.0, k=0.75, sat=1.15, delta=15),
       "loud_outro": dict(ev=1.6, crush=0.02, pull=1.0, k=0.65, sat=1.1, delta=25),
       "outro": dict(ev=0.7, crush=0.03, pull=1.0, k=0.45, sat=0.85, delta=30),
       "final": dict(ev=0.9, crush=0.03, pull=1.0, k=0.40, sat=0.6, delta=30),
       "ending": dict(ev=0.6, crush=0.04, pull=1.0, k=1.0, sat=0.45, delta=0, taupe=True)}
KNEE = {"gopro1": 0.70}        # highlight shoulder starts earlier on GoPro1 (QA: the drum kit clipped to flat shapes)


''' + t[b:]
old = "    yy = torch.where(yy > 0.85, 0.85 + 0.15 * torch.tanh((yy - 0.85) / 0.15), yy)"
assert old in t
t = t.replace(old, "    kn = KNEE.get(cam, 0.85)\n    yy = torch.where(yy > kn, kn + (1 - kn) * torch.tanh((yy - kn) / (1 - kn)), yy)")
old = '"gopro1": (0.04, 3.0, (0.85, 1, 1.0), 0.30, 1.0)'
assert old in t; t = t.replace(old, '"gopro1": (0.04, 2.5, (0.85, 1, 1.0), 0.30, 1.0)')
open(q, "w", encoding="utf-8").write(t)

p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
a = s.index('            if lcam == "phone1" and sec["ev"] < 0:'); b = s.index("            pal = LK.palette(role, sec)")
s = s[:a] + '''            # per-camera exposure against the section's value (cut 8: every section was lifted toward the official's level)
            if lcam == "phone1":                              # her phone exposes darker than the others
                sec = dict(sec, ev=sec["ev"] + 0.45)
            elif lcam == "crowd":
                sec = dict(sec, ev=sec["ev"] + 0.3, sat=sec["sat"] * 0.7)
            elif lcam == "gopro1":                             # GoPro1 is the brightest source: a quarter of the section's lift
                sec = dict(sec, ev=sec["ev"] * 0.25, sat=sec["sat"] * 1.15)
''' + s[b:]
old = '''        _VIG["v"] = (1 - 0.62 * ((r - 0.55) / 0.85).clamp(0, 1) ** 1.7)[None]'''
assert old in s; s = s.replace(old, '''        _VIG["v"] = (1 - 0.45 * ((r - 0.55) / 0.85).clamp(0, 1) ** 1.7)[None]''')
old = "                        v = v * (1 - k_s * core) * (1 - 0.45 * halo)"
assert old in s; s = s.replace(old, "                        v = v * (1 - k_s * core) * (1 - 0.30 * halo)")
a = s.index("                        kk = 1 - 0.85 * (LK.band(hh, 95, 200, 25)")
b = s.index("                        Y = LK.luma(x); x = (Y + (x - Y) * kk[None]).clamp(0, 1)", a)
s = s[:a] + '''                        if lcam == "gopro1":                              # green/mint always; blue-violet only in the darker half
                            Yg = LK.luma(x)[0]                            # (the lens ghost at 2:04; QA round 4)
                            kk = 1 - 0.85 * torch.maximum(LK.band(hh, 95, 200, 25), LK.band(hh, 200, 290, 20) * (1 - LK.ss(0.35, 0.50, Yg)))
                        else:
                            kk = 1 - 0.85 * LK.band(hh, 95, 290, 25)
''' + s[b:]
old = '''                    if lcam in ("phone1", "gopro1"):                 # QA: blue-violet chroma noise in the shadows
                        Cc = Cc * LK.ss(0.05, 0.20, Y)'''
assert old in s
s = s.replace(old, '''                    if lcam in ("phone1", "gopro1"):                 # QA: blue-violet chroma noise in the shadows
                        Cc = Cc * LK.ss(0.05, 0.30 if lcam == "gopro1" else 0.20, Y)''')
open(p, "w", encoding="utf-8").write(s); print("patched")
