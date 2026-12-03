"""Lyric timing from the band leader's taps (setup/lyrics_tap.py): he taps each karaoke line when it starts, "more or
less"; that decides WHAT is sung and roughly WHEN. The aligner then only refines: each tapped line is aligned alone
(stable-ts align on the Mel-Band RoFormer vocal stem) inside its own window [tap - 0.9 s, next tap + 0.3 s], and its
result is kept only when it agrees with the tap (start within 0.8 s, no collapsed words); otherwise the line starts at
the tap (less a 0.15 s reaction) and its words are spread evenly. A line never tapped is not sung: hidden.
Writes (backups *.pre-taps.json once):
  metadata/lyricist/NN.json    "pin" [start, end], "fa": "tap+align" | "tap", "timing"; untapped lines: "show": "none"
  metadata/lyrics_fix/NN.json  word times per line (start equal to the pin's start, as the event builders expect)
  _derived/check/fa/NN-taps-report.txt
Usage: <gpu python> setup/taps_to_timing.py NN"""
import json, os, shutil, sys
import soundfile as sf, torch, torchaudio, stable_whisper

R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()); n = sys.argv[1]
LP = os.path.join(R, "metadata", "lyricist", n + ".json"); FP = os.path.join(R, "metadata", "lyrics_fix", n + ".json")
for p in (LP, FP):
    if os.path.exists(p) and not os.path.exists(p.replace(".json", ".pre-taps.json")):
        shutil.copyfile(p, p.replace(".json", ".pre-taps.json"))
L = json.load(open(LP, encoding="utf-8"))
T = sorted(json.load(open(os.path.join(R, "metadata", "taps", n + ".json"), encoding="utf-8"))["taps"], key=lambda x: x["t"])
aud, sr = sf.read(os.path.join(R, "_derived", "scratch", "stems", n, "vocals_roformer.flac"), dtype="float32"); aud = aud.mean(1) if aud.ndim > 1 else aud
if sr != 16000:
    aud = torchaudio.functional.resample(torch.from_numpy(aud), sr, 16000).numpy()
dur = len(aud) / 16000
model = stable_whisper.load_model(os.environ.get("STS_MODEL", "large-v3"), device="cuda")
# second aligner, tried when stable-ts does not agree with the tap: MMS-FA (letter model) as  * line *  in the same window,
# on the RoFormer stem and then on the Demucs stem (the word times approved earlier in this show came from it)
sys.path.insert(0, os.environ.get("VIBECUT_STAGING_SCRIPTS", r"$VIBECUT_STAGING\scripts")); os.environ.setdefault("VIBECUT_SHOW_ROOT", R)
from lyrics_align_show import emissions, norm as fa_norm, SR as FA_SR
_b = torchaudio.pipelines.MMS_FA; _fa = _b.get_model(with_star=True).cuda().eval(); _dic = _b.get_dict(star="*")
STEMS = [aud]
_dp = os.path.join(R, "_derived", "scratch", "stems", n, "vocals.flac")
if os.path.exists(_dp):
    _a, _sr = sf.read(_dp, dtype="float32"); _a = _a.mean(1) if _a.ndim > 1 else _a
    STEMS.append(torchaudio.functional.resample(torch.from_numpy(_a), _sr, 16000).numpy() if _sr != 16000 else _a)


def mms(a16, lo, hi, words):
    seg = a16[int(lo * 16000):int(hi * 16000)]
    em = emissions(_fa, seg).log_softmax(-1); ratio = len(seg) / em.shape[0] / FA_SR
    per = [[list(pc) for pc in fa_norm(w, "en")] for w in words]                 # a word may be several pieces
    tok = [[_dic["*"]]] + [[_dic[c] for pc in ps for c in pc if c in _dic] for ps in per] + [[_dic["*"]]]
    if any(not t for t in tok):
        return None
    flat = torch.tensor([x for t in tok for x in t], dtype=torch.int32, device="cuda")
    if len(flat) + 2 >= em.shape[0]:
        return None
    ali, sc = torchaudio.functional.forced_align(em[None], flat[None], blank=0)
    sp = torchaudio.functional.merge_tokens(ali[0], sc[0].exp()); out = []; q = 1
    for w, t in zip(words, tok[1:-1]):
        b = sp[q:q + len(t)]; q += len(t)
        out.append(dict(w=w, start=round(lo + b[0].start * ratio, 2), end=round(lo + b[-1].end * ratio, 2), score=round(float(sum(x.score for x in b) / len(b)), 3)))
    return out


def agrees(ws, t, lo, nwords):
    """An alignment is believed only when it agrees with the tap: starts within 0.6 s of it, not glued to the window's
    edge (the aligner giving up), words in order, and the line lasting at least 0.12 s per word."""
    return bool(ws) and abs(ws[0]["start"] - (t - 0.15)) <= 0.6 and ws[0]["start"] > lo + 0.06 and (ws[-1]["end"] - ws[0]["start"]) >= 0.12 * nwords         and all(b["start"] >= a["start"] for a, b in zip(ws, ws[1:]))


fix = []; rep = []; seen = set(); n_al = 0
for k, x in enumerate(T):
    i = x.get("lyricist_line")
    if i is None or i in seen:                    # other words (no line), or a second tap of a line (only its first is a line of the video)
        if i is not None:
            rep.append(f"line {i}: tapped again at {x['t']:.2f} (a repeat: not in the video yet)")
        continue
    seen.add(i); e = L[i]; t = x["t"]; t2 = T[k + 1]["t"] if k + 1 < len(T) else min(dur, t + 8.0)
    words = e["text"].split(); lo = max(0.0, t - 0.9); hi = min(dur, t2 + 0.3)
    ws = None
    try:
        res = model.align(aud[int(lo * 16000):int(hi * 16000)], " ".join(words), language="en", verbose=None)
        got = [w for s in res.segments for w in s.words]
        if len(got) == len(words):
            ws = [dict(w=w.word.strip(), start=round(float(w.start) + lo, 2), end=round(float(w.end) + lo, 2), score=round(float(w.probability), 3)) for w in got]
    except Exception as ex:
        rep.append(f"line {i}: aligner error {repr(ex)[:80]}")
    ok = agrees(ws, t, lo, len(words)); tool = "stable-ts"
    if not ok:
        for name, st in zip(("MMS-FA on the RoFormer stem", "MMS-FA on the Demucs stem"), STEMS):
            try:
                w2 = mms(st, max(0.0, t - 0.7), min(dur, t2 + 0.2), words)
            except Exception as ex:
                w2 = None
            if agrees(w2, t, max(0.0, t - 0.7), len(words)):
                ws, ok, tool = w2, True, name; break
    if ok:
        ws[-1]["end"] = min(ws[-1]["end"], t2 - 0.05) if ws[-1]["end"] > t2 - 0.05 and t2 - 0.05 > ws[-1]["start"] + 0.1 else ws[-1]["end"]
        n_al += 1; how = "tap+align"; note = f"the band leader's tap at {t:.2f}, word times by {tool} inside the tap's window (start moved {ws[0]['start'] - t:+.2f} s)"
    else:
        s0 = max(0.0, t - 0.15); e0 = min(t2 - 0.1, s0 + max(1.0, 0.45 * len(words))); step = (e0 - s0) / len(words)
        ws = [dict(w=w, start=round(s0 + j * step, 2), end=round(s0 + (j + 1) * step, 2), score=0.0) for j, w in enumerate(words)]
        how = "tap"; note = f"the band leader's tap at {t:.2f} (the aligner did not agree with it there: words spread evenly)"
    e["pin"] = [ws[0]["start"], ws[-1]["end"]]; e["fa"] = how; e["timing"] = note; e.pop("word_times", None)
    fix.append(dict(text=e["text"], start=ws[0]["start"], end=ws[-1]["end"], words=ws))
    rep.append(f"line {i:3d}  tap {t:7.2f}  ->  {ws[0]['start']:7.2f} - {ws[-1]['end']:7.2f}  {how}" + (f"  ({tool})" if ok else ""))
hidden = []
for i, e in enumerate(L):
    if i not in seen and e.get("show") != "none":
        e["show_before"] = e.get("show"); e["show"] = "none"; e["fa"] = "hidden"; e["timing"] = "not tapped by the band leader: not sung in this performance"; hidden.append(i)
json.dump(L, open(LP, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
os.makedirs(os.path.dirname(FP), exist_ok=True); json.dump(dict(lines=fix, source="taps_to_timing.py (taps + stable-ts per line)"), open(FP, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
head = f"{n}: {len(seen)} tapped lines timed ({n_al} refined by the aligner, {len(seen) - n_al} on the tap alone); hidden because never tapped: {hidden}"
os.makedirs(os.path.join(R, "_derived", "check", "fa"), exist_ok=True)
open(os.path.join(R, "_derived", "check", "fa", f"{n}-taps-report.txt"), "w", encoding="utf-8").write(head + "\n" + "\n".join(rep) + "\n"); print(head)
