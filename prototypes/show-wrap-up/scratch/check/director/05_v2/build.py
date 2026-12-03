import json, math, copy, statistics
R = '$VIBECUT_SHOW_ROOT/'
v1 = json.load(open(R + '_derived/check/director/05-plan.v1.json'))
dyn = json.load(open(R + 'metadata/dynamics/05.json'))
L = json.load(open(R + '_derived/overnight/lyrics_05_timing.json'))
V = {s['i']: s for s in v1['shots']}
fps = v1['fps']
OFF = {'GoPro1': 0.0, 'GoPro2': 1.142}
bars = dyn['bars']; bi = dyn['bar_intensity']


def inten(a, b):
    v = [bi[k] for k, t in enumerate(bars) if a - 0.01 <= t < b - 0.01]
    if not v:
        k = max([k for k, t in enumerate(bars) if t <= a] or [0])
        v = [bi[k]]
    return round(sum(v) / len(v), 3)


def section(a, b):
    m = (a + b) / 2
    for s in v1['shots']:
        if s['start'] <= m < s['end']:
            return s['section']
    return v1['shots'][-1]['section']


S = []


def add(a, b, t, **o):
    S.append((a, b, t, o))


add(0.0, 4.24, 0)
add(4.24, 11.58, None, camera='GoPro1', subject='keys', roles_visible=['guitar', 'keys', 'bass'],
    framing='KEYS_ENTRANCE', aspect='16:9', fill=None,
    rect_start_px=[1330, 960, 3394, 2121], rect_end_px=[1600, 1010, 3429, 2039], move='servo push in',
    panels=None, needs=[], special=[],
    cut_on='riff entry 4.24 (guitar transient +23 dB, mix hit 4.25)',
    why='Keys walk-on in one unbroken shot (the band leader liked it). Frames: at 4.24 she has just stepped past the '
        'guitarist, 4.3-8 she tiptoes across centre stage, 8-9 arm up, 9.5-11 she lands at her keyboard/mic; guitar '
        'left, bass right throughout. Cut on the riff entry 4.24; a slow push 1.24x->1.40x (0.016 log/s, smootherstep) '
        'follows her to her spot; next cut on the bar-3 downbeat 11.58 after she has arrived. Intensity ~0.85, guitar alone.')
add(11.58, 15.38, 1, cut_on='bar 3 downbeat 11.58 (keys has arrived)',
    why='Guitar-alone riff: the riff owner in 4:3 after the entrance (format and subject change on the same camera, '
        '1.40x 16:9 -> 1.54x 4:3). Was v1 shot 1 at 4.24; moved so the walk-on is not split.')
add(15.38, 17.31, 4); add(17.31, 19.40, 5); add(19.40, 21.18, 6)
add(21.18, 25.52, 7); add(25.52, 29.55, 8); add(29.55, 34.55, 9)
add(34.55, 42.17, 10, cut_on='bar 15 downbeat 34.55, voice 34.74',
    why='Verse 1 opens on the singer (vertical, GoPro1 between two GoPro2 shots), held 4 bars to 42.17, the first '
        'downbeat between sung lines (gap 42.14-42.32); v1 cut at 40.26 inside the line 38.48-41.02.')
add(42.17, 46.435, 11, cut_on='bar 19 downbeat 42.17, between lines (42.14 / 42.32)',
    why='Verse 1, intensity ~0.88: guitar and drums face-on with the slow push; starts on the free downbeat 42.17 and '
        'ends on beat 46.435, the only grid point between the lines ending 46.19 and starting 46.41 (no free downbeat there).')
add(46.435, 51.64, 12, cut_on='beat 46.435 between lines (46.19 / 46.41); v1 cut 45.96 fell inside a line')
add(51.64, 57.30, 13)
add(57.30, 61.53, 14, cut_on='bar 27 downbeat 57.30 (pre-chorus 1, voice 57.70)',
    why='Pre-chorus 1 (intensity ~0.89, a line on the glass every bar): the band wide with the slow push, held 2+ bars '
        'to beat 61.53, which sits between lines (61.46 / 61.64); no downbeat inside this pre-chorus falls between lines.')
add(61.53, 66.69, 15, rect_start_px=[1546, 861, 2494, 1394], move='servo push in', framing='SINGER_FACE_ON_PUSH',
    cut_on='beat 61.53 between lines (61.46 / 61.64); bass entered 61.06',
    why='Pre-chorus 1 second half: one shot on the singer face-on (GoPro2) through the last two lines, slow push '
        '2.7x->3.16x (0.030 log/s) building into the chorus; replaces v1\'s three one-bar shots (61.06, 62.94, 64.81) '
        'that each cut inside a sung line.')
add(66.69, 70.39, 18)
add(70.39, 74.09, 19, cut_on='bar 34 downbeat 70.39 (title line ended 69.60)',
    why='Chorus 1 between the two title lines (69.60-74.21, only an untexted shout at 72.73): the band wide, 2 bars, '
        'ending on the downbeat 74.09 just before the second title line.')
add(74.09, 77.81, 20, cut_on='bar 36 downbeat 74.09, before the title line 74.21',
    why='Chorus 1 second title line 74.21-77.16 held whole on the singer face-on, 2 bars, so the glass reads; v1 cut '
        'at 75.95 inside it.')
add(77.81, 79.67, 21, cut_on='bar 38 downbeat 77.81 (voice out)',
    why='The one-bar riff between chorus 1 and verse 2, no words: the guitar in 4:3, a quick shot before the calm '
        'verse. Was v1 shot 21 at 75.95 (inside a title line); v1 shot 22 dropped.')
for i in range(23, 26):
    add(V[i]['start'], V[i]['end'], i)
add(93.49, 96.67, 26, cut_on='stab 93.49 (mix hit +9.8 dB); kept from v1: no free downbeat within a bar')
add(96.67, 100.43, 27, cut_on='bar 48 downbeat 96.67, between lines (96.69 / 96.81)',
    why='Verse 2 stays calm (v1): the drift from the guitar to the singer, moved from the stab 97.50 (inside the line 96.81-98.58) to the free downbeat 96.67 one beat earlier.')
add(100.43, 104.19, 28, cut_on='bar 50 downbeat 100.43, between lines (100.42 / 100.58)',
    why='Verse 2 last lines: the bassist face-on, moved from the stab 101.25 (inside the line 100.58-102.40) to the free downbeat 100.43; 2 bars to the pre-chorus.')
add(104.19, 111.69, 32, cut_on='bar 52 downbeat 104.19 (pre-chorus 2)',
    why='Pre-chorus 2 (intensity ~0.89; GoPro2 blocked by a woman\'s hair 104-119): one 4-bar shot on the two voices, '
        'keys and bass, with the slow drift, so the four lines on the glass read; v1 cut every bar here (107.94, 109.81 '
        'inside lines). The section downbeat 104.19 falls inside the pickup line 102.72-104.94; no free downbeat nearby, '
        'kept on the section change.')
add(111.69, 115.41, 35, cut_on='bar 56 downbeat 111.69 (chorus 2, title line 111.90)',
    why='Chorus 2 opens wide: the whole band on the downbeat with the slow push, 2 bars over the title line '
        '111.90-114.80 (1.54x -> 1.02x vs the previous shot on the same camera).')
add(115.41, 117.28, 33, cut_on='bar 58 downbeat 115.41 (no text until 119.30)')
add(117.28, 119.14, 34, cut_on='bar 59 downbeat 117.28 (no text; the shout 117.80 is untexted)')
add(119.14, 122.85, 36, cut_on='bar 60 downbeat 119.14, before the title line 119.30',
    why='Chorus 2 title line 119.30-122.20 held whole on the singer face-on (GoPro2 clear of the hair by 119.1), 2 bars.')
add(122.85, 126.55, 37, cut_on='bar 62 downbeat 122.85 (title line ended 122.20)',
    why='The bassist (backing voice) whole in a vertical slice, 2 bars, between two GoPro2 shots; covers the untexted '
        'shout 125.20 and ends before the next title line 126.80.')
add(126.55, 130.28, 38)
add(130.28, 132.14, 39, cut_on='bar 66 downbeat 130.28 (title line ended 129.70; no text until 134.10)')
add(132.14, 134.00, 40)
add(134.00, 137.72, 41)
add(137.72, 139.58, 42); add(139.58, 141.43, 43)
for i in range(44, 58):
    add(V[i]['start'], V[i]['end'], i)
add(169.26, 174.85, 58, cut_on='bar 87 downbeat 169.26 (solo end; voice returns 170.42)',
    why='Solo end into the outro: the singer face-on as her voice returns (170.42) and through the first outro line '
        '170.56-172.65, 3 bars to 174.85, the first downbeat free between lines; v1 cut at 171.13 inside that line.')
add(174.85, 180.41, 59, cut_on='bar 90 downbeat 174.85, before the line 174.98',
    why='Outro chorus, the two voices together (keys and bass), 3 bars over the lines 174.98-176.58 and 176.70-180.33 '
        '(176.70 is free but a one-bar shot under words is too fast); ends on the free downbeat 180.41.')
add(180.41, 185.97, 62, cut_on='bar 93 downbeat 180.41 (line ended 180.33)',
    why='Outro: the band wide with the slow push, 3 bars over the title line 182.46-185.36.')
add(185.97, 191.51, 61, cut_on='bar 96 downbeat 185.97 (line ended 185.36)',
    why='Outro title line 187.46-190.19 on the two voices as two panels (bass GoPro1 | keys GoPro2), 3 bars.')
add(191.51, 197.03, 64, cut_on='bar 99 downbeat 191.51 (line ended 190.19)',
    why='Outro: the drift from the guitar to the singer over the lines 192.03-193.77 and 194.43-196.25, 3 bars.')
add(197.03, 200.71, 63, cut_on='bar 102 downbeat 197.03 (accent 2.7), before the line 197.56',
    why='The drummer, who drives the outro, face-on for 2 bars over the line 197.56-199.80 (v1 had him at 185.97; '
        'moved so the voices hold the earlier lines).')
add(200.71, 204.87, 67, cut_on='bar 104 downbeat 200.71 (no text on screen: untexted shout 199.88-202.07)',
    why='The four players as four posters, 2+ bars over the line 202.21-204.46; ends on beat 204.87 between lines '
        '(204.46 / 205.53).')
add(204.87, 208.10, 68, cut_on='beat 204.87 between lines (204.46 / 205.53)',
    why='Outro: the stage over the dancers with the slow push over the line 205.95-207.78, ending on the free downbeat 208.10.')
add(208.10, 212.60, 69)
add(212.60, 217.33, 70)
add(217.33, 221.55, 71,
    why='Final chord 217.33 (bass stem -52 -> -20 dB; guitar hit 218.03): hard cut ON the chord to the band wide '
        '(the backglass lights REPLAY), slow pull back, fade 217.95-221.55. The fade ends before a short spoken phrase '
        'at ~221.7 (Whisper on the isolated vocal stem: two words 221.78-222.46; spectrogram voice burst from ~221.7); '
        'v1\'s fade to 222.2 ran into it. The earlier Whisper hits at 217.3/217.9 are hallucinations (no-speech 0.77; '
        'nothing found in a 216.5-220.5 clip).')

shots = []
for k, (a, b, t, o) in enumerate(S):
    s = copy.deepcopy(V[t]) if t is not None else {}
    moved = t is None or abs(V[t]['start'] - a) > 1e-6 or abs(V[t]['end'] - b) > 1e-6 or bool(o)
    s['from_v1'] = t
    s.update(o)
    s['i'] = k; s['start'] = round(a, 3); s['end'] = round(b, 3); s['dur'] = round(b - a, 3)
    s['start_frame'] = round(a * fps); s['end_frame'] = round(b * fps)
    cam = s['camera']
    if s.get('panels'):
        for q in s['panels']:
            q['file_t_start'] = round(a - OFF[q['camera']], 3)
        s['file_t_start'] = None
        s['rate_log_per_s'] = 0.0
    else:
        s['source_file'] = '_derived/media/%s/05-You Shook Me All Night Long.mp4' % cam
        s['file_t_start'] = round(a - OFF[cam], 3)
        rs, re_ = s['rect_start_px'], s['rect_end_px']
        zs = 1440 / (rs[3] - rs[1]); ze = 1440 / (re_[3] - re_[1])
        s['zoom_start'] = round(zs, 2); s['zoom_end'] = round(ze, 2)
        s['rate_log_per_s'] = round(abs(math.log(ze / zs)) / (b - a), 4)
    s['thumb_t'] = round((a + b) / 2, 2)
    s['section'] = 'intro riff (guitar alone): keys walk-on' if k == 1 else section(a, b)
    s['intensity'] = inten(a, b)
    s['cut'] = 'plain (hard)'
    s['changed_from_v1'] = moved
    s.setdefault('freeze', False)
    s.setdefault('special', []); s.setdefault('needs', [])
    shots.append(s)
shots[-1]['special'] = ['fade_out']; shots[-1]['needs'] = ['fade_out']

for x, y in zip(shots, shots[1:]):
    assert abs(x['end'] - y['start']) < 1e-6
assert shots[0]['start'] == 0


def under_words(s):
    return any(l['show'] != 'none' and l['t0'] < s['end'] and l['t_end'] > s['start'] for l in L)


def cut_inside(t):
    return [(l['t0'], l['t_end']) for l in L if l['show'] != 'none' and l['t0'] + 0.03 < t < l['t_end'] - 0.03]


w = [s['dur'] for s in shots if under_words(s)]
nw = [s['dur'] for s in shots if not under_words(s)]
w1 = [V[i]['dur'] for i in V if under_words(V[i])]
print('n', len(shots), 'median words', statistics.median(w), len(w), 'median no words', statistics.median(nw), len(nw),
      'v1 median words', statistics.median(w1))
print('cuts inside text lines', [(s['i'], s['start'], cut_inside(s['start'])) for s in shots if cut_inside(s['start'])])
for x, y in zip(shots, shots[1:]):
    if x['camera'] == y['camera'] and not x.get('panels') and not y.get('panels'):
        r = max(x['zoom_end'], y['zoom_start']) / min(x['zoom_end'], y['zoom_start'])
        if r < 1.5 and x['aspect'] == y['aspect']:
            print('same cam+aspect <1.5x', x['i'], y['i'], round(r, 2), x['subject'], y['subject'])
    if '9:16' in (x['aspect'], y['aspect']) and x['camera'] == y['camera']:
        print('VERT neighbour', x['i'], y['i'])
role = {'guitar': 0, 'keys': 0, 'drums': 0, 'bass': 0, 'crowd': 0}; vis = {'guitar': 0, 'keys': 0, 'drums': 0, 'bass': 0}
for s in shots:
    rr = ['guitar', 'keys', 'drums', 'bass'] if s['subject'] == 'band' else s['subject'].split('+')
    for r in rr:
        if r in role:
            role[r] += s['dur']
    for r in s.get('roles_visible', []):
        vis[r] += s['dur']
plan = {k: v for k, v in v1.items() if k != 'shots'}
plan.update({
    'version': 'v2 director revision 2026-11-30 (from v1; band leader notes)', 'n_shots': len(shots),
    'median_shot_s': round(statistics.median([s['dur'] for s in shots]), 2),
    'mean_shot_s': round(statistics.mean([s['dur'] for s in shots]), 2),
    'median_shot_under_text_s': round(statistics.median(w), 2), 'median_shot_no_text_s': round(statistics.median(nw), 2),
    'end': 221.55, 'fade_out': [217.95, 221.55],
    'fade_why': 'The chord rings to ~222.2 but a short spoken phrase starts at ~221.7 (vocal stem: Whisper 221.78-222.46 '
                'plus a spectrogram burst); the fade ends 221.55, about 5 frames before it.',
    'sway': 0,
    'sway_why': 'No held-camera sway: the shake in this song is the backglass jolting on every "shook" beat; a swaying '
                'camera would blur the joke and the words.',
    'seconds_per_role_as_subject': {k: round(v, 1) for k, v in role.items()},
    'seconds_per_role_visible': {k: round(v, 1) for k, v in vis.items()},
    'lyric_timing': '_derived/overnight/lyrics_05_timing.json (validated; show none = no text)',
    'concept': 'metadata/specs/05-concept.md: fixed pinball backglass with the sung lines, jolts on every "shook", '
               'TILT at the band stop, REPLAY on the final chord.'})
plan['structure'] = plan['structure'].replace('final chord 217.33 rings to 222.26 | talk ~222.3.',
                                              'final chord 217.33 rings to ~222.2 | spoken phrase from ~221.7.')
plan['grammar'] = ('hard plain cuts only, on bar lines, stabs, entries and hits; no dissolves, no freezes, no sway. Pace: '
                   'the keys walk-on in one 7.3 s shot, riff intro and band riff fast (v1), verses calm (v1, cuts nudged '
                   'to downbeats/beats between lines in verse 1), pre-choruses 2-4 bar holds, chorus title lines held '
                   'whole in 2-bar shots with one-bar shots only in the untexted gaps, solo one bar (v1), outro 2-3 bar '
                   'holds, the voice alone held 4.7 s still, a cut on the final chord to the band wide.')
plan['shots'] = shots
json.dump(plan, open(R + '_derived/check/director/05-plan.json', 'w'), indent=1)
print(plan['seconds_per_role_as_subject'], plan['seconds_per_role_visible'], plan['median_shot_s'], plan['mean_shot_s'])
