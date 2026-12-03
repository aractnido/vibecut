import json, numpy as np, soundfile as sf
y, sr = sf.read(r'$VIBECUT_SHOW_ROOT\_derived\scratch\stems\04\vocals_roformer.flac')
if y.ndim > 1: y = y.mean(1)
hop = int(sr*0.02); n = len(y)//hop
db = 20*np.log10(np.sqrt((y[:n*hop].reshape(n,hop)**2).mean(1)+1e-12)); db -= np.percentile(db,95)
def lv(t, d=0.3): i=int(t/0.02); return db[i:i+int(d/0.02)].max()
def onset_after(t, lim):   # first frame after t where level rises above -16 after >=0.15 s below -22
    i0, i1 = int(t/0.02), int(lim/0.02); q=0
    for i in range(i0, i1):
        if db[i] < -22: q += 1
        elif db[i] > -16 and q >= 8: return i*0.02
        elif db[i] > -16: q = 0
    return None
T = json.load(open(r'$VIBECUT_SHOW_ROOT\metadata\timing\04.json'))
for r in T['lines']:
    ws = r['words']
    s = ' '.join(f"{w['w']}@{w['start']:.2f}({lv(w['start']):.0f})" for w in ws)
    print(r['row'], s)
