import os, sys, json, subprocess, numpy as np
os.environ["PATH"] = r"$ANALYSIS_ROOT\.venv\Lib\site-packages\torch\lib;" + os.environ["PATH"]
os.add_dll_directory(r"$ANALYSIS_ROOT\.venv\Lib\site-packages\torch\lib")
from faster_whisper import WhisperModel
raw = subprocess.run(["ffmpeg","-v","error","-i",r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\15\vocals.flac","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
AUD = np.frombuffer(raw, dtype=np.float32)
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
spans = [(21,33),(23,31),(47,53),(63,73),(68,79),(71,78),(83,89),(84.5,88),(119,131),(125,131),(130,140),(132,147),(141,147),(146,160),(148,158),(156,170),(159,178),(166,180),(176,190),(186,199),(188,194),(193,198),(208,220),(222,236)]
for a,b in spans:
    for temp in (0.0,):
        segs,_ = m.transcribe(AUD[int(a*16000):int(b*16000)], language="en", word_timestamps=True, vad_filter=False, condition_on_previous_text=False, beam_size=5, temperature=temp)
        print(f"[{a}-{b}]", " ".join(f"{w.start+a:.2f}-{w.end+a:.2f}:{w.word.strip()}({w.probability:.2f})" for s in segs for w in s.words), flush=True)
