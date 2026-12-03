"""Song 07 picks + design table -> metadata/lyricist/07.json and metadata/annot_tables/07.json (then build_annot_table)."""
import json, os, unicodedata

W = r"$VIBECUT_SHOW_ROOT"
LY = json.load(open(os.path.join(W, "metadata", "lyrics", "07.json"), encoding="utf-8"))
FIX = json.load(open(os.path.join(W, "metadata", "lyrics_fix", "07.json"), encoding="utf-8"))["lines"]
LINES = [l for b in LY["blocks"] for l in b["lines"]]


def n(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn" and c.isalnum())


def line_at(t):
    f = next((x for x in FIX if abs(x["start"] - t) < 0.15), None)
    return f or min(LINES, key=lambda l: abs(l["start"] - t))


# Phone1's phone is vertical (side panels) over these song times; everything else is landscape (corner boxes)
VERT = [(15.45, 34.40), (193.66, 216.67)]
# (t, show, words, key, why, room, block, cfg)
#   room: L/R/both = side panel; TL/TR/BL/BR = corner. words None = the whole line.
P = [
    (20.76, "none", [], ["never"], "repeat: the pickup, its words open the next line", "L", "BASE", {}),
    (22.54, "line", None, ["never", "good"], "the hero is how good she looks", "L", "BASE", {}),
    (25.34, "line", None, ["never", "act"], "never act: the bad-girl trait (negation kept)", "R", "BASE", {}),
    (29.54, "line", None, ["like"], "short confession, the wink", "L", "BASE", {}),
    (32.82, "keywords", ["like", "it", "too"], ["too"], "the answer: she likes it too", "BL", "BASE", {}),
    (37.73, "keywords", ["way", "want", "you"], ["want"], "desire", "BL", "BASE", {}),
    (39.67, "keywords", ["have", "you,", "yes,"], ["have", "yes,"], "have you + the eager yes", "BL", "BASE", {}),
    (44.95, "keywords", ["never", "stay", "out", "late"], ["never", "late"], "keeps the stuttered never (negation)", "TL", "BASE", {}),
    (49.61, "keywords", ["hardly", "wait"], ["wait"], "impatience", "BL", "BASE", {}),
    (53.90, "line", None, ["see"], "short line, whole", "BL", "BASE", {}),
    (57.20, "keywords", ["cannot", "wait"], ["cannot", "wait"], "answers 'hardly wait'; negation kept", "BL", "BASE", {}),
    (62.31, "keywords", ["see", "me", "too"], ["me"], "answers 57.20: she can't wait either", "BL", "BASE", {}),
    (65.94, "line", None, ["touch"], "short line, the heat word", "BL", "BASE", {"word_colors": {"touch": ["#FFE3F2", "#E0007A"]}}),
    (67.25, "keywords", ["baby,", "we'll", "be"], ["baby,"], "the pickup that rolls into the chorus", "TL", "BASE", {}),
    # chorus 1: the hiding-place roll call, each place a lit sign
    (70.71, "line", None, ["drive-in"], "place 1, the drive-in (sung twice)", "TL", "SIGN", {"n": 1, "arrow": "drivein", "word_colors": {"drivein": ["#D8F59A", "#62A042"]}}),
    (74.05, "keywords", ["old", "man's", "Ford"], ["Ford"], "place 2, Dad's car", "TL", "SIGN", {"n": 1, "chrome": "ford", "custom": ["ford"]}),
    (76.55, "line", None, ["bushes"], "place 3", "TL", "SIGN", {"n": 1, "rustle": "bushes", "custom": ["bushes"]}),
    (78.53, "keywords", ["screamin'", "more"], ["screamin'", "more"], "the wink: more", "TL", "SIGN", {"n": 1, "more": "more", "custom": ["more"]}),
    (82.64, "line", None, ["basement"], "place 4", "TL", "SIGN", {"n": 1, "stairs": "basement", "custom": ["basement"]}),
    (85.40, "line", None, ["Lock", "cellar", "door"], "place 5, locked in: the house kept out", "TL", "SIGN", {"n": 1, "lock": "door", "word_colors": {"lock": ["#FFE3F2", "#E0007A"]}}),
    (87.92, "line", None, ["baby"], "the call before the hook", "TL", "BASE", {}),
    (89.94, "line", None, ["dirty"], "title hook", "TL", "HOOK", {"n": 1, "neon": "dirty", "custom": ["dirty"]}),
    # verse 2: the phone call
    (93.48, "none", [], ["call"], "repeat: its words open the next line", "BL", "BASE", {}),
    (95.06, "keywords", ["call", "telephone"], ["telephone"], "the phone call (the video's opener)", "TL", "PHONE", {"phone": "telephone"}),
    (98.21, "keywords", ["hoping", "home"], ["home"], "hoping she is home", "BL", "BASE", {}),
    (102.26, "keywords", ["hear", "you"], ["hear"], "to hear her", "BL", "BASE", {}),
    (105.74, "keywords", ["say", "those", "words"], ["words"], "'those words' = the dirty talk, unnamed", "BL", "BASE", {"word_colors": {"words": ["#FFE3F2", "#E0007A"]}}),
    (110.70, "keywords", ["whisper", "softly"], ["whisper", "softly"], "the one soft moment", "BL", "SOFT", {"soft": True, "scale": 0.85}),
    (112.32, "keywords", ["gotta", "hear", "you"], ["hear"], "the need", "BL", "BASE", {}),
    (115.84, "keywords", ["baby,", "we'll", "be"], ["baby,"], "pickup into chorus 2", "TL", "BASE", {}),
    # chorus 2: repeats get fewer words; the signs grow
    (119.28, "keywords", ["drive-in"], ["drive-in"], "repeat: the place only", "TL", "SIGN", {"n": 2, "arrow": "drivein", "word_colors": {"drivein": ["#D8F59A", "#62A042"]}}),
    (122.72, "keywords", ["Ford"], ["Ford"], "repeat: the place only", "TL", "SIGN", {"n": 2, "chrome": "ford", "custom": ["ford"]}),
    (125.03, "keywords", ["bushes"], ["bushes"], "repeat: the place only", "TL", "SIGN", {"n": 2, "rustle": "bushes", "custom": ["bushes"]}),
    (127.19, "keywords", ["more"], ["more"], "repeat: the wink only", "TL", "SIGN", {"n": 2, "more": "more", "custom": ["more"]}),
    (130.89, "keywords", ["basement"], ["basement"], "repeat: the place only", "TL", "SIGN", {"n": 2, "stairs": "basement", "custom": ["basement"]}),
    (133.97, "none", [], ["door"], "unreliable: alignment not ok, words spread over 9 s", "TL", "SIGN", {}),
    (156.31, "none", [], ["baby"], "unreliable: alignment not ok, inside the solo break", "TL", "BASE", {}),
    (156.91, "line", None, ["dirty"], "the hook in the solo break (check: may be the guitar cue)", "TL", "HOOK", {"n": 2, "neon": "dirty", "custom": ["dirty"]}),
    # chorus 3: the last roll call, biggest signs
    (173.79, "keywords", ["baby,"], ["baby,"], "fast pickup: the hero only", "TL", "BASE", {}),
    (174.78, "keywords", ["drive-in"], ["drive-in"], "repeat: the place only", "TL", "SIGN", {"n": 3, "arrow": "drivein", "word_colors": {"drivein": ["#D8F59A", "#62A042"]}}),
    (176.98, "keywords", ["Ford"], ["Ford"], "repeat: the place only", "TL", "SIGN", {"n": 3, "chrome": "ford", "custom": ["ford"]}),
    (178.88, "keywords", ["bushes"], ["bushes"], "repeat: the place only", "TL", "SIGN", {"n": 3, "rustle": "bushes", "custom": ["bushes"]}),
    (181.78, "keywords", ["screamin'", "more,", "more"], ["more,", "more"], "more, more: each one bigger", "TL", "SIGN", {"n": 3, "more": "more", "custom": ["more"]}),
    (186.01, "keywords", ["basement"], ["basement"], "repeat: the place only", "TL", "SIGN", {"n": 3, "stairs": "basement", "custom": ["basement"]}),
    (188.73, "keywords", ["lock", "cellar", "door"], ["lock", "cellar", "door"], "the last lock, held long", "TL", "SIGN", {"n": 3, "lock": "door", "word_colors": {"lock": ["#FFE3F2", "#E0007A"]}}),
    (197.65, "line", None, ["baby"], "the call before the last hook", "R", "BASE", {}),
    (199.24, "keywords", ["Talk", "dirty", "to", "me,"], ["dirty"], "the last hook, both panels (yeah = filler)", "both", "HOOK", {"n": 3, "neon": "dirty", "custom": ["dirty"]}),
]
EXTRA = []   # lines found in the audio but missing from the lyrics file (filled after the Whisper check)


def inside(a, b, win):
    return any(a >= w0 and b <= w1 for w0, w1 in win)


def main():
    picks, rows = [], []
    for (t, show, words, key, why, room, block, cfg) in P + EXTRA:
        l = line_at(t)
        e = {"t": round(l["start"], 2), "text": l["text"], "show": show, "words": words if words is not None else [w["w"] for w in l["words"]],
             "key": key, "why": why}
        if room in ("L", "R", "both"):
            e["panel"] = room
        e["room"] = "panel" if room in ("L", "R", "both") else "pic"
        if room not in ("L", "R", "both"):
            e["corners"] = [room]
        picks.append(e)
        if show == "none":
            continue
        last = l["words"][-1]
        c = dict(cfg)
        if room in ("L", "R", "both"):
            c["pic_alt"] = "TL"
        else:
            c["panel_alt"] = "L" if len(rows) % 2 == 0 else "R"
        if block in ("HOOK",) and room not in ("L", "R", "both"):
            c.setdefault("feat_px", 100)
        rows.append({"t": round(l["start"], 2), "words": words or "ALL", "keys": key, "hero": key, "room": room, "block": block,
                     "cfg": c, "_end": last.get("end", last["start"] + 0.4), "_first": l["words"][0]["start"]})
    # exit: 0.27 s after the last sung word, never into the next line's entrance
    for i, r in enumerate(rows):
        ex = r["_end"] + 0.27
        if i + 1 < len(rows):
            ex = min(ex, rows[i + 1]["_first"] - 0.04)
        r["exit"] = round(max(ex, r["_first"] + 0.6), 2)
    for r in rows:
        r.pop("_end"); r.pop("_first")
    tab = {"title": "Talk Dirty To Me", "fx": "lyric_fx_07", "spec_source": "kinetic-typography spec metadata/specs/07.md, 2026-11-26",
           "palette": {"text": "#FFF6EA", "glow": "#86BC4D", "title": "#FF4FAE", "neon": "#FF3FA4", "tube": "#7DF6FF",
                       "lime": "#D8F59A", "amber": "#D39230"}, "rows": rows}
    os.makedirs(os.path.join(W, "metadata", "annot_tables"), exist_ok=True)
    os.makedirs(os.path.join(W, "metadata", "lyricist"), exist_ok=True)
    json.dump(tab, open(os.path.join(W, "metadata", "annot_tables", "07.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(picks, open(os.path.join(W, "metadata", "lyricist", "07.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(len(picks), "picks,", len(rows), "rows")


main()
