p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
old = '''                    x = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
'''
new = '''                    if lcam == "phone1":                             # QA: blue-violet chroma noise in the phone's shadows
                        Cc = Cc * LK.ss(0.05, 0.20, Y)
                    x = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
'''
assert old in s; open(p, "w", encoding="utf-8").write(s.replace(old, new)); print("patched")
