"""Lyric timing for a LIVE performance: the karaoke/MIDI lyrics are the anchor, the concert transcript says what was sung.

Why (band leader, after a last chorus came out wrong from start to end): forced alignment answers only "when is each word
sung". Given the karaoke text it pins every line somewhere, with the same confidence whether the line was sung or not, and
a validator that only asks "is there singing here" passes it. A live singer repeats a line, skips one, changes the order,
or shouts to the room ("come on guys"); the karaoke text has no room for any of that.

Method (his words: "use midi lyrics as an anchor; when things look off, align the next near match of the concert
transcript to midi"):
1. The karaoke lines, in their order, are the backbone (metadata/lyricist/NN.json: "text"; "show": "none" stays hidden).
2. The transcript of THIS performance (Whisper words on the vocal stem) is walked alongside. Every place where a run of
   transcript words is a near match of a line is a candidate; the best chain of candidates that keeps both the line order
   and the time order is the set of ANCHORS. A line never lands on words it does not match.
3. Between two anchors nothing is forced:
   - transcript words with no line: "adlib" (heard clearly, in no line), "repeat" (a near match of a line that already
     has its anchor: an extra chorus) or "unclear" (heard badly: probably singing the transcript could not read);
   - lines with no near match: placed in order in the singing that is left between the anchors ("between", unconfirmed),
     or marked "not_sung" when there is no room. Both are listed for the ear; a lyric line never covers an ad-lib.
4. Forced alignment comes last and only inside an anchored line's own window, for the word times (realign_idx.py).

Usage: py anchor_align.py NN [--min 0.6] [--apply]
  reads   metadata/lyricist/NN.json, _derived/overnight/whisper_NN.json, metadata/song_map/NN.json (vocal_intervals_stem)
  writes  metadata/lyrics_anchor/NN.json and _derived/check/fa/NN-anchor.txt (what to listen to)
  --apply also writes the times into metadata/lyricist/NN.json (backup NN.pre-anchor.json): anchors and between-lines get
          their "pin", not-sung lines are hidden. Without it nothing the renderer reads is touched.
The show folder is $VIBECUT_SHOW_ROOT (or the current folder). CPU only: this is string matching on a few hundred words."""
import argparse, json, os, re, shutil

ap = argparse.ArgumentParser(); ap.add_argument("song"); ap.add_argument("--min", type=float, default=0.6); ap.add_argument("--apply", action="store_true"); ap.add_argument("--far", type=float, default=25.0)
a = ap.parse_args(); n = a.song
R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd())
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower().replace("’", "'").replace("in'", "ing"))
def same(x, y):
    """The same word as Whisper may have read it: equal, the same first 4 letters, or one letter off (shook / shoot)."""
    if x == y or (len(x) > 3 and len(y) > 3 and (x.startswith(y[:4]) or y.startswith(x[:4]))):
        return True
    if len(x) >= 4 and len(x) == len(y):
        return sum(c != d for c, d in zip(x, y)) == 1
    return False

LP = os.path.join(R, "metadata", "lyricist", n + ".json"); L = json.load(open(LP, encoding="utf-8"))
import glob
READ = {}                                      # every reading of the performance: whisper_NN.json, whisper_NN.<name>.json (transcribe_concert.py)
for f in sorted(glob.glob(os.path.join(R, "_derived", "overnight", f"whisper_{n}*.json"))):
    ws = [w for s in json.load(open(f, encoding="utf-8")) for w in s["words"] if norm(w["w"])]
    if ws:
        READ[os.path.basename(f)[len(f"whisper_{n}"):-5].strip(".") or "stem"] = ws
W = []; wt = []
iv = json.load(open(os.path.join(R, "metadata", "song_map", n + ".json"), encoding="utf-8")).get("vocal_intervals_stem") or []
T = [[norm(x) for x in e["text"].split() if norm(x)] for e in L]
shown = [i for i, e in enumerate(L) if e.get("show") != "none" and T[i]]
# Where the karaoke/MIDI timeline expects each line (its time in the first whole-song pass, "t_guess", else its current
# time): the anchor is a place as well as a text. A chorus line's words are sung in every chorus; without this a line of
# the last chorus anchors on the second one, 50 s early. A near match further than --far seconds from it is not a match.
EXP = {i: (L[i].get("t_guess") if L[i].get("t_guess") is not None else (L[i].get("pin") or [None])[0]) for i in shown}


def use(name):
    global W, wt
    W = READ[name]; wt = [norm(w["w"]) for w in W]


def near(i, j):
    """Line i read from transcript word j: (score, last word index, matched word indexes). In order, a word of the line
    may be skipped; the score is hits over the longer of (line length, words spanned), so scattered common words score low."""
    t = T[i]; k = 0; hits = []; jj = j
    while jj < len(W) and k < len(t) and jj - j < len(t) * 2 + 2 and W[jj]["start"] - W[j]["start"] < 2.2 * len(t) + 3:
        if same(wt[jj], t[k]):
            hits.append(jj); k += 1
        elif k + 1 < len(t) and same(wt[jj], t[k + 1]):
            hits.append(jj); k += 2
        jj += 1
    if not hits or hits[0] != j:
        return 0.0, j, []
    return len(hits) / max(len(t), hits[-1] - j + 1), hits[-1], hits


# 1. candidates: every near match of every shown line (short lines need every word, so "yeah you" cannot anchor on noise)
C = []
for name in READ:
    use(name)
    for i in shown:
        need = 1.0 if len(T[i]) <= 2 else a.min
        for j in range(len(W)):
            sc, j1, hits = near(i, j)
            if sc >= need and (EXP[i] is None or abs(W[j]["start"] - EXP[i]) <= a.far):
                p = sum(W[x].get("p", 1.0) for x in hits) / len(hits)
                C.append(dict(line=i, src=name, t0=W[j]["start"], t1=W[j1]["end"], score=round(sc, 2), w=len(hits) * sc * (0.5 + 0.5 * p),
                              wt=[[W[x]["start"], W[x]["end"]] for x in hits]))
for c in C:                                    # a line read at the same place by more than one reading is worth more
    c["seen"] = sorted({d["src"] for d in C if d["line"] == c["line"] and min(c["t1"], d["t1"]) - max(c["t0"], d["t0"]) > 0.3 * (c["t1"] - c["t0"])})
    c["w"] *= 1 + 0.5 * (len(c["seen"]) - 1)
C.sort(key=lambda c: (c["t0"], c["line"]))
# 2. the best chain: line order and time order both kept (a line after a later line, or over it in time, is not allowed)
best = [c["w"] for c in C]; prev = [-1] * len(C)
for y in range(len(C)):
    for x in range(y):
        if C[x]["line"] < C[y]["line"] and C[x]["t1"] <= C[y]["t0"] + 0.05 and best[x] + C[y]["w"] > best[y]:
            best[y] = best[x] + C[y]["w"]; prev[y] = x
chain = []
if C:
    y = max(range(len(C)), key=lambda q: best[q])
    while y >= 0:
        chain.append(C[y]); y = prev[y]
    chain.reverse()
anch = {c["line"]: c for c in chain}
prim = max(READ, key=lambda k: (sum(c["src"] == k for c in chain), len(READ[k]))) if READ else None   # the reading the anchors came from most
if prim:
    use(prim)
used = {j for j, w in enumerate(W) if any(c["t0"] - 0.15 <= (w["start"] + w["end"]) / 2 <= c["t1"] + 0.15 for c in chain)}

# 3a. transcript words outside every anchor: phrases (split at 0.6 s of silence), each labelled
extras = []; cur = []
for j in range(len(W) + 1):
    if j < len(W) and j not in used and (not cur or W[j]["start"] - W[cur[-1]]["end"] <= 0.6 and j == cur[-1] + 1):
        cur.append(j); continue
    if cur:
        p = sum(W[x].get("p", 1.0) for x in cur) / len(cur)
        rep = max(((near(i, cur[0])[0], i) for i in shown), default=(0, None))
        kind = "repeat" if rep[0] >= a.min and len(cur) >= 2 else ("adlib" if p >= 0.6 and len(cur) >= 2 else "unclear")
        extras.append(dict(t0=round(W[cur[0]]["start"], 2), t1=round(W[cur[-1]]["end"], 2), kind=kind, heard_p=round(p, 2), n_words=len(cur),
                           starts=" ".join(W[x]["w"].strip() for x in cur[:4]), **({"line": rep[1]} if kind == "repeat" else {})))
    cur = [j] if j < len(W) and j not in used else []


# 3b. lines without an anchor: in order, in the singing left between their anchored neighbours (never over an ad-lib/repeat)
def free(t0, t1):
    seg = [[max(t0, x), min(t1, y)] for x, y in iv if min(t1, y) - max(t0, x) > 0.2] if iv else [[t0, t1]]
    for e in extras:
        if e["kind"] in ("adlib", "repeat"):
            seg = [s for x, y in seg for s in ([x, min(y, e["t0"])], [max(x, e["t1"]), y]) if s[1] - s[0] > 0.2]
    return seg


out = {i: dict(status="hidden") for i in range(len(L))}
for i, c in anch.items():
    out[i] = dict(status="anchor", pin=[round(c["t0"], 2), round(c["t1"], 2)], score=c["score"], readings=c["seen"], heard_words=c["wt"])
order = sorted(anch); end = max((y for _, y in iv), default=W[-1]["end"] if W else 0)
bounds = [(None, order[0])] + list(zip(order, order[1:])) + [(order[-1], None)] if order else [(None, None)]
for lo, hi in bounds:
    grp = [i for i in shown if (lo is None or i > lo) and (hi is None or i < hi)]
    if not grp:
        continue
    t0 = anch[lo]["t1"] + 0.1 if lo is not None else 0.0; t1 = anch[hi]["t0"] - 0.1 if hi is not None else end
    seg = free(t0, t1); room = sum(y - x for x, y in seg); words = sum(len(T[i]) for i in grp)
    if room < 0.8 * len(grp) or room < 0.22 * words:
        for i in grp:
            out[i] = dict(status="not_sung", why=f"no near match in the transcript and no room between its neighbours ({room:.1f} s of singing for {len(grp)} lines)")
        continue
    # in order through the free singing, each line a share by its word count, at a singing pace (no line stretched over a long hold)
    per = min(room / words, 0.6); pos = 0.0; flat = seg
    def at(d):
        for x, y in flat:
            if d <= y - x:
                return x + d
            d -= y - x
        return flat[-1][1]
    step = room / words
    for i in grp:
        s = at(pos); e_ = min(at(pos + len(T[i]) * step), s + max(1.0, len(T[i]) * per))
        out[i] = dict(status="between", pin=[round(s, 2), round(e_, 2)], why="no near match in the transcript: placed in order in the singing between its anchored neighbours (unconfirmed)")
        pos += len(T[i]) * step

os.makedirs(os.path.join(R, "metadata", "lyrics_anchor"), exist_ok=True); os.makedirs(os.path.join(R, "_derived", "check", "fa"), exist_ok=True)
json.dump(dict(song=n, method="karaoke lines as anchor, concert transcript near matches (anchor_align.py)", min_score=a.min,
               lines=[dict(i=i, **out[i]) for i in range(len(L))], extras=extras),
          open(os.path.join(R, "metadata", "lyrics_anchor", n + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
mm = lambda t: f"{int(t // 60)}:{t % 60:05.2f}"
cnt = {k: sum(out[i]["status"] == k for i in shown) for k in ("anchor", "between", "not_sung")}
rep = [f"{n}: readings {list(READ)} (voice with no line is from '{prim}'); {len(shown)} shown lines: {cnt['anchor']} anchored on the transcript, {cnt['between']} placed between anchors (unconfirmed), {cnt['not_sung']} not sung; "
       f"voice with no line: {sum(e['kind'] == 'adlib' for e in extras)} ad-lib, {sum(e['kind'] == 'repeat' for e in extras)} repeat, {sum(e['kind'] == 'unclear' for e in extras)} unclear", "", "LISTEN HERE (not confirmed by the transcript):"]
run = []
for i in shown + [None]:
    if i is not None and out[i]["status"] in ("between", "not_sung"):
        run.append(i); continue
    if run:
        ts = [out[x]["pin"] for x in run if "pin" in out[x]]
        rep.append(f"  lines {run[0]}-{run[-1]} ({', '.join(sorted({out[x]['status'] for x in run}))})" + (f"  {mm(ts[0][0])} - {mm(ts[-1][1])}" if ts else ""))
    run = []
rep += ["", "VOICE WITH NO LINE:"] + [f"  {mm(e['t0'])} - {mm(e['t1'])}  {e['kind']:8s} {e['n_words']} words, heard {e['heard_p']:.2f}" + (f", like line {e['line']}" if "line" in e else "") + f"  starts: {e['starts']}" for e in extras]
rep += ["", "LINES:"] + [f"  {i:3d} {out[i]['status']:9s} " + (f"{mm(out[i]['pin'][0])} - {mm(out[i]['pin'][1])}" if "pin" in out[i] else "") + (f"  score {out[i]['score']}  {'+'.join(out[i]['readings'])}" if "score" in out[i] else "") for i in shown]
open(os.path.join(R, "_derived", "check", "fa", f"{n}-anchor.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n"); print(rep[0])
if a.apply:
    shutil.copyfile(LP, LP.replace(".json", ".pre-anchor.json"))
    for i in shown:
        o = out[i]; e = L[i]
        if o["status"] == "not_sung":
            e["show_before"] = e.get("show"); e["show"] = "none"; e["fa"] = "hidden"; e["timing"] = "anchor_align: " + o["why"]
        else:
            e["pin"] = o["pin"]; e["fa"] = "anchor" if o["status"] == "anchor" else "between"; e.pop("word_times", None)
            e["timing"] = "anchor_align: near match of the concert transcript" + (f" (score {o['score']})" if o["status"] == "anchor" else "; " + o["why"])
    json.dump(L, open(LP, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("applied to", LP)
