"""Cut 9: all cameras matched to each other by measurement (setup/match_cameras.py -> metadata/cameras/match_15.json:
the band leader's upper body, same moments, 42 samples) and ONE palette for every camera (the band leader 2026-11-28: "all cameras must
match so it feels like the same set of cameras")."""
q = "$VIBECUT_SHOW_ROOT/setup/creep_look.py"; t = open(q, encoding="utf-8").read()
a = t.index("CAM = {"); b = t.index("def luma(x)")
t = t[:a] + '''# camera: (black floor, diffusion sigma @1440, linear RGB gains, halation k, saturation gain): MEASURED against the
# Nikon on the same subject at the same moments (metadata/cameras/match_15.json). The crowd camera is GoPro1's original.
CAM = {"nikon": (0.0187, 2.3, (1, 1, 1), 0.35, 1.0),
       "gopro1": (0.0657, 2.5, (0.758, 1.058, 1.058), 0.30, 0.87),
       "gopro2": (0.1436, 1.6, (0.997, 1.531, 2.189), 0.30, 0.78),
       "phone1": (0.016, 1.6, (1.588, 2.257, 2.222), 0.30, 0.88),
       "crowd": (0.0657, 2.5, (0.758, 1.058, 1.058), 0.30, 0.87)}
# tone match: the GoPros render the same subject with ~3x the contrast of the Nikon (p90/p10 90 and 76 vs 28): a gamma
# in linear light that keeps 0.08 in place brings them to the Nikon's scale.
GAMMA = {"gopro1": 0.78, "gopro2": 0.80, "crowd": 0.78}


''' + t[b:]
old = "    x = torch.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)"
assert old in t
t = t.replace(old, '''    if cam in GAMMA:
        g_ = GAMMA[cam]; lin = (0.08 ** (1 - g_)) * lin.clamp(min=0) ** g_
    x = torch.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)
    if presat != 1.0:
        Y0 = luma(x); x = (Y0 + (x - Y0) * presat).clamp(0, 1)''')
a = t.index("SEC = {"); b = t.index("KNEE = {")
t = t[:a] + '''SEC = {"intro": dict(ev=0.0, crush=0.025, pull=0.8, k=0.35, sat=0.8, delta=30),
       "verse": dict(ev=0.4, crush=0.03, pull=1.0, k=0.40, sat=0.85, delta=30),
       "chorus": dict(ev=0.9, crush=0.02, pull=1.0, k=0.55, sat=1.0, delta=40),
       "bridge": dict(ev=1.1, crush=0.02, pull=1.0, k=0.70, sat=1.15, delta=20),
       "peak": dict(ev=1.2, crush=0.02, pull=1.0, k=0.75, sat=1.15, delta=15),
       "loud_outro": dict(ev=1.2, crush=0.02, pull=1.0, k=0.65, sat=1.1, delta=25),
       "outro": dict(ev=0.4, crush=0.03, pull=1.0, k=0.45, sat=0.85, delta=30),
       "final": dict(ev=0.5, crush=0.03, pull=1.0, k=0.40, sat=0.6, delta=30),
       "ending": dict(ev=0.3, crush=0.04, pull=1.0, k=1.0, sat=0.45, delta=0, taupe=True)}
''' + t[b:]
open(q, "w", encoding="utf-8").write(t)

p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
a = s.index("            # per-camera exposure against the section's value"); b = s.index("            pal = LK.palette(role, sec)")
s = s[:a] + '''            # cut 9: no per-camera exposure offsets: the cameras are matched in creep_look.CAM (measured), so every camera
            # takes the section's look unchanged. The crowd camera films the dark room floor, not the lit stage: +0.3 EV.
            if lcam == "crowd":
                sec = dict(sec, ev=sec["ev"] + 0.3)
            role = "gold"                                      # ONE palette for every camera (the band leader 2026-11-28)
''' + s[b:]
open(p, "w", encoding="utf-8").write(s); print("patched")
