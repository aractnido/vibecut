"""One-off, cut 3b part 2 (coordinator's addendum 12-03): no framing on a sung line may cut a word. A word box is whole in the frame or out of it:
GoPro1 on sung lines gets the whole left word (right edge 2830: past the word, short of the right word that runs off the sensor); Nikon framings
stop left of the right word (x < 1797) or start left of it, and stay below / above the boxes."""
DD = "$VIBECUT_SHOW_ROOT/_derived/check/director"
p = DD + "/13_cut3_build.py"; s = open(p, encoding="utf-8").read()


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:90]); s = s.replace(a, b)


rep('"N_LEFT": (N, "16:9", [0, 150, 2100, 1331], [30, 170, 2040, 1301], "guitar+keys"),', '"N_LEFT": (N, "16:9", r169(0, 150, 1786), r169(10, 158, 1776), "guitar+keys"),          # right edge 1786: the whole left word, nothing of the right word (starts at 1797)')
rep('"N_LEFT_LONG": (N, "16:9", [0, 150, 2100, 1331], r169(40, 185, 1920), "guitar+keys"),', '"N_LEFT_LONG": (N, "16:9", r169(0, 144, 1786), r169(16, 162, 1770), "guitar+keys"),')
rep('"N_KEYS_T43": (N, "4:3", r43(0, 455, 1100), r43(0, 470, 1080), "keys"),', '"N_KEYS_T43": (N, "4:3", r43(0, 545, 1060), r43(0, 550, 1040), "keys"),')
rep('"N_BASS_R": (N, "16:9", r169(1760, 390, 1560), r169(1820, 430, 1440), "bass"),', '"N_BASS_R": (N, "16:9", r169(1760, 390, 1560), r169(1784, 412, 1490), "bass"),')
rep('"N_BASS_43": (N, "4:3", r43(1790, 355, 1400), r43(1850, 400, 1280), "bass"),', '"N_BASS_43": (N, "4:3", r43(1770, 340, 1420), r43(1784, 385, 1326), "bass"),')
rep('"N_BASS_BODY": (N, "4:3", r43(1860, 470, 1400), r43(1900, 490, 1320), "bass"),', '"N_BASS_BODY": (N, "4:3", r43(1776, 470, 1404), r43(1784, 480, 1346), "bass"),            # left edge <= 1784: the whole right word above him\n    "N_BASS_BODY_I": (N, "4:3", r43(1860, 470, 1400), r43(1900, 490, 1320), "bass"),          # the intro (no words): right of the guitarist, who stands further right there')
rep('"N_BASS_ARRIVE": (N, "4:3", r43(1880, 385, 1320), r43(1900, 400, 1280), "bass"),', '"N_BASS_ARRIVE": (N, "4:3", r43(1780, 380, 1332), r43(1784, 385, 1326), "bass"),')
rep('"N_BASS_STEP": (N, "4:3", r43(1860, 470, 1400), r43(1850, 400, 1280), "bass"),', '"N_BASS_STEP": (N, "4:3", r43(1776, 470, 1404), r43(1784, 385, 1326), "bass"),')
rep('"N_GB_WORD": (N, "16:9", r169(1180, 380, 1980), r169(1220, 400, 1900), "guitar+bass"),', '"N_GB_LOW": (N, "16:9", r169(1200, 648, 1920), r169(1240, 655, 1840), "guitar+bass"),      # below both word boxes (y > 642): no cut letters\n    "N_GUITAR_LOW": (N, "16:9", r169(840, 645, 1360), r169(860, 648, 1320), "guitar"),         # the singer close, below the word boxes')
rep('    "G1_43": (G1, "4:3",', '    "G1_WORD": (G1, "16:9", r169(1108, 346, 1722), r169(1168, 380, 1662), "guitar+keys"),      # sung lines: the WHOLE left word (x 1997-2567); right edge 2830 < the right word (2841, runs off the sensor); the bass chest-up at the right\n    "G1_43": (G1, "4:3",')
rep('"N_GB_INTRO": "guitar bass drums", "N_GB_WORD": "guitar bass", "N_GB_RIFF": "guitar bass drums",', '"N_GB_INTRO": "guitar bass drums", "N_GB_LOW": "guitar bass", "N_GB_RIFF": "guitar bass drums", "N_BASS_BODY_I": "bass", "N_GUITAR_LOW": "guitar", "G1_WORD": "guitar keys bass drums",')
# letters = a WHOLE word box; a sung shot may not hold part of one
rep('        if fr >= 0.6:\n            show.append(side)', '        if fr >= 0.985:\n            show.append(side)\n        elif fr > 0.02:\n            partial.append((i, s["name"], side, round(fr, 2)))')
rep('shots = []; shows = {}', 'shots = []; shows = {}; partial = []')
rep('print("CHECKS:", "all pass" if not bad else bad)', 'TLs = [(l["words"][0]["start"], l["words"][-1]["end"] + 1.2) for l in json.load(open(R + "/metadata/timing/13.json", encoding="utf-8"))["lines"] if l.get("words")]\nOKP = {("N_KEYS_43", "L")}   # the keys 4:3 ends at x 1264 (the guitarist stands at 1268): its lines carry short left words (5 and 4 letters, centred), which fit\nfor i, nm, side, fr in partial:\n    if any(a < shots[i]["end"] and b > shots[i]["start"] for a, b in TLs) and (nm, side) not in OKP:\n        bad.append(("a word box is cut by the frame on a sung line", i, nm, side, fr))\nprint("CHECKS:", "all pass" if not bad else bad)')
open(p, "w", encoding="utf-8").write(s)

p = DD + "/13_cut3_shots.py"; s = open(p, encoding="utf-8").read()


def line(prefix):
    i = s.index(prefix); j = s.index("\n", i); return s[i:j]


def swap(prefix, new):
    global s
    old = line(prefix); assert s.count(old) == 1; s = s.replace(old, new)


swap('shot(B(2), B(6), "N_BASS_BODY"', line('shot(B(2), B(6), "N_BASS_BODY"').replace('"N_BASS_BODY"', '"N_BASS_BODY_I"'))
swap('shot(B(22), f(51.44), "N_LEFT"', 'shot(B(22), f(51.44), "G1_WORD", "in", "verse", "THE WORDS ARE STILL THERE: bar 22 (46.88), the gap after the echo, straight from the opening wide: the side camera on a sung line (48.37-50.68) with the WHOLE left word over guitar, keys and the kit (right edge at 2830: past the word, short of the right word that runs off this camera). The bass stands chest-up at the right of the frame, not singing (verse); on this slot he stays put, so the edge never cuts his face.")')
swap('shot(f(51.44), f(58.23), "G1_43"', 'shot(f(51.44), f(58.23), "N_LEFT", "in", "verse", "Beat 51.44, between lines: the two singers (guitar lead, keys) on the front camera, the whole left word of the line above them (52.23-55.92). This slot was the side camera; with the whole word in its frame the bass slides half out of the right edge at 57-58 s, so the side-camera shot moved one slot earlier.")')
swap('shot(f(61.01), E(68.75), "N_GB_WORD"', 'shot(f(61.01), E(68.75), "N_GB_LOW", "in", "verse", "Beat 61.01, just before the pre-chorus line (61.33) and the build (bar 30, int 0.62 -> 0.83, 14 drum onsets): the picture opens from the bass to the lead singer and the bass together, framed below the string so no word is cut by the frame.")')
swap('shot(E(94.47), E(101.87), "G1_43"', 'shot(E(94.47), E(101.87), "N_KEYS_43", "in", "chorus", "Cut ON the entry 94.47 (fill 94.95): the keys player sings the chorus; 4:3, her low left with the left word of each line above her (was the side camera: with the whole word in its frame it shows the bass singing at his mic, which that camera must not).")')
swap('shot(B(71), f(141.70), "N_GUITAR_MED"', 'shot(B(71), f(141.70), "N_GUITAR_LOW", "in", "verse", "Bar 71 (137.15), in the 2.5 s gap: the guitar lick (135.34-138.97) and the lead singer close on the next line (138.89), framed below the string so no word is cut.")')
swap('shot(E(151.65), f(158.27), "G1_43"', 'shot(E(151.65), f(158.27), "G1_WORD", "in", "verse", "Cut ON the entry 151.65 = the pre-chorus kick-in (bar 79, int 0.70 -> 0.87, 16 drum onsets): the side camera with the WHOLE left word over the singers and the kit; the bass chest-up at the right of the frame, not singing yet (he steps to his mic at 165).")')
swap('shot(E(176.92), E(184.38), "G1_43"', 'shot(E(176.92), E(184.38), "N_LEFT", "in", "chorus", "Cut ON the entry 176.92: guitar and keys on the next two chorus lines, the whole left words (title line included) above them (was the side camera: with the whole word in its frame it shows the bass singing at his mic).")')
swap('shot(B(143), E(275.06), "G1_43"', 'shot(B(143), E(275.06), "N_GUITAR_LOW", "in", "chorus", "Bar 143 (268.36), in the 3.3 s gap (fill 270.16): the lead guitar close, into the next line (271.49); framed below the string (was the side camera: with the whole word in its frame it shows the bass singing at his mic).")')
open(p, "w", encoding="utf-8").write(s)
print("patched 2")
