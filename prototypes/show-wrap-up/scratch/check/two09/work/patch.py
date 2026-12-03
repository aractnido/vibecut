import json, os
os.chdir(r"$VIBECUT_SHOW_ROOT\lyric_fx")
p = "lyric_fx_09.py"
s = open(p, encoding="utf-8").read()
DOC_OLD = '''  CONFETTI the turn "could" (cfg "confetti"): lime, amber and white paper bursts from the word and flutters down;
           the final one on both sides and long.'''
assert s.count(DOC_OLD) == 1
s = s.replace(DOC_OLD, DOC_OLD + '''
  COUPLE   the "two" (cfg "couple"): the numeral 2 as the couple. One small figure of light stands alone on the
           alone-word; a lime jersey-script 2 draws itself around it, a second figure comes in, and on the number
           word the 2's base closes under both as they lean together, heads touching, in a soft amber warmth.''')
MARK = '''# ---------------------------------------------------------------- the frame'''
assert s.count(MARK) == 1
s = s.replace(MARK, open(r"$VIBECUT_SHOW_ROOT\_derived\check\two09\work\couple_block.py", encoding="utf-8").read() + "\n\n" + MARK)
CH = '''        if c.get("cheers"):
            cheers(can, c["cheers"], side_px, tier, t)'''
assert s.count(CH) == 1
s = s.replace(CH, CH + '''
        if c.get("couple"):
            couple(can, r, side_px, tier, t)''')
open(p, "w", encoding="utf-8").write(s)

ap = "../metadata/lyric_annotations/09.json"
raw = open(ap, encoding="utf-8").read()
old = '''    "text_exit": 101.92,
    "pic": "09TL",
    "screen": true
   },
   "exit": 102.47'''
assert raw.count(old) == 1
new = '''    "text_exit": 101.92,
    "pic": "09TL",
    "screen": true,
    "couple": {
     "alone": "only",
     "word": "two",
     "off": 105.0,
     "side": "L",
     "at": [
      360,
      385,
      290
     ]
    }
   },
   "exit": 105.7'''
raw = raw.replace(old, new)
json.loads(raw)
open(ap, "w", encoding="utf-8").write(raw)
print("ok")
