"""Supercut candidates: per song, the phrase windows (N bars, on bar lines) where the music is loudest, the band moves most and the
room answers. Numbers only; the pick is made on frames (supercut_sheet.py). Reads metadata/dynamics (bars, bar_intensity, crowd_idx),
_derived/people/<cam>/<song>-activity.json (pose motion per second), the plan's section names and metadata/timing lines (first words).
Usage: python setup/supercut_pick.py [--top 5] [--songs 10,20]  -> _derived/check/supercut/candidates.json + a table"""
import argparse, glob, json, os
import numpy as np
R = "$VIBECUT_SHOW_ROOT"
ap = argparse.ArgumentParser(); ap.add_argument("--top", type=int, default=5); ap.add_argument("--songs", default=""); a = ap.parse_args()
os.makedirs(R + "/_derived/check/supercut", exist_ok=True)


def act(cam, N):
    g = glob.glob(f"{R}/_derived/people/{cam}/{N}-*-activity.json")
    g = [p for p in g if not os.path.basename(p)[3:].startswith("Soundcheck")]
    if len(g) != 1:
        return None
    A = json.load(open(g[0], encoding="utf-8")); return np.array(A["max"], float), np.array(A["mean"], float), float(A.get("fps", 10))


out = {}; rows = []
for n in range(1, 24):
    N = "%02d" % n
    if a.songs and N not in a.songs.split(","):
        continue
    dp = f"{R}/metadata/dynamics/{N}.json"; cp = f"{R}/_derived/overnight/cams_{N}.json"
    if not (os.path.exists(dp) and os.path.exists(cp)):
        print(N, "skipped (no dynamics / camera table)"); continue
    D = json.load(open(dp, encoding="utf-8")); C = json.load(open(cp, encoding="utf-8")); bars = np.array(D["bars"], float); bi = np.array(D["bar_intensity"], float)
    title = os.path.basename(C["audio"])[3:-5]; bar_s = float(D.get("bar_s") or np.median(np.diff(bars)))
    nb = 4 if bar_s * 4 <= 8.2 else 2
    cr = D.get("crowd_idx") or {}; cr = np.array(next(iter(cr.values())), float) if cr else None           # per beat
    beats = np.array(D["beats"], float)
    A = {}
    for cam in ("Nikon", "GoPro2", "GoPro1"):
        if cam in C["cams"]:
            q = act(cam, N)
            if q is not None:
                off = C["cams"][cam][0][1]; A[cam] = (q[0], q[1], off)          # activity is per second of the camera FILE: file t = song t - off
    pl = f"{R}/_derived/check/director/{N}-plan.json"; shots = json.load(open(pl, encoding="utf-8"))["shots"] if os.path.exists(pl) else []
    tp = f"{R}/metadata/timing/{N}.json"; lines = json.load(open(tp, encoding="utf-8"))["lines"] if os.path.exists(tp) else []
    end = float(json.load(open(pl, encoding="utf-8")).get("end", bars[-1])) if os.path.exists(pl) else bars[-1]
    W = []
    for i in range(len(bars) - nb):
        t0, t1 = bars[i], bars[i + nb]
        if t1 > end - 1.0:
            break
        inten = float(bi[i:i + nb].mean())
        mv = []
        for cam, (mx, mn, off) in A.items():
            s0, s1 = int(max(0, t0 - off)), int(min(len(mx), t1 - off + 1))
            if s1 > s0:
                mv.append(float(np.mean(mx[s0:s1]) / max(1e-6, np.median(mx))))
        move = float(np.mean(mv)) if mv else 0.0
        crowd = float(cr[(beats >= t0) & (beats < t1)].mean()) if cr is not None and ((beats >= t0) & (beats < t1)).any() else 0.0
        sec = next((str(s.get("section")) for s in shots if s["start"] <= t0 + 0.2 < s["end"]), "")
        ln = [l for l in lines if t0 - 0.6 <= l["start"] < t1 - 1.0]
        txt = " / ".join(f"r{l['row']} {' '.join(l['text'].split()[:3])}" for l in ln[:3])
        cams = [c for c, v in C["cams"].items() if any(x[2] <= t0 and x[3] >= t1 for x in v)]
        W.append(dict(song=N, title=title, t0=round(float(t0), 2), t1=round(float(t1), 2), bars=nb, intensity=round(inten, 3), move=round(move, 2), crowd=round(crowd, 2),
                      section=sec[:28], lines=txt, cams=cams, voiced=len(ln)))
    if not W:
        continue
    zi = np.array([w["intensity"] for w in W]); zm = np.array([w["move"] for w in W]); zc = np.array([w["crowd"] for w in W])
    z = lambda v: (v - v.mean()) / (v.std() + 1e-6)
    sc = z(zi) + z(zm) + 0.5 * z(zc)
    for w, s in zip(W, sc):
        w["score"] = round(float(s), 2)
    order = np.argsort(-sc); keep = []
    for k in order:
        if all(abs(W[k]["t0"] - W[j]["t0"]) >= nb * bar_s * 0.99 for j in keep):
            keep.append(int(k))
        if len(keep) >= a.top:
            break
    out[N] = dict(title=title, bpm=D.get("bpm"), bar_s=bar_s, windows=W, top=[W[k] for k in keep])
    print(f"\n{N} {title}  bpm {D.get('bpm')}  bar {bar_s:.2f}s  x{nb}  cams {list(C['cams'])}")
    for k in keep:
        w = W[k]; print(f"   {w['t0']:7.2f}-{w['t1']:7.2f}  sc {w['score']:5.2f}  int {w['intensity']:.2f} mv {w['move']:.2f} cr {w['crowd']:5.2f}  [{w['section']}]  {w['lines'][:70]}  {'+'.join(c[:2] for c in w['cams'])}")
json.dump(out, open(R + "/_derived/check/supercut/candidates.json", "w", encoding="utf-8"), indent=0)
