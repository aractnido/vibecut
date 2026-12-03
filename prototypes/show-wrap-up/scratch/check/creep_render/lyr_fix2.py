import json
p = "$VIBECUT_SHOW_ROOT/metadata/lyricist/15.json"; L = json.load(open(p, encoding="utf-8"))
E = {round(e["t"], 2): e for e in L}
E[160.31]["end"] = 167.3      # the short "run"s stay on screen until the next one (no 3-frame blink); clipped to the next start
E[167.51]["end"] = 168.5
E[215.77]["end"] = 219.0      # the last "weirdo" stays while the note is held
json.dump(L, open(p, "w", encoding="utf-8"), indent=0, ensure_ascii=False)
p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
old = "                                x = x * (1 - 0.55 * LK.gblur(al[None], 5.0).clamp(0, 1))      # the soft dark edge of a burned-in subtitle"
new = "                                x = x * (1 - 0.55 * (1 - min(1.0, fl)) * LK.gblur(al[None], 5.0).clamp(0, 1))   # soft dark edge of a burned-in subtitle; gone in a flash"
assert old in s; open(p, "w", encoding="utf-8").write(s.replace(old, new)); print("ok")
