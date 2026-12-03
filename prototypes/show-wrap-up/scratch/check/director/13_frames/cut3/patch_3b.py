"""One-off: turns the cut-3 builder files into cut 3b (band leader 12-03: more of the bass where he moves, not in the solos)."""
DD = "$VIBECUT_SHOW_ROOT/_derived/check/director"
p = DD + "/13_cut3_build.py"; s = open(p, encoding="utf-8").read()


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:90]); s = s.replace(a, b)


rep('    "N_BASS_43": (N, "4:3", r43(1790, 355, 1400), r43(1850, 400, 1280), "bass"),\n',
    '    "N_BASS_43": (N, "4:3", r43(1790, 355, 1400), r43(1850, 400, 1280), "bass"),\n'
    '    # cut 3b (band leader 12-03: more of the bass when he moves): 4:3 mediums that show his body, low / right, the right word box (x 1797-2447, y 490-642) above him\n'
    '    "N_BASS_BODY": (N, "4:3", r43(1860, 470, 1400), r43(1900, 490, 1320), "bass"),\n'
    '    "N_BASS_ARRIVE": (N, "4:3", r43(1880, 385, 1320), r43(1900, 400, 1280), "bass"),\n'
    '    "N_BASS_STEP": (N, "4:3", r43(1860, 470, 1400), r43(1850, 400, 1280), "bass"),\n'
    '    "N_BASS_END": (N, "4:3", r43(1880, 420, 1340), r43(1850, 400, 1400), "bass"),\n'
    '    "N_GB_INTRO": (N, "16:9", r169(1100, 420, 1800), r169(1130, 435, 1740), "guitar+bass"),\n'
    '    "N_GB_WORD": (N, "16:9", r169(1180, 380, 1980), r169(1220, 400, 1900), "guitar+bass"),\n'
    '    "N_GB_RIFF": (N, "16:9", r169(1180, 440, 1760), r169(1200, 450, 1720), "guitar+bass"),\n'
    '    "N_WIDE_S": (N, "16:9", r169(60, 130, 3200), r169(90, 150, 3120), "band"),               # the wide with room for the handheld move\n')
rep('"N_GB_TWO": "guitar bass drums", "N_GB_JAM": "guitar bass drums",',
    '"N_GB_TWO": "guitar bass drums", "N_GB_JAM": "guitar bass drums", "N_BASS_BODY": "bass", "N_BASS_ARRIVE": "bass", "N_BASS_STEP": "bass", "N_BASS_END": "bass",\n       "N_GB_INTRO": "guitar bass drums", "N_GB_WORD": "guitar bass", "N_GB_RIFF": "guitar bass drums",')
rep("v3 'normal edit, lights as the steady line' 2026-12-02", "v3b 'normal edit, lights as the steady line, more bass on his moves' 2026-12-03")
rep('BK = DD + "/13-plan.cut2.json"', 'BK = DD + "/13-plan.cut2.json"; BK3 = DD + "/13-plan.cut3a.json"')
rep('old = json.load(open(BK, encoding="utf-8"))', 'assert os.path.exists(BK3), "13-plan.cut3a.json (the first cut 3) must exist before cut 3b is written"\nold = json.load(open(BK, encoding="utf-8"))')
open(p, "w", encoding="utf-8").write(s)

p = DD + "/13_cut3_shots.py"; s = open(p, encoding="utf-8").read()


def line(prefix):
    i = s.index(prefix); j = s.index("\n", i); return s[i:j]


def swap(prefix, new):
    global s
    old = line(prefix); assert s.count(old) == 1; s = s.replace(old, new)


def drop(prefix):
    global s
    old = line(prefix); assert s.count(old + "\n") == 1; s = s.replace(old + "\n", "")


M = "band leader 12-03: more of the bass where he moves"
# intro
swap('shot(B(2), B(4), "N_GK_TWO"', 'shot(B(2), B(6), "N_BASS_BODY", "in", "riff", "Bar 2 (10.53): the drums and the guitar join and the bass starts to move (' + M + '; his movement on the front camera peaks 11-13 s, window 10-24): his body in a 4:3 medium on his preferred camera, the right half of the string above him as its bulbs wake; four bars.")')
swap('shot(B(4), B(6), "N_GUITAR_MED"', 'shot(B(6), B(8), "N_GB_INTRO", "in", "riff", "Bar 6 (17.79): the picture opens to the left: guitar and bass carry the riff together, the drummer between them (still inside his movement window 10-24).")')
drop('shot(B(6), B(8), "N_BASS_R_AWAY"')
# verse 1
swap('shot(f(58.23), f(61.01), "N_BASS_R_AWAY"', 'shot(f(58.23), f(61.01), "N_BASS_BODY", "in", "verse", "Beat 58.23: the echo (58.62) lights the right word and the bass moves right under it (movement window 56-62); 4:3 medium, his body in the frame; a short answer shot (2.8 s) before the build.")')
swap('shot(f(61.01), E(68.75), "N_GUITAR_43"', 'shot(f(61.01), E(68.75), "N_GB_WORD", "in", "verse", "Beat 61.01, just before the pre-chorus line (61.33) and the build (bar 30, int 0.62 -> 0.83, 14 drum onsets): the picture opens from the bass to the lead singer and the bass together; the right word of each line lights between them, over the bass.")')
# chorus 1
swap('shot(B(39), E(87.06), "N_WIDE_C"', 'shot(B(39), E(87.06), "N_BASS_ARRIVE", "in", "chorus", "Bar 39 (78.15), the breath before the chorus: the bass steps up to his mic (movement window 78-81) and sings the first chorus lines (79.48); 4:3 on his camera, him low right, the right word of each line above him.")')
swap('shot(E(87.06), E(94.47), "N_BASS_43"', 'shot(E(87.06), E(94.47), "N_WIDE_C", "in", "chorus", "Cut ON the entry 87.06: the full stage, three voices; the title line lights across both halves of the string (90.21-93.99). Slow push.")')
swap('shot(E(101.87), f(109.85), "N_WIDE_A"', 'shot(E(101.87), f(109.85), "N_BASS_43", "out", "chorus", "Cut ON the entry 101.87: the bass on the last two chorus lines, their right words above him; from 106 he starts to move (movement window 106-126), a slow pull as he leaves the mic into the drop.")')
# riff 2
swap('shot(B(58), B(61), "N_GB_TWO"', 'shot(B(58), B(62), "N_GB_RIFF", "in", "riff", "Bar 58 (113.51): the bass has walked over to the guitar (his longest movement window, 106-126): the two play the riff to each other, the drummer between them; four bars.")')
swap('shot(B(61), f(127.16), "N_KEYS_T43"', 'shot(B(62), f(127.16), "N_KEYS_T43", "in", "riff", "Bar 62 (120.80): the synth riff, the keys player and her hands, 4:3; held through the first line of verse 2 (125.01) to the gap after it.")')
# verse 2
swap('shot(B(71), f(141.70), "N_BASS_R"', 'shot(B(71), f(141.70), "N_GUITAR_MED", "in", "verse", "Bar 71 (137.15), in the 2.5 s gap: the guitar lick (135.34-138.97) and the lead singer on the next line (138.89).")')
swap('shot(f(141.70), E(151.65), "N_WIDE_B"', 'shot(f(141.70), E(151.65), "N_BASS_BODY", "in", "verse", "Beat 141.70, between lines: the bass moves (movement window 142-147, peak 144) while the long line is sung; its last word and the two echoes light on the right half of the string above him (142.65-151.16). 4:3 medium, his body in the frame, slow push.")')
drop('shot(E(169.44), E(176.92), "N_BASS_R"')
swap('shot(E(165.15), E(169.44), "N_GUITAR_MED"', 'shot(E(165.15), E(176.92), "N_BASS_STEP", "in", "verse", "Cut ON the entry 165.15: the bass moves back to his mic (movement window 162-169, peak 167) and sings the chorus from 169.44; one shot, a slow push from his whole body to him at the mic, the right word of each line above him (int 0.85-0.89).")')
# solo: the bass singles go back to the guitar
swap('shot(B(116), B(119), "N_BASS_R_AWAY"', 'shot(B(116), B(119), "N_WIDE_S", "in", "solo", "Cut ON the fill 219.45: the whole band on the other side, the soloist at the centre, the string dark over them (band leader 12-03: no bass singles in the solos; this was one).", sway=SW)')
swap('shot(B(130), B(132), "N_BASS_R_AWAY"', 'shot(B(130), B(132), "N_DG_43", "hold_b", "solo", "Bar 130 (244.85): the guitarist bent over the neck, the drummer right behind him, 4:3; the next cut punches in on the fill (band leader 12-03: no bass singles in the solos; this was one).", sway=SW)')
# chorus 3
swap('shot(E(260.56), B(143), "N_LEFT"', 'shot(E(260.56), B(143), "N_BASS_R", "in", "chorus", "Cut ON the entry 260.56: the bass sings the last chorus, low right on his camera, the right word of each line above him.")')
swap('shot(B(143), E(275.06), "N_BASS_43"', 'shot(B(143), E(275.06), "G1_43", "in", "chorus", "Bar 143 (268.36), in the 3.3 s gap (fill 270.16): the side camera: the words are still there, the left word of the next line lights over guitar, keys and the kit (271.49).")')
swap('shot(E(275.06), f(282.85), "G1_43"', 'shot(E(275.06), f(282.85), "N_BASS_43", "in", "chorus", "Cut ON the entry 275.06: the bass on the last two sung lines, 4:3, their right words above him; slow push to the end of the voice (281.96).")')
# the end
swap('shot(B(175), f(333.85), "N_WIDE_A"', 'shot(B(175), f(333.85), "N_BASS_END", "in", "end", "Bar 175 (326.52): the bass moving through the last bars (movement window 326-334), 4:3 medium with the right half of the blinking string above him (the one end shot off the full stage); to the last chord (the front camera ends at 334.24).")')
open(p, "w", encoding="utf-8").write(s)
print("patched")
