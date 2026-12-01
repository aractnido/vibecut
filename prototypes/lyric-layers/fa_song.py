"""Forced alignment of a whole song, section by section (the band leader's timing review, 2026-11-30: "i can review the lyrics
alignment (FA)?"). Sections = the vocal stem's singing intervals (song map, vocal_intervals_stem) merged across gaps < 1.6 s.
Each section's lines (metadata/lyricist/NN.json, by their current time) are aligned jointly and in order with MMS-FA
(realign_window.py via setup/realign_idx.py, validated on the stem's singing map). A section that fails is split
at its largest silence and retried once per half. Passed lines get "pin" + "timing"; failed lines keep their old time and are
flagged "fa": "failed" so the check video shows them in a warning colour.
Writes metadata/lyricist/NN.json (backup NN.pre-fa.json once) and _derived/check/fa/NN-report.txt.
Usage: py setup/fa_song.py NN"""
import json, os, re, shutil, subprocess, sys

R = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r""); n = sys.argv[1]
P = os.path.join(R, "metadata", "lyricist", n + ".json"); bk = P.replace(".json", ".pre-fa.json")
if not os.path.exists(bk):
    shutil.copy2(P, bk)
L = json.load(open(P, encoding="utf-8"))
T = json.load(open(os.path.join(R, "_derived", "overnight", f"lyrics_{n}_timing.json"), encoding="utf-8"))
for e, t in zip(L, T):
    e.setdefault("t_guess", round(t["t0"], 2))
SM = json.load(open(os.path.join(R, "metadata", "song_map", n + ".json"), encoding="utf-8"))
iv = SM["vocal_intervals_stem"]
secs = []
for a, b in iv:
    if secs and a - secs[-1][1] < 1.6:
        secs[-1][1] = b
    else:
        secs.append([a, b])
env = dict(os.environ, REALIGN_SUNG="stem")
os.makedirs(os.path.join(R, "_derived", "check", "fa"), exist_ok=True)
rep = []


def run(a, b, idx):
    if not idx:
        return False, "no lines"
    r = subprocess.run(["py", os.path.join(R, "setup", "realign_idx.py"), n, f"{a:.2f}", f"{b:.2f}"] + [str(i) for i in idx],
                       capture_output=True, text=True, env=env, cwd=R)
    out = r.stdout
    if "VALIDATED" not in out:
        return False, " ".join(l.strip() for l in out.splitlines()[1:3])
    got = {}
    for ln in out.splitlines()[1:]:
        m = re.match(r"\s*(\d+)\s+([\d.]+)\s+([\d.]+)", ln)
        if m:
            got[int(m.group(1))] = (float(m.group(2)), float(m.group(3)))
    for i, (s, e) in got.items():
        L[i]["pin"] = [s, e]; L[i]["timing"] = "MMS-FA, validated on the stem singing map (setup/fa_song.py)"; L[i]["fa"] = "ok"
    return True, f"{len(got)} lines"


def gaps_in(a, b):
    inner = [(x, y) for x, y in iv if a <= x and y <= b]
    return max(((inner[k + 1][0] - inner[k][1], (inner[k][1] + inner[k + 1][0]) / 2) for k in range(len(inner) - 1)), default=(0, None))


for a, b in secs:
    if b - a < 0.8:
        continue
    idx = [i for i, e in enumerate(L) if a - 2.0 <= e["t_guess"] <= b + 1.0 and e.get("fa") != "ok"]
    ok, msg = run(a - 0.3, b + 0.3, idx)
    if not ok and len(idx) > 1:
        g, mid = gaps_in(a, b)
        if mid:
            i1 = [i for i in idx if L[i]["t_guess"] < mid]; i2 = [i for i in idx if L[i]["t_guess"] >= mid]
            ok1, m1 = run(a - 0.3, mid + 0.2, i1); ok2, m2 = run(mid - 0.2, b + 0.3, i2)
            msg = f"split at {mid:.1f}: [{'ok' if ok1 else 'FAIL'} {m1}] [{'ok' if ok2 else 'FAIL'} {m2}]"; ok = ok1 and ok2
    rep.append(f"{a:7.2f}-{b:7.2f}  lines {idx[:1]}..{idx[-1:]}  {'OK' if ok else 'FAILED'}  {msg}")
for i, e in enumerate(L):
    if e.get("fa") != "ok":
        e["fa"] = "failed"
        if e.get("show") != "none":
            e.setdefault("pin", [e["t_guess"], e["t_guess"] + 2.0])
json.dump(L, open(P, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
okn = sum(e.get("fa") == "ok" for e in L); shown = [e for e in L if e.get("show") != "none"]
rep.append(f"{okn}/{len(L)} lines aligned and validated; not aligned (shown in orange): {[i for i, e in enumerate(L) if e['fa'] != 'ok' and e.get('show') != 'none']}")
open(os.path.join(R, "_derived", "check", "fa", f"{n}-report.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
print("\n".join(rep))
