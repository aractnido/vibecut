p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
old = "                                x = x + al[None] * (0.80 + 0.04 * math.sin(f * 0.9)) * warm * (1 - x)"
new = """                                x = x * (1 - 0.55 * LK.gblur(al[None], 5.0).clamp(0, 1))      # the soft dark edge of a burned-in subtitle
                                x = x + al[None] * (0.80 + 0.04 * math.sin(f * 0.9)) * warm * (1 - x)"""
assert old in s; open(p, "w", encoding="utf-8").write(s.replace(old, new)); print("patched")
