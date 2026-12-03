p = r'$VIBECUT_SHOW_ROOT\lyric_fx\lyric_fx_02.py'
s = open(p, encoding='utf-8').read()
rep = [
('''    wins = []
    if t >= EXPLODE:''', '''    wins = []
    if CLIMAX0 <= t:                                      # a few early sparks over the held chord
        wins.append((CLIMAX0, EXPLODE, 4.0, 0, 13))
    if t >= EXPLODE:'''),
('''    climax = t >= EXPLODE                                  # the only time anything touches her outline
    if not climax:
        return''', '''    climax = t >= CLIMAX0                                  # her one climax effect (plus the earlier spotlight)
    if not climax:
        return'''),
('''    ride = 0.85 + 0.15 * vocal(t)                           # after the white-hot frames the glow rides the vocal
    lime_a, red_a = ride, ride''', '''    ride = 0.85 + 0.15 * vocal(t)                           # after the white-hot frames the glow rides the vocal
    lime_a, red_a = ride, ride
    if t < EXPLODE:                                        # the build over the held chord: lime only, 0 -> 80 %
        lime_a, red_a = 0.80 * cl((t - CLIMAX0) / (CLIMAX_FULL - CLIMAX0)), 0.0'''),
('''    hot = climax and frames_since(t, EXPLODE) < 2''', '''    hot = 0 <= frames_since(t, EXPLODE) < 2'''),
('''SPOT = (136.63, 138.67)''', '''SPOT = (136.63, 138.67)
CLIMAX0, CLIMAX_FULL = 177.70, 178.80                     # the climax rim builds over the held chord, bursts at 178.92'''),
]
for a, b in rep:
    assert a in s, a[:50]
    s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('ok')
