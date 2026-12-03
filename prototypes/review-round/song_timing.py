"""One timing file per song for the lyric layers: metadata/timing/NN.json. Row-based on the band's MIDI karaoke lines (screen
order), so it does not depend on any edited line list.
  {"source": "taps" | "machine", "lines": [{"row", "screen", "text", "start", "end", "status": "confirmed" | "unconfirmed",
    "how", "words": [{"w", "start", "end"}], "words_spread": bool}], "counts": {...}}
A LAYER MAY ONLY PUT WORDS ON SCREEN FOR "confirmed" LINES. Unconfirmed lines carry a guess for reference, never for display.

source "taps" (metadata/taps/NN.json exists: the band leader tapped each line as it started): every tapped row is confirmed;
  its word times come from an aligner run alone inside the tap's window (stable-ts, then MMS-FA on the RoFormer stem, then
  on the Demucs stem), kept only when it agrees with the tap; otherwise the words are spread evenly (words_spread).
  Rows he did not tap are not sung: left out. A row tapped more than once appears once per tap.
source "machine" (no taps): stable-ts aligns all rows over the whole song on the RoFormer stem; a row is confirmed only when
  its duration is believable AND MMS-FA, run alone in that row's window on BOTH stems, starts within 0.45 s of it.
  Measured against the band leader's taps on songs 05 and 07 (2026-11-30): rows passing this were right within 1 s in 29
  of 30 cases, but only 22-34 % of a song's rows pass. Everything else is unconfirmed (about 60 % of plain machine rows were
  within 1 s, some 30 s off: not good enough to show).
Usage: <gpu python> setup/song_timing.py NN [NN ...]"""
import json, os, re, sys
import numpy as np, soundfile as sf, torch, torchaudio, stable_whisper

R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd())
sys.path.insert(0, os.environ.get("VIBECUT_STAGING_SCRIPTS", r"$VIBECUT_STAGING\scripts")); os.environ.setdefault("VIBECUT_SHOW_ROOT", R)
from lyrics_align_show import emissions, norm as fa_norm, SR as FA_SR

sts = stable_whisper.load_model(os.environ.get("STS_MODEL", "large-v3"), device="cuda")
_b = torchaudio.pipelines.MMS_FA; _fa = _b.get_model(with_star=True).cuda().eval(); _dic = _b.get_dict(star="*")


def load16(p):
    a, sr = sf.read(p, dtype="float32"); a = a.mean(1) if a.ndim > 1 else a
    return torchaudio.functional.resample(torch.from_numpy(a), sr, 16000).numpy() if sr != 16000 else a


def rows_of(n):
    try:
        src = json.load(open(os.path.join(R, "metadata", "lyrics", n + ".json"), encoding="utf-8"))["karaoke"]
        K = json.load(open(os.path.join(R, "metadata", "karaoke", os.path.splitext(src)[0] + ".json"), encoding="utf-8"))
        return [dict(text=" ".join(t.split()), screen=b.get("screen")) for b in K["blocks"] for t in b.get("lines", []) if re.search(r"[A-Za-z0-9]", t)]   # spacer-only lines are not lyrics
    except Exception:
        return [dict(text=" ".join(e.get("text_karaoke", e["text"]).split()), screen=None) for e in json.load(open(os.path.join(R, "metadata", "lyricist", n + ".json"), encoding="utf-8"))]


def mms(a16, lo, hi, words):
    seg = a16[int(lo * 16000):int(hi * 16000)]
    em = emissions(_fa, seg).log_softmax(-1); ratio = len(seg) / em.shape[0] / FA_SR
    tok = [[_dic["*"]]] + [[_dic[c] for pc in fa_norm(w, "en") for c in pc if c in _dic] for w in words] + [[_dic["*"]]]
    if any(not t for t in tok):
        return None
    flat = torch.tensor([x for t in tok for x in t], dtype=torch.int32, device="cuda")
    if len(flat) + 2 >= em.shape[0]:
        return None
    ali, sc = torchaudio.functional.forced_align(em[None], flat[None], blank=0)
    sp = torchaudio.functional.merge_tokens(ali[0], sc[0].exp()); out = []; q = 1
    for w, t in zip(words, tok[1:-1]):
        bb = sp[q:q + len(t)]; q += len(t); out.append(dict(w=w, start=round(lo + bb[0].start * ratio, 2), end=round(lo + bb[-1].end * ratio, 2)))
    return out


def agrees(ws, t, lo, nw, tol):
    return bool(ws) and abs(ws[0]["start"] - t) <= tol and ws[0]["start"] > lo + 0.06 and (ws[-1]["end"] - ws[0]["start"]) >= 0.12 * nw and all(b["start"] >= a["start"] for a, b in zip(ws, ws[1:]))


TAP_TOL = float(os.environ.get("TAP_TOL", "0.6"))   # how far the aligner may move a line from the human tap (band leader 12-02: "a few ms at most")


def spread(words, s0, e0):
    step = (e0 - s0) / len(words)
    return [dict(w=w, start=round(s0 + j * step, 2), end=round(s0 + (j + 1) * step, 2)) for j, w in enumerate(words)]


for n in sys.argv[1:]:
    rows = rows_of(n); ro = load16(os.path.join(R, "_derived", "scratch", "stems", n, "vocals_roformer.flac")); dur = len(ro) / 16000
    dp = os.path.join(R, "_derived", "scratch", "stems", n, "vocals.flac"); stems = [ro] + ([load16(dp)] if os.path.exists(dp) else [])
    hp = os.path.join(R, "metadata", "taps", n + ".json"); lines = []
    ov_p = os.path.join(R, "metadata", "heard", n + ".json")           # the band leader's corrections of the words: {"row": "what is really sung"}
    ov = json.load(open(ov_p, encoding="utf-8")) if os.path.exists(ov_p) else {}
    for k, r in enumerate(rows):
        if str(k) in ov:
            r["text_karaoke"] = r["text"]; r["text"] = ov[str(k)]
    if os.path.exists(hp):
        source = "taps"; T = sorted((x for x in json.load(open(hp, encoding="utf-8"))["taps"] if x["line"] is not None), key=lambda x: x["t"])
        for k, x in enumerate(T):
            r = rows[x["line"]]; words = r["text"].split(); t = x["t"]; t2 = T[k + 1]["t"] if k + 1 < len(T) else min(dur, t + 8.0)
            lo = max(0.0, t - 0.9); hi = min(dur, t2 + 0.3); ws = None; how = None
            try:
                got = [w for s in sts.align(ro[int(lo * 16000):int(hi * 16000)], " ".join(words), language="en", verbose=None).segments for w in s.words]
                if len(got) == len(words):
                    ws = [dict(w=w.word.strip(), start=round(float(w.start) + lo, 2), end=round(float(w.end) + lo, 2)) for w in got]
            except Exception:
                ws = None
            if agrees(ws, t - 0.15, lo, len(words), TAP_TOL):
                how = "tap + stable-ts"
            else:
                for name, st in zip(("tap + MMS-FA (RoFormer stem)", "tap + MMS-FA (Demucs stem)"), stems):
                    try:
                        w2 = mms(st, max(0.0, t - 0.7), min(dur, t2 + 0.2), words)
                    except Exception:
                        w2 = None
                    if agrees(w2, t - 0.15, max(0.0, t - 0.7), len(words), TAP_TOL):
                        ws, how = w2, name; break
            sp = how is None
            if sp:
                s0 = max(0.0, t - 0.15); ws = spread(words, s0, min(t2 - 0.1, s0 + max(1.0, 0.45 * len(words)))); how = "tap (no aligner agreed: words spread evenly)"
            if ws[-1]["end"] > t2 - 0.05 and t2 - 0.05 > ws[-1]["start"] + 0.1:
                ws[-1]["end"] = round(t2 - 0.05, 2)
            lines.append(dict(row=x["line"], screen=r["screen"], text=r["text"], start=ws[0]["start"], end=ws[-1]["end"], status="confirmed", how=how, tap=t, words=ws, words_spread=sp))
    else:
        source = "machine"
        fr = 800; rms = np.sqrt(np.convolve(ro ** 2, np.ones(fr) / fr, "same"))[::fr]; thr = max(0.004, 0.08 * float(np.percentile(rms, 98)))
        sing = lambda a, b: float((rms[int(a * 20):max(int(a * 20) + 1, int(b * 20))] > thr).mean()) if b > a else 0.0
        segs = list(sts.align(ro, "\n".join(r["text"] for r in rows), language="en", original_split=True, verbose=None).segments)
        if len(segs) != len(rows):
            print(f"{n}: {len(segs)} segments back for {len(rows)} rows: skipped"); continue
        A = [dict(t=float(s.start), end=float(s.end), conf=float(sum(w.probability for w in s.words) / max(1, len(s.words))),
                  sw=[dict(w=w.word.strip(), start=round(float(w.start), 2), end=round(float(w.end), 2)) for w in s.words]) for s in segs]
        for k, (r, o) in enumerate(zip(rows, A)):
            words = r["text"].split(); nw = len(words); d = o["end"] - o["t"]; t = o["t"]; t2 = A[k + 1]["t"] if k + 1 < len(A) else t + 6
            basic = d >= 0.12 * nw and d <= 2.2 * nw + 3 and sing(t, t + min(d, 1.0)) >= 0.3 and (k == 0 or t >= A[k - 1]["t"])
            lo = max(0.0, t - 0.75); hi = min(dur, max(lo + 1.5, t2 + 0.2)); ag = []
            if basic:
                for st in stems:
                    try:
                        w2 = mms(st, lo, hi, words)
                    except Exception:
                        w2 = None
                    if agrees(w2, t, lo, nw, 0.45):
                        ag.append(w2)
            ok = basic and len(ag) == len(stems) and len(stems) == 2
            ws = ag[0] if ok else (o["sw"] if len(o["sw"]) == nw else spread(words, t, max(t + 0.3, o["end"])))
            lines.append(dict(row=k, screen=r["screen"], text=r["text"], start=ws[0]["start"], end=ws[-1]["end"], status="confirmed" if ok else "unconfirmed",
                              how=("stable-ts over the song, MMS-FA agrees on both stems" if ok else f"stable-ts only (conf {o['conf']:.2f}; {len(ag)} of {len(stems)} MMS-FA checks agree): do not display"),
                              conf=round(o["conf"], 3), words=ws, words_spread=False))
    for l, r in ((l, rows[l["row"]]) for l in lines):
        if r.get("text_karaoke"):
            l["text_karaoke"] = r["text_karaoke"]
    c = dict(rows=len(rows), lines=len(lines), confirmed=sum(l["status"] == "confirmed" for l in lines), unconfirmed=sum(l["status"] != "confirmed" for l in lines),
             words_spread=sum(bool(l.get("words_spread")) for l in lines))
    os.makedirs(os.path.join(R, "metadata", "timing"), exist_ok=True)
    json.dump(dict(song=n, source=source, duration=round(dur, 2), counts=c, lines=lines), open(os.path.join(R, "metadata", "timing", n + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{n}: {source}: {c}", flush=True)
