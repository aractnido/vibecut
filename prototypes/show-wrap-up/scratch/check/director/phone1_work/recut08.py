from clib import *
n = "08"; P = load(n); S = {s["i"]: s for s in P["shots"]}; D = dyn(n)
F = "08-Fallen Angel-01 (the guitarist, the band leader).MOV"
R0, R1 = rect_aspect(1080, 2150, 3500, "9:16"), rect_aspect(1080, 2150, 3250, "9:16")
out = [s for s in P["shots"] if s["i"] not in (40, 42, 44, 45)]
s45 = dict(S[45]); s45.update(aspect="16:9", rect_start_px=S[44]["rect_start_px"], rect_end_px=S[44]["rect_end_px"],
           why=S[45]["why"] + " Phone1 recut: 16:9 (shot 44's framing) so it alternates with Phone1's portrait before it.")
out += [phone1(F, 134.0, 137.25, R0, R1, "9:16", "guitar", ["guitar", "drums", "keys"], "PORTRAIT SINGER FACE-ON", "chorus 2", intensity(D, 134.0),
                "Bar 134.0 (chorus 2, intensity 0.83), 'Lose it all, rolling the dice': Phone1 first, the singing guitarist face-on from the floor "
                "with the drummer behind him and the keys player coming into frame; 2 bars, slow push; replaces the GoPro1 bass + drums side shot "
                "(the bassist stays in the chorus on the panels at 124.33)."),
        phone1(F, 142.12, 145.36, R0, R1, "9:16", "guitar", ["guitar", "drums", "bass"], "PORTRAIT SINGER + BAND", "bridge", intensity(D, 142.12),
                "Bar 142.12 (bridge, intensity 0.88, the loudest bar of the bridge), ''Cause when her ship came in': Phone1 face-on, the singer "
                "walks back to his mic past the drums, the bassist at the right; 2 bars, then the GoPro1 pull-out on 'She wasn't there' (kept)."),
        phone1(F, 150.23, 153.47, R0, R1, "9:16", "guitar", ["guitar", "drums", "keys"], "PORTRAIT SOLOIST", "guitar solo", intensity(D, 150.23),
                "Band leader 2026-11-30: 2:30-2:56 the guitar solo, stay with the guitarist. The solo's first bar 150.23: Phone1 face-on, the "
                "soloist centre, drums behind, keys at the left; 2 bars, slow push; the GoPro1 shots of him follow (formats alternate)."),
        s45]
save(n, P, out, "Phone1 134.0-137.25, 142.12-145.36, 150.23-153.47")
register(n, [(F, 128.233, 154.66, None)])
