# Shot list for 15 Creep, executed by build_plan.py: s(time, camera, framing, move, rate log/s, subject, why, **extras)
# ---------------- INTRO 0-22.8 ----------------
s(0.00, "gopro1", "WIDE", "in", 0.021, "SINGER", "Opens from black (fade 0-2.62 = to bar 0) on GoPro1: the band leader at his mic dedicating the song to Phone1 (on tape), the band behind him against the truss lamps = the official's band-in-silhouette opening (official shot 1, 0-6.6 on our time, zoom 0.04/s).", fade_in=2.62)
s(5.78, "nikon", "GUITAR_HANDS", "in", 0.07, "GUITAR_INSERT", "Guitar transient 5.78 (+10.6 dB, drums in): hard cut ON it to the guitarist hands on the arpeggio (official 2nd shot = guitar insert, 6.6-11.7).")
s(10.18, "c1", "DRUMS", "out", 0.05, "DRUMMER", "Bar 3 (0.50): a different player each bar as in the official intro; the drummer from Phone1's phone, the only angle that sees him clearly (the Nikon has him behind the guitarist).")
s(12.70, "nikon", "PHONE3", "in", 0.06, "GUITARIST2", "Bar 4 (0.46): Phone3 at the keys (official GUITARIST2, 11.7-14.4).")
s(15.23, "gopro2", "WIDE", "in", 0.05, "WIDE_FROM_CROWD", "Bar 5 (0.43): the room from behind the audience, heads in silhouette, BAND sign (official stage-from-the-crowd grammar).")
s(17.67, "gopro1", "BASS", "out", 0.04, "BASSIST", "Mix hit 17.67 (+8.8 dB), 2 frames before bar 6: hard cut ON it to the band leader with the bass (official BASSIST 19.5-21.6).")
s(20.28, "c1", "BASS_MS", "in", 0.05, "SINGER", "Bar 7 (0.23), the bar before the first line: her view of him at the mic (official ends the intro on the singer, 21.6-24.7).")
# ---------------- VERSE 1 22.8-53.66 ----------------
s(22.80, "nikon", "BASS_MCU", "in", 0.07, "SINGER", "Verse 1 downbeat (bar 8), 0.6 s before the first line (23.4): the band leader frontal MCU. One shot per bar as in the official verse (median 2.6 s, zoom 0.07/s).")
s(25.36, "gopro1", "BASS", "out", 0.05, "SINGER", "Bar 9: line 2 (24.92) continues on his profile at the mic.")
s(27.92, "c1", "BASS_MS", "in", 0.06, "SINGER", "Bar 10: her view on the 'angel' line (29.64), the dedication's she/he.")
s(30.48, "nikon", "FLARE", "in", 0.12, "FLARE_SILHOUETTE", "Bar 11, 0.66 s: truss lamps + sign as a flare insert (official flare 29.0-30.9) leading into the guitar hit.")
s(31.14, "gopro1", "GUITAR", "in", 0.07, "GUITARIST", "Guitar transient 31.14 (+11.5 dB): hard cut ON it to the guitarist (official guitarist 35.4).")
s(33.04, "nikon", "BASS_MS", "in", 0.07, "SINGER", "Bar 12 (0.22): back to the singer, frontal.")
s(35.61, "gopro2", "WIDE", "in", 0.05, "WIDE_FROM_CROWD", "Bar 13: no lyric 35.68-38.47, the room breathes, stage from behind the crowd.")
s(38.19, "gopro1", "BASS", "out", 0.05, "SINGER", "Bar 14: the 'skin' line at 38.47.")
s(40.76, "nikon", "PHONE3", "in", 0.06, "GUITARIST2", "Bar 15, no lyric: Phone3 (the official has the drummer here, 40.2-42.3; the drummer is hidden on the Nikon and Phone1-01 is panning around at this point).")
s(43.33, "nikon", "BASS_MCU", "in", 0.07, "SINGER", "Bar 16, the 'feather' line (43.91): frontal MCU (other member, other side of the Nikon frame than the Phone3 crop: not a jump cut).")
s(45.91, "gopro1", "GUITAR", "out", 0.05, "GUITARIST", "Bar 17 (0.42), accent 47.85 (+3.6 dB) inside: the guitarist (official guitarist 47.5-50.0).")
s(48.49, "gopro2", "WIDE", "in", 0.06, "WIDE_FROM_CROWD", "Bar 18, 'In a beautiful world' (48.79): the whole room.")
s(51.08, "nikon", "GUITAR_HANDS", "in", 0.08, "GUITAR_INSERT", "Bar 19 (0.52, the swell into the pre-chorus): guitar insert (official 50.2-52.6).")
# ---------------- PRE 1 53.66-64.11 ----------------
s(53.66, "c2", "BASS_MCU", "in", 0.08, "SINGER", "Pre-chorus 1 downbeat (bar 20, 0.23), 0.44 s before 'I wish I was special' (54.1): Phone1's phone takes over (her view, Gold).")
s(56.27, "nikon", "FLARE_R", "in", 0.15, "FLARE_SILHOUETTE", "Bar 21 (0.45): flare silhouette run-up to the first blast (official 56.3-57.5).")
s(57.98, "gopro1", "GUITAR", "in", 0.15, "GUITARIST", "BLAST 1 at 57.98 (+12.7 dB, off the beat): hard cut ON the hit, 3 white frames.", flash=3)
s(58.89, "nikon", "BASS_MS", "in", 0.09, "SINGER", "Bar 22, intensity 0.11 = the hush before the storm; the hinge line 'so ... special' (59.1-61.42) in one held singer shot (official 57.5-62.3).")
s(62.20, "gopro1", "GUITAR", "in", 0.20, "GUITARIST", "BLAST 2 at 62.20 (+16.4 dB, the biggest hit of the song; bar 23 = 0.82): 3 white frames, then 0.3-0.7 s shots (official 62.3-64.3).", flash=3)
s(62.50, "c2", "GUITAR", "in", 0.20, "GUITARIST", "Blast run, 0.6 s: the guitarist from Phone1's side.")
s(63.10, "nikon", "FLARE", "in", 0.20, "FLARE_SILHOUETTE", "Blast run, accent 63.46 (+4.3 dB) inside: lamps flare, 2 white frames.", flash=2)
s(63.84, "gopro2", "WIDE", "static", 0, "FLASH", "BLAST 3 at 63.84 (+14.1 dB): pure white-out for the 8 frames to the chorus downbeat (official 62.6-64.3 holds 9 flash frames).", whiteout=True)
# ---------------- CHORUS 1 64.11-84.96 ----------------
s(64.11, "nikon", "ROOM", "in", 0.15, "WIDE_FROM_CROWD", "Chorus 1 downbeat (bar 24, 0.67): lands on the stage seen through the audience, crushed to silhouettes (official lands on the crowd after the blasts).", silhouette=True)
s(65.52, "c2", "BASS_MCU", "in", 0.15, "SINGER", "Guitar blast 4 at 65.52 (+11.0 dB): hard cut ON it, 2 white frames; the 'creep' line (64.58-70.91).", flash=2)
s(66.72, "gopro1", "GUITAR", "in", 0.18, "GUITARIST", "Bar 25 (0.75): the guitarist, one beat.")
s(67.373, "nikon", "BASS_MCU", "in", 0.15, "SINGER", "Singer, 3 beats (official chorus: singer 61 %, shots ~0.75 s).")
s(69.33, "g1s", "CROWD", "in", 0.15, "CROWD", "Bar 26 (0.64): the dancing audience beside the stage, whole group, from GoPro1's original left half (the band leader's pick for crowd shots; official crowd inserts), 2 white frames.", flash=2)
s(69.985, "c2", "BASS_MCU", "out", 0.15, "SINGER", "'weirdo' (70.97).")
s(71.295, "nikon", "GUITAR_MCU", "in", 0.20, "GUITARIST", "One beat of the guitarist.")
s(71.95, "c2", "BASS_MCU", "out", 0.15, "SINGER", "Bar 27 (0.59), the 'what the hell' line (72.19).")
s(73.255, "nikon", "FLARE", "in", 0.20, "FLARE_SILHOUETTE", "Accent 73.26 (+4.0 dB): flare with 3 white frames.", flash=3)
s(73.907, "g1s", "CROWD", "out", 0.15, "CROWD", "Crowd, one beat.")
s(74.56, "nikon", "BASS_CU", "in", 0.15, "SINGER", "Bar 28 (0.59): singer CU.")
s(75.86, "c2", "GUITAR", "in", 0.20, "GUITAR_INSERT", "Guitar insert, 2 white frames.", flash=2)
s(76.51, "g1s", "CROWD", "in", 0.15, "CROWD", "Crowd, one beat.")
s(77.16, "c2", "GUITAR", "in", 0.15, "GUITARIST", "Bar 29 (0.73): the guitarist, 2 beats.")
s(78.46, "nikon", "ROOM", "in", 0.15, "WIDE_FROM_CROWD", "Stage through the silhouetted audience, 2 beats.", silhouette=True)
s(79.76, "c2", "BASS_MCU", "in", 0.12, "SINGER", "Bar 30 (0.71): 'I don't belong here' (80.56-82.28) gets a whole bar on her view (official singer 79.1-81.7).")
s(82.36, "gopro1", "BASS", "out", 0.10, "SINGER", "Bar 31, 0.83 = chorus 1 peak: 4 white frames (official 81.7-85.1 singer with 16 flash frames).", flash=4)
s(83.66, "nikon", "BASS_CU", "out", 0.15, "SINGER", "Pulls out of the chorus.")
# ---------------- VERSE 2 84.96-116.5 ----------------
s(84.96, "c2", "BASS_MS", "in", 0.10, "SINGER", "Verse 2 downbeat (bar 32), 0.49 s before the first line (85.45).")
s(87.59, "gopro1", "GUITAR", "in", 0.08, "GUITARIST", "Bar 33 (0.62): the guitarist (official guitarist 87.5-89.9).")
s(90.21, "nikon", "BASS_MCU", "in", 0.12, "SINGER", "Bar 34 (0.23), the 'control' line (90.72).")
s(91.91, "c2", "GUITAR", "in", 0.12, "GUITAR_INSERT", "Mix hit 91.91 (+8.1 dB): cut ON it (official insert 92.1-94.6).")
s(94.145, "gopro1", "BASS", "out", 0.06, "SINGER", "Accent 94.15 (+3.7 dB): the 'perfect body' line (92.42-98.03).")
s(97.425, "nikon", "PHONE3", "in", 0.10, "GUITARIST2", "Phone3 (official GUITARIST2 97.2-98.7).")
s(99.39, "c2", "BASS_MCU", "out", 0.10, "SINGER", "The 'perfect soul' line (98.21-103.41).")
s(102.672, "gopro1", "GUITAR", "in", 0.15, "GUITARIST", "One beat of the guitarist (official 102.5-102.8).")
s(103.33, "gopro2", "WIDE", "in", 0.08, "WIDE_FROM_CROWD", "Bar 39 (0.18): stage from behind the crowd (official 102.8-106.3).")
s(105.95, "nikon", "BASS_MCU", "in", 0.12, "SINGER", "Bar 40 (0.15, quietest of verse 2), the 'notice' line (106.43).")
s(108.59, "c2", "GUITAR", "in", 0.20, "GUITAR_INSERT", "Bar 41 (0.32): three quick inserts then a flare (official 108.0-110.3).")
s(108.92, "nikon", "BASS", "in", 0.20, "GUITAR_INSERT", "the band leader's hands on the bass, 0.33 s.")
s(109.248, "gopro1", "FLARE", "in", 0.12, "FLARE_SILHOUETTE", "His head and mic against the lamps, 4 white frames (official flare with 18 flash frames at 108.9).", flash=4)
s(110.562, "c2", "BASS_MCU", "in", 0.10, "SINGER", "The 'not around' line (108.29-113.22).")
s(113.86, "nikon", "GUITAR_MCU", "in", 0.15, "GUITARIST", "Bar 43 (0.14): one beat of the guitarist (official 113.8-114.1).")
s(114.52, "gopro1", "BASS", "out", 0.06, "SINGER", "Singer into the pre-chorus (official singer 114.1-118.2).")
# ---------------- PRE 2 116.5-126.94 ----------------
s(116.50, "nikon", "BASS_MS", "in", 0.08, "SINGER", "Pre-chorus 2 downbeat (bar 44, 0.33), 0.56 s before the 'special' line (117.06).")
s(119.98, "gopro1", "GUITAR", "in", 0.15, "GUITARIST", "BLAST at 119.98 (+13.1 dB): hard cut ON the hit, 3 white frames; the guitarist (official guitarist head-banging 119.5-121.7).", flash=3)
s(121.72, "c2", "BASS_MCU", "in", 0.15, "SINGER", "Bar 46 (0.23): 'I wish I was special' (122.16).")
s(123.025, "nikon", "BASS_CU", "in", 0.15, "SINGER", "Singer CU (official singer x3 121.7-124.4).")
s(124.33, "gopro1", "GUITAR", "in", 0.20, "GUITARIST", "Bar 47: intensity jumps 0.23 -> 0.64, the build.")
s(124.983, "nikon", "FLARE", "in", 0.20, "FLASH", "White-haze flare run into the blast (official flash 124.7-126.7, 10 white frames).", flash=10)
s(126.81, "gopro2", "WIDE", "in", 0.15, "WIDE_FROM_CROWD", "BLAST at 126.81 (+11.0 dB), 0.13 s before the chorus 2 downbeat: hard cut ON it to the room (official 126.7-127.5).")
# ---------------- CHORUS 2 126.94-150.62 ----------------
s(128.45, "gopro1", "GUITAR", "in", 0.18, "GUITARIST", "BLAST at 128.45 (+14.4 dB): hard cut ON it, 4 white frames (official guitarist 127.5-128.8 + flash).", flash=4)
s(129.58, "nikon", "FLARE_R", "in", 0.20, "FLASH", "Bar 49 (0.75): flare, 3 white frames.", flash=3)
s(130.238, "c2", "GUITAR", "in", 0.20, "GUITARIST", "the guitarist (official guitarist 129.5-131.1).")
s(131.09, "nikon", "BASS_MCU", "in", 0.16, "SINGER", "Mix hit 131.09 (+8.0 dB): cut ON it to the singer (official 131.1-134.2).")
s(132.87, "c2", "BASS_MCU", "out", 0.16, "SINGER", "Singer, her view.")
s(134.19, "g1s", "CROWD", "in", 0.16, "CROWD", "Crowd insert (official four crowd shots 134.2-135.7).")
s(134.85, "nikon", "BASS_MCU", "out", 0.15, "SINGER", "Bar 51 (0.52), 'weirdo' (134.51).")
s(135.51, "gopro2", "WIDE", "in", 0.18, "WIDE_FROM_CROWD", "The room from behind, hands up.")
s(136.17, "c2", "GUITAR", "in", 0.20, "GUITAR_INSERT", "Accent 136.17 (+3.6 dB): guitar insert, 2 white frames.", flash=2)
s(136.83, "nikon", "BASS", "in", 0.20, "GUITAR_INSERT", "Bass hands (official inserts 136.1-137.2).")
s(137.49, "gopro2", "WIDE", "in", 0.12, "WIDE_FROM_CROWD", "Bar 52 (0.61), the 'what the hell' line (137.45): the room (official wide 137.2-139.4).")
s(139.455, "gopro1", "GUITAR", "in", 0.16, "GUITARIST", "Guitarist run (official 139.4-142.7, four shots).")
s(140.768, "nikon", "GUITAR_MCU", "in", 0.20, "GUITARIST", "Bar 53 (0.74).")
s(141.425, "c2", "GUITAR", "out", 0.20, "GUITARIST", "the guitarist, Phone1's side.")
s(142.083, "nikon", "GUITAR_HANDS", "in", 0.20, "GUITAR_INSERT", "4 white frames (official guitarist with 17 flash frames, 142.0-142.7).", flash=4)
s(142.74, "gopro1", "BASS", "out", 0.12, "SINGER", "Bar 54 (0.75): 'I don't belong here' (143.76) (official singer 142.7-144.5).")
s(144.713, "gopro2", "WIDE", "in", 0.12, "WIDE_FROM_CROWD", "The room (official wide 144.5-147.7).")
s(147.343, "c2", "BASS_MCU", "in", 0.16, "SINGER", "Bars 55-56, the build (0.83 at 148.0).")
s(148.655, "g1s", "CROWD", "in", 0.20, "CROWD", "Crowd, 3 white frames.", flash=3)
s(149.31, "nikon", "GUITAR_HANDS", "in", 0.20, "GUITAR_INSERT", "Insert in the breath before the bridge (official inserts 150.1).")
# ---------------- BRIDGE 150.62-168.69 ----------------
s(149.85, "c2", "BASS_MS", "in", 0.12, "SINGER", "Bridge: cut 0.05 s before 'She's running out the door' (149.90); the bridge downbeat 150.62 lies inside (official singer 150.4-155.0).")
s(153.23, "nikon", "ROOM", "in", 0.17, "WIDE_FROM_CROWD", "Bar 58 (0.77): stage through the silhouetted audience.", silhouette=True)
s(154.535, "gopro1", "GUITAR", "in", 0.18, "GUITARIST", "the guitarist, 3 white frames.", flash=3)
s(155.84, "gopro2", "WIDE", "in", 0.15, "WIDE_FROM_CROWD", "Bar 59 (0.64): the room (official wide 156.4-157.5).")
s(157.145, "nikon", "BASS_MCU", "in", 0.17, "SINGER", "'She's running out' (157.29), 2 white frames.", flash=2)
s(158.45, "c2", "GUITAR", "in", 0.20, "GUITARIST", "Bar 60, 0.88 = the bridge peak: the guitarist (official guitarist 159.2-160.3).")
s(159.73, "gopro1", "FLARE", "in", 0.20, "FLASH", "0.58 s flare + 4 white frames right before the scream.", flash=4)
s(160.31, "nikon", "BASS_CU", "in", 0.20, "SINGER", "THE SCREAM: 'run, run, run' from 160.31, inside the loudest stretch (159.5-163.5): frontal mouth-open ECU, servo in to the tightest Nikon framing (official scream ECU).", flash=3)
s(162.29, "gopro2", "WIDE", "in", 0.15, "WIDE_FROM_CROWD", "The room hears the scream (official wide 160.8-162.7).")
s(163.57, "c2", "BASS_CU", "in", 0.20, "SINGER", "Bar 62 (0.78), the scream continues to 165.47: her view, ECU, 4 white frames.", flash=4)
s(165.49, "nikon", "GUITAR_HANDS", "in", 0.20, "GUITAR_INSERT", "Quick inserts (official 165.0-165.9).")
s(165.81, "gopro1", "FLARE", "in", 0.20, "FLARE_SILHOUETTE", "Lamps flare.")
s(166.13, "gopro2", "WIDE", "in", 0.20, "WIDE_FROM_CROWD", "Bar 63 (0.71) (official wide 165.9-166.8).")
s(166.77, "nikon", "BASS_MCU", "in", 0.20, "SINGER", "Singer, one beat.")
s(167.41, "g1s", "CROWD", "in", 0.20, "FLASH", "The 'run' calls (167.51, 167.75): 4 white frames on the room (official flash 167.2-167.5 + wide 167.5-168.6).", flash=4)
s(168.05, "c2", "BASS_MCU", "in", 0.10, "SINGER", "Cut 0.06 s before 'Whatever makes you happy' (168.11): the bridge ends in a 3.8 s white-haze singer shot (official 168.6-172.2, 47 flash frames).", haze=True)
# ---------------- OUTRO VERSE, loud 168.69-186.66 ----------------
s(171.865, "gopro2", "WIDE", "in", 0.15, "WIDE_FROM_CROWD", "Bar 65 (0.80) (official wide 172.2-173.1).")
s(172.50, "g1s", "CROWD", "in", 0.15, "CROWD", "The dancing audience (official crowd 173.1-174.8).")
s(173.77, "c2", "BASS_MCU", "out", 0.10, "SINGER", "Bar 66 (0.79): singer.")
s(175.668, "nikon", "BASS_CU", "in", 0.20, "SINGER", "Tightest frontal (official scream ECU 174.8-177.1), 3 white frames.", flash=3)
s(176.935, "g1s", "CROWD", "in", 0.20, "CROWD", "Crowd (official crowd inserts 177.1-178.2).")
s(177.57, "c2", "GUITAR", "in", 0.20, "GUITAR_INSERT", "Guitar insert, 2 white frames.", flash=2)
s(178.205, "nikon", "BASS_MCU", "in", 0.15, "SINGER", "His last beat at the mic before he hands the falsetto to the room.")
s(178.70, "g1s", "CROWD", "in", 0.08, "CROWD", "THE CROWD SINGS the second falsetto (178.7-186): hard cut on the crowd's entry to the audience itself, faces to the stage, the whole group singing (GoPro1 original, left half), a slow servo in.")
s(181.45, "gopro2", "WIDE", "in", 0.12, "WIDE_FROM_CROWD", "Bar 69 = the loudest bar of the song (0.96): the same singing room from behind, hands up, the band small beyond them, 3 white frames.", flash=3)
s(182.75, "c2", "BASS_MS", "out", 0.06, "SINGER", "the band leader stepped back from the mic (Nikon pose, ~179.6-186.1) and lets them sing: her view, MS so he stays whole while he moves.")
s(184.05, "nikon", "ROOM", "in", 0.15, "WIDE_FROM_CROWD", "Bar 70 (0.87): stage through the raised hands (official wide 183.3-184.7).", silhouette=True)
s(185.355, "gopro1", "BASS", "in", 0.10, "SINGER", "He comes back to the mic (~186.1) (official singer 184.7-185.6).")
# ---------------- COLLAPSE 186.66-199.6 ----------------
s(186.66, "nikon", "ROOM", "static", 0, "WIDE_FROM_CROWD", "THE COLLAPSE at 186.66 (0.87 -> 0.39): hard cut ON the drop to a still wide, audience in silhouette. Stillness is the effect.", silhouette=True)
s(189.27, "c2", "BASS_MCU", "static", 0, "SINGER", "Long still take, 5.2 s (official long singer CUs 185.6-196.0): 'Whatever you want' (189.77).")
s(194.43, "nikon", "GUITAR_HANDS", "static", 0, "GUITAR_INSERT", "Bar 74, intensity 0.00 (the emptiest bar): a still guitar insert (official 2.9 s insert 190.8-193.0).")
s(197.46, "gopro1", "GUITAR", "in", 0.03, "GUITARIST", "Guitar transient 197.46 (+10.4 dB): cut ON it; the guitarist picks it back up (official guitarist 197.3-201.6).")
# ---------------- PRE 3 199.6-209.84 ----------------
s(199.60, "nikon", "BASS_CU", "static", 0, "SINGER", "Pre-chorus 3 downbeat (bar 76, 0.18), 0.25 s before the 'special' line (199.85): a 5.1 s static ECU as in the official (201.6-206.6).")
s(204.72, "gopro2", "WIDE", "in", 0.02, "WIDE_FROM_CROWD", "Bar 78 (0.15): the room with raised hands, nearly still (official 206.6-209.6).")
s(207.28, "c2", "GUITAR", "in", 0.03, "GUITARIST", "Bar 79 (0.16): the guitarist (official guitarist 209.6-210.5).")
# ---------------- CHORUS 3 209.84-230.81 + END ----------------
s(209.84, "gopro1", "BASS", "static", 0, "SINGER", "Chorus 3 downbeat (bar 80, 0.27), 0.34 s before 'But I'm a creep' (210.18): almost static, the singer alone (official: singer 88 %, median 2.0 s, zoom 0.05/s).")
s(212.46, "c2", "BASS_MCU", "static", 0, "SINGER", "Two bars (0.42, 0.37) still, her view.")
s(217.69, "gopro1", "FLARE", "static", 0, "FLARE_SILHOUETTE", "Bar 83 (0.31): his head and mic against the lamps (official flare 218.8-220.8).")
s(220.31, "nikon", "BASS_CU", "in", 0.02, "SINGER", "Bar 84 (0.43), the 'what the hell' line (220.21); the 219.66 accent (+5.1 dB) sits in the flare shot.")
s(222.93, "gopro2", "WIDE", "static", 0, "WIDE_FROM_CROWD", "'I don't belong here' (222.19-231.5), the thesis, quiet: the room, still (official wide 223.6-225.4).")
s(225.56, "gopro1", "BASS", "static", 0, "SINGER", "Bar 86 (0.39): his profile, still.")
s(228.18, "c2", "BASS_MCU>WIDE", "pull", 0, "SINGER", "The end: from her close view of him, one slow constant pull-out to the stage while 'don't belong' fades (bars 87-89, 0.23 -> 0.11), through the applause build (236.03), fading to black 236.03-239.10 (official last shot: 12.3 s pull-out to black).", fade_out=[236.03, 239.10])
s(239.10, "nikon", "ROOM", "static", 0, "BLACK", "Black to the song end under the applause (Phone1-02 ends 239.17).", black=True)

TOP_WHY = ("15 Creep, director draft 2026-11-27. The official 1992 video is the template (the band leader: 'we will synthetize the original video'; "
           "metadata/reference/15-official.md). Shot lengths, subject mix, flash placement and servo zooms follow it section by section on OUR "
           "beat grid (92.3 BPM, bar 2.609 s; metadata/dynamics/15.json): one shot per bar in the verses (official median 2.6 s), 0.3-1.3 s "
           "shots in the choruses / bridge / loud 'whatever' (official 0.70-0.83 s), hard cuts ON the guitar blasts (57.98, 62.20, 63.84, "
           "65.52, 119.98, 126.81, 128.45) with white flash frames, the crowd singing the second falsetto 178.7-186, a still wide ON the "
           "collapse (186.66), static long takes after it and in the last chorus, opening from black and ending in a slow pull-out to black. "
           "Every cut is plain: the song is 'soft' in check/song_style.json (28-frame dissolves) but the official has only hard cuts. "
           "Framings are 4:3 crops (the colorist's 1920x1440 picture) in frame fractions; the band leader's framings are centred on his head track "
           "(_derived/head/<Cam>/15-*.json, 'smooth'). Moves are constant-rate log zooms ('profile': 'linear_log', 'rate_log_per_s') cut "
           "mid-move; the renderer's 'move' is smootherstep today, so every moving shot lists 'continuous_zoom'. Upscale limit: the 1992 "
           "look is 2-3x softer than our cameras (colorist: reference grad p99 14.5 vs ours 27-45), so Nikon crops go to ~2.6x upscale at "
           "1440 and Phone1's to ~2.3x; GoPro1 stays within the band leader's 1.45x.")
GLOBAL_NEEDS = [
    "aspect_4_3: pillarbox 1920x1440; 'move' rects are 4:3 (the renderer fits 16:9 around a rect's centre today, so the 4:3 centre crop of that equals the rect)",
    "continuous_zoom: linear log-zoom from the first frame to the last, no ease, cut mid-move (rate per shot)",
    "phone_crop_move: crops/moves on Phone1's clips (override 'move' only applies to fixed cameras today; Phone1-01 is portrait 2160x3840, rects in display pixels)",
    "head_track_follow: the band leader's crops follow his smooth head track between from/to; Phone1-01 has no head track yet",
    "flash_frames (n white frames at a shot's head) and whiteout (whole shot white): grade effects",
    "white_haze: bloom/haze on one shot (168.05-171.87)",
    "silhouette_audience: Nikon audience region pushed to near-black, stage stays lit (region-based, never per person)",
    "fade_from_black 0-2.62, fade_to_black 236.03-239.10, black_frame 239.10-241.0",
    "face_zoom: the two tight Phone1 CUs (163.57, plus MCUs) go past the phone 65 % detail rule; accepted only because the 1992 look is softer (ask)",
    "optional step_cadence_16fps: the official's ~16 new frames/s judder (ask)",
]
