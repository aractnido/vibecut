import json, re, subprocess, numpy as np, torch
M = r"$VIBECUT_SHOW_ROOT\metadata"
SR = 22050
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", r"$VIBECUT_SHOW_ROOT\_derived\scratch\lyrics\12\vocals.wav", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
x = torch.from_numpy(np.frombuffer(pcm, np.float32).copy()).cuda()
hop = 220
S = torch.stft(x, 1024, hop, window=torch.hann_window(1024, device="cuda"), return_complex=True).abs()
f = torch.fft.rfftfreq(1024, 1 / SR).cuda()
S = S[(f > 150) & (f < 5000)]
rms = S.pow(2).mean(0).sqrt().cpu().numpy()
db = 20 * np.log10(rms + 1e-6); db -= np.percentile(db, 95)
L = torch.log1p(S * 10); flux = torch.clamp(L[:, 1:] - L[:, :-1], min=0).sum(0).cpu().numpy()
np.save(r"$VIBECUT_SHOW_ROOT\_derived\check\qa12\qa_r1\db.npy", db)
norm = lambda w: re.sub(r"[^a-z]", "", w.lower())
words = []
for src in ("lyrics_fix", "lyrics"):
    d = json.load(open(f"{M}/{src}/12.json", encoding="utf-8"))
    lines = d["lines"] if src == "lyrics_fix" else [ln for b in d["blocks"] for ln in b["lines"]]
    for ln in lines:
        for w in ln.get("words") or []:
            t = w.get("start", w.get("s"))
            if t is not None: words.append((src, norm(w.get("word", w.get("text", w.get("w", "")))), float(t)))
a = json.load(open(f"{M}/lyric_annotations/12.json", encoding="utf-8"))
def onset(t, w=0.35):
    # first frame in [t-w, t+w] where level rises above -30 dB after >=60 ms below, else strongest flux peak
    i0, i1 = int((t - w) * 100), int((t + w) * 100)
    seg = db[i0:i1]
    on = [i0 + j for j in range(6, len(seg)) if seg[j] > -30 and (seg[j-6:j] < -30).all()]
    fl = flux[i0:i1]; pk = i0 + int(np.argmax(fl))
    return (on[0] / 100 if on else None), pk / 100, db[int(t*100)]
print("t_line word at fix lyr onset fluxpk dB@at")
for ln in a["lines"]:
    at = (ln.get("cfg") or {}).get("at") or {}
    for w, t in at.items():
        n = norm(w)
        c = {s: min((tt for ss, nn, tt in words if ss == s and nn == n), key=lambda tt: abs(tt - t), default=None) for s in ("lyrics_fix", "lyrics")}
        c = {k: (v if v is not None and abs(v - t) < 2.5 else None) for k, v in c.items()}
        o, pk, d0 = onset(t)
        print(f"{ln['t']:7} {w:9} {t:7.2f} {c['lyrics_fix'] if c['lyrics_fix'] is not None else '-':>7} {c['lyrics'] if c['lyrics'] is not None else '-':>7} {o if o else '-':>7} {pk:7.2f} {d0:5.0f}")
