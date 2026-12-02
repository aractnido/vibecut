"""Second pass for the lines setup/fa_song.py could not validate (what was done by hand on 08 today, automated): the lyric
words are matched in order to the Whisper words of the vocal stem (build_lyrics.align, Needleman-Wunsch); a failed line with
enough matched words gets its own window [first matched word - 0.3, last + 0.4] and is force-aligned alone (validated); if
that fails it keeps the Whisper window. Lines Whisper did not hear are placed in order between their neighbours, inside
the stem's singing. Lines that end up inside talk after the song (no stem singing) are hidden. Every line says where its
time came from ("timing"). Usage: py setup/fa_fix.py NN  -> metadata/lyricist/NN.json, _derived/check/fa/NN-fix.txt"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import build_lyrics as BL

R = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r""); n = sys.argv[1]
P = os.path.join(R, "metadata", "lyricist", n + ".json"); L = json.load(open(P, encoding="utf-8"))
W = BL.whisper_words(n); SM = json.load(open(os.path.join(R, "metadata", "song_map", n + ".json"), encoding="utf-8"))
iv = SM["vocal_intervals_stem"]
sing = lambda a, b: sum(max(0, min(b, y) - max(a, x)) for x, y in iv)
toks = [[BL.norm(x) for x in e["text"].split() if BL.norm(x)] for e in L]
al = BL.align(toks, W) if W else [[None] * len(t) for t in toks]
env = dict(os.environ, REALIGN_SUNG="stem"); rep = []


def fa(i, a, b):
    r = subprocess.run(["py", os.path.join(R, "setup", "realign_idx.py"), n, f"{a:.2f}", f"{b:.2f}", str(i)], capture_output=True, text=True, env=env, cwd=R)
    m = re.search(rf"^\s*{i}\s+([\d.]+)\s+([\d.]+)", r.stdout, re.M)
    return (float(m.group(1)), float(m.group(2))) if "VALIDATED" in r.stdout and m else None


for i, e in enumerate(L):
    if e.get("fa") == "ok" or e.get("show") == "none":
        continue
    hits = [x for x in al[i] if x is not None]
    if toks[i] and len(hits) / len(toks[i]) >= 0.45:
        a, b = W[hits[0]]["start"] - 0.3, W[hits[-1]]["end"] + 0.4
        got = fa(i, a, b)
        if got:
            e["pin"] = list(got); e["fa"] = "ok"; e["timing"] = "MMS-FA alone in the window of its Whisper words (fa_fix)"; rep.append(f"{i}: FA in Whisper window {got}")
        else:
            e["pin"] = [round(a + 0.3, 2), round(b - 0.4, 2)]; e["fa"] = "whisper"; e["timing"] = "Whisper word window on the vocal stem (forced alignment did not validate)"; rep.append(f"{i}: Whisper window {e['pin']}")
            words = e["text"].split(); st = []; k = 0              # each word on its Whisper time where heard, the rest in between
            for w in words:
                if BL.norm(w) and k < len(al[i]):
                    st.append(W[al[i][k]]["start"] if al[i][k] is not None else None); k += 1
                else:
                    st.append(None)
            known = [(j, t) for j, t in enumerate(st) if t is not None]
            if known:
                for j in range(len(st)):
                    if st[j] is None:
                        lo = max(((jj, t) for jj, t in known if jj < j), default=(None, e["pin"][0])); hi = min(((jj, t) for jj, t in known if jj > j), default=(None, e["pin"][1]))
                        st[j] = lo[1] + (hi[1] - lo[1]) * 0.5
                st = [max(st[0], x) for x in st]; st = [round(x, 3) for x in st]
                for j in range(1, len(st)):
                    st[j] = max(st[j], st[j - 1] + 0.05)
                e["word_times"] = [[st[j], (st[j + 1] if j + 1 < len(st) else e["pin"][1])] for j in range(len(st))]
# lines nobody could place: in order between placed neighbours, at least ~1 s each; a neighbour placed only by this pass
# that leaves no room (Whisper matched a repeated phrase elsewhere) is un-placed and joins the group; what still cannot get
# 1 s per line is hidden (better no text than text crammed onto the wrong singing)
fixed = lambda j: "fa_fix" in str(L[j].get("timing", "")) or L[j].get("fa") == "whisper"
end_sing = iv[-1][1] if iv else 0
for _ in range(len(L)):
    group = None
    for i, e in enumerate(L):
        if e.get("show") != "none" and e.get("fa") not in ("ok", "whisper", "between", "hidden"):
            group = i; break
    if group is None:
        break
    placed = [j for j, e in enumerate(L) if e.get("fa") in ("ok", "whisper", "between") and e.get("pin") and e.get("show") != "none"]
    prv = max((j for j in placed if j < group), default=None); nxt = min((j for j in placed if j > group), default=None)
    k = [j for j in range(prv + 1 if prv is not None else 0, nxt if nxt is not None else len(L)) if L[j].get("show") != "none" and L[j].get("fa") not in ("ok", "whisper", "between", "hidden")]
    a_ = L[prv]["pin"][1] + 0.1 if prv is not None else max(0.0, L[nxt]["pin"][0] - 3.0 * len(k) if nxt is not None else 0)
    b_ = L[nxt]["pin"][0] - 0.1 if nxt is not None else min(end_sing, a_ + 3.0 * len(k))
    span = (b_ - a_) / max(1, len(k))
    if span < 1.0 and nxt is not None and fixed(nxt):
        L[nxt]["fa"] = "unplaced"; rep.append(f"{nxt}: un-placed (no room for lines {k[0]}-{k[-1]})"); continue
    if span < 1.0 and prv is not None and fixed(prv):
        L[prv]["fa"] = "unplaced"; rep.append(f"{prv}: un-placed (no room for lines {k[0]}-{k[-1]})"); continue
    for pos, i in enumerate(k):
        if span < 1.0:
            L[i]["show"] = "none"; L[i]["fa"] = "hidden"; L[i]["timing"] = "hidden: could not be placed (no room between aligned lines)"; rep.append(f"{i}: hidden (no room)")
        else:
            t0 = a_ + pos * span; L[i]["pin"] = [round(t0, 2), round(t0 + span * 0.9, 2)]; L[i]["fa"] = "between"
            L[i]["timing"] = "placed in order between its aligned neighbours (not heard by the aligner or Whisper)"; rep.append(f"{i}: between neighbours {L[i]['pin']}")
# order: lines must follow each other; a line that overlaps the previous shown line by more than 0.3 s is moved after it
# when it is not a validated alignment (or hidden when there is no room before the next line)
sh = [i for i, e in enumerate(L) if e.get("show") != "none" and e.get("pin")]
for a_i, b_i in zip(sh, sh[1:]):
    A_, B_ = L[a_i], L[b_i]
    if A_.get("show") == "none" or B_.get("show") == "none":
        continue
    if B_["pin"][0] < A_["pin"][1] - 0.3:
        mover = b_i if B_.get("fa") != "ok" or A_.get("fa") == "ok" else a_i
        M = L[mover]
        if mover == b_i:
            nxt = next((L[j]["pin"][0] for j in sh if j > b_i and L[j].get("show") != "none"), 1e9)
            st = A_["pin"][1] + 0.1; ln = max(0.8, B_["pin"][1] - B_["pin"][0])
            if st + 0.8 < nxt:
                M["pin"] = [round(st, 2), round(min(st + ln, nxt - 0.1), 2)]; M["timing"] = str(M.get("timing", "")) + "; moved after the previous line (order)"; rep.append(f"{mover}: moved after {a_i}")
            else:
                M["show"] = "none"; M["fa"] = "hidden"; M["timing"] = str(M.get("timing", "")) + "; hidden: overlapped its neighbours"; rep.append(f"{mover}: hidden (overlap)")
        else:
            M["show"] = "none"; M["fa"] = "hidden"; M["timing"] = str(M.get("timing", "")) + "; hidden: overlapped a validated line"; rep.append(f"{mover}: hidden (overlap)")
try:                                                            # nothing after the video's fade starts
    _fo = json.load(open(os.path.join(R, "_derived", "check", "director", n + "-plan.json"), encoding="utf-8")).get("fade_out")
except Exception:
    _fo = None
if _fo:
    for i, e in enumerate(L):
        if e.get("show") != "none" and e.get("pin") and e["pin"][0] >= _fo[0] - 0.2:
            e["show"] = "none"; e["timing"] = str(e.get("timing", "")) + "; hidden: after the fade"; rep.append(f"{i}: hidden (after the fade)")
for i, e in enumerate(L):                                       # nothing on screen over talk after the song
    if e.get("show") != "none" and e.get("pin") and sing(*e["pin"]) < 0.25 * (e["pin"][1] - e["pin"][0]):
        e["show"] = "none"; e["timing"] = str(e.get("timing", "")) + "; hidden: no singing on the vocal stem there"; rep.append(f"{i}: hidden (no singing)")
json.dump(L, open(P, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
c = {k: sum(e.get("fa") == k for e in L if e.get("show") != "none") for k in ("ok", "whisper", "between")}; c["hidden"] = sum(e.get("fa") == "hidden" for e in L)
rep.append(f"shown lines: {c}")
open(os.path.join(R, "_derived", "check", "fa", f"{n}-fix.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n"); print(rep[-1])
