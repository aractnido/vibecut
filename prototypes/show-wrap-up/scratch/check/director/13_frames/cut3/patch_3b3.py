"""One-off, cut 3b part 3: the chorus shots that replaced the side camera hold a WHOLE left word (two-shot) or none (singer close), never most of one."""
DD = "$VIBECUT_SHOW_ROOT/_derived/check/director"
p = DD + "/13_cut3_shots.py"; s = open(p, encoding="utf-8").read()


def line(prefix):
    i = s.index(prefix); j = s.index("\n", i); return s[i:j]


def swap(prefix, new):
    global s
    old = line(prefix); assert s.count(old) == 1; s = s.replace(old, new)


swap('shot(E(94.47), E(101.87), "N_KEYS_43"', 'shot(E(94.47), E(101.87), "N_LEFT", "in", "chorus", "Cut ON the entry 94.47 (fill 94.95): keys and guitar sing the next two chorus lines, the whole left word of each above them (was the side camera: with the whole word in its frame it shows the bass singing at his mic, which that camera must not).")')
swap('shot(E(176.92), E(184.38), "N_LEFT"', 'shot(E(176.92), E(184.38), "N_GUITAR_LOW", "in", "chorus", "Cut ON the entry 176.92: the lead guitar close on the next two chorus lines (title line included), framed below the string so no word is cut (was the side camera: with the whole word in its frame it shows the bass singing at his mic).")')
swap('shot(B(143), E(275.06), "N_GUITAR_LOW"', 'shot(B(143), E(275.06), "N_LEFT", "out", "chorus", "Bar 143 (268.36), in the 3.3 s gap (fill 270.16): keys and guitar, the whole left word of the next line above them (271.49); slow pull (was the side camera: with the whole word in its frame it shows the bass singing at his mic).")')
open(p, "w", encoding="utf-8").write(s)
print("patched 3")
