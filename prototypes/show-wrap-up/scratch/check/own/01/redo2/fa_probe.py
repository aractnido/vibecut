import sys, os, json
sys.argv = [sys.argv[0]]; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\setup")
import song_timing as ST
R = ST.R; sd = R + r"\_derived\scratch\stems\01"
ro = ST.load16(sd + r"\vocals_roformer.flac"); de = ST.load16(sd + r"\vocals.flac")
T = json.load(open(R + r"\metadata\timing\01.json", encoding="utf-8"))["lines"]
for row, lo, hi in ([(int(a), float(b), float(c)) for a, b, c in (x.split(":") for x in os.environ["PROBE"].split(","))] if os.environ.get("PROBE") else [(29, 115.6, 118.6), (31, 132.9, 136.4), (32, 136.1, 139.8), (33, 139.4, 143.3), (34, 142.9, 146.8), (36, 149.6, 153.7), (38, 156.6, 160.6), (39, 160.2, 164.0), (11, 46.4, 50.2), (19, 81.0, 84.4)]):
    words = T[row]["text"].split()
    for nm, st in (("ro", ro), ("de", de)):
        w = ST.mms(st, lo, hi, words)
        print(row, nm, " ".join(f"{x['w']}@{x['start']:.2f}" for x in w) if w else None)
