import sys; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\_derived\check\director\phone1_1623")
from lib import *
n = "20"; backup(n); P = load(n); d = dyn(n)
F = "20-Crazy Train-01 (the guitarist, the band leader).MOV"; OFF = 27.40
G1G = [1054, 673, 2485, 1477]
new = [
 phone1(n, d, 29.43, 36.52, [0, 0, 2160, 3840], [124, 300, 2036, 3700], "band", ["guitar", "drums", "bass", "keys"],
         "C3 riff (0.42-0.77), hard cut ON the hit at 29.43: Phone1 first (another show) - from the stage edge, the whole band under the BAND sign, "
         "4 bars, slow push from the bar line (0.017 log/s); cut at 36.52 (bar) as she starts walking along the stage (37-40 pans).", F, OFF),
 phone1(n, d, 41.80, 45.30, [0, 0, 2160, 3840], [135, 180, 2160, 3780], "guitar", ["guitar", "drums", "keys"],
         "C3 riff end (0.68-0.69), bars 41.80-45.30: Phone1 at the guitarist's feet, the riff whole-figure, 2 bars, slow push; "
         "cut on the D4 downbeat 45.30.", F, OFF),
 phone1(n, d, 53.69, 55.44, [0, 0, 2160, 3840], [0, 0, 2160, 3840], "bass+drums", ["bass", "drums"],
         "D4 (0.72), the gap between 'But that's how it goes' (ends 53.48) and 'Millions of people' (56.22): Phone1, the bass player whole "
         "with the drummer behind, held 1 bar (replaces the Nikon drum cutaway); back to the singing keys player at 55.44.", F, OFF),
 room(n, d, 45.30, 47.07, "push", "D4 downbeat 45.30 (0.64), the first verse groove: the room - the dance floor fills in front of the stage, 1 bar"),
 band(n, d, "GoPro1", 179.44, 181.19, G1G, G1G, "guitar", ["guitar"], "F10 solo (0.94): the soloist from the side (was a GoPro2 band shot: GoPro2 = room only)"),
 band(n, d, "GoPro1", 193.32, 195.05, G1G, G1G, "guitar", ["guitar"], "F10 solo (0.88): the soloist from the side (was a GoPro2 band shot: GoPro2 = room only)"),
 room(n, d, 85.11, 87.26, "push", "E5 hook 'I'm going off the rails [...]' (83.98-87.90, crowd index peak 83.8-84.2): the room sings it"),
 room(n, d, 149.91, 151.66, "held", "E7 peak (1.00 at 148.18), second 'off the rails' (147.0-154.3): the room at the top of the chorus"),
 room(n, d, 175.13, 176.84, "pull", "F10 solo peak (0.99): the room, 1 bar, pull"),
 room(n, d, 255.95, 257.69, "push", "E13 'off the rails on a crazy train' (256.72): the room sings the hook, 1 bar"),
 room(n, d, 297.36, 301.00, "pull", "last chord and the fade (297.4-301.0): the room from the back, slow pull - the night, not just the band"),
]
gone = splice(P, new); finalize(P)
P["phone1_note"] = ("Phone1 (another show's way): 20-01 at song 27.40-63.18 (audio xcorr, halves agree), used 29.43-36.52 (band from the stage edge), "
                     "41.80-45.30 (guitarist), 53.69-55.44 (bass + drums); 36.5-41 she walks (pans), 56-63 keys sings + phone pans away. "
                     f"GoPro2 = room only (its 3 guitar shots moved to GoPro1; room on the hooks, the D4 downbeat and the last chord). Backup 20-plan.pre-phone1.json. Replaced/trimmed old shots {gone}.")
save(n, P); register(n, F, OFF, 27.40, 63.17)
print(gone); print(share(P))
