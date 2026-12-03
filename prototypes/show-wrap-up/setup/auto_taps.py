"""Machine "taps" for a song the band leader has not tapped: where each MIDI karaoke line starts, found by aligning the
karaoke lines (in screen order) to the Mel-Band RoFormer vocal stem, with a verdict per line. Measured against his real
taps on the songs he did tap (--eval), so the accuracy is a number, not a hope.
Method: stable-ts align over the whole song (it found the true structure on song 05 where the per-section run and the
old pipeline did not), then each line is checked: "ok" needs a believable duration (>= 0.12 s per word, <= 2.2 s per
word + 3 s), a start on singing, and order kept; a line that fails is "weak" and is placed between its ok neighbours by
word count. Nothing is hidden here: the report says which lines are weak, and the song's metadata carries the counts.
Writes metadata/taps_auto/NN.json {"taps": [{"t", "line" (karaoke row), "lyricist_line", "v": ok|weak, "conf"}]}
Usage: <gpu python> setup/auto_taps.py NN [NN ...] [--eval]     (--eval: compare with metadata/taps/NN.json and print)"""
import difflib, json, os, re, sys
import numpy as np, soundfile as sf, torch, torchaudio, stable_whisper

R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()); EVAL = "--eval" in sys.argv; songs = [x for x in sys.argv[1:] if not x.startswith("--")]
key = lambda t: " ".join(re.sub(r"[^a-z ]", "", t.lower()).split())


def rows_of(n):
    """Karaoke rows in screen order with the index of the same line in metadata/lyricist/NN.json (as setup/lyrics_tap.py)."""
    lyr = json.load(open(os.path.join(R, "metadata", "lyricist", n + ".json"), encoding="utf-8"))
    try:
        src = json.load(open(os.path.join(R, "metadata", "lyrics", n + ".json"), encoding="utf-8"))["karaoke"]
        K = json.load(open(os.path.join(R, "metadata", "karaoke", os.path.splitext(src)[0] + ".json"), encoding="utf-8"))
        rows = [dict(text=t, line=None) for b in K["blocks"] for t in b.get("lines", []) if t.strip()]
    except Exception:
        return [dict(text=e.get("text_karaoke", e["text"]), line=i) for i, e in enumerate(lyr)]
    sm = difflib.SequenceMatcher(None, [key(r["text"]) for r in rows], [key(e.get("text_karaoke", e["text"])) for e in lyr], autojunk=False)
    for a, b, size in sm.get_matching_blocks():
        for d in range(size):
            rows[a + d]["line"] = b + d
    return rows


model = stable_whisper.load_model(os.environ.get("STS_MODEL", "large-v3"), device="cuda")
for n in songs:
    rows = rows_of(n)
    aud, sr = sf.read(os.path.join(R, "_derived", "scratch", "stems", n, "vocals_roformer.flac"), dtype="float32"); aud = aud.mean(1) if aud.ndim > 1 else aud
    if sr != 16000:
        aud = torchaudio.functional.resample(torch.from_numpy(aud), sr, 16000).numpy()
    dur = len(aud) / 16000
    # where the stem sings: RMS in 50 ms frames over a floor (the RoFormer stem is near-silent between phrases)
    fr = 800; rms = np.sqrt(np.convolve(aud ** 2, np.ones(fr) / fr, "same"))[::fr]; thr = max(0.004, 0.08 * float(np.percentile(rms, 98)))
    sing = lambda a, b: float((rms[int(a * 20):max(int(a * 20) + 1, int(b * 20))] > thr).mean()) if b > a else 0.0
    res = model.align(aud, "\n".join(" ".join(r["text"].split()) for r in rows), language="en", original_split=True, verbose=None)
    segs = list(res.segments)
    if len(segs) != len(rows):
        print(f"{n}: {len(segs)} segments back for {len(rows)} rows: skipped"); continue
    out = []
    for r, s in zip(rows, segs):
        ws = s.words; nw = max(1, len(r["text"].split())); d = float(s.end - s.start)
        conf = float(sum(w.probability for w in ws) / max(1, len(ws)))
        ok = d >= 0.12 * nw and d <= 2.2 * nw + 3 and sing(float(s.start), float(s.start) + min(d, 1.0)) >= 0.3
        out.append(dict(t=round(float(s.start), 2), end=round(float(s.end), 2), line=len(out), lyricist_line=r["line"], v="ok" if ok else "weak", conf=round(conf, 3), nw=nw))
    for k in range(1, len(out)):                              # order: a line starting before the previous ok line is weak
        if out[k]["v"] == "ok" and out[k]["t"] < max((o["t"] for o in out[:k] if o["v"] == "ok"), default=-1) + 0.1:
            out[k]["v"] = "weak"
    k = 0
    while k < len(out):                                        # weak runs: spread by word count between the ok neighbours
        if out[k]["v"] == "ok":
            k += 1; continue
        j = k
        while j < len(out) and out[j]["v"] != "ok":
            j += 1
        a = out[k - 1]["end"] + 0.1 if k else max(0.0, (out[j]["t"] if j < len(out) else dur) - 2.5 * (j - k))
        b = out[j]["t"] - 0.1 if j < len(out) else min(dur, a + 3.0 * (j - k))
        tot = sum(o["nw"] for o in out[k:j]); pos = a
        for o in out[k:j]:
            o["t"] = round(pos, 2); pos += (b - a) * o["nw"] / max(1, tot); o["end"] = round(pos - 0.05, 2)
        k = j
    os.makedirs(os.path.join(R, "metadata", "taps_auto"), exist_ok=True)
    json.dump(dict(song=n, source="auto_taps.py: stable-ts align of the karaoke rows on the RoFormer stem", taps=out), open(os.path.join(R, "metadata", "taps_auto", n + ".json"), "w", encoding="utf-8"), indent=1)
    msg = f"{n}: {len(out)} rows, ok {sum(o['v'] == 'ok' for o in out)}, weak {sum(o['v'] != 'ok' for o in out)}"
    hp = os.path.join(R, "metadata", "taps", n + ".json")
    if EVAL and os.path.exists(hp):
        H = {}
        for x in sorted(json.load(open(hp, encoding="utf-8"))["taps"], key=lambda x: x["t"]):
            if x["line"] is not None:
                H.setdefault(x["line"], x["t"])
        for name, sel in (("all", lambda o: True), ("ok", lambda o: o["v"] == "ok"), ("weak", lambda o: o["v"] != "ok")):
            d = [abs(o["t"] - (H[o["line"]] - 0.15)) for o in out if o["line"] in H and sel(o)]
            if d:
                msg += f"\n   vs his taps, {name:4s}: {len(d):3d} lines, within 0.5 s {sum(x <= 0.5 for x in d):3d}, within 1 s {sum(x <= 1 for x in d):3d}, within 2 s {sum(x <= 2 for x in d):3d}, median {float(np.median(d)):.2f} s, worst {max(d):.1f} s"
        msg += f"\n   rows he never tapped: {[o['line'] for o in out if o['line'] not in H]}"
    print(msg, flush=True)
