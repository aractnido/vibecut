"""Song 23 redo 12-02b: raw MMS forced alignment of every tapped line's words on BOTH vocal stems (RoFormer, Demucs),
inside a window around the tapped line. Writes the raw per-word starts/ends of both stems; decisions are made on the CPU
afterwards (fa23_decide.py). GPU (MMS-FA). Run from the show root with the GPU python."""
import json, os, sys
import numpy as np, soundfile as sf, torch, torchaudio
sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
from lyrics_align_show import emissions, norm as fa_norm, SR as FA_SR

R = "$VIBECUT_SHOW_ROOT"; n = "23"
_b = torchaudio.pipelines.MMS_FA; _fa = _b.get_model(with_star=True).cuda().eval(); _dic = _b.get_dict(star="*")


def load16(p):
    a, sr = sf.read(p, dtype="float32"); a = a.mean(1) if a.ndim > 1 else a
    return torchaudio.functional.resample(torch.from_numpy(a), sr, 16000).numpy() if sr != 16000 else a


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
        bb = sp[q:q + len(t)]; q += len(t)
        out.append(dict(w=w, start=round(lo + bb[0].start * ratio, 3), end=round(lo + bb[-1].end * ratio, 3),
                        score=round(float(np.mean([b.score for b in bb])), 3)))
    return out


D = json.load(open(f"{R}/metadata/timing/{n}.json", encoding="utf-8"))
ro = load16(f"{R}/_derived/scratch/stems/{n}/vocals_roformer.flac"); dm = load16(f"{R}/_derived/scratch/stems/{n}/vocals.flac")
dur = len(ro) / 16000
L = sorted(D["lines"], key=lambda l: l["start"]); out = []
for k, l in enumerate(L):
    words = [w["w"] for w in l["words"]]
    nxt = L[k + 1]["start"] if k + 1 < len(L) else dur
    res = {}
    for tag, (lo, hi) in {"tight": (l["start"] - 0.5, l["end"] + 0.6),
                          "wide": (l["start"] - 1.0, min(max(l["end"], nxt) + 0.8, l["end"] + 3.0))}.items():
        lo, hi = max(0.0, lo), min(dur, hi)
        try:
            res[tag] = dict(lo=lo, hi=hi, ro=mms(ro, lo, hi, words), dm=mms(dm, lo, hi, words))
        except Exception as e:
            res[tag] = dict(err=str(e))
    out.append(dict(row=l["row"], start=l["start"], end=l["end"], tap=l.get("tap"), words=l["words"], fa=res))
    print(l["row"], flush=True)
json.dump(out, open(f"{R}/_derived/check/own/23/redo1202b/fa23_raw.json", "w", encoding="utf-8"), indent=1)
print("ok")
