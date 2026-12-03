"""Which lyric line is sung where, when the transcript cannot be read (Whisper on a loud live chorus invents phrases):
the forced aligner's own acoustic scores, used as a detector instead of as a placer.
For every distinct line text among the given lines and every window of the vocal stem (WIN s long, every HOP s), the line
is force-aligned as  * line *  (the stars take everything else in the window) and scored by the mean probability of its
letters where it landed. A line that is sung in the window scores high at its true place; one that is not sung scores low
everywhere. Output: detections (line text id, start, end, score) for setup/anchor_align.py to chain like transcript matches.
Usage: <gpu python> setup/line_detect.py NN T0 T1 I0 I1 [--win 6 --hop 1.5]
  writes _derived/overnight/detect_NN.json  {"texts": {id: [line indexes with that text]}, "hits": [[id, t0, t1, score], ...]}
The text is never printed: lines are named by index."""
import argparse, json, os, re, sys
import numpy as np, soundfile as sf, torch, torchaudio

ap = argparse.ArgumentParser(); ap.add_argument("song"); ap.add_argument("t0", type=float); ap.add_argument("t1", type=float); ap.add_argument("i0", type=int); ap.add_argument("i1", type=int)
ap.add_argument("--win", type=float, default=6.0); ap.add_argument("--hop", type=float, default=1.5); a = ap.parse_args()
R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()); n = a.song
sys.path.insert(0, os.environ.get("VIBECUT_STAGING_SCRIPTS", r"$VIBECUT_STAGING\scripts"))
os.environ.setdefault("VIBECUT_SHOW_ROOT", R)
from lyrics_align_show import emissions, norm, SR

L = json.load(open(os.path.join(R, "metadata", "lyricist", n + ".json"), encoding="utf-8"))
key = lambda t: " ".join(re.sub(r"[^a-z' ]", "", t.lower()).split())
texts = {}
for i in range(a.i0, a.i1 + 1):
    texts.setdefault(key(L[i]["text"]), []).append(i)
aud, sr = sf.read(os.path.join(R, "_derived", "scratch", "stems", n, "vocals.flac"), dtype="float32")
if aud.ndim > 1:
    aud = aud.mean(1)
if sr != SR:
    aud = torchaudio.functional.resample(torch.from_numpy(aud), sr, SR).numpy()
bundle = torchaudio.pipelines.MMS_FA; model = bundle.get_model(with_star=True).cuda().eval(); dic = bundle.get_dict(star="*")
hits = []; ids = list(texts)
t = a.t0
while t < a.t1 - 1.0:
    seg = aud[int(t * SR):int(min(a.t1, t + a.win) * SR)]
    em = emissions(model, seg).log_softmax(-1); ratio = len(seg) / em.shape[0] / SR
    for k, tx in enumerate(ids):
        words = [list(pc) for ow in tx.split() for pc in norm(ow, "en")]
        seq = [["*"]] + words + [["*"]]
        tok = [[dic[c] for c in w if c in dic] for w in seq]; tok = [x for x in tok if x]
        flat = torch.tensor([x for w in tok for x in w], dtype=torch.int32, device="cuda")
        if len(flat) + 2 >= em.shape[0]:
            continue
        ali, sc = torchaudio.functional.forced_align(em[None], flat[None], blank=0)
        sp = torchaudio.functional.merge_tokens(ali[0], sc[0].exp())
        body = sp[len(tok[0]):len(sp) - len(tok[-1])]
        if not body:
            continue
        s0, s1 = t + body[0].start * ratio, t + body[-1].end * ratio
        # per word: mean letter score; the line's score is its WORST-half mean, so one loud word cannot carry a line
        ws = []; q = 0
        for w in tok[1:-1]:
            ws.append(float(np.mean([x.score for x in body[q:q + len(w)]]))); q += len(w)
        ws.sort(); low = ws[:max(1, (len(ws) + 1) // 2)]
        hits.append([k, round(s0, 2), round(s1, 2), round(float(np.mean(ws)), 3), round(float(np.mean(low)), 3), round(len(tx.split()) / max(0.1, s1 - s0), 2)])
    t += a.hop
out = os.path.join(R, "_derived", "overnight", f"detect_{n}.json")
json.dump(dict(t0=a.t0, t1=a.t1, win=a.win, hop=a.hop, texts={str(k): texts[tx] for k, tx in enumerate(ids)}, cols=["text id", "start", "end", "mean word score", "worst-half score", "words per s"], hits=hits),
          open(out, "w", encoding="utf-8"), indent=0)
print(f"{n}: {len(ids)} distinct texts, {len(hits)} scores -> {out}")
