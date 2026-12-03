import whisper, soundfile as sf, numpy as np, librosa, json, sys
y, sr = librosa.load(r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\14\vocals_roformer.flac", sr=16000, mono=True)
# level per 0.25 s
hop = 4000; rms = [float(np.sqrt(np.mean(y[i:i+hop]**2))) for i in range(0, len(y)-hop, hop)]
ref = np.percentile(rms, 95)
db = [round(20*np.log10(max(r,1e-6)/ref)) for r in rms]
json.dump(db, open(r"$VIBECUT_SHOW_ROOT\_derived\check\own\14\vocal_db.json","w"))
m = whisper.load_model("large-v3", device="cuda")
for a,b in [(17,50),(60,84),(95,111)]:
    seg = y[a*16000:b*16000]
    r = m.transcribe(seg, language="en", word_timestamps=True, condition_on_previous_text=False, initial_prompt="Nirvana song lyrics.")
    print("WINDOW",a,b)
    for s in r["segments"]:
        print("  ", " ".join(f"{w['word'].strip()}@{a+w['start']:.2f}" for w in s["words"]))
