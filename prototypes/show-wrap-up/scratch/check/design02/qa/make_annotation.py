"""Writes metadata/lyric_annotations/02.json from the spec's per-line table (metadata/specs/02.md)."""
import json

L1 = lambda i, t, k="feat", **kw: dict(z="L", n=1, i=i, k=k, t=t, **kw)
L2 = lambda i, t, k="feat", **kw: dict(z="L", n=2, i=i, k=k, t=t, **kw)
L3 = lambda i, t, k="feat", **kw: dict(z="L", n=3, i=i, k=k, t=t, **kw)
R1 = lambda i, t, k="feat", **kw: dict(z="R", n=1, i=i, k=k, t=t, **kw)
R2 = lambda i, t, k="feat", **kw: dict(z="R", n=2, i=i, k=k, t=t, **kw)


def tk(s, **kw):
    return dict(s=s, **kw)


# (t, lyric text, id, block, rows, exit, words kept, extra cfg)
ROWS = [
    (19.57, "Well you're the real [...]", "COOKIE1", "SLAM", [L2(0, ["tough"], "lead"), L2(1, ["COOKIE"])], 21.65, ["tough", "cookie"], {}),
    (21.79, "With a long history", "HISTORY1", "SLAM", [L2(0, ["long"], "lead"), L2(1, [tk("HISTORY", fx="track", track=0.25)])], 24.18, ["long", "history"],
     {"track_to": 23.91, "track_max": 0.25}),
    (23.95, "Of breaking little hearts", "HEARTS1", "SLAM", [L2(0, ["breaking"], "lead"), L2(1, ["HEARTS"])], 25.73, ["breaking", "hearts"], {"heart_beats": 2}),
    (25.46, "Like the one in me", "ME1", "SLAM", [L2(0, ["in"], "lead"), L2(1, ["ME"])], 26.87, ["in", "me"], {}),
    (28.12, "That's okay", "OKAY1", "SLAM", [L2(0, ["That's"], "lead"), L2(1, [tk("OKAY", fx="shrug")])], 29.37, ["that's", "okay"], {"shrug": [28.90, -6]}),
    (29.10, "Let's see how you [...]", "DOIT", "SLAM", [L1(0, ["DO IT"])], 31.47, ["do", "it"], {}),
    (31.58, "Put up your dukes", "DUKES", "SLAM", [L2(0, ["Put", "up", "your"], "lead"), L2(1, [tk("DUKES", fx="jab")])], 33.31, ["put", "up", "your", "dukes"], {}),
    (33.08, "Let's get down to it", "DOWN1", "SLAM", [L2(0, ["get"], "lead"), L2(1, [tk("DOWN", fx="dip")])], 34.33, ["get", "down"], {}),
    (35.47, "Hit me with your best shot", "TITLE1", "THUD", [L3(0, ["HIT ME"], "title"), L3(1, ["your"], "lead"), L3(2, ["BEST", "SHOT"], "title")], 37.43, ["hit", "me", "your", "best", "shot"], {}),
    (38.34, "Why don't you hit [...]", "WHY1", "SLAM", [L1(0, ["WHY", "DON'T", "YOU"], px=96)], 39.37, ["why", "don't", "you"], {"kiss": 1}),
    (42.91, "Hit me with your best shot", "TITLE2", "THUD", [L2(0, ["BEST"], "title"), L2(1, ["SHOT"], "title")], 44.81, ["best", "shot"], {}),
    (45.79, "Fire away", "FIRE1", "THUD", [L2(0, ["FIRE"], "title"), L2(1, ["AWAY"], "title")], 47.04, ["fire", "away"], {"restrike": 46.77}),
    (50.23, "You come on with [...]", "COMEON", "SLAM", [L2(0, ["You"], "lead"), L2(1, [tk("COME ON", fx="quotes")])], 52.63, ["you", "come", "on"], {"quotes": 51.87}),
    (52.66, "You don't fight fair", "FAIR", "SLAM", [L2(0, ["DON'T FIGHT"]), L2(1, [tk("FAIR", fx="slash")])], 53.79, ["don't", "fight", "fair"], {"slash": 53.30}),
    (53.54, "But that's okay", "OKAY2", "SLAM", [L2(0, ["that's"], "lead"), L2(1, [tk("OKAY", fx="shrug")])], 55.79, ["that's", "okay"], {"shrug": [55.20, -9]}),
    (56.12, "See if I care", "CARE", "SLAM", [L2(0, ["SEE IF I"]), L2(1, [tk("CARE", fx="shrink")])], 57.70, ["see", "if", "i", "care"], {"shrink_to": 57.43}),
    (57.66, "Knock me down", "KNOCK", "SLAM", [L2(0, [tk("KNOCK", fx="fall"), tk("ME", fx="fall")]), L2(1, [tk("DOWN", fx="fall")])], 62.72, ["knock", "me", "down"], {"fall": 58.07, "nocap": True}),
    (59.23, "It's all in vain", "VAIN", "SLAM", [L1(0, [tk("in", k="lead"), tk("VAIN", fx="noover", px=72)])], 61.32, ["in", "vain"], {"valign": "top"}),
    (61.68, "I get right back", "BACK", "SLAM", [L3(0, [tk("BACK", fx="slamup"), tk("ON", ev="FEET")]),
                                                L3(1, [tk("MY", ev="FEET"), tk("FEET", ev="FEET", fx="slamup")], "lime", px=150),
                                                L3(2, [tk("again", ev="FEET")], "leadlime")], 65.84, ["back"], {"nocap": True}),
    (63.26, "On my feet again", "FEET", "SLAM", [], 65.84, ["on", "my", "feet", "again"], {"note": "drawn by BACK (one slam-up, BACK ON / MY FEET / again)"}),
    (65.66, "Hit me with your best shot", "TITLE3", "THUD", [L2(0, ["BEST"], "title"), L2(1, ["SHOT"], "title")], 67.54, ["best", "shot"], {}),
    (68.52, "Why don't you hit [...]", "WHY2", "SLAM", [L1(0, ["WHY", "DON'T", "YOU"])], 69.41, ["why", "don't", "you"], {"kiss": 2}),
    (73.08, "Hit me with your best shot", "TITLE4", "THUD", [L1(0, ["HIT ME"], "title")], 73.66, ["hit", "me"], {}),
    (75.89, "Fire away", "FIRE2", "THUD", [L2(0, ["FIRE"], "title"), L2(1, ["AWAY"], "title")], 77.10, ["fire", "away"], {"restrike": 76.88}),
    (110.12, "Well you're the real [...]", "COOKIE2", "SLAM", [L1(0, ["COOKIE"], px=150)], 112.35, ["cookie"], {}),
    (112.15, "With a long history", "HISTORY2", "SLAM", [L1(0, [tk("HISTORY", fx="track", track=0.30)])], 114.54, ["history"], {"track_to": 114.54, "track_max": 0.30}),
    (114.29, "Of breaking little hearts", "HEARTS2", "SLAM", [L1(0, ["HEARTS"])], 116.10, ["hearts"], {"heart_beats": 3}),
    (115.83, "Like the one in me", "ME2", "SLAM", [L1(0, ["ME"])], 116.94, ["me"], {}),
    (116.79, "Before I put another notch", "NOTCH", "SLAM", [L2(0, ["another"], "lead"), L2(1, ["NOTCH"])], 119.66, ["another", "notch"], {"notch": [118.97, 119.21]}),
    (119.73, "In my lipstick case", "LIPSTICK", "SLAM", [L3(0, ["In my"], "lead"), L3(1, [tk("LIPSTICK", fx="lipstick")], "lip"), L3(2, ["CASE"])], 121.90,
     ["in", "my", "lipstick", "case"], {"sweep": 120.11}),
    (121.71, "You better make sure", "SURE", "SLAM", [L2(0, ["better"], "lead"), L2(1, ["MAKE SURE"])], 123.43, ["better", "make", "sure"], {}),
    (123.22, "You put me in [...]", "PLACE", "SLAM", [L2(0, ["my"], "lead"), L2(1, ["PLACE"])], 125.97, ["my", "place"], {}),
    (125.72, "Hit me with your best shot", "TITLE5", "THUD", [L2(0, ["HIT ME"], "title"), L2(1, ["BEST", "SHOT"], "title")], 128.17,
     ["hit", "me", "best", "shot"], {"heavy": True}),
    (128.78, "C'mon, hit me with [...]", "CMON", "SLAM", [L2(0, [tk("C'MON", w="c'mon")]), L2(1, ["HIT ME"])], 130.17, ["c'mon,", "hit", "me"], {"kiss": 3}),
    (133.31, "Hit me with your best shot", "TITLE6", "THUD", [L2(0, ["BEST"], "title"), L2(1, ["SHOT"], "title")], 135.40, ["best", "shot"], {}),
    (136.11, "Fire away", "FIRE3", "THUD", [L2(0, ["FIRE"], "title", px=140), L2(1, ["AWAY"], "title", px=140)], 138.67, ["fire", "away"], {"restrike": 137.11, "crack": True}),
    (140.82, "Hit me with your best shot", "TITLE7", "THUD", [L2(0, ["BEST"], "title"), L2(1, ["SHOT"], "title")], 142.87, ["best", "shot"], {}),
    (143.87, "Why don't you hit [...]", "WHY3", "SLAM", [L1(0, ["WHY", "DON'T", "YOU"])], 144.85, ["why", "don't", "you"], {"kiss": 4}),
    (148.39, "Hit me with your best shot", "TITLE8", "THUD", [L1(0, ["HIT ME"], "title", px=160)], 149.39, ["hit", "me"], {}),
    (151.24, "Fire away", "FIN", "SLAM", [L2(0, ["FIRE"], "fin"), L2(1, ["AWAY"], "fin")], 152.5, ["fire", "away"], {"dart": "explosion", "explosion": True}),
]

lines = [{
    "t": 19.57, "text": "Well you're the real [...]", "show": "line", "at": 5.39, "key": [], "final": True,
    "cfg": {"board": True, "id": "BOARD", "block": "BOARD"}, "exit": 180.0,
    "note": "the dartboard itself, 5.39-180.0 (keeps the render drawing every frame); its words are not drawn"}]
for t, text, iid, blk, rows, ex, words, extra in ROWS:
    cfg = {"id": iid, "block": blk, "rows": rows}
    cfg.update(extra)
    lines.append({"t": t, "text": text, "show": "keywords", "key": [], "words": words, "cfg": cfg, "exit": ex})

ann = {
    "song": "02", "title": "Hit Me With Your Best Shot", "fx": "lyric_fx_02", "adaptive": False,
    "spec_source": "kinetic-typography spec metadata/specs/02.md, 2026-11-26 (The Oche at the venue)",
    "palette": {"red": "#E8202E", "lime": "#86BC4D", "hot_show": "#C9F24B", "led": "#FF5A5A", "lipstick": "#D61228",
                "white": "#F7F7F2", "ink": "#0A0A0A"},
    "notes": ("Times are the CURRENT alignment (metadata/lyrics/02.json, matched by text), incl. the 3 repeat_added "
              "closing lines 169.6 / 171.99 / 178.92. Rows: z zone, n rows in the zone, i row index, k kind (lead, "
              "leadlime, feat, title, fin, lime, lip), t tokens (lowercase = lead words, CAPS = features). Kisses sit "
              "on song-map bars (K1 B(18,0), K2 B(34,0), K3 B(66,0), K4 B(76,0)); the fire-away RESTRIKEs on "
              "B(22,0), B(38,0), B(70,0) (the crack on B(70,0)); the one dart (DART-X) is word-timed on FIN's "
              "'Fire'. Wind-up freeze from 174.0 (drums out), "
              "not 170.94. 2026-11-26 re-time (corrected lyrics): 4 fire aways (45.79, 75.89, 136.11, 151.24); FIRE3 cracks the heart, the one dart on 151.24 explodes it; K4 on 143.87; the closing-repeat lines are gone (outro 152-177 is aftermath). Re-layout 2026-11-26: all text in zone L (left of the board), the kisses pressed on the board's lower rim; checked against the people boxes (people_out occluders) on every GoPro1 frame."
              " Revision 2026-11-27 (specs/02-revision-1127.md): darts D1-D4 and Phone3's climax shine removed; DART-X, BLOOM, RESTRIKE."),
    "lines": lines,
}
json.dump(ann, open(r"$VIBECUT_SHOW_ROOT\metadata\lyric_annotations\02.json", "w", encoding="utf-8"), indent=1,
          ensure_ascii=False)
print(len(lines))
