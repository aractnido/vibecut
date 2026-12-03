import numpy as np, soundfile as sf, whisper, librosa
y, sr = sf.read(r'$VIBECUT_SHOW_ROOT\_derived\scratch\stems\04\vocals_roformer.flac')
if y.ndim > 1: y = y.mean(1)
y16 = librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=16000)
m = whisper.load_model('large-v3', device='cuda')
for a, b in ((17.5, 27.0), (145.0, 160.0), (119.0, 129.0)):
    r = m.transcribe(y16[int(a*16000):int(b*16000)], language='en', word_timestamps=True, condition_on_previous_text=False, initial_prompt="Green Day, When I Come Around. No time to search [...]")
    print(a, b, [(round(w['start']+a,2), w['word'].strip()) for s in r['segments'] for w in s['words']], flush=True)
