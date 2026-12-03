p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
old = "                    x = LK.grain(x.clamp(0, 1), f)"
new = """                    # grain per shot, as in the official video (measured, setup/ref_grain_shots.py): most shots carry a light,
                    # even grain; the stage seen from the back of the room (a long lens far away) is 2-4x grainier; the
                    # white-outs have almost none (clipped)
                    g_amt = 0.055 if s.get("subject") in ("WIDE_FROM_CROWD", "CROWD") else 0.016
                    if fl > 0.5 or "whiteout" in sp:
                        g_amt *= 0.4
                    x = LK.grain(x.clamp(0, 1), f, amt=g_amt)"""
assert old in s; open(p, "w", encoding="utf-8").write(s.replace(old, new)); print("patched")
