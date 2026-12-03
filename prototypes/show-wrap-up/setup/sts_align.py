"""Align the OFFICIAL lyric lines to the performance with stable-ts (Whisper's cross-attention + DTW used as a forced
aligner: model.align, never transcribe: nothing is invented, the text is given) on the Mel-Band RoFormer vocal stem.
What it adds over the letter-model aligner used before: a confidence per word, so the stretches where the live
performance left the official text (a changed last chorus, a skipped line, a shout) show up as low-confidence rows
instead of passing as "validated".
Writes metadata/lyrics_sts/NN.json: {"lines": [{"i", "text", "start", "end", "conf", "words": [{w, start, end, p}]}]}
  conf = the mean word probability of the line; i = the line's index in metadata/lyricist/NN.json.
Nothing the renderer reads is changed. GPU.
Usage: <gpu python> setup/sts_align.py NN [NN ...]   (env STS_MODEL, default large-v3; STS_STEM=demucs to use the old stem)"""
import json, os, re, sys, time
import stable_whisper

R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd())
model = stable_whisper.load_model(os.environ.get("STS_MODEL", "large-v3"), device="cuda")
for n in sys.argv[1:]:
    L = json.load(open(os.path.join(R, "metadata", "lyricist", n + ".json"), encoding="utf-8"))
    idx = [i for i, e in enumerate(L) if re.search(r"[A-Za-z]", e.get("text", ""))]
    text = "\n".join(" ".join(L[i]["text"].split()) for i in idx)
    stem = os.path.join(R, "_derived", "scratch", "stems", n, "vocals.flac" if os.environ.get("STS_STEM") == "demucs" else "vocals_roformer.flac")
    t0 = time.time()
    # Section by section, never the whole song at once: aligned globally, a line of the last chorus lands on the same
    # words in the chorus before it, 50 s early, and everything after drifts. A section = lines whose expected times
    # (their current times, the official order as anchor) follow each other without a gap over GAP s; the audio is cut
    # to the section (+- a margin, never into the neighbour section's lines) so a line cannot leave it.
    import numpy as np, soundfile as sf, torch, torchaudio
    aud, sr = sf.read(stem, dtype="float32"); aud = aud.mean(1) if aud.ndim > 1 else aud
    if sr != 16000:
        aud = torchaudio.functional.resample(torch.from_numpy(aud), sr, 16000).numpy()
    dur = len(aud) / 16000; GAP = float(os.environ.get("STS_GAP", 6)); exp = {}
    last = None
    for i in idx:                                 # a line with no time takes its neighbour's
        if L[i].get("pin"):
            last = L[i]["pin"]
        exp[i] = last
    nxt = None
    for i in reversed(idx):
        if exp[i] is None:
            exp[i] = nxt
        nxt = exp[i] or nxt
    secs = []
    for i in idx:
        if secs and exp[i] and exp[secs[-1][-1]] and exp[i][0] - exp[secs[-1][-1]][1] <= GAP:
            secs[-1].append(i)
        else:
            secs.append([i])
    lines = []
    for k, sec in enumerate(secs):
        a0 = exp[sec[0]][0] if exp[sec[0]] else 0.0; a1 = exp[sec[-1]][1] if exp[sec[-1]] else dur
        lo = max(0.0, a0 - 4.0, (exp[secs[k - 1][-1]][1] + a0) / 2 if k and exp[secs[k - 1][-1]] else 0.0)
        hi = min(dur, a1 + 6.0, (a1 + exp[secs[k + 1][0]][0]) / 2 if k + 1 < len(secs) and exp[secs[k + 1][0]] else dur)
        if k == len(secs) - 1:
            hi = dur
        text = chr(10).join(" ".join(L[i]["text"].split()) for i in sec)
        res = model.align(aud[int(lo * 16000):int(hi * 16000)], text, language="en", original_split=True, verbose=None)
        segs = [s for s in res.segments]
        if len(segs) != len(sec):
            print(f"{n}: section {k} lines {sec[0]}-{sec[-1]}: {len(segs)} segments back for {len(sec)} lines, skipped"); continue
        for i, sg in zip(sec, segs):
            ws = [dict(w=w.word.strip(), start=round(float(w.start) + lo, 2), end=round(float(w.end) + lo, 2), p=round(float(w.probability), 3)) for w in sg.words]
            lines.append(dict(i=i, text=L[i]["text"], section=k, window=[round(lo, 2), round(hi, 2)], start=ws[0]["start"], end=ws[-1]["end"],
                              conf=round(sum(w["p"] for w in ws) / max(1, len(ws)), 3), words=ws))
    os.makedirs(os.path.join(R, "metadata", "lyrics_sts"), exist_ok=True)
    json.dump(dict(song=n, aligner="stable-ts align (" + os.environ.get("STS_MODEL", "large-v3") + ")", stem=os.path.basename(stem), lines=lines),
              open(os.path.join(R, "metadata", "lyrics_sts", n + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    c = [l["conf"] for l in lines]
    print(f"{n}: {len(lines)} lines aligned in {time.time() - t0:.0f} s; confidence >=0.6: {sum(x >= 0.6 for x in c)}, 0.3-0.6: {sum(0.3 <= x < 0.6 for x in c)}, <0.3: {sum(x < 0.3 for x in c)}", flush=True)
