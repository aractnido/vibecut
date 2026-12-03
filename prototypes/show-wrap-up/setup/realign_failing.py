"""L3: re-align the lines the first pass flagged (ok=False). Each run of consecutive failing lines is re-aligned jointly
and in order (realign_window.py, MMS-FA on the GPU with a star between lines) inside the window bounded by its good
neighbours: [previous ok line's end, next ok line's start]. A result is taken only when realign_window's validator
passes (every word on singing, no internal gaps, ordered, plausible pace, no uncovered singing); otherwise the run is
retried once with the window widened by 1.5 s, then left as it was and reported.
First run keeps the first-pass file at metadata/lyrics_v1/NN.json. Usage: realign_failing.py [NN ...]"""
import json, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = r"$VIBECUT_SHOW_ROOT"
PY = r"$GPU_PYTHON"
RW = r"$VIBECUT_STAGING\scripts\realign_window.py"
LY = os.path.join(ROOT, "metadata", "lyrics")
V1 = os.path.join(ROOT, "metadata", "lyrics_v1")
FIX = os.path.join(ROOT, "metadata", "lyrics_fix")
SM = os.path.join(ROOT, "metadata", "song_map")
NUMS = {"1969": "nineteen sixty nine", "69": "sixty nine"}
FILLER = re.compile(r"\(?\s*((oh|ooh|yeah|uh|huh|uh-huh|whoa|woah|hey|na|la|ah|yeah-yeah|mm)[\s,!.-]*)+\)?", re.I)
ENV = dict(os.environ, VIBECUT_SHOW_ROOT=ROOT)


def clean(t):
    t = re.sub(r"[\"“”()\[\]]", "", t).strip()
    for k, v in NUMS.items():
        t = re.sub(rf"\b{k}\b", v, t)
    return t


def window(num, t0, t1, texts):
    r = subprocess.run([PY, "-X", "utf8", RW, num, f"{t0:.2f}", f"{t1:.2f}", "|".join(texts)], capture_output=True,
                       text=True, encoding="utf-8", env=ENV)
    if "VALIDATED" not in r.stdout:
        return None, (r.stdout + r.stderr[-400:]).strip().splitlines()[1:4]
    fx = json.load(open(os.path.join(FIX, num + ".json"), encoding="utf-8"))["lines"]
    got = sorted((l for l in fx if t0 - 0.01 <= l["start"] <= t1 + 0.01), key=lambda l: l["start"])
    return (got if len(got) == len(texts) else None), [f"{len(got)} lines back for {len(texts)}"]


def song(num):
    p = os.path.join(LY, num + ".json")
    if not os.path.exists(os.path.join(V1, num + ".json")):
        shutil.copy2(p, os.path.join(V1, num + ".json"))
    d = json.load(open(os.path.join(V1, num + ".json"), encoding="utf-8"))
    sung = json.load(open(os.path.join(SM, num + ".json"), encoding="utf-8"))["vocal_intervals"]
    flat = [l for b in d["blocks"] for l in b["lines"]]
    for l in flat:
        l.pop("realigned", None); l.pop("unsung", None)
    runs, cur = [], []
    for i, l in enumerate(flat):
        if not l.get("ok") and re.sub(r"[^A-Za-z0-9]", "", l["text"]):
            cur.append(i)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    if os.path.exists(os.path.join(FIX, num + ".json")):
        os.remove(os.path.join(FIX, num + ".json"))
    log, fixed = [], 0
    for run0 in runs:
        done = False
        got, why = None, ["no window"]
        for grow in (0, 1, 2):                              # widen the section by ok neighbours on each side
            lo, hi, k = run0[0], run0[-1], 0
            while k < grow:
                lo, hi, k = max(0, lo - 1), min(len(flat) - 1, hi + 1), k + 1
            prv = next((flat[j] for j in range(lo - 1, -1, -1) if flat[j].get("ok")), None)
            nxt = next((flat[j] for j in range(hi + 1, len(flat)) if flat[j].get("ok")), None)
            t0 = prv["end"] + 0.05 if prv else max(0.0, sung[0][0] - 0.5)
            t1 = nxt["start"] - 0.05 if nxt else sung[-1][1] + 0.5
            full = [i for i in range(lo, hi + 1) if re.sub(r"[^A-Za-z0-9]", "", flat[i]["text"])]
            nofill = [i for i in full if not FILLER.fullmatch(flat[i]["text"].strip()) or flat[i].get("ok")]
            for run in ([full, nofill] if nofill != full else [full]):
                if not run or t1 - t0 < 0.8 * len(run):
                    continue
                for a, b in ((t0, t1), (max(0.0, t0 - 1.5), t1 + 1.5)):
                    got, why = window(num, a, b, [clean(flat[i]["text"]) for i in run])
                    if got and ((prv and got[0]["start"] < prv["end"] - 0.05) or (nxt and got[-1]["end"] > nxt["start"] + 0.05)):
                        got, why = None, ["overlaps an ok neighbour"]   # the widened window must not cross a good line
                    if got:
                        break
                if got:
                    break
            if got:
                for i, g in zip(run, got):
                    flat[i].update(start=g["start"], end=g["end"], words=g["words"], ok=True, realigned=True,
                                   score=round(sum(w["score"] for w in g["words"]) / len(g["words"]), 3),
                                   words_per_s=round(len(g["words"]) / max(1e-3, g["end"] - g["start"]), 2))
                for i in set(full) - set(run):
                    flat[i]["unsung"] = True                # a filler the band did not sing live
                fixed += sum(1 for i in run if i in run0)
                log.append(f"  lines {run0[0] + 1}-{run0[-1] + 1}: validated (section {lo + 1}-{hi + 1}, "
                           f"{len(full) - len(run)} unsung fillers dropped)")
                done = True
                break
        if not done:
            log.append(f"  lines {run0[0] + 1}-{run0[-1] + 1} ({len(run0)}): REJECTED  " + " / ".join(why)[:220])
    # order check: a re-aligned line must sit between its neighbours
    bad = [i for i in range(1, len(flat)) if flat[i]["start"] < flat[i - 1]["start"] - 0.05]
    d["lines_ok"] = sum(1 for l in flat if l.get("ok"))
    d["realign"] = "realign_failing.py: failing runs re-aligned jointly between ok neighbours, validated"
    json.dump(d, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    before = sum(1 for l in json.load(open(os.path.join(V1, num + ".json"), encoding="utf-8"))["blocks"]
                 for l in l["lines"] if l.get("ok"))
    head = f"{num} ok {before}/{len(flat)} -> {d['lines_ok']}/{len(flat)}  (+{fixed})" + (f"  ORDER BREAKS at {bad}" if bad else "")
    return head + "\n" + "\n".join(log)


if __name__ == "__main__":
    os.makedirs(V1, exist_ok=True)
    nums = sys.argv[1:] or sorted(f[:2] for f in os.listdir(LY) if re.fullmatch(r"\d\d\.json", f))
    with ThreadPoolExecutor(4) as pool:                  # 4 songs at once: MMS-FA is small next to the pose job
        for out in pool.map(song, nums):
            print(out, flush=True)
