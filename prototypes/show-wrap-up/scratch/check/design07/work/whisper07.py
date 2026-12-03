import whisper, soundfile as sf, numpy as np, json, sys
a, sr = sf.read(r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\07\vocals.flac", dtype="float32")
if a.ndim > 1: a = a.mean(1)
import librosa
a16 = librosa.resample(a, orig_sr=sr, target_sr=16000) if sr != 16000 else a
m = whisper.load_model("large-v3", device="cuda")
out = []
for t0, t1 in [(125, 175), (195, 250)]:
    seg = a16[int(t0*16000):int(t1*16000)]
    r = m.transcribe(seg, language="en", word_timestamps=True, condition_on_previous_text=False)
    for s in r["segments"]:
        for w in s.get("words", []):
            out.append((round(w["start"]+t0, 2), round(w["end"]+t0, 2), w["word"].strip(), round(w["probability"], 2)))
json.dump(out, open(r"$VIBECUT_SHOW_ROOT\_derived\check\design07\work\whisper07.json", "w"), indent=0)
print(len(out))
