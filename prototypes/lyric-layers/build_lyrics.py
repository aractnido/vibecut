"""Lyric events for one song: the lyricist's picks (metadata/lyricist/NN.json) timed on the vocal stem (Whisper words:
_derived/overnight/whisper_NN.json or _derived/check/concept04/whisper_04.json), falling back to the lyric file's times.
Writes _derived/overnight/lyrics_NN.json for render_song.py --lyrics.
Style per song (the four approved looks; 04 = its own Napkin Map).
Usage: python build_lyrics.py NN"""
import json, os, re, sys
R = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"")
STYLE = {"04": "napkin", "05": "impact", "06": "neon", "07": "impact", "08": "neon", "10": "impact", "11": "led", "12": "impact",
         "13": "neon", "14": "chalk", "16": "neon", "17": "led", "18": "chalk", "19": "chalk", "20": "impact", "21": "impact",
         "22": "neon", "23": "led"}
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower().replace("’", "'").replace("in'", "ing"))


def whisper_words(n):
    for p in (R + rf"\_derived\overnight\whisper_{n}.json", R + rf"\_derived\check\concept{n}\whisper_{n}.json"):
        if os.path.exists(p):
            return [w for s in json.load(open(p, encoding="utf-8")) for w in s["words"] if norm(w["w"])]
    return []


def file_times(n):
    L = json.load(open(R + rf"\metadata\lyrics\{n}.json", encoding="utf-8"))
    return [l for b in L.get("blocks", []) for l in b.get("lines", []) if l.get("text")]


def match(tokens, W, t_guess, after):
    """Best window of whisper words for the line tokens near t_guess, starting after `after`: (score, i0, i1)."""
    best = (0.0, None, None); nt = len(tokens)
    if nt == 0:
        return best
    for i in range(len(W)):
        if W[i]["start"] < after - 0.05 or W[i]["start"] < t_guess - 10 or W[i]["start"] > t_guess + 10:
            continue
        j, hit, k = i, 0, 0
        while j < len(W) and k < nt and W[j]["start"] - W[i]["start"] < 2.2 * nt + 3:
            a, b = norm(W[j]["w"]), tokens[k]
            if a == b or (len(a) > 3 and len(b) > 3 and (a.startswith(b[:4]) or b.startswith(a[:4]))):
                hit += 1; k += 1; j += 1
            elif k + 1 < nt and a == tokens[k + 1]:
                k += 2; hit += 1; j += 1
            else:
                j += 1
                if j - i > nt * 2 + 2:
                    break
        sc = hit / nt - 0.01 * abs(W[i]["start"] - t_guess) / 10
        if sc > best[0]:
            best = (sc, i, j - 1)
    return best


def align(lines_tok, W):
    """Global in-order alignment of all lyric tokens to the whisper word stream (Needleman-Wunsch; skipping whisper words
    is cheap, skipping lyric words costs more). Returns per lyric token the matched whisper index or None."""
    toks = [(li, t) for li, L in enumerate(lines_tok) for t in L]; wt = [norm(w["w"]) for w in W]
    n, m = len(toks), len(wt)
    def sim(a, b):
        return 2.0 if a == b else (1.2 if len(a) > 3 and len(b) > 3 and (a.startswith(b[:4]) or b.startswith(a[:4])) else -1.0)
    import numpy as np
    D = np.zeros((n + 1, m + 1), np.float32); B = np.zeros((n + 1, m + 1), np.int8)
    D[1:, 0] = -0.8 * np.arange(1, n + 1)
    for i in range(1, n + 1):
        a = toks[i - 1][1]
        for j in range(1, m + 1):
            d0 = D[i - 1, j - 1] + sim(a, wt[j - 1]); d1 = D[i - 1, j] - 0.8; d2 = D[i, j - 1] - 0.15
            if d0 >= d1 and d0 >= d2:
                D[i, j], B[i, j] = d0, 0
            elif d1 >= d2:
                D[i, j], B[i, j] = d1, 1
            else:
                D[i, j], B[i, j] = d2, 2
    i, j, res = n, m, [None] * n
    while i > 0 and j > 0:
        if B[i, j] == 0:
            if sim(toks[i - 1][1], wt[j - 1]) > 0:
                res[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif B[i, j] == 1:
            i -= 1
        else:
            j -= 1
    per_line = [[] for _ in lines_tok]
    for (li, _), r in zip(toks, res):
        per_line[li].append(r)
    return per_line


def main(n):
    picks = json.load(open(R + rf"\metadata\lyricist\{n}.json", encoding="utf-8"))
    W = whisper_words(n); FT = file_times(n); out = []
    toks = [[norm(x) for x in p["text"].split() if norm(x)] for p in picks]
    al = align(toks, W) if W else [[None] * len(t) for t in toks]
    for p, tk, a in zip(picks, toks, al):
        f = min(FT, key=lambda l: (l["text"] != p["text"], abs(l["start"] - p.get("t", l["start"]))), default=None)
        hits = [x for x in a if x is not None]
        if p.get("pin"):                                                     # director's correction: [t0, t1] wins
            (t0, t1), src, wt = p["pin"], "pin", {}
        elif tk and len(hits) / len(tk) >= 0.45:
            t0, t1, src = W[hits[0]]["start"], W[hits[-1]]["end"], "stem"
            wt = {tk[k]: W[x]["start"] for k, x in enumerate(a) if x is not None}
        else:
            t0, t1, src = (f["start"], f["end"], "file") if f else (p.get("t", 0), p.get("t", 0) + 2, "guess"); wt = {}
        out.append(dict(text=p["text"], show=p.get("show", "line"), words=p.get("words", []), key=[k.lower() for k in ([p["key"]] if isinstance(p.get("key"), str) else p.get("key", []))],   # some picks give one key as a string
                        prop=p.get("prop"), voice=p.get("voice", "her"), t0=round(t0, 2), t_end=round(t1, 2), src=src, wt=wt))
    for k in range(1, len(out)):                                                # file-timed lines must stay in order
        if out[k]["src"] != "stem" and out[k]["t0"] < out[k - 1]["t0"]:
            out[k]["t0"] = out[k - 1]["t_end"] + 0.1; out[k]["t_end"] = max(out[k]["t_end"], out[k]["t0"] + 1.5)
    for k, l in enumerate(out):                                                 # display: until the next line or end + 0.6 s
        nxt = next((m["t0"] for m in out[k + 1:] if m["show"] != "none"), 1e9)
        l["t1"] = round(max(min(nxt - 0.08, l["t_end"] + 0.6), l["t0"] + 1.1), 2)
    style = STYLE.get(n, "impact")
    if style == "napkin":
        res = {"style": "napkin", "events": napkin_events(out)}
    else:
        res = {"style": style, "lines": [dict(t0=l["t0"], t1=l["t1"], words=l["words"], key=l["key"], voice=l["voice"]) for l in out if l["show"] != "none" and l["words"]]}
        if n == "12":                                                           # director: use the yaw/tilt stage plane
            res.update(plane="metadata/planes/12.json", plane_name="here_i_am")
    json.dump(res, open(R + rf"\_derived\overnight\lyrics_{n}.json", "w", encoding="utf-8"), indent=1)
    json.dump(out, open(R + rf"\_derived\overnight\lyrics_{n}_timing.json", "w", encoding="utf-8"), indent=1)
    st = sum(1 for l in out if l["src"] == "stem")
    print(f"{n} {style}: {len(out)} lines, {st} timed on the stem, {len(out) - st} from the file")
    return out


def napkin_events(L):
    ev = []; path_on = False
    for l in L:
        if l["show"] == "none" or not l["words"]:
            continue
        pr = l["prop"]
        if pr in ("napkin", "label") and "where" in l["key"]:
            xt = l["wt"].get("where", l["t0"] + 0.6 * (l["t_end"] - l["t0"]))
            ev.append(dict(type="napkin", t0=l["t0"], t1=l["t1"], x_t=xt, label=pr == "label", cx=1280, cy=1000))
            ev.append(dict(type="phrase", t0=l["t0"], t1=l["t1"], words=l["words"], key=l["key"], cy=1330))
        elif pr == "tag" and "loser" in l["key"]:
            t2 = l["wt"].get("user", l["t0"] + 0.7 * (l["t_end"] - l["t0"]))
            ev.append(dict(type="tag", t0=l["t0"], t1=max(l["t1"], t2 + 2.0), w1="LOSER", w2="& USER", t2=t2, cx=560, cy=1120))
        elif pr == "pile":
            pass
        else:
            ev.append(dict(type="phrase", t0=l["t0"], t1=l["t1"], words=l["words"], key=l["key"]))
            if pr == "path":
                ev.append(dict(type="path", t0=l["t0"], t1=l["t1"] + 1.5, draw=1.8, doodle=any(k in l["key"] for k in ("prowl", "roaming"))))
    piles = [l for l in L if l["prop"] == "pile"]
    if piles:
        ev.append(dict(type="pile", t0=piles[0]["t0"], t1=piles[-1]["t1"] + 2.5, times=[l["t0"] for l in piles]))
        for l in piles:
            ev.append(dict(type="phrase", t0=l["t0"], t1=l["t1"], words=l["words"], key=l["key"], cy=1340))
    return ev


if __name__ == "__main__":
    for n in sys.argv[1:]:
        main(n)
