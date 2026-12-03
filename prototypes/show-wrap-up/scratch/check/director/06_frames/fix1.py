p = r'$VIBECUT_SHOW_ROOT\_derived\check\director\06_frames\plan06.py'
s = open(p, encoding='utf-8').read()
s = s.replace('"G1_WIDE_T": [1700, 870, 3700, 1995],', '"G1_WIDE_T": [1640, 840, 3773, 2040],')
s = s.replace('"G2_FRONT_T":[1200, 790, 2400, 1465],',
              '"G2_FRONT_T":[1178, 770, 2422, 1470],\n "G2_KG_W":   [1150, 820, 2146, 1380],\n "G2_CROWD":  [1950, 1000, 3230, 1720],')
s = s.replace('"G2_KG": "keys guitar drums",', '"G2_KG": "keys guitar drums", "G2_KG_W": "keys guitar drums", "G2_CROWD": "",')
s = s.replace('"G2_FRONT_T", "G2_KG", "keys+guitar", "16:9", "bar 51 downbeat 99.37",',
              '"G2_FRONT_T", "G2_KG_W", "keys+guitar", "16:9", "bar 51 downbeat 99.37",')
s = s.replace("a slow push 2.13x -> 3.16x onto keys and guitar (0.07 log/s over 2 bars... capped: see rate).",
              "a slow push 2.06x -> 2.57x onto the keys player and the guitarist.")
s = s.replace("slow push 1.71x -> 2.13x (0.059 log/s over 3.75 s, kept under the servo limit by the ease)", "slow push 1.71x -> 2.06x")
s = s.replace("2.13x", "2.06x").replace("1.28x", "1.20x").replace("0.064 log/s", "0.047 log/s").replace("(0.059 log/s)", "(0.050 log/s)")
s += "\nexec(open(r'$VIBECUT_SHOW_ROOT\\_derived\\check\\director\\06_frames\\build06.py', encoding='utf-8').read())\n"
open(p, 'w', encoding='utf-8').write(s)
