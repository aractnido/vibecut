p = r'$VIBECUT_SHOW_ROOT\_derived\check\director\06_frames\plan06.py'
s = open(p, encoding='utf-8').read()
add = '''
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
'''
marker = "\nexec(open("
s = s.replace(marker, add + marker, 1)
open(p, 'w', encoding='utf-8').write(s)
