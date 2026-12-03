import whisper, numpy as np, librosa
m = whisper.load_model("large-v3", device="cuda")
for stem in ["vocals_roformer.flac", "vocals.flac"]:
    y, sr = librosa.load(rf"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\14\{stem}", sr=16000, mono=True)
    y = y / (np.abs(y).max() + 1e-9) * 0.9
    r = m.transcribe(y[:115*16000], language="en", word_timestamps=True, condition_on_previous_text=False, temperature=0.0, no_speech_threshold=0.9)
    print("STEM", stem)
    for s in r["segments"]:
        print("  ", " ".join(f"{w['word'].strip()}@{w['start']:.2f}" for w in s["words"]))
