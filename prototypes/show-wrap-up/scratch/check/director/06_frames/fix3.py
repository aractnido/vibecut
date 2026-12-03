import re
p = r'$VIBECUT_SHOW_ROOT\_derived\check\director\06_frames\plan06.py'
s = open(p, encoding='utf-8').read()


def rep(a, b, count=1):
    global s
    if a not in s:
        raise SystemExit("missing: " + a[:80])
    s = s.replace(a, b, count)


rep('"G2_KV":     [1188, 960, 1444, 1416],', '"G2_KV":     [1222, 940, 1478, 1396],')
rep('"G2_BV":     [2165, 920, 2421, 1376],', '"G2_BV":     [2180, 920, 2436, 1376],')
rep('"G1_DV":     [2600, 1000, 3126, 1935],', '"G1_DV":     [2480, 1000, 3006, 1935],')
rep('"G2_KG":     [1150, 860, 1960, 1316],', '"G2_KG":     [1150, 860, 1960, 1316],\n "G2_GB_W":   [1500, 780, 2638, 1420],')
rep('"G2_KG_W": "keys guitar drums",', '"G2_KG_W": "keys guitar drums", "G2_GB_W": "guitar drums bass",')
rep('"G2_bass": [2090, 920, 2495, 1376], "G1_drums": [2447, 1000, 3278, 1935]',
    '"G2_bass": [2105, 920, 2510, 1376], "G1_drums": [2350, 1000, 3181, 1935]')
rep('"G2_keys": [1181, 960, 1451, 1416], "G1_bass": [2694, 955, 3406, 2155],\n     "G1_drums": [2606, 1000, 3160, 1935], "G2_bass": [2158, 920, 2428, 1376]',
    '"G2_keys": [1215, 940, 1485, 1396], "G1_bass": [2694, 955, 3406, 2155],\n     "G1_drums": [2460, 1000, 3014, 1935], "G2_bass": [2173, 920, 2443, 1376]')
rep('"G2_keys": [1215, 960, 1417, 1416], "G1_drums": [2656, 1000, 3071, 1935],\n     "G2_bass": [2192, 920, 2394, 1376]',
    '"G2_keys": [1249, 940, 1451, 1396], "G1_drums": [2530, 1000, 2945, 1935],\n     "G2_bass": [2207, 920, 2409, 1376]')

# 4: intro 13.32 -> bass+drums 16:9
rep('sh(13.32, "GoPro1", "DRUMS_VERTICAL", "G1_DV", None, "drums", "9:16", "bar 5 downbeat 13.32",\n   "Bar 5: the four-on-the-floor kick is the song\'s engine (126 BPM disco pulse): the drummer, one bar, while the bassist stands right of the kit.")',
    'sh(13.32, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD", "G1_BD_L", "bass+drums", "16:9", "bar 5 downbeat 13.32",\n   "Bar 5: the four-on-the-floor kick and the new bass line are the song\'s engine (disco pulse): the rhythm section from the side, the drummer behind the bassist; drift left 100 px.")')
# 5: hook panels
rep('sh(26.42, "panels", "TWO_VOICES_HOOK", ["G2_keys", "G1_bass"], None, "keys+bass", "panels", "B2 downbeat 26.42 (high-voice span)",\n   "Section B2: the hook goes high (high-voice span from 26.4, f0 ~420 Hz). Both singers are at their mics: keys (front, GoPro2) | bass (side, GoPro1), two angles.")',
    'sh(26.42, "panels", "THREE_FRONT_LINE_HOOK", ["G1_guitar", "G2_keys", "G1_bass"], None, "guitar+keys+bass", "panels", "B2 downbeat 26.42 (high-voice span)",\n   "Section B2: the hook goes high (high-voice span from 26.4, f0 ~420 Hz): the front line as a row, guitar (side) | keys singing (front) | bass on the harmony (side), cameras alternating.")')
# 6: verse 1 opening
rep('sh(41.38, "GoPro2", "BASS_VERTICAL_FRONT_PUSH", "G2_BV_W", "G2_BV", "bass", "9:16", "C3 downbeat 41.38 (verse)",\n   "Verse 1 (section C3, the voice drops to ~230 Hz: the bassist sings the verse): face-on, a slow push 2.8x -> 3.16x over 3 bars (0.022 log/s). Verse = longer shots.")',
    'sh(41.38, "GoPro2", "ROOM_TO_SINGER", "G2_FRONT", "G2_GB_W", "guitar+bass", "16:9", "C3 downbeat 41.38 (verse)",\n   "Verse 1 (section C3, the voice drops to ~230 Hz: the bassist sings the verse): from the room, the dancers\' heads in front, a slow servo push 1.71x -> 2.25x over 3 bars (0.049 log/s) onto the guitarist and the singing bassist. Verse = longer shots. (A man stands in front of the bassist 44-47 s on GoPro2, so no tight front portrait here.)")')
# 7: pre 1
old = s[s.index('sh(63.83, "panels", "MIRROR_SINGER_TWO_ANGLES"'):s.index('sh(67.56, "GoPro1"')]
rep(old, 'sh(63.83, "GoPro1", "BASS_DRUMS_MEDIUM", "G1_BD", "G1_BD_L", "bass+drums", "16:9", "bar 32 downbeat 63.83 (voice 64.01)",\n   "\\"\'Cause girl, I was [...]" (64.01, 66.47): the singer with the drummer behind him, 2 bars (GoPro2 is covered by a woman\'s hair 62-68 s).")\n')
# 8: 82.52
old = s[s.index('sh(82.52, "panels", "TWO_VOICES_CHORUS"'):s.index('# VERSE 2')]
rep(old, 'sh(82.52, "GoPro2", "KEYS_GUITAR_FRONT", "G2_KG", None, "keys+guitar", "16:9", "bar 42 downbeat 82.52 (loudest chorus bar 0.96)",\n   "Bar 42, the loudest chorus bar (0.96): \'can you get enough [...]' (83.84), the keys player singing with the guitarist beside her, face-on, 2 bars.")\n')
# 9: chorus 3
old = s[s.index('sh(217.04, "panels"'):s.index('sh(220.78, "GoPro1"')]
rep(old, 'sh(217.04, "panels", "THREE_ROW_GUITAR_KEYS_DRUMS", ["G1_guitar", "G2_keys", "G1_drums"], None, "guitar+keys+drums", "panels", "bar 114 downbeat 217.04",\n   "End of the chorus-3 lines into the hook: guitar (side) | keys (front) | drums (side). GoPro2\'s centre is covered by two women from ~211 s, so only its keys corner is used.")\n')
old = s[s.index('sh(231.97, "panels"'):s.index('# HOOK 235.71')]
rep(old, 'sh(231.97, "GoPro2", "BASS_VERTICAL_FRONT", "G2_BV", None, "bass", "9:16", "bar 122 downbeat 231.97",\n   "The hook ends (\'ooh\' to 231.5) and the bassist is clear again on GoPro2 (from ~231 s): his face-on portrait, 2 bars into the wordless hook.")\n')
old = s[s.index('sh(254.35, "panels"'):s.index('sh(258.07, "GoPro1"')]
rep(old, 'sh(254.35, "panels", "THREE_VOICES_ROW", ["G1_guitar", "G2_keys", "G1_bass"], None, "guitar+keys+bass", "panels", "bar 134 downbeat 254.35",\n   "\'You were made for lovin\' me\' (253.91) into \'and I can\'t get enough\' (257.66): the front line row once more, the voices on either side of the guitar, 2 bars.")\n')
open(p, 'w', encoding='utf-8').write(s)
print("ok")
