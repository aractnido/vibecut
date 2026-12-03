import whisper, soundfile as sf, numpy as np, librosa
m = whisper.load_model("large-v3", device="cuda")
for st in ['vocals']:
    y,sr=sf.read(r'$VIBECUT_SHOW_ROOT\_derived\scratch\stems\05\%s.flac'%st); y=y.mean(1) if y.ndim>1 else y
    y=librosa.resample(y,orig_sr=sr,target_sr=16000).astype(np.float32)
    for a,b in [(216.5,220.5),(217.3,222.3),(220.5,225.0),(212.6,225.0)]:
        seg=y[int(a*16000):int(b*16000)]
        r=m.transcribe(seg,language="en",word_timestamps=True,condition_on_previous_text=False,no_speech_threshold=0.3)
        print(st,a,b,[(round(a+w['start'],2),round(a+w['end'],2),w['word'],round(w['probability'],2)) for s in r['segments'] for w in s.get('words',[])], [round(s['no_speech_prob'],2) for s in r['segments']])
