"""Builds the 06 director plan (I Was Made for Lovin' You) from a compact shot table.
Writes _derived/check/director/06-plan.json, 06-plan.md and metadata/shot_overrides/06.director.json."""
import json, math, statistics, os

ROOT = r"$VIBECUT_SHOW_ROOT"
FPS = 30000 / 1001
dyn = json.load(open(os.path.join(ROOT, "metadata", "dynamics", "06.json"), encoding="utf-8"))
BARS, BI = dyn["bars"], dyn["bar_intensity"]
CAMS = json.load(open(os.path.join(ROOT, "_derived", "overnight", "cams_06.json"), encoding="utf-8"))["cams"]
SRC = {"GoPro1": "_derived/media/GoPro1/06-I Was Made for Lovin\u2019 You.mp4",
       "GoPro2": "_derived/media/GoPro2/06-I Was Made for Lovin\u2019 You.mp4"}
OFF = {"GoPro1": 0.0, "GoPro2": 1.142}

# ---- framing presets, source px in the RAW 3840x2160 files (measured on frames, see 06_frames/*.jpg)
R = {
 # GoPro1 (side of stage, fisheye): guitar x1840-2120, keys behind him x2080-2220, drums kit x2440-3000 (head ~2900), bass x2800-3300
 "G1_WIDE":   [1300, 690, 3840, 2119],
 "G1_WIDE_P": [1560, 800, 3782, 2050],
 "G1_WIDE_T": [1640, 840, 3773, 2040],
 "G1_GK":     [1250, 1000, 2912, 1935],
 "G1_GK_R":   [1400, 1000, 3062, 1935],
 "G1_BD":     [2178, 950, 3840, 1885],
 "G1_BD_L":   [2078, 950, 3740, 1885],
 "G1_GV":     [1717, 1060, 2243, 1995],
 "G1_KGV":    [1840, 1060, 2366, 1995],
 "G1_DV":     [2480, 1000, 3006, 1935],
 "G1_DV_T":   [2660, 1040, 3065, 1760],   # brief drummer close-up 2.0x (< 2 s, allowed for drums only)
 "G1_BV":     [2712, 955, 3387, 2155],
 # GoPro2 (behind the crowd, lens-corrected + upscaled in the renderer): keys x1190-1440, guitar x1650-1900, drums behind guitar, bass x2160-2420
 "G2_ROOM":   [760, 430, 3320, 1870],
 "G2_ROOM_P": [1000, 560, 3080, 1730],
 "G2_FRONT":  [1050, 700, 2550, 1544],
 "G2_FRONT_T":[1178, 770, 2422, 1470],
 "G2_KG_W":   [1135, 805, 2177, 1391],
 "G2_CROWD":  [1950, 1000, 3230, 1720],
 "G2_KV":     [1222, 940, 1478, 1396],
 "G2_GV":     [1647, 930, 1903, 1386],
 "G2_BV":     [2180, 920, 2436, 1376],
 "G2_BV_W":   [2150, 895, 2439, 1409],    # 2.8x, start of a push to G2_BV
 "G2_KG":     [1150, 860, 1960, 1316],
 "G2_GB_W":   [1500, 780, 2638, 1420],
 "G2_GB":     [1600, 850, 2410, 1306],
}
P = {  # panel rects: aspect (2560/N)/1440
 2: {"G2_keys": [1114, 960, 1519, 1416], "G1_bass": [2516, 955, 3583, 2155], "G1_guitar": [1564, 1060, 2395, 1995],
     "G2_bass": [2105, 920, 2510, 1376], "G1_drums": [2350, 1000, 3181, 1935], "G2_guitar": [1572, 930, 1977, 1386]},
 3: {"G1_guitar": [1702, 1060, 2256, 1995], "G2_keys": [1215, 940, 1485, 1396], "G1_bass": [2694, 955, 3406, 2155],
     "G1_drums": [2460, 1000, 3014, 1935], "G2_bass": [2173, 920, 2443, 1376], "G2_guitar": [1640, 930, 1910, 1386]},
 4: {"G1_guitar": [1773, 1060, 2188, 1995], "G2_keys": [1249, 940, 1451, 1396], "G1_drums": [2530, 1000, 2945, 1935],
     "G2_bass": [2207, 920, 2409, 1376]},
}

ROLES_IN = {  # who is visible in each preset
 "G1_WIDE": "guitar keys drums bass", "G1_WIDE_P": "guitar keys drums bass", "G1_WIDE_T": "guitar keys drums bass",
 "G1_GK": "guitar keys drums", "G1_GK_R": "guitar keys drums", "G1_BD": "bass drums", "G1_BD_L": "bass drums",
 "G1_GV": "guitar keys", "G1_KGV": "keys guitar", "G1_DV": "drums", "G1_DV_T": "drums", "G1_BV": "bass drums",
 "G2_ROOM": "keys guitar drums bass", "G2_ROOM_P": "keys guitar drums bass", "G2_FRONT": "keys guitar drums bass",
 "G2_FRONT_T": "keys guitar drums bass", "G2_KV": "keys", "G2_GV": "guitar", "G2_BV": "bass", "G2_BV_W": "bass",
 "G2_KG": "keys guitar drums", "G2_KG_W": "keys guitar drums", "G2_GB_W": "guitar drums bass", "G2_CROWD": "", "G2_GB": "guitar drums bass",
}

# ---- the shot table: start, camera, framing name, preset start, preset end (or None), subject, aspect, cut_on, why
# end = next start. Panels: camera "panels", preset = list of panel keys.
S = []
def sh(start, cam, framing, r0, r1, subject, aspect, cut_on, why, special=None, needs=None):
    S.append(dict(start=start, camera=cam, framing=framing, r0=r0, r1=r1 or r0, subject=subject, aspect=aspect,
                  cut_on=cut_on, why=why, special=special or [], needs=needs or []))

b = BARS
# INTRO 0-18.92: count-in, the riff alone (3.97), bass+drums in (11.45)
sh(0.0, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE", "G1_WIDE_P", "band", "16:9", "song start",
   "Count-in and talk before the riff (banter 0-4.56, mix -10 dB): the four on stage from the side, a slow servo push (0.035 log/s) while they get ready.")
sh(4.33, "GoPro2", "GUITAR_VERTICAL_FRONT", "G2_GV", None, "guitar", "9:16", "riff attack 4.33 (mix hit +12.9 dB)",
   "The riff's first attack (mix hit 4.33, +12.9 dB, the guitar transient 5.24 inside it): the guitarist face-on as a portrait. The riff is his; he is the first face.")
sh(7.71, "GoPro1", "GUITAR_KEYS_MEDIUM", "G1_GK", "G1_GK_R", "guitar+keys", "16:9", "bar 2 downbeat 7.71",
   "Bar 2: the keys double the riff (other stem -1.3 dB, the loudest intro bar 0.87) and the first high 'ooh' (7.22, D#5): guitarist with the keys player behind him, drifting right 150 px toward the kit.")
sh(11.45, "GoPro2", "BASS_VERTICAL_FRONT", "G2_BV", None, "bass", "9:16", "bass + full kit entry 11.45 (song_map fill)",
   "Bar 4: the bass enters (bass stem -55 -> -35 dB) with the full kit after the fill: cut ON the entry to the bassist face-on.")
sh(13.32, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD", "G1_BD_L", "bass+drums", "16:9", "bar 5 downbeat 13.32",
   "Bar 5: the four-on-the-floor kick and the new bass line are the song's engine (disco pulse): the rhythm section from the side, the drummer behind the bassist; drift left 100 px.")
sh(15.19, "GoPro2", "KEYS_VERTICAL_FRONT", "G2_KV", None, "keys", "9:16", "bar 6 downbeat 15.19",
   "Bar 6: the keys player's 'ooh' (15.2, f0 540 Hz) over the riff: the fourth face of the roll call, 2 bars before the voice.")
# HOOK 18.92-41.38: the wordless do-do-do hook sung (keys high + bass)
sh(18.92, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE", "G1_WIDE_P", "band", "16:9", "bar 8 downbeat 18.92, voice 19.14",
   "The voice enters (vocal stem -3 dB from 19.14, 'mmm yeah' 19.87): the whole band, servo push 0.037 log/s. The hook is the crowd's line, so the stage is shown whole first.")
sh(22.67, "GoPro2", "BAND_FRONT", "G2_FRONT", "G2_FRONT_T", "band", "16:9", "bar 10 downbeat 22.67",
   "'Ooh' hook (23.42): the band from the room, the BAND sign and the dancers' heads; slow push 1.71x -> 2.06x.")
sh(26.42, "panels", "THREE_FRONT_LINE_HOOK", ["G1_guitar", "G2_keys", "G1_bass"], None, "guitar+keys+bass", "panels", "B2 downbeat 26.42 (high-voice span)",
   "Section B2: the hook goes high (high-voice span from 26.4, f0 ~420 Hz): the front line as a row, guitar (side) | keys singing (front) | bass on the harmony (side), cameras alternating.")
sh(30.17, "GoPro1", "GUITAR_KEYS_MEDIUM", "G1_GK_R", "G1_GK", "guitar+keys", "16:9", "bar 14 downbeat 30.17",
   "The riff under the hook (crunch -2.9 dB): the guitarist and the keys player behind him, drifting left 150 px.")
sh(33.92, "GoPro2", "KEYS_VERTICAL_FRONT", "G2_KV", None, "keys", "9:16", "bar 16 downbeat 33.92",
   "The hook's second pass (33.0-45.6, vocal peak -0.3 dB at bar 18): the keys player singing it face-on, 2 bars.")
sh(37.65, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD", "G1_BD_L", "bass+drums", "16:9", "bar 18 downbeat 37.65",
   "Hook end: the bassist singing the harmony with the drummer behind him, drifting left 100 px toward the next singer.")
# VERSE 1 41.38-63.83: bass sings (f0 ~230 Hz) -> slower shots with drifts
sh(41.38, "GoPro2", "ROOM_TO_SINGER", "G2_FRONT", "G2_GB_W", "guitar+bass", "16:9", "C3 downbeat 41.38 (verse)",
   "Verse 1 (section C3, the voice drops to ~230 Hz: the bassist sings the verse): from the room, the dancers' heads in front, a slow servo push 1.71x -> 2.25x over 3 bars (0.049 log/s) onto the guitarist and the singing bassist. Verse = longer shots. (A man stands in front of the bassist 44-47 s on GoPro2, so no tight front portrait here.)")
sh(46.99, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD_L", "G1_BD", "bass+drums", "16:9", "bar 23 downbeat 46.99",
   "'Tonight, I want to [...]' (47.46): the singer from the side with the drummer behind him; drift right 100 px. 3 bars.")
sh(52.60, "GoPro2", "BAND_FRONT", "G2_FRONT_T", "G2_FRONT", "band", "16:9", "bar 26 downbeat 52.60",
   "'In the darkness, there's so [...]' (50.88-54.97): the room view under the sign, a slow pull 2.06x -> 1.71x (0.050 log/s). 2 bars.")
sh(56.35, "GoPro1", "BASS_VERTICAL", "G1_BV", None, "bass", "9:16", "bar 28 downbeat 56.35",
   "'And tonight, I want [...]' (57.0): the bassist as a portrait from the side, whole, 1.2x (no zoom past his shoulders; GoPro1 limit).")
sh(60.09, "GoPro2", "KEYS_VERTICAL_FRONT", "G2_KV", None, "keys", "9:16", "bar 30 downbeat 60.09",
   "Line end (62.48) and the keys player's high answer (bar 31, f0 481 Hz): her portrait from the front, 2 bars (the centre of GoPro2 is covered by a woman's hair 62-68 s; the keys stay clear at the left).")
sh(63.83, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD", "G1_BD_L", "bass+drums", "16:9", "bar 32 downbeat 63.83 (voice 64.01)",
   "\"'Cause girl, I was [...]" (64.01, 66.47): the singer with the drummer behind him, 2 bars (GoPro2 is covered by a woman's hair 62-68 s).")
sh(67.56, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE", "G1_WIDE_T", "band", "16:9", "bar 34 downbeat 67.56",
   "Build into the chorus: bar 35 is the loudest so far (0.95, keys/guitar up to -1.1 dB): the band wide, a push 1.01x -> 1.20x (0.047 log/s, the fastest move so far, into the first chorus).")
# CHORUS 1 71.28-86.26: keys high lead + bass
sh(71.28, "GoPro2", "KEYS_VERTICAL_FRONT", "G2_KV", None, "keys", "9:16", "B4 downbeat 71.28 (chorus)",
   "Chorus 1 downbeat (B4, f0 ~420 Hz): 'I was made for lovin' you, baby' (72.69), the keys player singing the title face-on, 2 bars.")
sh(75.03, "GoPro1", "BASS_VERTICAL", "G1_BV", None, "bass", "9:16", "bar 38 downbeat 75.03",
   "'You were made for [...]' me' (76.41): the other voice, the bassist, one bar (the mirrored answer).")
sh(76.91, "GoPro2", "BAND_FRONT", "G2_FRONT", "G2_FRONT_T", "band", "16:9", "bar 39 downbeat 76.91",
   "'And I can't get enough [...]' (78.98): the room singing along under the sign; push 1.71x -> 2.06x over 2 bars.")
sh(80.65, "GoPro1", "GUITAR_VERTICAL", "G1_GV", None, "guitar", "9:16", "bar 41 downbeat 80.65",
   "Bar 41: the guitarist (keys behind his shoulder), one bar, between the voices.")
sh(82.52, "GoPro2", "KEYS_GUITAR_FRONT", "G2_KG", None, "keys+guitar", "16:9", "bar 42 downbeat 82.52 (loudest chorus bar 0.96)",
   "Bar 42, the loudest chorus bar (0.96): 'can you get enough [...]' (83.84), the keys player singing with the guitarist beside her, face-on, 2 bars.")
# VERSE 2 86.26-108.69: bass sings, slower
sh(86.26, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE_P", "G1_WIDE", "band", "16:9", "C5 downbeat 86.26 (verse 2)",
   "Verse 2 (C5): 'Tonight, I want to [...]' (86.56): the band wide, a slow pull 1.15x -> 1.01x (0.036 log/s): the verse breathes after the chorus.")
sh(90.01, "GoPro2", "BASS_VERTICAL_FRONT", "G2_BV", None, "bass", "9:16", "bar 46 downbeat 90.01",
   "The singer face-on through the end of the line (to 92.71), 2 bars.")
sh(93.76, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD", "G1_BD_L", "bass+drums", "16:9", "bar 48 downbeat 93.76",
   "'Feel the magic, there's something [...]' (94.35-101.07): bass and drums from the side, drifting left; 3 bars (5.6 s), the slowest stretch of the song.")
sh(99.37, "GoPro2", "KEYS_GUITAR_FRONT_PUSH", "G2_FRONT_T", "G2_KG_W", "keys+guitar", "16:9", "bar 51 downbeat 99.37",
   "Line end into 'and tonight, we're gonna make [...]' (101.93): from the room, a slow push 2.06x -> 2.57x onto the keys player and the guitarist.")
sh(103.10, "GoPro1", "GUITAR_KEYS_MEDIUM", "G1_GK", "G1_GK_R", "guitar+keys", "16:9", "bar 53 downbeat 103.10",
   "Guitar fill (bar 53 crunch -0.4 dB) under 'make it all come true': guitarist and keys from the side, drift right; 3 bars.")
sh(108.69, "panels", "MIRROR_SINGER_TWO_ANGLES", ["G2_bass", "G1_bass"], None, "bass", "panels", "bar 56 downbeat 108.69 (voice 108.84)",
   "The mirror again, flipped as the words flip: \"'cause girl, you were [...]" (108.84, 112.64): front | side, the panels swapped from 1:03.")
sh(112.43, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE", "G1_WIDE_T", "band", "16:9", "bar 58 downbeat 112.43",
   "Second line of the mirror and the build to chorus 2 (bar 59: 0.91): the band wide pushing in (0.047 log/s).")
# CHORUS 2 116.17-146.08 (16 bars)
sh(116.17, "GoPro2", "KEYS_VERTICAL_FRONT", "G2_KV", None, "keys", "9:16", "B6 downbeat 116.17 (chorus 2, f0 716 Hz)",
   "Chorus 2 downbeat (B6, the high voice at 716 Hz): the keys player singing the title face-on, 2 bars.")
sh(119.91, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD_L", "G1_BD", "bass+drums", "16:9", "bar 62 downbeat 119.91",
   "The answer line from the bassist with the drummer behind, drift right; 2 bars.")
sh(123.65, "GoPro2", "GUITAR_BASS_FRONT", "G2_GB", None, "guitar+bass", "16:9", "bar 64 downbeat 123.65",
   "Guitar and bass face-on (drummer between them), 2 bars; the crowd's raised hands at the bottom edge.")
sh(127.38, "GoPro1", "DRUMS_VERTICAL", "G1_DV", None, "drums", "9:16", "bar 66 downbeat 127.38 (0.93)",
   "Bar 66 (0.93) into the fill at 131.12: the drummer, 2 bars, the fill lands on the next cut.")
sh(131.12, "GoPro2", "CROWD_DANCING", "G2_CROWD", None, "crowd", "16:9", "drum fill 131.12 (song_map)",
   "The drum fill (131.12) turns the hook around: the floor is dancing (GoPro2 131-145: a man with his arms out, women dancing on the right). One bar.")
sh(132.99, "GoPro1", "GUITAR_KEYS_MEDIUM", "G1_GK_R", "G1_GK", "guitar+keys", "16:9", "bar 69 downbeat 132.99",
   "Back to the stage: guitarist and keys player, drift left; 2 bars.")
sh(136.73, "GoPro2", "KEYS_GUITAR_FRONT", "G2_KG", None, "keys+guitar", "16:9", "bar 71 downbeat 136.73",
   "Keys player singing the hook with the guitarist, face-on, 2 bars.")
sh(140.47, "panels", "THREE_VOICES_ROW", ["G1_guitar", "G2_keys", "G1_bass"], None, "guitar+keys+bass", "panels", "bar 73 downbeat 140.47",
   "Last chorus-2 lines: a row of three (guitar side | keys front | bass side), alternating cameras.")
sh(144.21, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE_P", "G1_WIDE", "band", "16:9", "bar 75 downbeat 144.21 (0.92)",
   "Chorus 2 ends into the solo: the band wide, a pull 1.15x -> 1.01x over 2 bars, opening the stage for the guitar.")
# SOLO 147.95-175.96: fast, guitar first
sh(147.95, "GoPro2", "GUITAR_VERTICAL_FRONT", "G2_GV", None, "guitar", "9:16", "bar 77 downbeat 147.95 (crunch -1.1 dB)",
   "The solo lifts off (crunch -1.1 -> -0.2 dB, the high 'ooh' 148.2): the guitarist face-on, 2 bars.")
sh(151.68, "GoPro1", "GUITAR_VERTICAL", "G1_GV", None, "guitar", "9:16", "bar 79 downbeat 151.68 (crunch +1.1)",
   "Solo bar 79 (crunch +1.1 dB): the same player from the side; one bar.")
sh(153.55, "GoPro2", "BAND_FRONT", "G2_FRONT", "G2_FRONT_T", "band", "16:9", "bar 80 downbeat 153.55 (crunch +2.2)",
   "Crunch +2.2 dB (bar 80), the solo's first peak: the room in front of the stage moving, push 1.71x -> 2.06x, 2 bars.")
sh(157.29, "GoPro1", "GUITAR_KEYS_MEDIUM", "G1_GK", "G1_GK_R", "guitar+keys", "16:9", "bar 82 downbeat 157.29",
   "Solo middle: guitarist with the keys player comping behind; drift right toward the kit; 2 bars.")
sh(161.03, "panels", "SOLO_TWO_ANGLES", ["G2_guitar", "G1_drums"], None, "guitar+drums", "panels", "bar 84 downbeat 161.03 (0.94, crunch +2.0)",
   "Bar 84 (0.94): soloist face-on (GoPro2) | drummer (GoPro1), two angles, the two players carrying the solo.")
sh(162.89, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD", None, "bass+drums", "16:9", "bar 85 downbeat 162.89",
   "The rhythm section under the solo, still, one bar.")
sh(164.76, "GoPro2", "GUITAR_VERTICAL_FRONT", "G2_GV", None, "guitar", "9:16", "bar 86 downbeat 164.76",
   "Back to the soloist face-on, 2 bars into the solo's top (crunch +3.5 dB at bar 88).")
sh(168.48, "GoPro1", "GUITAR_VERTICAL", "G1_GV", None, "guitar", "9:16", "bar 88 downbeat 168.48 (crunch +3.5, solo peak)",
   "The solo's loudest bar (crunch +3.5 dB): the guitarist from the side, one bar.")
sh(170.35, "GoPro2", "CROWD_DANCING", "G2_CROWD", None, "crowd", "16:9", "bar 89 downbeat 170.35",
   "The floor dancing to the solo (GoPro2 right side), one bar.")
sh(172.22, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE", "G1_WIDE_T", "band", "16:9", "bar 90 downbeat 172.22",
   "Last solo bars (bar 91: 0.95): the band wide, push 1.01x -> 1.20x over 2 bars into the riff return.")
# RIFF + KEYS OOH 175.96-181.53
sh(175.96, "GoPro2", "KEYS_VERTICAL_FRONT", "G2_KV", None, "keys", "9:16", "fill + A8 downbeat 175.96",
   "The riff returns after the fill (A8, 175.96) with the keys player's high 'ooh' (f0 ~600-720 Hz): her portrait, 3 bars.")
# DRUM BREAK 181.53-187.14
sh(181.53, "GoPro1", "DRUMS_VERTICAL", "G1_DV", None, "drums", "9:16", "drum break 181.53 (drums -9.6 dB, voice/bass out)",
   "THE DRUM BREAK: voice and bass drop out (bass -44 dB), the drums alone carry it (-9.6 -> -6.2 dB). Cut ON the break to the drummer; the bassist steps aside at ~182.7 and reveals him.")
sh(183.39, "GoPro2", "BAND_FRONT", "G2_FRONT", None, "band", "16:9", "fill 183.39 (drums -6.2 dB, loudest drum moment)",
   "The fill at 183.39 (the loudest drum moment of the song): the room view, still, the band in the break.")
sh(185.27, "GoPro1", "DRUMS_CLOSE", "G1_DV_T", None, "drums", "9:16", "bar 97 downbeat 185.27",
   "Last bar of the break: the drummer close (2.0x, brief < 2 s, the drummer exception).")
sh(187.14, "GoPro2", "BASS_VERTICAL_FRONT", "G2_BV", None, "bass", "9:16", "voice back 187.14 (-46 -> -5 dB)",
   "The voice returns alone over the drums (187.41, f0 ~150-360 Hz: the bassist): his face-on portrait, 2 bars.")
# BASS BREAKDOWN 190.89-198.34 (intensity dips to 0.73): one long, still, slow shot
sh(190.89, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE", "G1_WIDE_P", "band", "16:9", "bar 100 downbeat 190.89 (voice out)",
   "The breakdown: voice out, the bass line climbs (-42 -> -25 dB) while the intensity dips to 0.73 (bar 103, the song's only valley). One long 7.45 s shot, a slow push 1.01x -> 1.15x (0.018 log/s): stillness.")
# BUILD 198.34-205.84 -> peak bar 203.97 (1.00)
sh(198.34, "GoPro2", "GUITAR_VERTICAL_FRONT", "G2_GV", None, "guitar", "9:16", "bar 104 downbeat 198.34 (other -5.7 -> -2.0, accent +2.9)",
   "The build: guitar and keys surge (other -5.7 -> -2.0 dB, accent +2.9 dB on 198.34): the guitarist face-on, 2 bars.")
sh(202.09, "GoPro1", "KEYS_GUITAR_VERTICAL", "G1_KGV", None, "keys+guitar", "9:16", "bar 106 downbeat 202.09 (crunch +1.0)",
   "Bar 106 (crunch +1.0): keys and guitar from the side, one bar; the shots shorten into the peak.")
sh(203.97, "panels", "FOUR_ROW_PEAK", ["G1_guitar", "G2_keys", "G1_drums", "G2_bass"], None, "band", "panels", "bar 107 downbeat 203.97 (intensity 1.00, the peak bar)",
   "THE PEAK BAR (intensity 1.00, the only 1.0 of the song): all four in a row (guitar | keys | drums | bass, cameras alternating), the one time the full row appears.")
# CHORUS 3 205.84-235.71
sh(205.84, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE_T", "G1_WIDE", "band", "16:9", "B9 downbeat 205.84 (voice 205.14, accent +2.0)",
   "Chorus 3 explodes (B9): the band wide, a pull 1.20x -> 1.01x (0.047 log/s) opening the stage as the room sings 'I was made for lovin' you'.")
sh(209.57, "GoPro2", "KEYS_VERTICAL_FRONT", "G2_KV", None, "keys", "9:16", "bar 110 downbeat 209.57 (accent +2.3)",
   "'And I can't get enough [...]' (208.38-211.74): the keys player face-on, 2 bars.")
sh(213.30, "GoPro1", "BASS_VERTICAL", "G1_BV", None, "bass", "9:16", "bar 112 downbeat 213.30",
   "'Can you give it [...]' (213.7): the bassist, 2 bars.")
sh(217.04, "panels", "THREE_ROW_GUITAR_KEYS_DRUMS", ["G1_guitar", "G2_keys", "G1_drums"], None, "guitar+keys+drums", "panels", "bar 114 downbeat 217.04",
   "End of the chorus-3 lines into the hook: guitar (side) | keys (front) | drums (side). GoPro2's centre is covered by two women from ~211 s, so only its keys corner is used.")
sh(220.78, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD", "G1_BD_L", "bass+drums", "16:9", "bar 116 downbeat 220.78",
   "The hook inside chorus 3 ('ooh' 220.71-231.5): bass and drums from the side, drift left; 2 bars.")
sh(224.50, "GoPro2", "KEYS_VERTICAL_FRONT", "G2_KV", None, "keys", "9:16", "bar 118 downbeat 224.50",
   "The keys player singing the hook face-on, 2 bars.")
sh(228.23, "GoPro1", "DRUMS_VERTICAL", "G1_DV", None, "drums", "9:16", "bar 120 downbeat 228.23",
   "The drummer, 2 bars, the pulse under the hook.")
sh(231.97, "GoPro2", "BASS_VERTICAL_FRONT", "G2_BV", None, "bass", "9:16", "bar 122 downbeat 231.97",
   "The hook ends ('ooh' to 231.5) and the bassist is clear again on GoPro2 (from ~231 s): his face-on portrait, 2 bars into the wordless hook.")
# HOOK 235.71-250.64: the crowd's wordless line
sh(235.71, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE", "G1_WIDE_P", "band", "16:9", "A10 downbeat 235.71 (drums -10.7 accent)",
   "Section A10, the wordless hook (the crowd's line; vocal stem drops to -14 dB on alternate bars: the room answers). The whole stage and the dancers at the left edge, slow push 0.037 log/s, 2 bars.")
sh(239.42, "GoPro2", "KEYS_VERTICAL_FRONT", "G2_KV", None, "keys", "9:16", "bar 126 downbeat 239.42 (voice -4.0)",
   "The hook sung again (238.94): the keys player, 2 bars.")
sh(243.14, "GoPro1", "GUITAR_KEYS_MEDIUM", "G1_GK_R", "G1_GK", "guitar+keys", "16:9", "bar 128 downbeat 243.14",
   "Guitar riff answering the hook, guitarist and keys, drift left; 2 bars.")
sh(246.89, "GoPro2", "BASS_VERTICAL_FRONT", "G2_BV", None, "bass", "9:16", "bar 130 downbeat 246.89",
   "The bassist face-on into the last chorus, 2 bars.")
# CHORUS 4 250.64-265.57
sh(250.64, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE_P", "G1_WIDE", "band", "16:9", "B11 downbeat 250.64 (voice 250.19)",
   "Last chorus (B11): 'I was made for lovin' you, baby' (250.19): the band wide, pull 1.15x -> 1.01x, 2 bars.")
sh(254.35, "panels", "THREE_VOICES_ROW", ["G1_guitar", "G2_keys", "G1_bass"], None, "guitar+keys+bass", "panels", "bar 134 downbeat 254.35",
   "'You were made for [...]' me' (253.91) into 'and I can't get enough' (257.66): the front line row once more, the voices on either side of the guitar, 2 bars.")
sh(258.07, "GoPro1", "DRUMS_VERTICAL", "G1_DV", None, "drums", "9:16", "fill 258.07 (song_map)",
   "The fill at 258.07: the drummer, one bar.")
sh(259.94, "GoPro2", "KEYS_GUITAR_FRONT", "G2_KG", None, "keys+guitar", "16:9", "bar 137 downbeat 259.94",
   "'Can you get enough [...]' (261.27): keys and guitar face-on, 2 bars.")
sh(263.69, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD", "G1_BD_L", "bass+drums", "16:9", "bar 139 downbeat 263.69",
   "Last chorus bar and the fill 265.57: bass and drums, drift left.")
# OUTRO 265.57-278
sh(265.57, "GoPro2", "BAND_FRONT", "G2_FRONT_T", "G2_FRONT", "band", "16:9", "fill + A12 downbeat 265.57 (drums -9.7)",
   "Outro riff (A12): from the room, a pull 2.06x -> 1.71x over 3 bars as the song starts to let go.")
sh(271.16, "GoPro1", "BAND_WIDE_SIDE", "G1_WIDE_P", "G1_WIDE", "band", "16:9", "bar 143 downbeat 271.16",
   "The ending: the band wide, a slow pull 1.15x -> 1.01x through the last sung 'me' (274.89, the high note) and the final chord (drums out 276.3); picture and sound fade 274.4-278.0, before the talk at 278.6.",
   special=["fade_out"])

END = 278.0
FADE = [274.4, 278.0]

MUSIC = ("129.2 BPM disco four-on-the-floor. Intensity is flat and high (0.76-0.96 until the end), so the pacing contrast comes "
         "from the ARRANGEMENT, not the level: riff alone (3.97, first attack 4.33) -> bass + kit in (11.45) -> sung hook (18.92, high "
         "from 26.42) -> verse 1 sung by the bassist (41.38, f0 ~230 Hz) -> mirror pre-chorus (63.83) -> chorus 1 led by the keys "
         "player (71.28, f0 ~420 Hz) -> verse 2 (86.26) -> pre (108.69) -> chorus 2 (116.17) -> guitar solo (147.95-175.96, crunch "
         "+2.2/+3.5 dB) -> riff + keys 'ooh' (175.96) -> DRUM BREAK (181.53-187.14, bass and voice out) -> the bassist's line alone "
         "(187.14) -> breakdown, the only valley (190.89-198.34, 0.73) -> build (198.34) -> PEAK BAR 203.97 (1.00) -> chorus 3 "
         "(205.84) -> wordless hook (235.71) -> chorus 4 (250.64) -> outro (265.57) -> last sung note 274.89, drums out 276.3, last "
         "chord rings to ~278.2, talk from 278.6 (vocal stem jumps, other stem -17 dB).")
VOICES = ("From GoPro2 face-on frames (mouths at the mics): the verses are the bassist's (f0 150-300 Hz); the hook and choruses are "
          "led by the keys player (high, f0 ~400-720 Hz) with the bassist on harmony; the guitarist does not sing. No whisper file "
          "for 06; the lyric file is partly mis-aligned, so line times come from its 'ok' lines plus the vocal stem.")
PACING = ("intro 1-2 bar roll call (1.9-3.7 s); hook and choruses 2-bar shots (3.7 s) with 1-bar accents; verses 2-3 bars "
          "(3.7-5.6 s) with drifts and slow pushes; solo 1-2 bars; drum break 1 bar each; breakdown one 7.45 s still-ish shot; "
          "build shortening 3.7 -> 1.9 -> 1.9 s into the peak bar; the ending one 6.8 s wide with the fade.")

exec(open(r'$VIBECUT_SHOW_ROOT\_derived\check\director\06_frames\build06.py', encoding='utf-8').read())
