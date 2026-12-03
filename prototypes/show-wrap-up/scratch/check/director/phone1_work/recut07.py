from clib import *
n = "07"; P = load(n); S = {s["i"]: s for s in P["shots"]}; D = dyn(n)
F6, F10 = "07-Talk Dirty To Me-06.MOV", "07-Talk Dirty To Me-10.MOV"; OFF10 = 193.662
out = [s for s in P["shots"] if s["i"] not in (9, 10, 11, 12, 76, 77, 78)]
out += [trim(S[9], end=22.08),
        phone1(F6, 22.08, 25.08, rect_aspect(1080, 2150, 3500, "9:16"), rect_aspect(1080, 2150, 3300, "9:16"), "9:16", "guitar+keys",
                ["guitar", "keys", "drums"], "PORTRAIT TWO-SHOT", "verse1", intensity(D, 22.08),
                "Bar 22.08 (C3, intensity 0.76), 'I never seen you [...]' (22.54-25.34): Phone1 first; her phone follows the guitarist "
                "(just out of his guitar move, the band leader's 0:16 note kept on GoPro1 16.01-20.57) over to the singer: the guitar + keys "
                "two-shot face-on, 2 bars, slow push; GoPro1 keys keeps the singer's first line 20.57-22.08."),
        trim(S[10], end=29.52),
        phone1(F6, 29.52, 34.2, rect_aspect(1080, 2150, 3500, "9:16"), rect_aspect(1080, 2150, 3200, "9:16"), "9:16", "keys",
                ["keys", "bass", "drums", "guitar"], "PORTRAIT SINGER + BAND", "verse1", intensity(D, 29.64),
                "Cut ON the vocal entry 'But I like it' (29.54, 1 frame early); bass back in (bass stem -40 -> -30 dB from 27.7): Phone1 face-on, "
                "singer centre with the drummer behind her, bass right, guitar walking in from the left by 31.5; steady phone (pan jitter < 5 px "
                "29.4-32.4); 3 bars to the line 'And I know you [...]' (32.69) and the bar 34.2. Drummer shot before it extended to 29.52 "
                "(his screen time, the band leader's 'don't forget the drummer')."),
        dict(trim(S[11], start=34.2, end=37.22), why="The band from the side, slow pull out (moved from 28.11): after Phone1's face-on, the side angle under 'And I know you [...]' to the bar 37.22."),
        trim(S[76], end=205.83),
        phone1(F10, 205.83, 211.49, rect_aspect(1080, 2840, 1590, "4:3"), rect_aspect(1080, 2810, 1462, "4:3"), "4:3", "keys",
                ["keys", "guitar", "bass", "drums"], "4:3 BAND FACE-ON (from the portrait)", "break", intensity(D, 205.83),
                "The break (A21, intensity 0.72 at 205.83): the drums stop for four bars and the singer holds the high C5 (207.2-209.5): Phone1 "
                "from the floor, the singer centre, guitarist left, bassist right, BAND sign above: 4:3 crop of her portrait (the band spreads "
                "across her frame; a 9:16 slice would cut the bassist), slow push 0.015 log/s. Clip re-verified by me (10 windows, lag "
                "+0.010 s each; offset 193.662). Cut out ON the drum crash 211.49 to the GoPro1 wide."),
        ]
# shot 76 was keys 205.83-209.22, drop it entirely (Phone1 takes the break); the trim above is a no-op guard -> remove
out = [s for s in out if not (s["camera"] == "GoPro1" and s["start"] == 205.83 and s["end"] == 205.83)]
out.append(S[78])
save(n, P, out, "Phone1 22.08-25.08, 29.52-34.2, 205.83-211.49")
register(n, [(F6, 15.442, 34.45, None), (F10, 193.662, 216.67, OFF10)])
