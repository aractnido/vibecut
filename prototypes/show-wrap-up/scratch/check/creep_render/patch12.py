p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
old = "                        kk = 1 - 0.85 * LK.band(hh, 95, 290, 25)"
new = """                        # the band leader 2026-11-28: GoPro1's colours looked wrong (0:25, 3:47): cutting 95-290 deg removed nearly all of
                        # its picture's colour (this rig lights it violet/magenta), so it went sepia next to the rose/gold
                        # cameras. GoPro1 loses only the green/mint band (the lens ghost); the crowd camera keeps the wide cut.
                        kk = 1 - 0.85 * (LK.band(hh, 95, 200, 25) if lcam == "gopro1" else LK.band(hh, 95, 290, 25))"""
assert old in s; open(p, "w", encoding="utf-8").write(s.replace(old, new)); print("patched")
