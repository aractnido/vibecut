"""19: re-align every line containing "home" on the vocal stems (MMS-FA, as setup/song_timing.py mms()) inside the line's
window, and list vocal-energy onsets near each "home". Writes _derived/check/own/19/home_fa.json. GPU (torch)."""
import json, os, sys
import numpy as np, soundfile as sf, torch, torchaudio
R = r"$VIBECUT_SHOW_ROOT"
sys.path.insert(0, r"$VIBECUT_STAGING\scripts"); os.environ.setdefault("VIBECUT_SHOW_ROOT", R)
from lyrics_align_show import emissions, norm as fa_norm, SR as FA_SR
_b = torchaudio.pipelines.MMS_FA; _fa = _b.get_model(with_star=True).cuda().eval(); _dic = _b.get_dict(star="*")


def load16(p):
    a, sr = sf.read(p, dtype="float32"); a = a.mean(1) if a.ndim > 1 else a
    return torchaudio.functional.resample(torch.from_numpy(a), sr, 16000).numpy() if sr != 16000 else a


def mms(a16, lo, hi, words):
    seg = a16[int(lo * 16000):int(hi * 16000)]
    em = emissions(_fa, seg).log_softmax(-1); ratio = len(seg) / em.shape[0] / FA_SR
    tok = [[_dic["*"]]] + [[_dic[c] for pc in fa_norm(w, "en") for c in pc if c in _dic] for w in words] + [[_dic["*"]]]
    flat = torch.tensor([x for t in tok for x in t], dtype=torch.int32, device="cuda")
    ali, sc = torchaudio.functional.forced_align(em[None], flat[None], blank=0)
    sp = torchaudio.functional.merge_tokens(ali[0], sc[0].exp()); out = []; q = 1
    for w, t in zip(words, tok[1:-1]):
        bb = sp[q:q + len(t)]; q += len(t)
        out.append(dict(w=w, start=round(lo + bb[0].start * ratio, 2), end=round(lo + bb[-1].end * ratio, 2), score=round(float(np.mean([b.score for b in bb])), 3)))
    return out


st = {k: load16(os.path.join(R, "_derived", "scratch", "stems", "19", f)) for k, f in (("ro", "vocals_roformer.flac"), ("dm", "vocals.flac"))}
a = st["ro"]; hop = 160                                                       # 10 ms energy envelope
rms = np.sqrt(np.convolve(a ** 2, np.ones(400) / 400, "same"))[::hop]; db = 20 * np.log10(rms + 1e-6)
T = json.load(open(os.path.join(R, "metadata", "timing", "19.json"), encoding="utf-8")); L = T["lines"]
res = []
for k, l in enumerate(L):
    if "home" not in l["text"].lower():
        continue
    words = l["text"].split(); nxt = L[k + 1]["start"] if k + 1 < len(L) else l["end"] + 3
    lo = max(0.0, l["start"] - 0.7); hi = max(l["end"], nxt) + 0.2
    fa = {}
    for name, s in st.items():
        try:
            fa[name] = mms(s, lo, hi, words)
        except Exception as e:
            fa[name] = str(e)
    # energy onsets: rises of >= 8 dB within 120 ms, above -40 dB, in the window
    i0, i1 = int(lo * 100), int(hi * 100); on = []
    for i in range(i0 + 12, i1):
        if db[i] > -40 and db[i] - db[i - 12] >= 8 and (not on or i / 100 - on[-1] > 0.25):
            on.append(round(i / 100, 2))
    res.append(dict(row=l["row"], text=l["text"], lo=round(lo, 2), hi=round(hi, 2), cur=l["words"], fa=fa, onsets=on,
                    env=[round(float(x), 1) for x in db[i0:i1:5]]))
    print(l["row"], l["text"], "cur", [(w["w"], w["start"]) for w in l["words"]])
    for name in fa:
        print("   ", name, [(w["w"], w["start"], w["score"]) for w in fa[name]] if isinstance(fa[name], list) else fa[name])
    print("    onsets", on)
json.dump(res, open(os.path.join(R, "_derived", "check", "own", "19", "home_fa.json"), "w"), indent=1)
