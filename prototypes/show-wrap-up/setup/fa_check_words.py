"""Word-level forced-alignment pass over a song's timing file (the band leader 12-02 on song 19: "didn't you run FA?" after a
word was coloured 2.5 s after it was sung). For every confirmed line: MMS-FA of the line's words on BOTH vocal stems
(RoFormer and Demucs) inside a window around the line; a word is moved only when both stems agree on its start (within
0.20 s) and that start differs from the file by more than 0.35 s; words stay in order. Prints every change; writes the file
(backup <NN>.pre-fa.json). GPU (MMS-FA, torchaudio on CUDA).
Usage: <gpu python> setup/fa_check_words.py NN [--dry]"""
import json, os, sys, shutil
n = sys.argv[1]; DRY = "--dry" in sys.argv
sys.argv = [sys.argv[0]]
import song_timing as ST  # noqa: E402  (loads the models; runs over no songs)

R = ST.R; p = os.path.join(R, "metadata", "timing", n + ".json"); D = json.load(open(p, encoding="utf-8"))
ro = ST.load16(os.path.join(R, "_derived", "scratch", "stems", n, "vocals_roformer.flac"))
dm = ST.load16(os.path.join(R, "_derived", "scratch", "stems", n, "vocals.flac")); dur = len(ro) / 16000
L = sorted([l for l in D["lines"] if l["status"] == "confirmed" and l.get("words")], key=lambda l: l["start"])
changes = 0
for k, l in enumerate(L):
    words = [w["w"] for w in l["words"]]
    nxt = L[k + 1]["start"] if k + 1 < len(L) else dur
    lo = max(0.0, l["start"] - 1.0); hi = min(dur, max(l["end"], nxt) + 0.8)
    try:
        a = ST.mms(ro, lo, hi, words); b = ST.mms(dm, lo, hi, words)
    except Exception:
        continue
    if not a or not b:
        continue
    new = [dict(w) for w in l["words"]]; moved = []
    for i, (wa, wb) in enumerate(zip(a, b)):
        if abs(wa["start"] - wb["start"]) <= 0.20:
            s = round((wa["start"] + wb["start"]) / 2, 2); e = round((wa["end"] + wb["end"]) / 2, 2)
            if abs(s - new[i]["start"]) > 0.35:
                moved.append((new[i]["w"], new[i]["start"], s)); new[i]["start"], new[i]["end"] = s, max(e, s + 0.1)
    if moved and all(x["start"] <= y["start"] for x, y in zip(new, new[1:])):
        print(f"row {l['row']}: " + ", ".join(f"{w} {o:.2f}->{s:.2f}" for w, o, s in moved), flush=True)
        changes += len(moved)
        if not DRY:
            l["words"] = new; l["start"] = new[0]["start"]; l["end"] = max(l["end"], new[-1]["end"])
            l["how"] = l.get("how", "") + " | 12-02 FA pass (both stems agree): " + ", ".join(f"{w} {o}->{s}" for w, o, s in moved)
print(changes, "word starts moved", "(dry run)" if DRY else "")
if not DRY and changes:
    shutil.copy(p, p.replace(".json", ".pre-fa.json")); json.dump(D, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
