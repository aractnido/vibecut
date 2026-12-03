import os, sys, json, subprocess, numpy as np
os.environ["PATH"] = r"$ANALYSIS_ROOT\.venv\Lib\site-packages\torch\lib;" + os.environ["PATH"]
try: os.add_dll_directory(r"$ANALYSIS_ROOT\.venv\Lib\site-packages\torch\lib")
except Exception as e: print(e)
from faster_whisper import WhisperModel
raw = subprocess.run(["ffmpeg","-v","error","-i",r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems\15\vocals.flac","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
AUD = np.frombuffer(raw, dtype=np.float32)
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
for vad in (False, True):
    segs, info = m.transcribe(AUD, language="en", word_timestamps=True, vad_filter=vad, condition_on_previous_text=False, beam_size=5)
    ws = [(round(w.start,2), round(w.end,2), w.word.strip(), round(w.probability,2)) for s in segs for w in s.words]
    json.dump(ws, open(f"fw_vad{int(vad)}.json","w"))
    print("VAD", vad, len(ws), flush=True)
