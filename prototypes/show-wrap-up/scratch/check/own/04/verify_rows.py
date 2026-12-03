import json, numpy as np, soundfile as sf, whisper, torch
y, sr = sf.read(r'$VIBECUT_SHOW_ROOT\_derived\scratch\stems\04\vocals_roformer.flac')
if y.ndim > 1: y = y.mean(1)
# envelope
hop = int(sr*0.05)
n = len(y)//hop
rms = np.sqrt((y[:n*hop].reshape(n,hop)**2).mean(1)+1e-12)
db = 20*np.log10(rms); db -= np.percentile(db,95)
T = json.load(open(r'$VIBECUT_SHOW_ROOT\metadata\timing\04.json'))
rows = T['lines']
model = whisper.load_model('medium', device='cuda')
import librosa
y16 = librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=16000)
def env(a,b):
    i0,i1=int(a/0.05),int(b/0.05)
    return ''.join('#' if v>-14 else ('+' if v>-24 else '.') for v in db[i0:i1])
for r in rows:
    if r['status']!='confirmed': continue
    a, b = r['start']-3, r['end']+3
    seg = y16[int(a*16000):int(b*16000)]
    res = model.transcribe(seg, language='en', word_timestamps=True, condition_on_previous_text=False)
    ws = [(round(w['start']+a,2), w['word'].strip()) for s in res['segments'] for w in s['words']]
    print('ROW', r['row'], r['start'], r['end'], '| timing words:', [(w['w'], w['start']) for w in r['words']])
    print('  whisper:', ws)
    print('  env %.1f..%.1f:'%(a,b), env(a,b))
# outro envelope
for a in range(140, 188, 8):
    print('env', a, env(a, a+8))
