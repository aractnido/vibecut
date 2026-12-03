import whisper, json
m = whisper.load_model("large-v3", device="cuda")
r = m.transcribe(r"$VIBECUT_SHOW_ROOT\_derived\overnight\voc_05_16k.wav", language="en", word_timestamps=True,
                 initial_prompt="She was a fast machine, she kept her motor clean. You shook me all night long. American thighs. Walls start shaking, earth was quaking.")
json.dump([{"start": s["start"], "end": s["end"], "text": s["text"], "words": [{"w": w["word"], "start": round(w["start"], 2), "end": round(w["end"], 2)} for w in s.get("words", [])]} for s in r["segments"]],
          open("whisper_05_gpu.json", "w"), indent=1)
for s in r["segments"]: print(f'{s["start"]:7.2f} {s["end"]:7.2f} {s["text"]}')
