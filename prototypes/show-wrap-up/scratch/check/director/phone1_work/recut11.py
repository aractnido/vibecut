from clib import *
n = "11"; P = load(n); S = {s["i"]: s for s in P["shots"]}; D = dyn(n)
F = "11-We're not gonna take it-01.MOV"; W, H = 3840, 2160
out = [s for s in P["shots"] if s["i"] not in (45, 47)]
a = phone1(F, 126.267, 129.5, [700, 475, 3100, 1825], [800, 520, 3000, 1758], "16:9", "band+crowd", ["guitar", "keys", "drums", "bass", "crowd"],
            "ROOM: BAND OVER THE CROWD (landscape phone)", "C18", intensity(D, 126.27),
            "C18 126.27, the last chorus before the solo (intensity 0.82-0.88): the room shouts 'We're not gonna take it... anymore' (127.21) and "
            "fists go up in front of Phone1: her view from inside the crowd, the band under the BAND sign above the fans' heads and raised arms; "
            "replaces the GoPro1 wide (2 bars). Sync re-verified by me (4 windows, lag 0.000 +/- 0.001 s).", W=W, H=H)
b = phone1(F, 132.733, 135.933, [1000, 500, 3000, 1625], [1100, 540, 2900, 1553], "16:9", "band", ["guitar", "drums", "bass", "keys"],
            "BAND FROM THE CROWD (landscape phone)", "D19", intensity(D, 132.72),
            "D19 132.72 (intensity 0.91), the held 'anymore' until 135.2 into the solo: Phone1's crowd view again, tighter on guitar, drums and the "
            "bassist (who leads into the solo), fans' heads in the lower edge; 2 bars, then the solo's hard cut on the guitarist at 135.95 (kept).", W=W, H=H)
for s in (a, b): s["special"] = ["landscape phone clip, 16:9"]
out += [a, b]
save(n, P, out, "Phone1 126.27-129.5, 132.73-135.93")
register(n, [(F, 126.955, 138.38, None)])
