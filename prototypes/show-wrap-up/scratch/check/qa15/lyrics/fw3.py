import os, sys, json, subprocess, numpy as np
os.environ["PATH"] = r"$ANALYSIS_ROOT\.venv\Lib\site-packages\torch\lib;" + os.environ["PATH"]
os.add_dll_directory(r"$ANALYSIS_ROOT\.venv\Lib\site-packages\torch\lib")
from faster_whisper import WhisperModel
def load(p):
    raw = subprocess.run(["ffmpeg","-v","error","-i",p,"-vn","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)
S = {"stem": load(r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\15\vocals.flac"), "mix": load(r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\15-Creep.mp4")}
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
spans = [(147,158),(149,153.5),(153,161),(158,170),(160,166.5),(164,170),(186.5,193.5),(188.8,193),(187,198),(192,198)]
for a,b in spans:
    for nm, AUD in S.items():
        for temp in (0.0, 0.4):
            segs,_ = m.transcribe(AUD[int(a*16000):int(b*16000)], language="en", word_timestamps=True, vad_filter=False, condition_on_previous_text=False, beam_size=5 if temp==0 else 1, best_of=3, temperature=temp)
            print(f"[{a}-{b} {nm} T{temp}]", " ".join(f"{w.start+a:.2f}:{w.word.strip()}({w.probability:.2f})" for s in segs for w in s.words), flush=True)
