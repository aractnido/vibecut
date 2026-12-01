"""Re-align a few lines whose global alignment collapsed, inside a known window, with MMS-FA (torchaudio, GPU).
The text sequence is exact and the window is bounded by the song map's vocal intervals, so forced alignment is
reliable there even when the whole-song pass smeared repeated choruses (the band leader 2026-11-22, Me Vale 1:04: "it goes
silent, no painting even if we have space").
Usage: realign_window.py NUM T0 T1 "line 1|line 2|..."   (needs scratch/fa/NUM.wav from vocals_tmp.py)
Writes metadata/lyrics_fix/NUM.json: {"lines": [{"text", "start", "end", "words": [{w, start, end, score}]}]}"""
import json, os, sys
import numpy as np, soundfile as sf, torch, torchaudio
from showpaths import song_lang, WP, W, SOURCE, ARCHIVE, PY, VIBECUT, SCRIPTS, CPU_WORKERS, NVENC_SESSIONS  # places come from show.json
sys.path.insert(0, os.path.dirname(__file__))
from lyrics_align_show import emissions, norm, SR

W = W
num, t0, t1, texts = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4].split("|")
lang = song_lang(num)  # show.json languages, default en
a, sr = sf.read(WP("scratch", "fa", num + ".wav"), dtype="float32")
if a.ndim > 1:
    a = a.mean(1)
if sr != SR:
    a = torchaudio.functional.resample(torch.from_numpy(a), sr, SR).numpy()
seg = a[int(t0 * SR):int(t1 * SR)]
bundle = torchaudio.pipelines.MMS_FA
model = bundle.get_model(with_star=True).cuda().eval()
dic = bundle.get_dict(star="*")
em = emissions(model, seg)
ratio = len(seg) / em.shape[0] / SR
seq, meta = [["*"]], [None]
for li, text in enumerate(texts):
    for ow in text.split():
        for pc in norm(ow, lang):
            seq.append(list(pc)); meta.append((li, ow))
    seq.append(["*"]); meta.append(None)                  # a star between lines absorbs breaths and ad-libs
tokens = [[dic[c] for c in w if c in dic] for w in seq]
keep = [i for i, t in enumerate(tokens) if t]
tokens = [tokens[i] for i in keep]; meta = [meta[i] for i in keep]
flat = torch.tensor([t for w in tokens for t in w], dtype=torch.int32, device="cuda")
ali, sc = torchaudio.functional.forced_align(em.log_softmax(-1)[None], flat[None], blank=0)
spans = torchaudio.functional.merge_tokens(ali[0], sc[0].exp())
lines = [{"text": t, "words": []} for t in texts]
si = 0
for w, m in zip(tokens, meta):
    sp = spans[si:si + len(w)]; si += len(w)
    if m is None:
        continue
    li, ow = m
    st, en = round(t0 + sp[0].start * ratio, 2), round(t0 + sp[-1].end * ratio, 2)
    ws = lines[li]["words"]
    if ws and ws[-1]["w"] == ow and st - ws[-1]["end"] < 0.6:
        ws[-1]["end"] = en
    else:
        ws.append({"w": ow, "start": st, "end": en, "score": round(float(np.mean([x.score for x in sp])), 3)})
for l in lines:
    l["start"], l["end"] = l["words"][0]["start"], l["words"][-1]["end"]
# Validate before accepting (the band leader 2026-11-22: "understand why your process didn't work, fix it, verify it").
# Forced alignment always "finds" a line somewhere, and scores of different lines are not comparable, so a result is
# only accepted when it agrees with the singing: every word inside a sung interval (song map, +-0.3 s), no gap over
# 1.5 s inside a line, lines in order without overlapping, and a plausible pace.
_sm = json.load(open(WP("metadata", "song_map", num + ".json"), encoding="utf-8"))
# REALIGN_SUNG=stem: validate against the vocal stem's intervals, for a section sung quietly that the narrow map misses
# (song 05 verse 2, 80-104 s: singing on the stem, gaps in vocal_intervals). Default: the narrow map, as before.
sung = _sm["vocal_intervals_stem"] if os.environ.get("REALIGN_SUNG") == "stem" and "vocal_intervals_stem" in _sm else _sm["vocal_intervals"]
problems = []
for i, l in enumerate(lines):
    for w in l["words"]:
        if not any(a - 0.3 <= w["start"] <= b + 0.3 for a, b in sung):
            problems.append(f"line {i + 1} '{w['w']}' at {w['start']} is outside the singing")
    gaps = [b["start"] - a["end"] for a, b in zip(l["words"], l["words"][1:])]
    if gaps and max(gaps) > 1.5:
        problems.append(f"line {i + 1} has a {max(gaps):.1f} s gap inside it")
    wps = len(l["words"]) / max(0.1, l["end"] - l["start"])
    if not (0.6 <= wps or len(l["words"]) <= 2) or wps > 7:      # a held one/two-word line may be slow
        problems.append(f"line {i + 1} pace {wps:.1f} words/s")
    if i and l["start"] < lines[i - 1]["end"] - 0.05:
        problems.append(f"line {i + 1} overlaps line {i}")
# Singing inside the window that no line covers means a line is missing from the text (Atado's outro, 2026-11-23: a
# repeat of the chant was left out and the validator passed anyway)
cov = [(l["start"] - 0.4, l["end"] + 0.4) for l in lines]
for a, b in sung:
    a, b = max(a, t0), min(b, t1)
    t = a
    while t < b:
        if not any(c0 <= t <= c1 for c0, c1 in cov):
            s0 = t
            while t < b and not any(c0 <= t <= c1 for c0, c1 in cov):
                t += 0.1
            if t - s0 >= 3.0:
                problems.append(f"{t - s0:.1f} s of singing at {s0:.1f} with no line: a line is missing from the text")
        t += 0.1
if problems:
    print("REJECTED:\n  " + "\n  ".join(problems))
    if os.environ.get("REALIGN_DUMP"):                     # where each line landed, times only (diagnosis, no text)
        for i, l in enumerate(lines):
            print(f"  line {i + 1}: {l['start']:7.2f}-{l['end']:7.2f}  word starts " + " ".join(f"{w['start']:.2f}" for w in l["words"]))
    sys.exit(2)
print("VALIDATED: every word on singing, no internal gaps, ordered, plausible pace")
os.makedirs(WP("metadata", "lyrics_fix"), exist_ok=True)
p = WP("metadata", "lyrics_fix", num + ".json")
old = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"lines": []}
old["lines"] = [l for l in old["lines"] if not (t0 <= l["start"] <= t1)] + lines
json.dump(old, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for l in lines:
    print(f"{l['start']:7.2f}-{l['end']:7.2f}  {l['text']}  |  " + " ".join(f"{w['w']}@{w['start']}" for w in l["words"]))
