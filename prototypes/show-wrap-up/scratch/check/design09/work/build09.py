"""Build metadata/lyricist/09.json and metadata/lyric_annotations/09.json for Sweet Caroline at the venue.
Written directly (not through annot_tables + build_annot_table.py) because lyrics_fix/09.json holds two wrong lines
(inclined 83.74 / believe 85.28) that build_annot_table would pick for the row at 83.65 (|dt| < 0.15)."""
import json, os, unicodedata

R = r"$VIBECUT_SHOW_ROOT"
LY = json.load(open(os.path.join(R, "metadata", "lyrics", "09.json"), encoding="utf-8"))
LINES = [l for b in LY["blocks"] for l in b["lines"]]
PHONE1 = [(16.99, 36.38), (76.50, 93.65), (126.11, 144.91)]   # vertical phone clips (song time): panel tier
DISS = 0.5


def n(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn" and c.isalnum())


def line_at(t, text=None):
    cs = [l for l in LINES if abs(l["start"] - t) < 0.05 and (text is None or n(text) in n(l["text"]))]
    assert cs, (t, text)
    return cs[0]


Q = 0.4675                                     # a quarter note at 128-129 BPM (song map bar 1.87-1.90 s)
BAH = [[70.59, 71.06, 71.53], [81.82, 82.29, 82.76], [142.92, 143.39, 143.86], [154.23, 154.70, 155.17],
       [179.05, 179.51, 179.96], [190.19, 190.67, 191.14], [201.43, 201.90, 202.36], [212.67, 213.14, 213.61]]
GOOD = [[76.68, 77.61, 78.55], [149.05, 150.00, 150.94], [185.01, 185.93, 186.86], [206.62, 207.51, 208.44]]


def bah(i, scale, finale=False):
    h = BAH[i]
    d = {"word": "BAH", "hits": h, "on": round(h[0] - 2 * Q, 2), "off": round(h[-1] + 1.5 * Q, 2), "scale": scale,
         "side": "R", "corner": "TR"}
    if finale:
        d["finale"] = True
        d["off"] = round(h[-1] + 2.5 * Q, 2)
    return d


def good(i, scale):
    h = [round(x - 0.2, 2) for x in GOOD[i]]     # the board lights on "so"; the shout peaks on "good"
    return {"word": "SO GOOD!", "hits": h, "on": round(h[0] - 0.6, 2), "off": round(GOOD[i][-1] + 1.5 * Q, 2),
            "scale": scale, "side": "R", "corner": "TR"}


# (t, show-words-idx or None, keys, pic_idx or None, why, extra cfg)
# show: whole line unless pinned single word. keys are feature words (norm). pic_idx = corner words (<= 3 for long).
ROWS = [
    (19.11, None, ["began"], None, "where it all started: the hero is the beginning", {}),
    (23.00, None, ["know", "when"], [1, 4, 5], "can't know when: negation kept; 'begin' echoes 'began'", {}),
    (26.82, None, ["know"], None, "the answer to the doubt before", {}),
    (28.65, None, ["strong"], None, "the feeling growing", {}),
    (34.46, None, ["spring"], None, "the season it began", {}),
    (38.39, None, ["summer"], [1, 2, 4], "spring became summer: the love ripening", {}),
    (42.15, None, ["believed"], None, "disbelief at luck", {}),
    (43.74, None, ["along"], None, "she came: the question that ends the verse", {}),
    ("HANDS", None, ["hands"], None, "the held word that opens the touch build (crowd raises hands)", {"lift": "hands"}),
    (53.08, None, ["hands"], None, "touch begins", {}),
    (57.15, None, ["out"], None, "reaching out", {"reach": "out", "custom": ["out"]}),
    (60.60, None, ["me"], None, "touch reaches me", {}),
    (63.05, None, ["you"], None, "touch reaches you: the toast", {}),
    (67.70, None, ["sweet", "caroline"], None, "the title hook; the room answers BAH BAH BAH", {}),
    (72.43, None, ["good"], None, "the hook line the whole bar sings; answered SO GOOD x3", {}),
    (79.04, None, ["inclined"], None, "the doubt sets up; answered BAH x3", {}),
    (83.65, None, ["never", "would"], [1, 3, 4], "the doubt: they never would (negation kept)", {}),
    (89.22, None, ["now", "i"], None, "the turn to now (the line runs on into the next)", {}),
    (91.30, None, ["night"], None, "the night image", {}),
    (95.17, None, ["lonely"], [2, 3, 5], "don't seem lonely: negation kept", {}),
    (98.95, None, ["fill", "it", "up"], None, "they fill the night", {}),
    (100.37, None, ["only", "two"], None, "just the two of them", {}),
    (106.59, None, ["hurt"], None, "the hurt", {}),
    (110.26, None, ["hurtin", "shoulders"], [0, 1, 4], "hurt runs off: the image (rain off shoulders)", {}),
    (114.16, None, ["hurt"], None, "the rhetorical question", {}),
    (116.13, None, ["holdin", "you"], None, "the answer: holding you", {}),
    ("WARM", None, ["warm"], None, "the held word that opens touch build 2", {"lift": "warm"}),
    (125.26, None, ["warm"], None, "touch, warmer", {}),
    (129.45, None, ["out"], None, "reaching out", {"reach": "out", "custom": ["out"]}),
    (132.87, None, ["me"], None, "touch reaches me", {}),
    (135.32, None, ["you"], None, "touch reaches you: the toast", {}),
    (140.04, None, ["sweet", "caroline"], None, "title hook 2", {}),
    (144.81, None, ["good"], None, "hook line 2", {}),
    (151.83, None, ["inclined"], None, "doubt 2", {}),
    (156.05, None, ["never", "would"], [1, 3, 4], "doubt 2 (negation kept)", {}),
    (159.94, None, ["no"], None, "the cry before the break", {}),
    (176.20, None, ["sweet", "caroline"], None, "title hook 3 after the break", {}),
    (180.89, None, ["good"], None, "hook line 3", {}),
    (187.51, None, ["sweet", "caroline"], None, "title hook 4", {}),
    (192.17, None, ["never", "could"], [1, 3, 4], "THE TURN: would becomes could", {"word_colors": {"could": ["#C9F24B", "#3E8E1E"]}}),
    (198.56, None, ["sweet", "caroline"], None, "title hook 5", {}),
    (201.74, None, ["good"], None, "hook line 4 (first word re-timed)", {}),
    (209.76, None, ["sweet", "caroline"], None, "title hook 6, the last", {}),
    (214.87, None, ["never", "could"], [1, 3, 4], "THE TURN, final: the night is won", {"word_colors": {"could": ["#C9F24B", "#3E8E1E"]}}),
]
# word re-timing where the alignment is wrong (spec: retime). Index into the line's words.
RETIME = {72.43: [[5, 75.02]],                  # chorus 1 "good": the lyrics file put it on the crowd's first shout
          201.74: [[0, 203.19], [1, 203.43], [2, 204.17], [3, 204.85], [4, 205.31], [5, 205.93]]}  # chorus 5 line
# pinned held words: lyric line, word, sung time (vocal-stem interval + the pre-chorus-2 offset)
PINS = {"HANDS": (53.08, "hands", 48.62), "WARM": (125.26, "warm", 120.75)}
TITLE_N = {67.70: 0, 140.04: 1, 176.20: 2, 187.51: 3, 198.56: 4, 209.76: 5}
CROWD = {67.70: [bah(0, 1.0)], 72.43: [good(0, 1.0)], 79.04: [bah(1, 1.0)],
         140.04: [bah(2, 1.08)], 144.81: [good(1, 1.08)], 151.83: [bah(3, 1.08)],
         176.20: [bah(4, 1.14)], 180.89: [good(2, 1.14)], 187.51: [bah(5, 1.2)],
         198.56: [bah(6, 1.25)], 201.74: [good(3, 1.25)], 209.76: [bah(7, 1.3, finale=True)]}
CHEERS = {60.60: {"me": 61.21, "go": 63.05, "you": 63.82, "off": 66.85},
          132.87: {"me": 133.47, "go": 135.32, "you": 136.29, "off": 139.35, "warm": True}}
CONFETTI = {192.17: {"t": 194.68, "dur": 3.0, "n": 60, "both": True},
            214.87: {"t": 217.25, "dur": 4.6, "n": 110, "both": True}}

out_ann, out_lyr = [], []
last_on_side = {"L": -1e9, "R": -1e9}           # when each side becomes free (text + dissolve, boards, glasses)
rows = []
for t, _, keys, pic_idx, why, extra in ROWS:
    if t in PINS:
        lt, word, at = PINS[t]
        l = line_at(lt)
        wi = next(i for i, w in enumerate(l["words"]) if n(w["w"]) == word)
        w = l["words"][wi]
        shift = at - w["start"]
        words = [[w["w"], w["start"] + shift, w["end"] + shift]]
        text, start = word.capitalize(), at
        pinned = {"at": round(l["start"] + shift, 2), "src_t": l["start"], "word": w["w"]}
        hold_end = {"HANDS": 51.1, "WARM": 123.4}[t]
        words[0][2] = hold_end
    else:
        l = line_at(t)
        words = [[w["w"], w["start"], w.get("end", w["start"] + 0.4)] for w in l["words"]]
        for i, tv in RETIME.get(t, []):
            dur = words[i][2] - words[i][1]
            words[i][1] = tv
            words[i][2] = tv + min(dur, 0.6) if i == len(words) - 1 else None
        for i in range(len(words)):
            if words[i][2] is None:
                words[i][2] = words[i + 1][1] - 0.02
        text, start, pinned = l["text"], words[0][1], None
    last_end = words[-1][2]
    rows.append(dict(t=t, l=l, words=words, keys=keys, pic_idx=pic_idx, why=why, extra=extra, text=text, start=start,
                     pinned=pinned, last_end=last_end))

for i, r in enumerate(rows):
    nxt = rows[i + 1]["start"] if i + 1 < len(rows) else 1e9
    tx = r["last_end"] + 0.27
    side = "L"
    # the sung line must be gone (dissolve included) before the next sung line arrives on the same side
    if r["t"] in CROWD:                         # the call fades as the room's answer lights
        tx = min(tx, CROWD[r["t"]][0]["hits"][0] + 0.3)
    if tx + DISS > nxt - 0.02:
        cap = nxt - 0.02 - DISS
        if cap - r["words"][-1][1] >= 0.45:
            tx = cap
        else:
            side = "R"
    if r["start"] < last_on_side[side]:
        side = "R" if side == "L" else "L"
    r["side"], r["tx"] = side, round(tx, 2)
    last_on_side[side] = tx + DISS
    for cr in CROWD.get(r["t"], []):
        last_on_side[cr["side"]] = max(last_on_side[cr["side"]], cr["off"] + 0.35)
    if r["t"] in CHEERS:
        last_on_side["R"] = max(last_on_side["R"], CHEERS[r["t"]]["off"] + 0.55)

for r in rows:
    t, l, keys, side = r["t"], r["l"], r["keys"], r["side"]
    corner = "TL" if side == "L" else "TR"
    cfg = {"block": "BASE", "keys": keys, "hero": keys[-1:], "soft": True, "side": side, "text_exit": r["tx"]}
    cfg.update({k: v for k, v in r["extra"].items()})
    nwords = [n(w[0]) for w in r["words"]]
    if r["t"] in TITLE_N:
        k = TITLE_N[r["t"]]
        cfg.update(jersey=True, custom=["sweet", "caroline"], jersey_scale=[1.0, 1.08, 1.14, 1.2, 1.25, 1.3][k])
    if cfg.get("lift"):
        cfg.update(custom=[n(cfg["lift"])], cap=True, pic_feat_px=124)
    if cfg.get("reach"):
        cfg["custom"] = [n(cfg["reach"])]
    if "hurtin" in nwords:
        runs = next(w for w in r["words"] if n(w[0]) == "runs")
        cfg.update(runoff={"word": "hurtin", "at": round(runs[1], 2)}, custom=["hurtin"])
    if r["pic_idx"]:
        cfg["pic_idx"] = r["pic_idx"]
    if t in RETIME:
        cfg["retime"] = RETIME[t]
    # rows in the layout: runs of feature / lead words
    pw = [nwords[i] for i in (r["pic_idx"] or range(len(nwords)))]
    runs_n = 1 + sum(1 for a, b in zip(pw, pw[1:]) if (a in keys) != (b in keys))
    if corner == "TR":
        cfg.update(pic_lead_px=46, pic_feat_px=66)
    elif runs_n >= 3:
        cfg.update(pic_feat_px=76)
    inside = any(a <= r["start"] and r["tx"] <= b for a, b in PHONE1)
    if inside:
        cfg.update(panel=side, pic_alt=corner)
    else:
        cfg.update(pic="09" + corner, screen=True)
    ends = [r["tx"] + DISS + 0.05]
    if t in CROWD:
        cfg["crowd"] = CROWD[t]
        ends += [c["off"] + 0.35 for c in CROWD[t]]
    if t in CHEERS:
        cfg["cheers"] = dict(CHEERS[t], side="R", corner="TRg")
        ends.append(CHEERS[t]["off"] + 0.55)
    if t in CONFETTI:
        cfg["confetti"] = dict(CONFETTI[t], side=side, corner=corner)
        ends.append(CONFETTI[t]["t"] + CONFETTI[t]["dur"] + 0.1)
    a = {"t": round(r["start"], 2), "text": r["text"] if not r["pinned"] else r["pinned"]["word"],
         "show": "line" if not r["pinned"] else "keywords", "key": keys[-1:], "cfg": cfg, "exit": round(max(ends), 2)}
    if r["pinned"]:
        a["words"] = [r["pinned"]["word"]]
        a["at"] = r["pinned"]["at"]
        a["t"] = round(r["pinned"]["src_t"] - 2.5, 2)       # events() looks for the source line within 3 s
    if side in ("L", "R") and inside:
        a["panel"] = side
    out_ann.append(a)
    # lyricist entry
    shown = [r["words"][i][0] for i in (r["pic_idx"] or [])]
    e = {"t": round(r["start"], 2), "text": l["text"] if not r["pinned"] else r["pinned"]["word"],
         "show": "line" if not r["pinned"] else "keywords",
         "words": [w[0] for w in r["words"]] if not r["pinned"] else [r["pinned"]["word"]],
         "key": [w[0] for w in r["words"] if n(w[0]) in keys][-2:] or keys, "why": r["why"],
         "panel": side, "room": "panel" if inside else "pic", "corners": [corner]}
    if shown:
        e["corner_words"] = shown
    if r["pinned"]:
        e["at"] = round(r["start"], 2)
        e["why"] += " (no validated time: pinned to the vocal-stem interval)"
    if t in RETIME:
        e["retimed"] = RETIME[t]
    out_lyr.append(e)
    for cr in CROWD.get(t, []):
        out_lyr.append({"t": cr["hits"][0], "text": "(crowd) " + " ".join([cr["word"]] * 3 if cr["word"] == "BAH" else [cr["word"]] * 3),
                        "show": "crowd", "words": [cr["word"]] * 3, "key": [cr["word"]],
                        "why": "the room's answer: the song's signature communal shout (not in the lyrics file; hits found in the vocal stem on the beat grid)",
                        "answers": round(r["start"], 2), "hits": cr["hits"], "panel": cr["side"], "corners": [cr["corner"]]})

# silent lines of the lyrics file (not shown), so the gaps are visible
used = {round(r["l"]["start"], 2) for r in rows if not r["pinned"]}
for l in LINES:
    if round(l["start"], 2) not in used and l["text"] not in ("Hands", "Warm"):
        out_lyr.append({"t": l["start"], "text": l["text"], "show": "none", "words": [], "key": [], "why": "?"})
out_lyr.sort(key=lambda x: x["t"])

ann = {"song": "09", "title": "Sweet Caroline", "fx": "lyric_fx_09", "adaptive": True,
       "reading": open(os.path.join(R, "metadata", "song_research", "09.md"), encoding="utf-8").read(),
       "spec_source": "kinetic-typography spec metadata/specs/09.md, 2026-11-26 (Game Night at the venue)",
       "palette": {"text": "#F4F6EE", "glow": "#1E6B4F", "title": "#C9F24B", "title_glow": "#3E8E1E",
                   "led": "#FFB21E", "led_glow": "#FF6A00", "rain": "#C8DCEE"},
       "lines": out_ann}
p = os.path.join(R, "metadata", "lyric_annotations", "09.json")
json.dump(ann, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
json.dump(out_lyr, open(os.path.join(R, "metadata", "lyricist", "09.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for a in out_ann:
    c = a["cfg"]
    print(f'{a["t"]:7.2f} {c["side"]} {"panel" if "pic" not in c else c["pic"]:6} tx={c["text_exit"]:7.2f} exit={a["exit"]:7.2f}',
          a["text"][:28], "|", ",".join(k for k in ("jersey", "crowd", "cheers", "confetti", "lift", "reach", "runoff", "retime") if c.get(k)))
