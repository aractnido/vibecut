# Shot list for 10 (exec'd by plan_10.py). (start, camera|panels, kind, subject, section, cut_on, why); end = next start.
# A CAPPELLA INTRO (0-8.34): voices alone (drums -60 dB), intensity 0.37-0.54
add(0.00, "GoPro1", "WIDE_IN", "band", "a cappella intro", "song start",
    "'Shot through the heart / and you're to blame': voices alone (drums stem -60 dB, intensity 0.37-0.47, the quietest bars of the song). The song breathes, so one slow servo push (0.04 log/s) on the whole stage; the guitarist sings at the centre mic. GoPro2 is blocked by a woman's head until ~33 s.")
add(6.38, "GoPro2", "V:keys", "keys", "a cappella intro", "stab 6.38 (crunch -38 -> -12 dB)",
    "'Darlin', you give love': the first band stab (crunch +26 dB): cut ON it to the keys player face-on, the only clear member left of the woman in front of GoPro2.")
add(7.36, "GoPro1", "V:drums", "drums", "a cappella intro", "drum hit 7.36 (accent +8.2 dB)",
    "'A bad name': the drum hit (accent 8.2 dB, the biggest of the intro): the drummer for the one beat before the band lands. Tight 1.8x is allowed (< 2 s, drummer).")
# INTRO RIFF (8.34-31.79): band in, intensity 0.63-0.70, one-bar cuts
add(8.34, "GoPro1", "V:guitar", "guitar", "intro riff", "bar 4 downbeat 8.34 (band in: drums -60 -> -14 dB, crunch -4)",
    "The band lands (intensity 0.54 -> 0.63): the riff's player as a portrait.")
add(10.29, "GoPro2", "V:bass", "bass", "intro riff", "bar 5 downbeat 10.29",
    "The 'whoa' (high E5 10.11-11.70) over the riff: the bassist face-on (right of the woman blocking GoPro2).")
add(12.25, "GoPro1", "MED:guitar+keys>bass+drums", "guitar+keys+drums+bass", "intro riff", "bar 6 downbeat 12.25 (riff alone, vocals out)",
    "Vocals out, the riff carries it (crunch -0.9 dB): a side medium drifting from the guitarist to the bassist and the drummer behind him (servo drift, one bar).")
add(14.20, "P:GoPro1:guitar|GoPro2:bass", "guitar+bass", "intro riff", "bar 7 downbeat 14.20",
    "Two angles, the two string players: guitarist side | bassist front.")
add(16.16, "GoPro1", "WIDE_IN", "band", "intro riff", "bar 8 downbeat 16.16 (fill, 11 onsets)",
    "Fill into the second half of the riff: the whole stage and the BAND sign, slow push, two bars.")
add(20.06, "GoPro2", "V:keys", "keys", "intro riff", "bar 10 downbeat 20.06 (0.683)",
    "Keys face-on.")
add(22.01, "GoPro1", "V:bass", "bass", "intro riff", "bar 11 downbeat 22.01",
    "The bassist whole, from the side.")
add(23.96, "GoPro1", "V:guitar", "guitar", "intro riff", "bar 12 downbeat 23.96 (fill, 18 onsets)",
    "The drum fill (18 onsets, the busiest intro bar) into the turnaround: the guitarist who plays it. Same camera, clear change of subject from the bassist.")
add(25.92, "GoPro2", "V:bass", "bass", "intro riff", "bar 13 downbeat 25.92",
    "Bassist face-on.")
add(27.88, "GoPro1", "MED:guitar+keys>guitar+keys", "guitar+keys", "intro riff", "bar 14 downbeat 27.88",
    "Guitar and keys together, side medium, two bars before the verse.")
# VERSE 1 (31.79-47.41): the bassist sings; slower
add(31.79, "GoPro2", "V:bass", "bass", "verse 1", "bar 16 downbeat 31.79 (voice ~32.5)",
    "'An angel's smile / is what you sell': the singer face-on, in the breath before his entry (vocals -36 -> -6 dB). 3.9 s still.")
add(35.70, "GoPro1", "MED:bass+drums>bass+drums", "bass+drums", "verse 1", "bar 18 downbeat 35.70 (accent 3.9 dB)",
    "'You promise me heaven, then put me through hell': the singer at his mic from the side, the drummer behind him. 5.9 s.")
add(41.56, "GoPro1", "WIDE_OUT", "band", "verse 1", "bar 21 downbeat 41.56",
    "'Chains of love got a hold on me / when passion's a prison': the stage, slow pull out (format/subject change from the medium).")
# PRE-CHORUS 1 (47.41-63.04): tighten bar by bar
add(47.41, "P:GoPro1:guitar|GoPro2:bass", "guitar+bass", "pre-chorus 1", "bar 24 downbeat 47.41 (fill 15 onsets, intensity 0.758)",
    "'Whoa, you're a loaded gun': both singers at their mics, two angles.")
add(51.34, "GoPro2", "BAND_IN", "band", "pre-chorus 1", "bar 26 downbeat 51.34 (fill 13 onsets)",
    "The band from the room with the sign, slow push; GoPro2 is clear of the woman now.")
add(55.26, "GoPro1", "V:guitar", "guitar", "pre-chorus 1", "bar 28 downbeat 55.26 (voice back 55.9)",
    "'Whoa, there's nowhere to run'.")
add(59.15, "GoPro2", "V:keys", "keys", "pre-chorus 1", "bar 30 downbeat 59.15 (accent 1.3)",
    "'No one can save me'.")
# CHORUS 1 (63.04-84.66)
add(63.04, "P:GoPro1:guitar|GoPro2:keys|GoPro1:bass", "guitar+keys+bass", "chorus 1", "bar 32 downbeat 63.04 (drums -12 dB crash)",
    "'Shot through the heart': the three voices of the chorus side by side (GoPro1 | GoPro2 | GoPro1, no two adjacent panels from the same picture).")
add(66.98, "GoPro2", "BAND_OUT", "band", "chorus 1", "bar 34 downbeat 66.98",
    "'You give love a [...]': the room's view, slow pull out.")
add(70.91, "GoPro1", "MED:guitar+keys>bass+drums", "guitar+keys+drums+bass", "chorus 1", "bar 36 downbeat 70.91",
    "'I play my part / and you play your game': side medium drifting from the guitarist to the bassist (each sings a half).")
add(74.83, "GoPro2", "V:bass", "bass", "chorus 1", "bar 38 downbeat 74.83",
    "'You give love a [...]' face-on.")
add(78.74, "GoPro2", "THREE:guitar", "guitar+drums", "chorus 1 tag", "bar 40 downbeat 78.74",
    "'You give love... a [...]' tag: guitar face-on, slow push.")
add(82.69, "GoPro1", "WIDE", "band", "chorus 1 tag", "bar 42 downbeat 82.69",
    "'Bad name' lands; the stage still before the riff.")
# RIFF BREAK (84.66-92.49): vocals out, one-bar cuts
add(84.66, "GoPro1", "V:guitar", "guitar", "riff break", "bar 43 downbeat 84.66 (fill 18 onsets, vocals -48 dB)",
    "Vocals out, the riff returns: the guitarist portrait.")
add(86.63, "GoPro1", "V:keys", "keys", "riff break", "bar 44 downbeat 86.63 (accent 2.4)",
    "Keys from the side, behind the guitarist.")
add(88.58, "GoPro2", "V:bass", "bass", "riff break", "bar 45 downbeat 88.58",
    "Bassist face-on (clear of the crowd at 89 s).")
add(90.53, "GoPro1", "WIDE", "band", "riff break", "bar 46 downbeat 90.53 (crunch +0.3 dB peak)",
    "Last riff bar: the whole stage still (GoPro2 has a woman's face in the foreground here).")
# VERSE 2 (92.49-108.15): the bassist sings
add(92.49, "GoPro1", "MED:bass+drums>bass+drums", "bass+drums", "verse 2", "bar 47 downbeat 92.49 (voice 92.4)",
    "'Paint your smile on your lips / blood red nails on your fingertips': the singer from the side, 5.9 s.")
add(98.36, "GoPro2", "V:keys", "keys", "verse 2", "bar 50 downbeat 98.36",
    "'A school boy's dream, you act so shy': keys face-on (a woman's head covers the bass side of GoPro2 98-108 s).")
add(102.28, "GoPro1", "V:bass", "bass", "verse 2", "bar 52 downbeat 102.28",
    "'Your very first kiss was your first kiss goodbye': the singer's portrait on the line's sting.")
# PRE-CHORUS 2 (108.15-123.69)
add(108.15, "P:GoPro2:guitar|GoPro1:bass", "guitar+bass", "pre-chorus 2", "bar 55 downbeat 108.15 (accent 1.5)",
    "'Whoa, you're a loaded gun': the two singers, the other way round from pre-chorus 1 (front | side).")
add(112.06, "GoPro1", "WIDE_IN", "band", "pre-chorus 2", "bar 57 downbeat 112.06",
    "The vocal gap (vocals -31 dB in bar 58): the stage, slow push.")
add(115.96, "GoPro1", "V:guitar", "guitar", "pre-chorus 2", "bar 59 downbeat 115.96 (voice back, accent 2.5)",
    "'Whoa, there's nowhere to run', two bars.")
add(119.84, "GoPro2", "V:bass", "bass", "pre-chorus 2", "bar 61 downbeat 119.84",
    "'No one can save me'.")
add(121.77, "GoPro1", "V:drums", "drums", "pre-chorus 2", "bar 62 downbeat 121.77 (fill)",
    "'The damage is done' over the drum fill: the drummer.")
# CHORUS 2 (123.69-141.27)
add(123.69, "P:GoPro2:keys|GoPro1:guitar|GoPro2:bass", "keys+guitar+bass", "chorus 2", "bar 63 downbeat 123.69",
    "'Shot through the heart': the three voices again, mirrored cameras from chorus 1.")
add(127.58, "GoPro1", "WIDE_IN", "band", "chorus 2", "bar 65 downbeat 127.58",
    "'You give love a [...]': the stage, push.")
add(131.51, "GoPro2", "V:guitar", "guitar", "chorus 2", "bar 67 downbeat 131.51 (accent 1.9)",
    "'I play my part'.")
add(133.47, "GoPro1", "V:bass", "bass", "chorus 2", "bar 68 downbeat 133.47",
    "'And you play your game'.")
add(135.42, "GoPro2", "BAND_OUT", "band", "chorus 2", "bar 69 downbeat 135.42",
    "'You give love a [...]': the room's view, pull out.")
add(139.32, "GoPro1", "V:guitar", "guitar", "chorus 2 tag", "bar 71 downbeat 139.32",
    "'You give love, oh' into the solo: the guitarist.")
# SOLO (141.27-160.86): the guitarist, one-bar cuts
add(141.27, "GoPro2", "THREE:guitar", "guitar+drums", "solo", "bar 72 downbeat 141.27 (vocals out)",
    "The solo starts: the soloist face-on, push.")
add(143.24, "GoPro1", "V:guitar", "guitar", "solo", "bar 73 downbeat 143.24 (intensity 0.835, 22 onsets)",
    "The solo's peak bar: the soloist's portrait from the side.")
add(145.21, "GoPro1", "V:drums", "drums", "solo", "bar 74 downbeat 145.21",
    "The drummer under the solo.")
add(147.17, "GoPro2", "V:keys", "keys", "solo", "bar 75 downbeat 147.17 (scream A#5 147.02)",
    "The scream over the solo: keys face-on.")
add(149.14, "GoPro1", "WIDE_IN", "band", "solo", "bar 76 downbeat 149.14 (intensity dips 0.66)",
    "The solo's second half: the stage, two bars, push.")
add(153.03, "GoPro1", "V:guitar", "guitar", "solo", "bar 78 downbeat 153.03",
    "The soloist from the side (a head covers him on GoPro2 here).")
add(154.98, "GoPro1", "V:drums", "drums", "solo", "bar 79 downbeat 154.98 (fill 21 onsets, 0.771)",
    "The big drum fill: the drummer tight (1.8x, < 2 s).")
add(156.92, "P:GoPro2:guitar|GoPro1:bass", "guitar+bass", "solo", "bar 80 downbeat 156.92",
    "Soloist front | bassist side.")
add(158.89, "GoPro2", "BAND_IN", "band", "solo", "bar 81 downbeat 158.89 (scream A5 159.35)",
    "The scream into the breakdown: the band from the room.")
# BREAKDOWN (160.86-176.6): guitar out, intensity 0.57 -> 0.43, then the drums build
add(160.86, "GoPro1", "WIDE", "band", "breakdown", "bar 82 downbeat 160.86 (crunch -1 -> -25 dB)",
    "The collapse: guitar out, voices and drums only ('Oh, shot through the heart'), intensity 0.57 -> 0.43. One cut to a still wide and hold: everyone claps with arms up.")
add(164.79, "GoPro2", "ROOM", "band+crowd", "breakdown", "bar 84 downbeat 164.79 (0.437, the lowest bar)",
    "'You give love a [...]': the room from behind, the crowd clapping overhead with the band, still. The only crowd shot.")
add(168.61, "GoPro1", "V:bass", "bass", "breakdown build", "mix hit 168.61 (+8.3 dB): drums back",
    "The drums kick back in (mix hit +8.3 dB, intensity 0.43 -> 0.63): cut ON the hit, 'I play my part'.")
add(170.73, "GoPro2", "V:guitar", "guitar", "breakdown build", "bar 87 downbeat 170.73",
    "'And you play your game' (onsets 14).")
add(172.71, "GoPro1", "V:keys", "keys", "breakdown build", "bar 88 downbeat 172.71 (onsets 18)",
    "'You give love a [...]' (onsets 18).")
add(174.65, "GoPro1", "V:drums", "drums", "breakdown build", "bar 89 downbeat 174.65 (24 onsets)",
    "The build's top bar (24 onsets): the drummer, half bar.")
add(175.62, "GoPro2", "V:bass", "bass", "breakdown build", "bar 89 beat 3 175.62",
    "Half-bar cut into the release.")
# FINAL CHORUS (176.6-192.22)
add(176.60, "GoPro1", "WIDE_IN", "band", "final chorus", "bar 90 downbeat 176.60 (crunch -14 -> -5 dB, intensity 0.744)",
    "The release: the full band back, 'Shot through the heart'. The whole stage, push.")
add(180.49, "GoPro2", "THREE:guitar", "guitar+drums", "final chorus", "bar 92 downbeat 180.49",
    "'You give love a [...]': front medium, push.")
add(184.40, "P:GoPro2:keys|GoPro1:bass", "keys+bass", "final chorus", "bar 94 downbeat 184.40 (accent 1.5)",
    "'I play my part / and you play your game': keys front | bassist side.")
add(188.31, "GoPro1", "V:guitar", "guitar", "final chorus", "bar 96 downbeat 188.31",
    "'You give love a [...]'.")
add(190.26, "GoPro2", "BAND_IN", "band", "final chorus", "bar 97 downbeat 190.26",
    "The band from the room into the outro.")
# OUTRO (192.22-219.43): 'you give love' call and response, 2-bar shots
add(194.17, "GoPro1", "V:drums", "drums", "outro", "bar 99 downbeat 194.17",
    "Drummer.")
add(196.12, "GoPro2", "V:bass", "bass", "outro", "bar 100 downbeat 196.12 (voice 195.96)",
    "'You give love' face-on.")
add(199.99, "GoPro1", "MED:guitar+keys>guitar+keys", "guitar+keys", "outro", "bar 102 downbeat 199.99",
    "'You give love... (bad name)': guitar and keys from the side.")
add(203.87, "GoPro2", "V:keys", "keys", "outro", "bar 104 downbeat 203.87 (voice 203.8)",
    "Keys face-on.")
add(205.80, "GoPro1", "V:bass", "bass", "outro", "bar 105 downbeat 205.80",
    "Bassist whole.")
add(207.74, "P:GoPro2:guitar|GoPro1:drums", "guitar+drums", "outro", "bar 106 downbeat 207.74 (accent 2.1)",
    "Guitar front | drums side.")
add(211.60, "GoPro1", "WIDE_IN", "band", "outro", "bar 108 downbeat 211.60",
    "The stage, push.")
add(215.52, "GoPro2", "THREE:bass", "bass+drums", "outro", "bar 110 downbeat 215.52",
    "'You give love (bad name)': front medium on the bass side, push.")
# CLIMAX (217.47-225.25): tightening to the peak bar 223.31
add(217.47, "P:GoPro2:guitar|GoPro1:keys|GoPro2:bass", "guitar+keys+bass", "climax", "bar 111 downbeat 217.47",
    "Three voices, building.")
add(219.43, "GoPro1", "V:bass", "bass", "climax", "bar 112 downbeat 219.43 (0.743, long note 219.86)",
    "The long 'love' (219.86-222.54): half-bar cuts start; the bassist from the side (a woman walks into GoPro2 here).")
add(220.40, "GoPro1", "V:guitar", "guitar", "climax", "bar 112 beat 3 220.40 (accent 0.8)",
    "Guitarist.")
add(221.37, "P:GoPro1:drums|GoPro2:keys|GoPro1:bass|GoPro2:guitar", "band", "climax", "bar 113 downbeat 221.37 (0.776)",
    "The full band row, four panels, the only time in the song, one bar before the peak.")
add(223.31, "GoPro1", "V:drums", "drums", "climax", "bar 114 downbeat 223.31 (intensity 1.0, 43 drum onsets)",
    "The song's peak bar is a drum fill (43 onsets): the drummer, tight 1.8x (< 2 s).")
# ENDING (225.25-232.4): chord hold, a cappella 'bad name', final hit 229.62, wail, fade
add(225.25, "GoPro1", "WIDE", "band", "ending", "bar 115 downbeat 225.25 (drums -15 -> -36 dB)",
    "The drums drop out on the held chord: one cut to the still wide and hold through the a cappella 'you give love a...' (227.18), the final hit 229.62 and the last wail (to 231.84). Stillness is the effect. Fade 228.9-232.4, before 'thank you' at 232.48.")
