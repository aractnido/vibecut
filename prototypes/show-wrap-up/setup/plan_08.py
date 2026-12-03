"""Director plan for song 08 Fallen Angel (draft): writes _derived/check/director/08-plan.json.
Rects are RAW media px (3840x2160). zoom = 1440 / rect height. Roles only (guitar, keys, drums, bass)."""
import json, statistics, sys
R = r"$VIBECUT_SHOW_ROOT"
D = json.load(open(R + r"\metadata\dynamics\08.json"))
BARS, INT = D["bars"], D["bar_intensity"]
FPS = 30000 / 1001
OFF = {"GoPro1": 0.0, "GoPro2": -0.851}          # file t = song t - offset
SRC = {"GoPro1": "_derived/media/GoPro1/08-Fallen Angel.mp4", "GoPro2": "_derived/media/GoPro2/08-Fallen Angel.mp4"}
G2_END = 248.17
W, H = 3840, 2160


def rect(cx, y0, h, ar):
    """rect of height h, aspect ar (w/h), centred on cx, top at y0, clamped to the frame."""
    w = round(h * ar)
    x0 = round(cx - w / 2)
    x0 = max(0, min(W - w, x0)); y0 = max(0, min(H - h, y0))
    return [x0, y0, x0 + w, y0 + h]


A169, AV = 16 / 9, 9 / 16
PAR = {2: 1280 / 1440, 3: (2560 / 3) / 1440, 4: 640 / 1440}

# ---- framing library (verified on frames, see why fields) ----
# GoPro1: side of stage, fisheye. guitar mic ~x2010, keys behind ~2160, drums ~2840, bass ~3110 (right edge near camera)
G1 = {
    "wide": [1200, 640, 3760, 2080],                    # 1.0x whole band + BAND sign
    "wide115": [1420, 780, 3646, 2032],                 # 1.15x
    "wide13": [1560, 900, 3530, 2008],                  # 1.30x
    "gtr_v": rect(2010, 1120, 935, AV),                 # guitar portrait at his mic 1.54x
    "bass_v": rect(3110, 960, 1200, AV),                # bass portrait 1.2x (keep him whole-ish)
    "drums_v": rect(2840, 1060, 935, AV),               # drums portrait 1.54x
    "gtr169": rect(2150, 1090, 935, A169),              # guitar (+keys, drums) 1.54x
    "gb169": rect(2560, 1080, 935, A169),               # the two voices, guitar + bass 1.54x
    "bd169": rect(2990, 1000, 935, A169),               # bass + drums 1.54x
}
G2 = {
    "wide": [1200, 660, 2720, 1515],                    # 1.68x band + BAND sign, crowd heads low
    "wide2": [1260, 700, 2540, 1420],                   # 2.0x
    "keys169": rect(1530, 900, 456, A169),              # keys + drums 3.16x
    "keys28": rect(1560, 870, 514, A169),               # keys + drums 2.8x
    "bass169": rect(2140, 900, 480, A169),              # bass (+guitar when centre) 3.0x
    "drums169": rect(1760, 900, 456, A169),             # drums (+guitar) 3.16x
    "bass_v": rect(2205, 960, 456, AV),                 # bass portrait 3.16x
    "keys_v": rect(1255, 980, 456, AV),
    "drums_v": rect(1760, 990, 456, AV),
}


def g2_gtr_v(cx):
    return rect(cx, 960, 456, AV)


def g2_gtr169(cx, h=456):
    return rect(cx, 900 + (456 - h) // 2, h, A169)


def pan(n, items):
    out = []
    for cam, role, cx, y0, h in items:
        out.append({"camera": cam, "role": role, "rect": rect(cx, y0, h, PAR[n])})
    return out


def bar(t):
    return min(range(len(BARS)), key=lambda i: abs(BARS[i] - t))


# (start, end, camera, subject, aspect, r0, r1, panels, cut_on, section, why, extra)
S = []
def add(t0, t1, cam, subj, aspect, r0, r1=None, panels=None, cut_on="", section="", why="", **kw):
    S.append(dict(start=t0, end=t1, camera=cam, subject=subj, aspect=aspect, rect_start_px=r0,
                  rect_end_px=r1 or r0, panels=panels, cut_on=cut_on, section=section, why=why, **kw))

B = BARS
# ---------------- INTRO: guitar riff alone, then the band ----------------
add(0.0, 3.58, "GoPro2", "band", "16:9", [760, 430, 3320, 1870], [1100, 600, 2900, 1613], cut_on="song start",
    section="intro (count-in)", why="Count-in: mix hits 1.92/3.15 and the first guitar stab 2.05 ride a servo push from the room into the stage (1.0->1.42x, 0.10 log/s). Cut ON the biggest guitar transient 3.58 (+19.1 dB).")
add(3.58, 7.75, "GoPro1", "guitar", "9:16", rect(2250, 1060, 935, AV), cut_on="guitar transient 3.58 (+19.1 dB)",
    section="intro (riff alone)", why="The riff is the guitar alone (drums -30 dB, bass -57 dB until 9.40): the guitarist owns the first frame, vertical portrait, roaming centre stage.")
add(7.75, 9.40, "GoPro2", "guitar", "16:9", g2_gtr169(1900, 514), cut_on="bar 3 downbeat 7.75",
    section="intro (riff alone)", why="Second angle of the riff (front, 2.8x), last bar before the band lands; crunch peaks bar 2-3 (-0.4 dB).")
add(9.40, 12.62, "GoPro1", "band", "16:9", G1["wide"], G1["wide115"], cut_on="bar 4 downbeat 9.40: drums + bass enter",
    section="intro (band in)", why="Drums (-10 dB) and bass (-26 dB) slam in at 9.40: hard cut to the whole band, slow servo push 1.0->1.15x.")
add(12.62, 14.23, "GoPro1", "drums", "9:16", G1["drums_v"], cut_on="bar 6 downbeat 12.62",
    section="intro (band in)", why="One-bar intro cuts start: the drummer who just came in (drum onsets 4->6/bar).")
add(14.23, 15.84, "GoPro2", "bass", "9:16", G2["bass_v"], cut_on="bar 7 downbeat 14.23",
    section="intro (band in)", why="One bar: the bassist face-on from the room (drums -11 dB accent bar).")
add(15.84, 17.46, "GoPro2", "keys", "16:9", G2["keys28"], cut_on="bar 8 downbeat 15.84",
    section="intro (band in)", why="One bar: keys + drums from the front (2.8x): the fourth member before the riff repeats.")
add(17.46, 19.09, "GoPro1", "guitar", "9:16", rect(2150, 1060, 935, AV), cut_on="bar 9 downbeat 17.46",
    section="intro (band in)", why="Back to the riff owner, side portrait.")
add(19.09, 20.71, "GoPro1", "bass", "9:16", G1["bass_v"], cut_on="bar 10 downbeat 19.09",
    section="intro (band in)", why="Bass portrait from the side; same camera but a different player and size (1.54x -> 1.2x).")
add(20.71, 22.34, "GoPro2", "drums", "16:9", G2["drums169"], cut_on="bar 11 downbeat 20.71 (intensity 0.87)",
    section="intro (band in)", why="Intensity jumps 0.78->0.87 at 20.71: drums + guitar front 3.16x.")
add(22.34, 25.58, "GoPro1+GoPro2", "guitar+bass", "panels", G1["gb169"], panels=pan(2, [("GoPro1", "guitar", 2150, 1080, 935), ("GoPro2", "bass", 2205, 960, 456)]),
    cut_on="bar 12 downbeat 22.34 (section B, intensity 0.87-0.93)", section="intro (riff 2)",
    why="Riff 2, the loudest bars of the intro (0.909-0.933): the two singers side by side, two angles (guitar side GoPro1 | bass front GoPro2).")
add(25.58, 28.82, "GoPro1", "band", "16:9", G1["wide115"], G1["wide13"], cut_on="bar 14 downbeat 25.58 (0.933 intro peak)",
    section="intro (riff 2)", why="Intro peak bar 25.58 (0.933, crunch -0.65 dB): band wide pushing 1.15->1.3x toward the guitar mic, landing on the verse.")
# ---------------- VERSE 1 (lead = guitar at his mic) ----------------
add(28.82, 35.27, "GoPro1", "guitar", "16:9", rect(2080, 1100, 935, A169), rect(2230, 1100, 935, A169), cut_on="bar 16 downbeat 28.82, voice 29.10",
    section="verse 1", why="Verse: slower (4 bars, 6.45 s). 'She stepped off the bus' (29.10): the singer at his mic with keys behind, slow drift right toward the drums.")
add(35.27, 41.73, "GoPro1", "guitar", "9:16", rect(2000, 1110, 935, AV), cut_on="bar 20 downbeat 35.27, voice 35.46",
    section="verse 1", why="'Just a small town girl... suitcase by her feet': singer portrait (format change from the 16:9 before). GoPro2 is blocked 36-45 s by a woman walking past its lens.")
add(41.73, 46.60, "GoPro1", "band", "16:9", G1["wide"], G1["wide115"], cut_on="bar 24 downbeat 41.73, voice 42.44",
    section="verse 1", why="'But somehow the lights didn't [...]': the whole stage and its lights, servo push 1.0->1.15x (size change >= 1.5x from the portrait).")
add(46.60, 49.85, "GoPro2", "guitar", "16:9", g2_gtr169(2000, 514), cut_on="bar 27 downbeat 46.60, voice 46.90",
    section="verse 1", why="'On her mama's TV screen': front angle on the singer (2.8x), GoPro2 clear again after 45 s.")
add(49.85, 54.71, "GoPro1", "drums", "9:16", G1["drums_v"], cut_on="bar 29 downbeat 49.85, voice 49.44",
    section="verse 1", why="'Work seemed harder, days seemed longer': drums portrait for the steady eighths (drum onsets 6-9/bar); the drummer rarely shines.")
# ---------------- PRE-CHORUS 1 ----------------
add(54.71, 57.95, "GoPro2", "band", "16:9", G2["wide"], G2["wide2"], cut_on="bar 32 downbeat 54.71, section C3",
    section="pre-chorus 1", why="'You know you gotta stick [...]' (56.06): the band under the BAND sign, push 1.68->2.0x.")
add(57.95, 61.19, "GoPro1", "bass", "9:16", G1["bass_v"], cut_on="bar 34 downbeat 57.95",
    section="pre-chorus 1", why="'When it all comes down': bassist portrait (he steps to his mic for the backing voices).")
add(61.19, 64.40, "GoPro2", "guitar", "16:9", g2_gtr169(2030), cut_on="bar 36 downbeat 61.19, voice 61.00",
    section="pre-chorus 1", why="''Cause sometimes you can't choose': the lead singer front, 3.16x.")
add(64.40, 67.62, "GoPro1", "drums", "9:16", G1["drums_v"], cut_on="bar 38 downbeat 64.40",
    section="pre-chorus 1", why="'Heads they win, tails you're gonna lose': the build into the chorus on the drummer (accents 1.1-1.4 dB in bars 38-40).")
add(67.62, 69.25, "GoPro2", "guitar", "9:16", g2_gtr_v(2050), cut_on="bar 40 downbeat 67.62 (high voice F#4 67.58)",
    section="pre-chorus 1", why="High held note 'lose' (F#4, 67.58-68.36) and the pickup 'Win' (68.74): singer face-on vertical for one bar.")
# ---------------- CHORUS 1 ----------------
add(69.25, 72.51, "GoPro1+GoPro2", "guitar+keys+bass", "panels", G1["gb169"], panels=pan(3, [("GoPro1", "guitar", 2010, 1120, 935), ("GoPro2", "keys", 1255, 980, 456), ("GoPro1", "bass", 3110, 1060, 935)]),
    cut_on="bar 41 downbeat 69.25: chorus ('big' 69.16), intensity 0.79->0.87", section="chorus 1",
    why="'Win big, mama's fallen angel': the three voices as three posters (guitar | keys | bass) on the chorus downbeat.")
add(72.51, 75.75, "GoPro2", "band", "16:9", G2["wide2"], cut_on="bar 43 downbeat 72.51",
    section="chorus 1", why="'Lose big, livin' out her lies': the band and the BAND sign, still (2.0x).")
add(75.75, 78.98, "GoPro1", "guitar+bass", "16:9", rect(2480, 1080, 935, A169), rect(2640, 1080, 935, A169), cut_on="bar 45 downbeat 75.75 (accent 1.8 dB)",
    section="chorus 1", why="Second 'Win big': both voices from the side, drift guitar -> bass.")
add(78.98, 80.60, "GoPro1", "drums", "9:16", G1["drums_v"], cut_on="bar 47 downbeat 78.98 (accent 1.7 dB)",
    section="chorus 1", why="One bar of drums at the chorus tail (accent 1.7 dB): size/subject change from the two-shot.")
add(80.60, 83.84, "GoPro2", "guitar", "16:9", g2_gtr169(2000, 456), g2_gtr169(2000, 560), cut_on="bar 48 downbeat 80.60, last 'lies' 80.86",
    section="chorus 1 tail", why="Turnaround riff after the chorus: lead guitar front, slow pull 3.16->2.57x.")
# ---------------- VERSE 2 ----------------
add(83.84, 88.70, "GoPro1", "guitar", "16:9", rect(2060, 1100, 935, A169), rect(2200, 1100, 935, A169), cut_on="bar 50 downbeat 83.84, voice 83.92",
    section="verse 2", why="'Now she found herself [...]' (83.92, the bass drops out 83.8-88.7): singer side 1.54x, slow drift.")
add(88.70, 93.58, "GoPro2", "band", "16:9", G2["wide"], G2["wide2"], cut_on="bar 53 downbeat 88.70 (crunch back, -2.6 dB)",
    section="verse 2", why="Guitars and bass back in at 88.70 (crunch -2.6, intensity 0.86->0.92): the band from the room, push 1.68->2.0x.")
add(93.58, 98.42, "GoPro1", "guitar", "9:16", rect(2000, 1110, 935, AV), cut_on="bar 56 downbeat 93.58, voice 93.94",
    section="verse 2", why="'And watched her family [...]': singer portrait (verse peak 0.931).")
add(98.42, 103.27, "GoPro2", "keys", "16:9", G2["keys28"], G2["keys169"], cut_on="bar 59 downbeat 98.42",
    section="verse 2", why="'A lost soul caught up [...]': keys + drums front, slow push 2.8->3.16x (keys sings backing).")
add(103.27, 108.13, "GoPro1", "guitar+bass", "16:9", G1["gb169"], cut_on="bar 62 downbeat 103.27, voice 104.94",
    section="verse 2", why="'Such a good actress [...]': both voices from the side, still.")
add(108.13, 111.37, "GoPro1", "drums", "9:16", G1["drums_v"], cut_on="bar 65 downbeat 108.13",
    section="verse 2", why="'Trading in memories for [...]': drums portrait (size change from the 16:9 two-shot).")
# ---------------- PRE-CHORUS 2 ----------------
add(111.37, 116.24, "GoPro2", "guitar", "16:9", g2_gtr169(1990, 514), g2_gtr169(1990, 456), cut_on="bar 67 downbeat 111.37, voice 111.30",
    section="pre-chorus 2", why="'Just a step away [...]': the singer front, servo push 2.8->3.16x over 3 bars.")
add(116.24, 119.49, "GoPro1", "band", "16:9", G1["wide"], cut_on="bar 70 downbeat 116.24 (dip 0.74-0.76)",
    section="pre-chorus 2", why="'Caught between Heaven and Hell' (117.10): the quietest bars since the intro (0.741-0.764): the still band wide breathes.")
add(119.49, 122.72, "GoPro1", "guitar", "9:16", rect(2000, 1110, 935, AV), cut_on="bar 72 downbeat 119.49, voice 120.04",
    section="pre-chorus 2", why="'Where's the girl I knew [...]': singer portrait, the question of the song.")
add(122.72, 124.33, "GoPro2", "drums", "16:9", G2["drums169"], cut_on="bar 74 downbeat 122.72",
    section="pre-chorus 2", why="One bar of drums into the chorus (pickup 'Win' 124.00).")
# ---------------- CHORUS 2 ----------------
add(124.33, 127.55, "GoPro1+GoPro2", "guitar+bass", "panels", G1["gb169"], panels=pan(2, [("GoPro2", "guitar", 1960, 900, 456), ("GoPro1", "bass", 3110, 1060, 935)]),
    cut_on="bar 75 downbeat 124.33 ('big' 124.32)", section="chorus 2",
    why="'Win big, mama's fallen angel': two voices, two angles (guitar front GoPro2 | bass side GoPro1).")
add(127.55, 130.77, "GoPro1", "band", "16:9", G1["wide115"], cut_on="bar 77 downbeat 127.55",
    section="chorus 2", why="'Lose big': the band, still.")
add(130.77, 134.00, "GoPro2", "keys", "16:9", G2["keys169"], cut_on="bar 79 downbeat 130.77 (accent 1.6 dB)",
    section="chorus 2", why="'Wants it all, mama's fallen angel': keys + drums front 3.16x.")
add(134.00, 137.25, "GoPro1", "bass+drums", "16:9", G1["bd169"], cut_on="bar 81 downbeat 134.00",
    section="chorus 2", why="'Lose it all, rolling the dice': bass and drums from the side.")
# ---------------- BRIDGE ----------------
add(137.25, 142.12, "GoPro2", "guitar", "16:9", g2_gtr169(1980, 560), g2_gtr169(1980, 456), cut_on="bar 83 downbeat 137.25, voice 136.78",
    section="bridge", why="'Too much, too soon, or just a little too late': the one sad line; the singer front, servo push 2.57->3.16x (3 bars).")
add(142.12, 145.36, "GoPro1", "guitar", "9:16", rect(1990, 1110, 935, AV), cut_on="bar 86 downbeat 142.12 (0.883)",
    section="bridge", why="''Cause when her ship came in': singer portrait.")
add(145.36, 150.23, "GoPro1", "band", "16:9", G1["wide13"], G1["wide"], cut_on="bar 88 downbeat 145.36, voice 145.92",
    section="bridge", why="'She wasn't there, it just wouldn't wait': slow pull 1.3->1.0x, the whole stage as the line lets go.")
add(150.23, 153.47, "GoPro2", "bass", "16:9", G2["bass169"], cut_on="bar 91 downbeat 150.23",
    section="bridge", why="Last vocal bar, the bass front (3.0x) before the solo.")
# ---------------- GUITAR SOLO (153.47-176.10): fast, building to 169.62 / 172.85 ----------------
add(153.47, 156.70, "GoPro1", "guitar", "9:16", rect(1880, 1080, 935, AV), cut_on="bar 93 downbeat 153.47: vocals out, solo",
    section="solo", why="Solo entry (vocals gone at 153.5, 'other' -1.8 dB): the soloist portrait.")
add(156.70, 158.31, "GoPro2", "guitar", "16:9", g2_gtr169(1500, 514), cut_on="bar 95 downbeat 156.70 (0.883)",
    section="solo", why="Front angle on the soloist (he plays stage-left by the keys in the solo), one bar.")
add(158.31, 159.93, "GoPro1", "drums", "9:16", G1["drums_v"], cut_on="bar 96 downbeat 158.31",
    section="solo", why="One bar: drums.")
add(159.93, 161.55, "GoPro2", "keys", "16:9", G2["keys169"], cut_on="bar 97 downbeat 159.93",
    section="solo", why="One bar: keys (and the soloist beside her).")
add(161.55, 163.17, "GoPro1", "bass", "9:16", G1["bass_v"], cut_on="bar 98 downbeat 161.55",
    section="solo", why="One bar: bass.")
add(163.17, 164.79, "GoPro1+GoPro2", "guitar", "panels", G1["gtr169"], panels=pan(2, [("GoPro1", "guitar", 1880, 1080, 935), ("GoPro2", "guitar", 1500, 920, 456)]),
    cut_on="bar 99 downbeat 163.17 (crunch -0.45 dB)", section="solo",
    why="Crunch peak of the solo (-0.45 dB): the soloist twice, side | front.")
add(164.79, 166.40, "GoPro1", "band", "16:9", G1["wide"], cut_on="bar 100 downbeat 164.79",
    section="solo", why="One bar wide to breathe between the tight cuts.")
add(166.40, 168.01, "GoPro2", "guitar", "9:16", g2_gtr_v(1500), cut_on="bar 101 downbeat 166.40 (accent 2.4 dB)",
    section="solo", why="Accent 2.4 dB: soloist face-on vertical.")
add(168.01, 169.62, "GoPro1", "drums", "9:16", rect(2840, 1150, 760, AV), cut_on="bar 102 downbeat 168.01",
    section="solo", why="Brief tight drums (1.9x, < 2 s, allowed for the drummer) into the peak bar.")
add(169.62, 171.22, "GoPro1+GoPro2", "guitar+drums+bass", "panels", G1["gtr169"], panels=pan(3, [("GoPro2", "guitar", 1500, 920, 456), ("GoPro1", "drums", 2840, 1060, 935), ("GoPro1", "bass", 3110, 1060, 935)]),
    cut_on="bar 103 downbeat 169.62 (0.954, solo peak)", section="solo",
    why="Peak bar of the solo (0.954): three posters (guitar front | drums | bass).")
add(171.22, 172.85, "GoPro1", "guitar", "9:16", rect(1880, 1080, 935, AV), cut_on="bar 104 downbeat 171.22",
    section="solo", why="Soloist portrait from the side.")
add(172.85, 174.47, "GoPro1+GoPro2", "band", "panels", G1["wide"], panels=pan(4, [("GoPro2", "guitar", 1500, 920, 456), ("GoPro2", "keys", 1255, 980, 456), ("GoPro1", "drums", 2840, 1060, 935), ("GoPro1", "bass", 3110, 1060, 935)]),
    cut_on="bar 105 downbeat 172.85 (0.935)", section="solo",
    why="Second peak (0.935, crunch -0.7): the full row of four posters, the first time in the song.")
add(174.47, 176.10, "GoPro2", "band", "16:9", G2["wide"], cut_on="bar 106 downbeat 174.47 (drum hit -7.2 dB)",
    section="solo", why="Drum hit 174.47: the band wide from the room, the solo's last bar.")
# ---------------- BREAKDOWN 176.10-189.09 (drums half out 177.7-181, bass out 181-189) ----------------
add(176.10, 182.60, "GoPro1", "band", "16:9", G1["wide"], G1["wide115"], cut_on="bar 107 downbeat 176.10: voices back, drums drop",
    section="breakdown", why="The floor drops: drums -23/-21 dB in 177.7-181.0, voices only over the guitar. One long shot (4 bars, 6.5 s), a slow servo push 1.0->1.15x (0.02 log/s): stillness against the solo.")
add(182.60, 189.09, "GoPro1", "guitar+bass", "16:9", G1["gb169"], rect(2560, 1150, 800, A169) if False else G1["gb169"], cut_on="bar 111 downbeat 182.60 (bass out until 189.09)",
    section="breakdown", why="Bass out (-53 dB) 181-189, the voices carry it: the two singers at their mics, held (size change 1.0 -> 1.54x from the wide).")
# ---------------- FINAL CHORUSES 189.09-229.55 ----------------
add(189.09, 192.32, "GoPro2", "band", "16:9", G2["wide"], cut_on="bar 115 downbeat 189.09: bass re-enters (-22.7 dB), chorus",
    section="final chorus 1", why="The bass slams back at 189.09 under 'Win big' (187.86): hard cut to the room, the band and the crowd on its feet.")
add(192.32, 195.55, "GoPro1", "guitar", "9:16", rect(2000, 1110, 935, AV), cut_on="bar 117 downbeat 192.32",
    section="final chorus 1", why="'Lose big': lead singer portrait.")
add(195.55, 198.78, "GoPro2", "bass", "9:16", G2["bass_v"], cut_on="bar 119 downbeat 195.55 (accent 1.3)",
    section="final chorus 1", why="Bass face-on vertical (vertical -> vertical on different cameras).")
add(198.78, 202.02, "GoPro1", "bass+drums", "16:9", G1["bd169"], cut_on="bar 121 downbeat 198.78",
    section="final chorus 1", why="Bass and drums from the side, still.")
add(202.02, 205.26, "GoPro1+GoPro2", "guitar+keys", "panels", G1["gtr169"], panels=pan(2, [("GoPro1", "guitar", 2010, 1080, 935), ("GoPro2", "keys", 1300, 920, 456)]),
    cut_on="bar 123 downbeat 202.02 (0.918, drums -8.8 dB)", section="final chorus 2",
    why="Chorus repeat 2: guitar side | keys front, the two voices on the left of the stage.")
add(205.26, 208.50, "GoPro1", "drums", "9:16", G1["drums_v"], cut_on="bar 125 downbeat 205.26 (0.943, accent 1.6)",
    section="final chorus 2", why="Loud bar 0.943: drums portrait.")
add(208.50, 211.74, "GoPro2", "guitar", "16:9", g2_gtr169(1700, 514), cut_on="bar 127 downbeat 208.50",
    section="final chorus 2", why="'Win big' again: the singer front 2.8x.")
add(211.74, 214.99, "GoPro1", "band", "16:9", G1["wide115"], G1["wide"], cut_on="bar 129 downbeat 211.74 (accent 2.0)",
    section="final chorus 3", why="Accent 2.0 dB: band wide, slow pull 1.15->1.0x.")
add(214.99, 218.24, "GoPro2", "keys", "16:9", G2["keys169"], cut_on="bar 131 downbeat 214.99 (0.95, drums -7.2)",
    section="final chorus 3", why="Keys + drums front 3.16x on a 0.95 bar.")
add(218.24, 221.48, "GoPro1", "bass", "9:16", G1["bass_v"], cut_on="bar 133 downbeat 218.24",
    section="final chorus 3", why="Bass portrait from the side.")
add(221.48, 224.71, "GoPro1+GoPro2", "guitar+keys+bass", "panels", G1["gb169"], panels=pan(3, [("GoPro1", "guitar", 2010, 1120, 935), ("GoPro2", "keys", 1255, 980, 456), ("GoPro2", "bass", 2205, 960, 456)]),
    cut_on="bar 135 downbeat 221.48 (0.94, accent 1.8)", section="final chorus 4",
    why="Last 'Win big' round (221.0): the three voices as posters again, now two from the front.")
add(224.71, 227.94, "GoPro2", "guitar", "16:9", g2_gtr169(1750, 456), cut_on="bar 137 downbeat 224.71",
    section="final chorus 4", why="Singer front 3.16x.")
add(227.94, 229.55, "GoPro1", "drums", "9:16", rect(2840, 1150, 760, AV), cut_on="bar 139 downbeat 227.94 (0.981)",
    section="final chorus 4", why="0.981 bar, drums brief tight (1.9x, 1.6 s).")
# ---------------- OUTRO TAG 229.55-242.49: climb to the 1.0 bar at 239.25 ----------------
add(229.55, 232.78, "GoPro1+GoPro2", "band", "panels", G1["wide"], panels=pan(4, [("GoPro1", "guitar", 2010, 1120, 935), ("GoPro2", "keys", 1255, 980, 456), ("GoPro1", "drums", 2840, 1060, 935), ("GoPro2", "bass", 2205, 960, 456)]),
    cut_on="bar 140 downbeat 229.55 (section A16)", section="outro tag",
    why="The tag starts: the full row of four, every member at once.")
add(232.78, 236.01, "GoPro2", "band", "16:9", G2["wide2"], G2["wide"], cut_on="bar 142 downbeat 232.78",
    section="outro tag", why="The room: band + crowd, slow pull 2.0->1.68x.")
add(236.01, 237.63, "GoPro1", "bass", "9:16", G1["bass_v"], cut_on="bar 144 downbeat 236.01",
    section="outro tag", why="Climax cuts tighten (1 bar each): bass.")
add(237.63, 239.25, "GoPro2", "guitar", "9:16", g2_gtr_v(1750), cut_on="bar 145 downbeat 237.63, voice 'too soon' 237.3",
    section="outro tag", why="'Too much, too soon': the singer face-on vertical.")
add(239.25, 240.87, "GoPro1", "drums", "9:16", G1["drums_v"], cut_on="bar 146 downbeat 239.25 (intensity 1.0, the song's peak)",
    section="outro tag", why="Peak bar of the song (1.0): drums.")
add(240.87, 242.49, "GoPro1", "guitar", "9:16", rect(2000, 1110, 935, AV), cut_on="bar 147 downbeat 240.87 (crunch +2.5 dB)",
    section="outro tag", why="'Just a little too late' + crunch +2.5 dB: the singer portrait on the last line.")
# ---------------- ENDING: drums out 242.49, final chord, fade before the talk ----------------
add(242.49, 250.20, "GoPro1", "band", "16:9", G1["wide"], cut_on="bar 148 downbeat 242.49: drums drop (-31 dB), bass out",
    section="ending", why="Collapse: drums -31 dB and bass gone at 242.49, the last held chord rings out (guitar off by 248.5). One cut to the still band wide and hold; fade 246.6-250.2 picture + audio, well before the talk at 255.5.", special=["fade_out"])

FADE = [246.6, 250.2]


def zoom(r):
    return round(1440 / (r[3] - r[1]), 2)


ROLES_IN = {  # who is visible, per framing (verified on frames)
}
shots = []
for i, s in enumerate(S):
    cam0 = s["camera"].split("+")[0]
    s2 = {"i": i, "start": round(s["start"], 3), "end": round(s["end"], 3), "dur": round(s["end"] - s["start"], 3),
          "start_frame": round(s["start"] * FPS), "end_frame": round(s["end"] * FPS)}
    s2.update(camera=s["camera"], source_file=SRC[cam0], file_t_start=round(s["start"] - OFF[cam0], 3),
              subject=s["subject"], framing=s["subject"].upper().replace("+", "_") + "_" + s["aspect"].replace(":", "x").upper(),
              aspect=s["aspect"], fill="blur" if s["aspect"] == "9:16" else None,
              rect_start_px=s["rect_start_px"], rect_end_px=s["rect_end_px"],
              zoom_start=zoom(s["rect_start_px"]), zoom_end=zoom(s["rect_end_px"]))
    pn = s["panels"]
    if pn:
        for p in pn:
            p["zoom"] = zoom(p["rect"]); p["source_file"] = SRC[p["camera"]]; p["file_t_start"] = round(s["start"] - OFF[p["camera"]], 3)
    s2["panels"] = pn
    z0, z1 = s2["zoom_start"], s2["zoom_end"]
    import math
    rate = abs(math.log(z1 / z0)) / s2["dur"] if not pn else 0.0
    move = "still"
    if pn is None and s["rect_start_px"] != s["rect_end_px"]:
        move = "servo push in" if z1 > z0 + 0.005 else ("servo pull out" if z1 < z0 - 0.005 else "drift")
    s2.update(move=move, rate_log_per_s=round(rate, 4), cut="plain (hard)", cut_on=s["cut_on"],
              special=s.get("special", []),
              needs=(["panels"] if pn else []) + (["vertical_9_16_fill"] if s["aspect"] == "9:16" else []) + (["fade_out"] if s.get("special") else []),
              thumb_t=round((s["start"] + s["end"]) / 2, 3), section=s["section"])
    bi = [k for k in range(len(BARS)) if s["start"] - 0.05 <= BARS[k] < s["end"] - 0.05] or [bar(s["start"])]
    s2["intensity"] = round(max(INT[k] for k in bi), 3)
    s2["why"] = s["why"]
    shots.append(s2)

# checks
errs = []
for a, b in zip(shots, shots[1:]):
    if abs(a["end"] - b["start"]) > 1e-6: errs.append(f"gap {a['i']}->{b['i']}")
for s in shots:
    cams = [p["camera"] for p in s["panels"]] if s["panels"] else [s["camera"]]
    for p in (s["panels"] or [{"camera": s["camera"], "rect": s["rect_start_px"]}, {"camera": s["camera"], "rect": s["rect_end_px"]}]):
        z = zoom(p["rect"]); lim = {"GoPro1": 1.54, "GoPro2": 3.16}[p["camera"]]
        r = p["rect"]
        if r[0] < 0 or r[1] < 0 or r[2] > W or r[3] > H: errs.append(f"{s['i']} rect out of frame {r}")
        if z > lim + 0.01 and not (s["dur"] < 2.0 and "drums" in s["subject"]): errs.append(f"{s['i']} zoom {z} > {lim}")
    if "GoPro2" in cams and s["end"] > G2_END: errs.append(f"{s['i']} GoPro2 past its end")
print("\n".join(errs) or "checks ok")

durs = [s["dur"] for s in shots]
sec = {r: 0.0 for r in ["guitar", "keys", "drums", "bass"]}
for s in shots:
    subj = s["subject"]
    roles = ["guitar", "keys", "drums", "bass"] if subj == "band" else subj.split("+")
    for r in roles:
        if r in sec: sec[r] += s["dur"]
plan = {"song": "08", "title": "Fallen Angel", "version": "v1 director draft 2026-11-29 (overnight)", "fps": round(FPS, 5),
        "n_shots": len(shots), "median_shot_s": round(statistics.median(durs), 2), "mean_shot_s": round(statistics.mean(durs), 2),
        "end": shots[-1]["end"], "fade_out": FADE,
        "sources": {"GoPro1": SRC["GoPro1"] + " (raw 3840x2160, 29.97): file t = song t, song 0-258.02, one file.",
                    "GoPro2": SRC["GoPro2"] + " (raw 3840x2160, 29.97): file t = song t + 0.851, song 0-248.17. Blocked 36-45 s (a woman walks past the lens); a standing woman in front of the keys' lower body all song (keys framed from the chest up); dancers on the right from ~150 s; foreground heads near the end (243+)."},
        "rect_format": "source pixels [x0,y0,x1,y1] in the RAW _derived/media files. zoom = 1440 / rect height. aspect 16:9 = 2560x1440 output; 9:16 = vertical slice centred, sides filled with the same frame blurred and darkened (fill 'blur'); panels = N vertical panels of (2560/N)x1440 with a 2 px dark gap, each rect of aspect (2560/N)/1440, shot rect ignored. Moves: rect_start -> rect_end, constant log zoom, smootherstep centre travel.",
        "zoom_limits": "GoPro1 <= 1.54x (bass portrait 1.2x to keep him whole), GoPro2 <= 3.16x; two brief (< 2 s) drum close-ups at 1.9x on GoPro1 (168.01, 227.94).",
        "grammar": "hard plain cuts only on bar downbeats (152 bpm, bar 1.62 s), vocal entries and hits; no dissolves, no freezes. Intensity is loud all song (0.74-1.0), so pace comes from the form: intro one-bar cuts after the band lands (9.40), verses 3-4 bars (4.9-6.5 s) on the singer, choruses 2 bars with posters, solo one-bar cuts building to the peaks 169.62/172.85, breakdown two long held shots, the bass re-entry 189.09 as the restart, the tag tightening to the 1.0 bar 239.25, one still wide for the collapse 242.49.",
        "lead_vocal": "guitar (centre mic) sings the verses; bass and keys join the pre-choruses and choruses (checked on GoPro1 frames 36-117 s).",
        "music_end": "drums out 242.49, crunch fades 247.3-248.5, guitar ring to ~250; talk ('you've got to sing it with us') starts 255.5. Fade 246.6-250.2.",
        "word_timing_source": "faster-whisper medium on the vocal stem (no _derived/overnight/whisper_08.json yet); the lyric file is off after 140 s.",
        "seconds_per_role_as_subject": {k: round(v, 1) for k, v in sec.items()},
        "roles_note": "subject 'band' counts for all four; panels and two-shots count for each role in them.",
        "text_room": "GoPro1 16:9 framings keep the lower third on the stage floor / monitors; GoPro2 16:9 lower third = stage front + crowd heads; verticals leave the blurred side bands.",
        "shots": shots}
json.dump(plan, open(R + r"\_derived\check\director\08-plan.json", "w"), indent=1)
print(len(shots), "shots, median", plan["median_shot_s"], "mean", plan["mean_shot_s"], sec)

# readable table
def mm(t): return f"{int(t//60)}:{t%60:05.2f}"
L=[f"# 08 Fallen Angel: director plan (2026-11-29, overnight draft)","",
f"{plan['n_shots']} shots, median {plan['median_shot_s']} s, mean {plan['mean_shot_s']} s, 0:00-{mm(plan['end'])}, fade {FADE[0]}-{FADE[1]} (music ends ~249-250, talk 255.5). Hard plain cuts only. Contact sheet: 08-contact.jpg (index = # below).","",
"Seconds as subject: "+", ".join(f"{k} {v}" for k,v in plan['seconds_per_role_as_subject'].items())+". Lead vocal = guitar; bass and keys sing the choruses.","",
"| # | Start | Len | Section | Int | Camera | Format | Subject | Zoom | Move | Cut on |","|---|---|---|---|---|---|---|---|---|---|---|"]
for s in shots:
    if s['panels']: z="/".join(str(x['zoom']) for x in s['panels']); fmt=f"panels x{len(s['panels'])}"; sub=" / ".join(x['role'] for x in s['panels'])
    else:
        z=f"{s['zoom_start']}x" if s['zoom_start']==s['zoom_end'] else f"{s['zoom_start']}-{s['zoom_end']}x"; fmt=s['aspect']; sub=s['subject']
    L.append(f"| {s['i']} | {mm(s['start'])} | {s['dur']:.2f} | {s['section']} | {s['intensity']:.2f} | {s['camera']} | {fmt} | {sub} | {z} | {s['move']} | {s['cut_on']} |")
L+=["",plan['grammar'],"","Gaps for the renderer: vertical_9_16_fill, panels (2-4, mixed cameras), fade_out; rects are RAW media px."]
open(R + "/_derived/check/director/08-plan.md", "w", encoding="utf-8").write(chr(10).join(L) + chr(10))
