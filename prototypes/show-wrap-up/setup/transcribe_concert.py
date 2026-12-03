"""Transcripts of THIS performance for setup/anchor_align.py: what was sung, read by Whisper (large-v3, GPU) more than once,
because one reading of a separated vocal stem misreads whole verses (2026-11-30: 8 of 45 lines anchored on song 05).
Readings, each written as _derived/overnight/whisper_NN.<name>.json (same format as whisper_NN.json):
  stem-p   the vocal stem, with the song's vocabulary as a spelling hint
  mix      the full mix, no hint
  mix-p    the full mix, with the hint
The hint is the karaoke lines' distinct words in alphabetical order: spelling only, never the lines in order, so Whisper
is not told what comes next (it must still hear it). condition_on_previous_text is off so one misread does not carry on.
Words outside the stem's singing (song map, +-0.5 s) are dropped: that is where a hinted Whisper invents text.
Usage: <gpu python> setup/transcribe_concert.py NN [NN ...]"""
import json, os, re, sys, time

R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd())
import whisper

m = whisper.load_model("large-v3", device="cuda")
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))
for n in sys.argv[1:]:
    L = json.load(open(os.path.join(R, "metadata", "lyricist", n + ".json"), encoding="utf-8"))
    vocab = sorted({norm(x) for e in L for x in e["text"].split() if norm(x)})
    hint = "Song lyrics. Words: " + ", ".join(vocab)[:900]
    iv = json.load(open(os.path.join(R, "metadata", "song_map", n + ".json"), encoding="utf-8")).get("vocal_intervals_stem") or []
    sung = lambda t: (not iv) or any(x - 0.5 <= t <= y + 0.5 for x, y in iv)
    stem = os.path.join(R, "_derived", "scratch", "stems", n, "vocals.flac")
    mix = json.load(open(os.path.join(R, "_derived", "overnight", f"cams_{n}.json"), encoding="utf-8"))["audio"]
    for name, audio, prompt in (("stem-p", stem, hint), ("mix", mix, None), ("mix-p", mix, hint)):
        out = os.path.join(R, "_derived", "overnight", f"whisper_{n}.{name}.json")
        if os.path.exists(out) or not os.path.exists(audio):
            continue
        t0 = time.time()
        r = m.transcribe(audio, language="en", word_timestamps=True, condition_on_previous_text=False, fp16=True, initial_prompt=prompt, temperature=0.0)
        segs = []
        for s in r["segments"]:
            ws = [dict(w=w["word"], start=round(float(w["start"]), 2), end=round(float(w["end"]), 2), p=round(float(w.get("probability", 0)), 2)) for w in s.get("words", []) if sung(float(w["start"]))]
            if ws:
                segs.append(dict(start=ws[0]["start"], end=ws[-1]["end"], text="".join(w["w"] for w in ws).strip(), words=ws))
        json.dump(segs, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"{n} {name}: {sum(len(s['words']) for s in segs)} words in {time.time() - t0:.0f} s", flush=True)
