from clib import *
n = "10"; P = load(n); S = {s["i"]: s for s in P["shots"]}; D = dyn(n)
F1, F2, F3 = "10-You Give Love A Bad Name-01 (the band leader).MOV", "10-You Give Love A Bad Name-02.MOV", "10-You Give Love A Bad Name-03.MOV"
def C(*a, **k):
    s = phone1(*a, **k); return s
out = [s for s in P["shots"] if s["i"] not in (25, 28, 34, 39)]
a = C(F1, 82.69, 84.66, [0, 0, 1, 1], [0, 0, 1, 1], "4:3", "bass", ["bass"], "", "chorus 1 tag", intensity(D, 82.69),
      "Bar 82.69 (chorus 1 tag, intensity 0.66): the bassist sings the long 'A bad name' (83.39): Phone1 close at his feet, face-on, "
      "head, chest and bass (framed high: the band leader's 'no belly' note), 1 bar before the riff returns on the guitarist (84.66).")
to43(a, 1700, 1590, 1500)
b = C(F1, 88.58, 90.53, [0, 0, 1, 1], [0, 0, 1, 1], "4:3", "bass+drums", ["bass", "drums"], "", "riff break", intensity(D, 88.58),
      "Bar 88.58 (riff break, intensity 0.58, the quietest bar here): Phone1 steps back, the bassist and the drummer face-on (replaces the "
      "GoPro2 bass face-on; adds drummer time). Her lens switch at ~88.0 is before the cut.")
to43(b, 2300, 1620, 1520)
W, H = 3840, 2160
c = C(F2, 112.06, 115.96, [0, 0, W, H], [460, 170, 3840 - 920 + 460, 170 + 1913], "16:9", "band", ["guitar", "keys", "drums", "bass"],
      "BAND FACE-ON (landscape phone)", "pre-chorus 2", intensity(D, 112.06),
      "The vocal gap after 'You're a loaded gun' (vocals -31 dB in bar 58, intensity 0.72): Phone1's landscape view from the floor, the "
      "whole band face-on under the BAND sign (keys left, guitarist, drummer, bassist right), slow push 0.031 log/s; replaces the GoPro1 wide.", W=W, H=H)
d = C(F3, 127.58, 131.51, [0, 220, 3000, 1908], [400, 260, 3400, 1948], "16:9", "band", ["guitar", "keys", "drums", "bass"],
      "BAND FACE-ON (landscape phone)", "chorus 2", intensity(D, 127.58),
      "Chorus 2 'You give love a [...]' (127.54, cut on the bar 127.58, intensity 0.70): Phone1's landscape view, the band face-on as the "
      "room sings it; the crop keeps left of the fans' raised hands at her right edge and drifts with her pan to the centre (129.2).", W=W, H=H)
for s in (c, d):
    s["special"] = ["landscape phone clip, 16:9"]
out += [a, b, c, d]
save(n, P, out, "Phone1 82.69-84.66, 88.58-90.53, 112.06-115.96, 127.58-131.51")
register(n, [(F1, 80.59, 90.23, None), (F2, 100.62, 120.35, None), (F3, 123.092, 132.95, None)])
