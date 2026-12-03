import json, statistics
FPS = 29.97003


def R(cx, cy, h, ar=16 / 9):
    w = round(h * ar); h = round(h); x0 = round(cx - w / 2); y0 = round(cy - h / 2)
    return [x0, y0, x0 + w, y0 + h]


K = {
 'N_wide': ('Nikon', R(1696, 1054, 1908), 'guitar keys drums bass', 'band wide'),
 'N_band': ('Nikon', R(1600, 1150, 1800), 'guitar keys drums bass', 'band'),
 'N_gb': ('Nikon', R(2050, 1005, 1350), 'guitar bass', 'guitar+bass two-shot'),
 'N_guitar_med': ('Nikon', R(1540, 840, 720), 'guitar', 'guitar medium'),
 'N_guitar_loose': ('Nikon', R(1550, 830, 900), 'guitar', 'guitar'),
 'N_bass_med': ('Nikon', R(2940, 920, 720), 'bass', 'bass medium'),
 'N_bass_loose': ('Nikon', R(2950, 880, 900), 'bass', 'bass'),
 'N_keys_med': ('Nikon', R(700, 1000, 720), 'keys', 'keys medium'),
 'N_keys_loose': ('Nikon', R(800, 980, 900), 'keys', 'keys'),
 'N_drums_gd': ('Nikon', R(1990, 1010, 720), 'drums guitar', 'drums + guitar'),
 'G1_wide': ('GoPro1', R(2468, 1371, 1543), 'guitar keys drums bass', 'side wide'),
 'G1_gk': ('GoPro1', R(2081, 1267, 935), 'guitar keys', 'guitar+keys'),
 'G1_db': ('GoPro1', R(3009, 1247, 935), 'drums bass', 'drums+bass'),
 'G1_bass': ('GoPro1', [2730, 880, 3405, 2080], 'bass', 'bass vertical'),
 'G1_guitar': ('GoPro1', [1640, 820, 2166, 1755], 'guitar', 'guitar vertical'),
 'G2_keys': ('GoPro2', R(1550, 1180, 700), 'keys guitar', 'keys+guitar'),
 'G2_gd': ('GoPro2', R(2100, 1150, 700), 'guitar drums bass', 'guitar+drums+bass'),
 'G2_stage': ('GoPro2', R(1800, 1200, 1013), 'guitar keys drums bass', 'stage wide + BAND sign'),
}
VERT = {'G1_bass', 'G1_guitar'}


def scale(r, f):
    cx = (r[0] + r[2]) / 2; cy = (r[1] + r[3]) / 2; w = (r[2] - r[0]) * f; h = (r[3] - r[1]) * f
    return [round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2)]


SEQ = [
 (0.0, 'N_wide', 'push', 'banter/pre-count 0-4.68: wide, slow push into the first blast'),
 (4.68, 'G1_gk', None, 'guitar blast 4.68 (+21.8 dB): hard cut on it, guitar+keys riff'),
 (7.30, 'N_bass_loose', None, 'riff bar 2 (.73): bass'),
 (9.36, 'G2_keys', None, 'riff bar 3: keys+guitar from the back'),
 (11.41, 'N_guitar_med', None, 'riff bar 4: guitar close'),
 (13.47, 'N_band', 'push', 'main riff explodes (.80): full band'),
 (15.49, 'G1_bass', None, 'riff .78: bass vertical (side cam, different from the Nikon before)'),
 (17.52, 'N_guitar_loose', None, 'riff .75: guitar'),
 (19.55, 'G2_gd', None, 'riff .81: guitar+drums+bass from behind the crowd'),
 (21.57, 'N_gb', 'push', 'riff .76: two-shot guitar+bass, 2 bars'),
 (25.62, 'G1_db', None, 'riff .80: drums+bass'),
 (27.65, 'N_keys_med', None, 'riff .72: keys'),
 (29.68, 'G1_wide', None, 'riff ends .70, breath before the drop'),
 (31.75, 'N_wide', 'push', 'verse 1 begins, intensity .43 -> .11: wide, slow push'),
 (35.89, 'N_gb', 'push', 'verse vocal enters 36.14 (stem): both vocalists in frame, quiet .13'),
 (40.04, 'G1_gk', 'drift', 'quiet .11-.21: 6.2 s shot, drift from guitar+keys toward keys+drums'),
 (46.25, 'N_keys_med', None, 'pre-chorus build starts (.39): shots shorten to one bar'),
 (48.33, 'N_bass_loose', 'push', 'build .27-.41: bass'),
 (50.41, 'G2_gd', None, 'build .41: guitar+drums+bass'),
 (52.49, 'N_guitar_med', 'push', 'last bar before the chorus (.30): guitar tightens'),
 (54.57, 'N_band', None, 'CHORUS hit 54.57 (.887): hard cut ON the downbeat, full band'),
 (56.62, 'G1_bass', None, 'chorus .79: bass vertical'),
 (58.68, 'N_guitar_loose', None, 'chorus .81: guitar'),
 (60.73, 'G2_keys', None, 'chorus .78: keys+guitar'),
 (62.79, 'N_gb', 'pull', 'chorus .68-.75: two-shot, 2 bars'),
 (66.86, 'G1_db', None, 'chorus .74: drums+bass'),
 (68.90, 'N_keys_loose', None, 'bar line 68.90 (.62): keys'),
 (70.94, 'N_band', None, 'section B (.70) downbeat: band'),
 (72.97, 'G1_gk', 'push', 'B .68: guitar+keys, 2 bars'),
 (77.05, 'N_bass_med', None, 'B .69: bass'),
 (79.09, 'G2_gd', None, 'B .68: drums area'),
 (81.12, 'N_guitar_loose', 'push', 'B .68: guitar, 2 bars'),
 (85.20, 'G1_bass', None, 'B .68: bass vertical'),
 (87.24, 'N_keys_med', None, 'B .66: keys'),
 (89.27, 'G1_db', None, 'B .66: drums+bass'),
 (91.30, 'N_gb', None, 'B .65: two-shot'),
 (93.33, 'G2_stage', None, 'B .65: stage wide before the fill'),
 (95.36, 'N_drums_gd', None, 'FILL at 95.36 (.80): drummer + guitar, cut on it'),
 (97.41, 'G1_gk', None, 'guitar/keys solo section .60: guitar+keys'),
 (99.46, 'N_keys_loose', None, 'solo .71: keys'),
 (101.51, 'G2_keys', None, 'solo .67: keys+guitar'),
 (103.56, 'N_guitar_loose', None, '.73: guitar before the drop'),
 (105.63, 'G1_db', None, '.72: drums+bass until the blast'),
 (108.69, 'N_band', 'hold', 'guitar blast 108.69 (+9 dB) then collapse (.37 at 109.76): cut on the blast to a still wide, hold 5.2 s'),
 (113.89, 'N_gb', 'push', 'verse 2 quiet .35: two-shot, slow push, 2 bars'),
 (118.03, 'G1_gk', 'drift', 'quiet .28-.53: drift guitar+keys toward drums+bass'),
 (122.18, 'N_guitar_med', 'push', 'verse .43: guitar tightens'),
 (126.36, 'G2_stage', 'hold', 'last quiet bar (.25) before chorus: stage wide, hold'),
 (128.45, 'N_band', None, 'CHORUS 2 hit 128.45 (.76): band'),
 (130.51, 'G1_bass', None, 'chorus .75: bass vertical'),
 (132.56, 'N_guitar_loose', None, '.72: guitar'),
 (134.62, 'G2_keys', None, '.68: keys+guitar'),
 (136.67, 'G1_db', None, '.67: drums+bass'),
 (138.70, 'N_bass_med', None, '.76: bass'),
 (140.74, 'N_keys_loose', None, '.75: keys'),
 (142.77, 'G1_gk', None, '.66: guitar+keys'),
 (144.80, 'N_gb', 'push', 'B .71: two-shot, 2 bars'),
 (148.88, 'G2_gd', None, '.70: drums area'),
 (150.91, 'N_guitar_med', None, '.66: guitar'),
 (152.95, 'G1_guitar', None, '.65: guitar vertical'),
 (154.98, 'N_keys_med', None, '.60 lowest chorus bar: keys'),
 (157.00, 'G1_wide', 'push', '.67: side wide, 2 bars'),
 (161.05, 'N_bass_loose', None, '.66: bass'),
 (163.07, 'G2_gd', None, '.62: drums area'),
 (165.09, 'N_guitar_loose', None, '.67: guitar'),
 (167.11, 'G1_db', None, '.69: drums+bass'),
 (169.13, 'N_guitar_med', None, 'instrumental (solo) begins 169.13: guitar'),
 (171.17, 'G1_gk', None, 'solo .63: guitar+keys'),
 (173.20, 'N_keys_med', None, 'solo .67: keys'),
 (175.23, 'G1_db', None, 'build .65: drums'),
 (177.26, 'N_band', None, 'F section / climax run begins 177.26 (.73 -> .92)'),
 (179.27, 'G1_bass', None, '.92 hit: bass vertical'),
 (181.28, 'N_guitar_med', None, '.97: guitar tight'),
 (183.29, 'G2_keys', None, '.96: keys+guitar'),
 (185.29, 'N_guitar_loose', None, '.94: half-bar cuts start, building into the peak bar 191.37'),
 (186.31, 'G1_db', None, 'half bar: drums+bass'),
 (187.32, 'N_keys_med', None, '.98: keys'),
 (188.34, 'G1_bass', None, 'half bar: bass vertical'),
 (189.35, 'G2_gd', None, '.94: guitar+drums+bass'),
 (190.36, 'N_bass_med', None, 'half bar: bass tight'),
 (191.37, None, None, 'PEAK bar 191.37 (1.00): three panels guitar | keys | bass, three different cameras'),
 (193.40, 'G1_gk', 'push', '.94: guitar+keys, one bar'),
 (195.42, 'N_guitar_med', None, '.98: guitar'),
 (197.44, 'G1_db', None, '.92: drums+bass'),
 (199.46, 'N_keys_loose', None, '.90: keys'),
 (201.48, 'N_drums_gd', None, 'FILL 201.48 (.89): drums + guitar'),
 (203.52, 'G2_gd', None, '.88: drums area'),
 (205.57, 'G1_gk', None, '.89: guitar+keys'),
 (207.61, 'N_band', None, '.98: band wide'),
 (209.65, 'N_bass_med', None, 'fill 209.65, .72: bass'),
 (211.70, 'N_band', 'hold', 'COLLAPSE (.48 at 211.7): cut to the still wide, hold 6.15 s'),
 (217.85, 'N_gb', 'push', 'verse 3 vocal enters ~217.6; quiet .50: two-shot, 2 bars'),
 (221.98, 'G1_gk', 'drift', 'quiet .52: drift guitar+keys toward drums+bass'),
 (226.12, 'N_bass_loose', 'push', '.61: bass tightens'),
 (230.23, 'G2_stage', 'push', 'dip (.30): stage wide, slow push'),
 (234.34, 'N_band', None, 'CHORUS 3 hit 234.34 (.74): band'),
 (236.38, 'G1_guitar', None, '.73: guitar vertical'),
 (238.42, 'N_bass_med', None, '.63: bass'),
 (240.47, 'G2_keys', None, '.74: keys+guitar'),
 (242.51, 'G1_db', None, '.72: drums+bass'),
 (244.53, 'N_guitar_loose', None, '.79: guitar'),
 (246.55, 'G1_gk', None, '.80: guitar+keys'),
 (248.57, 'N_keys_loose', None, '.73: keys'),
 (250.59, 'N_band', None, 'B .75: band'),
 (252.60, 'G2_gd', None, '.75: drums area'),
 (254.62, 'G1_bass', None, '.71: bass vertical'),
 (256.63, 'N_guitar_med', None, '.77: guitar'),
 (258.65, 'N_gb', 'push', '.71: two-shot, 2 bars'),
 (262.69, 'G2_keys', None, '.72: keys+guitar'),
 (264.71, 'G1_db', None, '.74: drums+bass'),
 (266.73, 'N_bass_loose', None, '.69: bass'),
 (268.73, 'G1_gk', None, '.73: guitar+keys'),
 (270.73, 'N_keys_med', None, '.68: keys'),
 (272.74, 'G2_gd', None, '.72: drums area'),
 (274.74, 'N_guitar_loose', None, '.72: guitar'),
 (276.78, 'G1_bass', None, '.70: bass vertical'),
 (278.83, 'N_gb', None, '.72: two-shot'),
 (280.87, 'G1_db', None, '.71: drums+bass'),
 (282.91, 'N_bass_med', None, '.66: bass'),
 (284.96, 'G1_guitar', None, '.69: guitar vertical'),
 (287.01, 'N_keys_loose', None, '.69: keys'),
 (289.06, 'G2_keys', None, '.66: keys+guitar'),
 (291.11, 'N_bass_med', None, 'D section .74: bass'),
 (293.22, 'G1_gk', 'push', 'build .87 into the final hit: guitar+keys push'),
 (295.75, 'N_wide', 'hold', 'music ends 295.75 (level drops 4 dB; ring then talk from 299.3): still wide, hold; fade_out starts'),
]
END = 298.9
FADE = [295.75, 298.9]
P3 = [{'camera': 'Nikon', 'rect': [1287, 500, 1714, 1220]},
      {'camera': 'GoPro2', 'rect': [1030, 700, 1563, 1600]},
      {'camera': 'GoPro1', 'rect': [2700, 900, 3411, 2100]}]
SECT = [(0, 13.47, 'intro/riff'), (13.47, 31.75, 'main riff'), (31.75, 54.57, 'verse 1 / build'), (54.57, 70.94, 'chorus 1'),
        (70.94, 103.56, 'B (chorus)'), (103.56, 109.76, 'solo/transition'), (109.76, 128.45, 'verse 2'), (128.45, 177.26, 'chorus 2'),
        (177.26, 209.65, 'climax/solo'), (209.65, 217.85, 'collapse'), (217.85, 234.34, 'verse 3'), (234.34, 291.11, 'chorus 3'), (291.11, 302, 'outro')]


def sect(t):
    for a, b, n in SECT:
        if a <= t < b: return n


dyn = json.load(open('$VIBECUT_SHOW_ROOT/metadata/dynamics/18.json'))
bt = dyn['bars']; bi = dyn['bar_intensity']


def inten(t0, t1):
    v = [bi[i] for i in range(len(bt)) if t0 - 0.01 <= bt[i] < t1 - 0.01]
    if not v:
        c = [j for j in range(len(bt)) if bt[j] <= t0]
        v = [bi[c[-1] if c else 0]]
    return round(sum(v) / len(v), 2)


def fr(t): return round(t * FPS) / FPS


res = []
secs = {'guitar': 0, 'keys': 0, 'drums': 0, 'bass': 0}
subj = dict(secs)
for i, (a, key, mv, why) in enumerate(SEQ):
    b = SEQ[i + 1][0] if i + 1 < len(SEQ) else END
    d = dict(i=i, start=round(fr(a), 3), end=round(fr(b), 3), section=sect(a), intensity=inten(a, b), why=why, cut='plain')
    if key is None:
        d.update(camera='panels', subject='guitar | keys | bass (3 panels)', framing='3 panels', aspect='16:9', fill=None,
                 panels=P3, rect_start_px=None, rect_end_px=None, move='none')
        roles = 'guitar keys bass'
    else:
        cam, rect, roles, sj = K[key]
        vert = key in VERT
        e = rect; move = 'none'; dur = b - a
        if mv in ('push', 'pull'):
            f = 0.9 if dur > 5 else (0.93 if dur > 2.5 else 0.96)
            e = scale(rect, f if mv == 'push' else 1 / f)
            e = [max(0, e[0]), max(0, e[1]), min(3840, e[2]), min(2160, e[3])]
            move = mv
        elif mv == 'drift':
            e = R(2431, 1267, 935) if a < 100 else R(2760, 1260, 935)
            move = 'drift'
        elif mv == 'hold':
            move = 'hold'
        d.update(camera=cam, subject=sj, framing=key, aspect='9:16' if vert else '16:9', fill='blur' if vert else None,
                 panels=None, rect_start_px=rect, rect_end_px=e, move=move)
    d['roles'] = roles.split()
    for r in roles.split(): secs[r] += b - a
    if len(roles.split()) == 1: subj[roles] += b - a
    res.append(d)
lens = [d['end'] - d['start'] for d in res]
plan = dict(song='18', title='Smells Like Teen Spirit', version='v1 director draft 2026-11-30', fps=30, n_shots=len(res),
            median_shot_s=round(statistics.median(lens), 2), mean_shot_s=round(statistics.mean(lens), 2), end=END, fade_out=FADE,
            sources=dict(GoPro1='_derived/media/GoPro1/18-Smells Like Teen Spirit.mp4 raw 3840x2160, file t = song',
                         GoPro2='_derived/media/GoPro2/18-Smells Like Teen Spirit.mp4 file t = song + 4.746',
                         Nikon='_derived/media/Nikon/18-Smells Like Teen Spirit.mp4 file t = song + 3.049 (covers song 0-298.43)'),
            rect_format='source pixels [x0,y0,x1,y1] raw; zoom=1440/rect height; 9:16 = 810x1440 slice with blurred fill; panels = N vertical panels',
            zoom_limits='Nikon<=2.0 (min crop h 720, used 720), GoPro1<=1.54 (min h 935, used), GoPro2<=3.16 (used <=2.1)',
            seconds_per_role_visible={k: round(v, 1) for k, v in secs.items()},
            seconds_per_role_as_sole_subject={k: round(v, 1) for k, v in subj.items()},
            shots=res)
json.dump(plan, open('$VIBECUT_SHOW_ROOT/_derived/check/director/18-plan.json', 'w'), indent=1)
print(len(res), plan['median_shot_s'], plan['mean_shot_s'], secs, subj)
