p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
old = '''            elif lcam == "gopro2":
                sec = dict(sec, ev=sec["ev"] + 0.3)'''
new = '''            elif lcam == "gopro2":
                sec = dict(sec, ev=sec["ev"] + 0.3)
            elif lcam == "gopro1":                             # the band leader 2026-11-28: GoPro1 looked wrong at 0:25 and 3:47: too dark and
                sec = dict(sec, ev=sec["ev"] + 0.3, sat=sec["sat"] * 1.35)   # crushed for its quality, and nearly colourless'''
assert old in s; open(p, "w", encoding="utf-8").write(s.replace(old, new)); print("patched")
