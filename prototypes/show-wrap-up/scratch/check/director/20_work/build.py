import json, statistics, math
R = '$VIBECUT_SHOW_ROOT/'
dyn = json.load(open(R + 'metadata/dynamics/20.json'))
beats = dyn['beats']; bars = dyn['bars']; bi = dyn['bar_intensity']
HITS = (9.8, 26.15, 24.1, 29.43, 80.36, 177.7, 219.5, 268.05, 99.43, 155.15, 95.94, 143.0, 87.26)

def snap(t):
    return min(beats, key=lambda b: abs(b - t))

def inten(t):
    i = max(0, min(len(bars) - 1, sum(1 for b in bars if b <= t) - 1)); return round(bi[i], 2)

def sec(t):
    for s in dyn['sections']:
        if s['t0'] <= t < s['t1']: return s['name']
    return 'C15'

def r(cx, cy, w):
    h = w * 9 / 16
    return [round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2)]

N = {'W': r(1500, 1000, 3100), 'K': r(700, 900, 1400), 'Kt': r(520, 900, 1280), 'Kw': r(900, 950, 1900),
     'G': r(1350, 880, 1700), 'Gt': r(1350, 850, 1280), 'Gw': r(1450, 950, 2300),
     'D': r(1750, 900, 1280), 'B': r(2400, 880, 1700), 'Bt': r(2560, 830, 1280)}
P1 = {'G': r(1990, 1330, 1662), 'B': r(2960, 1250, 1662), 'D': r(2700, 1330, 1662), 'W': r(2200, 1230, 2500), 'GK': r(2150, 1300, 2000)}
P2 = {'W': r(1900, 1130, 1800), 'G': r(1700, 1100, 1000), 'K': r(1330, 1100, 900), 'B': r(2500, 1100, 900), 'D': r(1950, 1100, 900)}
L = {'Nikon': N, 'GoPro1': P1, 'GoPro2': P2}

def push(rc, f):
    cx = (rc[0] + rc[2]) / 2; cy = (rc[1] + rc[3]) / 2; w = (rc[2] - rc[0]) * f; h = w * 9 / 16
    return [round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2)]

def cl(q):
    w = q[2] - q[0]; h = q[3] - q[1]
    x0 = min(max(q[0], 0), 3840 - w); y0 = min(max(q[1], 0), 2160 - h)
    return [round(x0), round(y0), round(x0 + w), round(y0 + h)]

S = json.load(open(R + '_derived/check/director/20_work/sched.json'))
END = 301.0
shots = []
for i, (t, c, k, sub, mv) in enumerate(S):
    t0 = t if (i == 0 or t in HITS) else snap(t)
    shots.append(dict(i=i, start=round(t0, 3), camera=c, key=k, subject=sub, move=mv))
out = []
for i, s in enumerate(shots):
    s['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else END
    if s['camera'] == 'GoPro1': assert s['end'] <= 169.01, s
    rc = cl(L[s['camera']][s['key']]); d = s['end'] - s['start']
    if s['move'] == 'hold': re = rc
    else:
        f = math.exp(-0.04 * d) if s['move'] == 'push' else math.exp(0.04 * d)
        mzz = {'GoPro1': 1.54, 'GoPro2': 3.16, 'Nikon': 2.0}[s['camera']]
        z=1440/(rc[3]-rc[1]); f = min(max(f, 0.8), 1.25); f=max(f, z/mzz*1.0) if s['move']=='push' else f; re = cl(push(rc, f))
    z0 = 1440 / (rc[3] - rc[1]); z1 = 1440 / (re[3] - re[1])
    mz = {'GoPro1': 1.54, 'GoPro2': 3.16, 'Nikon': 2.0}[s['camera']]
    assert max(z0, z1) <= mz + 0.01, (s, z0, z1)
    out.append(dict(i=s['i'], start=s['start'], end=round(s['end'], 3), camera=s['camera'], subject=s['subject'],
                    framing=s['key'], aspect='16:9', fill=None, panels=None, rect_start_px=rc, rect_end_px=re,
                    move=s['move'], cut='hit' if s['start'] in HITS else 'beat', section=sec(s['start'] + 0.01),
                    intensity=inten((s['start'] + s['end']) / 2)))
json.dump(out, open(R + '_derived/check/director/20_work/shots.json', 'w'), indent=1)
ds = [o['end'] - o['start'] for o in out]
print(len(out), round(statistics.median(ds), 2), round(statistics.mean(ds), 2))
# consecutive checks
for a, b in zip(out, out[1:]):
    if a['camera'] == b['camera'] and a['subject'] == b['subject']:
        print('SAME', a['i'], b['i'], a['subject'], a['camera'])
