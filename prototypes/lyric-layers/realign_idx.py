"""Re-align lines of metadata/lyricist/NN.json, chosen by index, inside [t0, t1] with realign_window.py (MMS-FA, GPU).
The lyric text is read from the file and never printed: output is line indices and times only.
Usage: py realign_idx.py NN T0 T1 SPEC [SPEC ...]
  SPEC = i | i0-i1 | i0-i1 with an "s" suffix on a single index (e.g. 34s) = split that line at its comma for the aligner
  (a breath inside the line), joined back afterwards. Repeats are fine: 35-37 36-37 = a chorus sung twice.
Env REALIGN_SUNG=stem validates on the vocal stem's singing map (quiet sections the narrow map misses).
Writes the validated times to _derived/overnight/realign_NN.json as {"runs": [{t0, t1, lines: [[idx, start, end], ...]}]}."""
import json, os, re, subprocess, sys

ROOT = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"")
PY = os.environ.get("VIBECUT_GPU_PYTHON", sys.executable)
RW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "realign_window.py")
num, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
L = json.load(open(os.path.join(ROOT, "metadata", "lyricist", num + ".json"), encoding="utf-8"))
parts = []                                    # (original index, text)
for spec in sys.argv[4:]:
    if spec.endswith("s"):
        i = int(spec[:-1])
        for p in [x.strip() for x in L[i]["text"].split(",") if x.strip()]:
            parts.append((i, p))
        continue
    a, b = (spec.split("-") + [spec])[:2]
    for i in range(int(a), int(b) + 1):
        parts.append((i, L[i]["text"]))
texts = [re.sub(r"[|\"]", " ", t) for _, t in parts]
env = dict(os.environ, VIBECUT_SHOW_ROOT=ROOT)
r = subprocess.run([PY, "-X", "utf8", RW, num, f"{t0:.2f}", f"{t1:.2f}", "|".join(texts)], capture_output=True,
                   text=True, encoding="utf-8", env=env)
ok = "VALIDATED" in r.stdout
print("VALIDATED" if ok else "FAILED")
if not ok:                                    # reasons only, quoted words stripped
    for ln in (r.stdout + r.stderr).splitlines():
        if any(k in ln.lower() for k in ("gap", "pace", "missing", "overlap", "outside", "error", "word starts")):
            print("  " + re.sub(r"'[^']*'", "'...'", ln)[:160].encode("ascii", "replace").decode())
    sys.exit(1)
fx = json.load(open(os.path.join(ROOT, "metadata", "lyrics_fix", num + ".json"), encoding="utf-8"))["lines"]
got = sorted((l for l in fx if t0 - 0.01 <= l["start"] <= t1 + 0.01), key=lambda l: l["start"])
if len(got) != len(parts):
    print(f"{len(got)} lines back for {len(parts)}"); sys.exit(1)
out, k = [], 0                                # join a split line's parts (adjacent in `parts`) back into one line
while k < len(parts):
    i = parts[k][0]; j = k
    split = sys.argv[4:].count(f"{i}s") > 0
    while split and j + 1 < len(parts) and parts[j + 1][0] == i and parts[j + 1][1] != L[i]["text"]:
        j += 1
    sc = [w.get("score", 0) for l in got[k:j + 1] for w in l.get("words", [])]
    out.append((i, got[k]["start"], got[j]["end"], sc)); k = j + 1
for i, s, e, sc in out:
    print(f"{i:3d} {s:7.2f} {e:7.2f}  words {len(sc)}  mean score {sum(sc) / max(1, len(sc)):.2f}")
p = os.path.join(ROOT, "_derived", "overnight", f"realign_{num}.json")
db = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"runs": []}
db["runs"] = [x for x in db["runs"] if not (x["t0"] == t0 and x["t1"] == t1)]
db["runs"].append({"t0": t0, "t1": t1, "sung": os.environ.get("REALIGN_SUNG", "narrow"),
                   "lines": [[i, round(s, 2), round(e, 2)] for i, s, e, _ in out]})
json.dump(db, open(p, "w", encoding="utf-8"), indent=1)
