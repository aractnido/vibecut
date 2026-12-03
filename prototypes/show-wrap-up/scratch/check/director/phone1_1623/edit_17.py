import sys; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\_derived\check\director\phone1_1623")
from lib import *
n = "17"; backup(n); P = load(n); d = dyn(n)
F, OFF = "17-Cum on Feel The Noize-01 (the guitarist).MOV", 141.24
FULL = [0, 0, 2160, 3840]; MP = [60, 107, 2100, 3733]
old = {round(s["start"], 2): s for s in P["shots"]}
def ext(t_old, t0, t1, why):
    s = dict(old[t_old]); s["start"], s["end"] = t0, t1; s["why"] = s["why"] + " " + why; return s
C = lambda t0, t1, r1, subj, roles, why: phone1(n, d, t0, t1, FULL, r1, subj, roles, why, F, OFF, move="held" if r1 == FULL else None) if r1 == FULL else phone1(n, d, t0, t1, FULL, r1, subj, roles, why, F, OFF)
new = [
 band(n, d, "Nikon", 143.50, 145.13, [844, 630, 2196, 1390], [844, 630, 2196, 1390], "drums", ["drums", "guitar"], "E16 instrumental (0.95): the centre of the stage (the drummer, the guitarist at the edge), one bar (was keys: Phone1 takes the keys player next)"),
 C(145.13, 148.40, MP, "keys", ["keys"], "E16 instrumental (0.95), bars 145.13-148.40: Phone1 first (another show) - she walks the stage edge and finds the keys player in the smoke, 2 bars, slow push."),
 room(n, d, 148.40, 150.03, "held", "E16 (0.83): one bar of the room between Phone1's walk-ups"),
 C(153.30, 154.93, FULL, "guitar", ["guitar", "drums"], "E16 climax (1.00, half-bar cuts from 153.3): Phone1 at the guitarist's knee, the drummer behind, one bar (her phone is still panning from the drums before 153.3)."),
 C(156.53, 158.17, FULL, "guitar", ["guitar", "drums"], "E16 climax half-bars (0.94-1.00): back to Phone1's guitarist close-up for one bar between the half-bar cuts."),
 ext(159.80, 159.00, 161.41, "[extended back over the old GoPro2 half-bar 159.0: GoPro2 = room only]"),
 C(161.41, 164.64, MP, "bass", ["bass"], "E16 (0.83-0.92): Phone1 on the bass player, whole figure from the stage edge (no belly framing), 2 bars."),
 room(n, d, 164.64, 166.27, "pull", "E16 (0.88): the room, one bar"),
 C(171.13, 172.77, FULL, "keys", ["keys"], "E16 end (0.90): Phone1's last walk-up lands on the keys player, one bar, right before she sings the C17 verse (173.56)."),
 room(n, d, 4.53, 5.50, "held", "CUT ON the guitar blast 4.52 (+16.8 dB): the room jumps"),
 room(n, d, 31.10, 34.43, "push", "chorus D4 second half (0.71): the room on the chorus"),
 room(n, d, 80.80, 84.07, "push", "chorus D8 'I don't know why' (0.73): the room sings it"),
 band(n, d, "GoPro1", 103.80, 105.47, [751, 349, 3147, 1698], [751, 349, 3147, 1698], "band", ["guitar", "keys", "drums", "bass"], "D10 (0.72): stage wide from the side (was GoPro2 band: GoPro2 = room only)"),
 room(n, d, 131.80, 133.47, "held", "last chorus bar before the instrumental (0.88): the room"),
 room(n, d, 212.50, 215.40, "push", "CUT ON mix hit 212.51 (+8.6 dB) in the bridge: the room"),
 room(n, d, 241.83, 243.43, "held", "F24 shouts (0.67): the room shouts back"),
 room(n, d, 259.77, 261.40, "held", "E25 loud (0.79-0.87): one bar of the room"),
 ext(267.93, 267.93, 269.57, "[extended over the old GoPro2 half-bar 268.77: GoPro2 = room only]"),
 band(n, d, "GoPro1", 272.87, 274.50, [960, 823, 2565, 1726], [960, 823, 2565, 1726], "guitar", ["guitar"], "E25 (0.83): guitar from the side (was GoPro2 band: GoPro2 = room only)"),
 room(n, d, 286.07, 291.00, "pull", "final chord at 287.4 into the fade: the room from the back, slow pull"),
]
gone = splice(P, new); finalize(P)
P["phone1_note"] = ("Phone1 (another show's way): 17-01 at song 141.24-174.12 (audio xcorr, halves agree): she walks the stage edge during the E16 instrumental; "
                     "used keys 145.13-148.40, guitar 153.30-154.93 and 156.53-158.17, bass 161.41-164.64, keys 171.13-172.77; her pans (143-145, 149-151, 159-161, 165-166, 169-171) "
                     f"and the heads at 141-143 skipped. GoPro2 = room only. Backup 17-plan.pre-phone1.json. Replaced/trimmed old shots {gone}.")
save(n, P); register(n, F, OFF, 141.24, 174.10)
print(gone); print(share(P))
