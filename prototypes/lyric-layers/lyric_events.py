"""Lyric events for a song's own layer (generalised from setup/tilt_events.py, 05). Usage: py setup/lyric_events.py NN
Extra per entry (metadata/lyricist/NN.json): "kcls" {word: class} = the key words and what kind of word each is (the
song's layer decides what a class looks like and does); "role" (hook, verse, chorus1...); a "hook" line of nonsense
syllables (doo-doo-doo) is split into its syllables, spread evenly over the line's pin.
Original docstring (05):
Step 1 (this file, any python): the shown lines (metadata/lyricist/05.json, pins = validated forced alignment) with a
time for EVERY word from metadata/lyrics_fix/05.json (MMS-FA word times), written to _derived/overnight/tilt_05_lines.json.
Step 2 (setup/tilt_room.py, the venv with ultralytics): the free space of the picture for each line -> "box".
Lyric text is never printed. Usage: py setup/tilt_events.py"""
import os
import json, re, sys
NN = sys.argv[1]
R = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"")
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
L = json.load(open(R + rf"\metadata\lyricist\{NN}.json", encoding="utf-8"))
FX = json.load(open(R + rf"\metadata\lyrics_fix\{NN}.json", encoding="utf-8"))["lines"]
out = []
for i, e in enumerate(L):
    if e.get("show") == "none" or not e.get("words"):
        continue
    t0, te = e["pin"]
    if e.get("role") == "hook":                            # nonsense syllables: one word per syllable, evenly over the pin
        syl = [x for tok in e["words"] for x in re.split(r"[-\s]+", tok.strip(",")) if x]
        d = (te - t0) / len(syl)
        st = e.get("syl_times")                            # measured syllable onsets, when the picks give them
        if st and len(st) == len(syl):
            words = [dict(w=x, t0=st[j], t1=(st[j + 1] if j + 1 < len(st) else min(te, st[j] + 0.6)), key=False) for j, x in enumerate(syl)]
        else:
            words = [dict(w=x, t0=round(t0 + j * d, 3), t1=round(t0 + (j + 1) * d, 3), key=False, est=True) for j, x in enumerate(syl)]
        out.append(dict(i=i, role="hook", t0=t0, t_end=te, words=words)); continue
    if e.get("word_times") and len(e["word_times"]) == len(e["words"]):      # word times given in the picks (measured)
        words = [dict(w=w.strip(","), t0=a, t1=b) for w, (a, b) in zip(e["words"], e["word_times"])]
        for a_, b_ in zip(words, words[1:]):
            a_["t1"] = round(min(max(a_["t1"], a_["t0"] + 0.08), b_["t0"]), 3)
        kc = {norm(k_): v for k_, v in (e.get("kcls") or {}).items()}; key = {norm(k_) for k_ in e.get("key", [])}
        for w in words:
            w["key"] = norm(w["w"]) in key or norm(w["w"]) in kc
            if norm(w["w"]) in kc: w["cls"] = kc[norm(w["w"])]
        out.append(dict(i=i, role=e.get("role"), t0=words[0]["t0"], t_end=round(max(te, words[-1]["t1"]), 3), words=words)); continue
    cand = [l for l in FX if abs(l["start"] - t0) < 0.08]
    fw = max(cand, key=lambda l: len(l["words"]))["words"] if cand else []
    words, k = [], 0
    for w in e["words"]:                                   # shown words, in sung order, matched to the aligned words
        hit = None
        for j in range(k, len(fw)):
            if norm(fw[j]["w"]) == norm(w):
                hit = j; break
        if hit is None:
            words.append(dict(w=w.strip(","), t0=None, t1=None))
        else:
            words.append(dict(w=w.strip(","), t0=round(fw[hit]["start"], 3), t1=round(fw[hit]["end"], 3))); k = hit + 1
    n = len(words)                                         # a word the aligner did not return: spread between neighbours
    for j, w in enumerate(words):
        if w["t0"] is None:
            a = next((words[q]["t1"] for q in range(j - 1, -1, -1) if words[q]["t1"] is not None), t0)
            b = next((words[q]["t0"] for q in range(j + 1, n) if words[q]["t0"] is not None), te)
            w["t0"], w["t1"], w["est"] = round(a + 0.02, 3), round(max(a + 0.1, b - 0.02), 3), True
    for a, b in zip(words, words[1:]):                     # a word ends when the next starts (the sung legato)
        a["t1"] = round(min(max(a["t1"], a["t0"] + 0.08), b["t0"]), 3)
    key = {norm(k_) for k_ in e.get("key", [])}
    kc = {norm(k_): v for k_, v in (e.get("kcls") or {}).items()}
    for w in words:
        w["key"] = norm(w["w"]) in key or norm(w["w"]) in kc
        if norm(w["w"]) in kc:
            w["cls"] = kc[norm(w["w"])]
    words[-1]["t1"] = round(min(max(words[-1]["t1"], words[-1]["t0"] + 0.15), max(te, words[-1]["t0"] + 0.15)), 3)   # the pin ends the line
    out.append(dict(i=i, role=e.get("role"), t0=round(words[0]["t0"], 3), t_end=round(max(te, words[-1]["t1"]), 3), words=words))
for a, b in zip(out, out[1:]):                             # on screen: unlit print 0.3 s early, off just before the next line
    a["off"] = round(min(a["t_end"] + 0.7, b["t0"] - 0.34), 3)
out[-1]["off"] = round(out[-1]["t_end"] + 0.7, 3)
for k, a in enumerate(out):
    prev_off = out[k - 1]["off"] if k else -1
    a["on"] = round(max(a["t0"] - 0.3, prev_off + 0.04), 3)
    a["off"] = max(a["off"], a["words"][-1]["t0"] + 0.25)
json.dump(out, open(R + rf"\_derived\overnight\lines_{NN}.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
est = sum(1 for a in out for w in a["words"] if w.get("est"))
print(f"{len(out)} lines, {sum(len(a['words']) for a in out)} words, {est} words without an aligned time (spread)")
