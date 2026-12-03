import json, numpy as np, soundfile as sf
R = '$VIBECUT_SHOW_ROOT'
T = json.load(open(R + '/metadata/timing/13.json', encoding='utf-8')); D = json.load(open(R + '/metadata/dynamics/13.json', encoding='utf-8'))
beats = np.array(D['beats']); bars = np.array([b['t'] if isinstance(b, dict) else b for b in D['bars']])
a, sr = sf.read(R + '/_derived/scratch/stems/13/vocals_roformer.flac'); a = a.mean(1) if a.ndim > 1 else a; h = sr // 50
env = np.sqrt(np.convolve(a[: len(a) // h * h] ** 2, np.ones(h) / h, 'same')[::h]); FLOOR = max(0.004, 0.08 * np.percentile(env, 98))
L = sorted([l for l in T['lines'] if l['status'] == 'confirmed' and l.get('words')], key=lambda l: l['start'])
def lines():
    out = []
    for k, l in enumerate(L):
        s = l['words'][0]['start']; e = l['words'][-1]['end']; nxt = L[k + 1]['start'] if k + 1 < len(L) else e + 3
        j = int(e * 50); lim = min(nxt, e + 2.5)
        while j < min(len(env), int(lim * 50)) and env[j] > FLOOR: j += 1
        out.append((s, max(e, j / 50), l['row'], ' '.join(l['text'].split()[:3])))
    return out
if __name__ == '__main__':
    LN = lines()
    print('bars type', type(D['bars'][0]), D['bars'][:3]); print('sections', D['sections'])
    for k, (s, e, row, tx) in enumerate(LN):
        nxt = LN[k + 1][0] if k + 1 < len(LN) else 999
        lo, hi = e + 0.6, nxt - 0.3
        bb = [round(float(b), 2) for b in beats if lo <= b <= hi]; br = [round(float(b), 2) for b in bars if lo <= b <= hi]
        print(f'row {row:2d} {s:7.2f}-{e:7.2f} [{tx}]  window {lo:7.2f}..{hi:7.2f} ({hi-lo:5.2f})  bars {br[:6]} beats {bb[:8] if len(bb)<9 else str(len(bb))+" beats"}')
