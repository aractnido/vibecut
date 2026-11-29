"""Insert a shot into a director's plan on the beat grid, without touching anything else (the approved cut is set in
stone; an insert replaces part of one shot or a short existing insert).
Times snap to the nearest beat of the song's dynamics map (dynamics_map.py) unless --no-snap. The inserted shot covers
t0-t1; the shots it overlaps are trimmed / split / dropped; continuity (each end = next start) is asserted.
Writes a NEW plan file (keep the old one for comparison renders and for a regression check with regress_cut.py).
Usage: python plan_insert.py plan.json out.json --t0 191.2 --t1 196.4 --camera PhoneA --framing DRUMMER
          --rect 1450,815,2210,1385 [--rect-end 1560,840,2240,1350] [--dynamics dynamics.json] [--why "..."] [--set k=v ...]
       (--set meter=highlights --set gain_cap=0.85 ... adds per-shot fields the renderer reads)"""
import argparse, copy, json
ap = argparse.ArgumentParser()
ap.add_argument("plan"); ap.add_argument("out"); ap.add_argument("--t0", type=float, required=True); ap.add_argument("--t1", type=float, required=True)
ap.add_argument("--camera", required=True); ap.add_argument("--framing", required=True); ap.add_argument("--subject", default=None)
ap.add_argument("--rect", required=True); ap.add_argument("--rect-end", default=None); ap.add_argument("--dynamics", default=None)
ap.add_argument("--no-snap", action="store_true"); ap.add_argument("--why", default="inserted"); ap.add_argument("--set", action="append", default=[])
a = ap.parse_args()
plan = json.load(open(a.plan, encoding="utf-8")); S = plan["shots"]
t0, t1 = a.t0, a.t1
if a.dynamics and not a.no_snap:
    B = json.load(open(a.dynamics, encoding="utf-8"))["beats"]
    t0 = min(B, key=lambda b: abs(b - t0)); t1 = min(B, key=lambda b: abs(b - t1))
assert t1 > t0, (t0, t1)
host = next(s for s in S if s["start"] <= t0 < s["end"])
new = copy.deepcopy(host)
r0 = [int(v) for v in a.rect.split(",")]; r1 = [int(v) for v in a.rect_end.split(",")] if a.rect_end else r0
new.update(start=t0, end=t1, dur=round(t1 - t0, 4), camera=a.camera, framing=a.framing, subject=a.subject or a.framing, rect_start_px=r0,
           rect_end_px=r1, flash_frames=0, special=[], cut="plain (hard)", move="servo zoom in", why=f"[insert] {a.why}")
for kv in a.set:
    k, v = kv.split("=", 1)
    try: v = json.loads(v)
    except ValueError: pass
    new[k] = v
out = []
for s in S:                                     # keep untouched shots; trim the ones the insert overlaps
    if s["end"] <= t0 or s["start"] >= t1:
        out.append(s); continue
    if s["start"] < t0:
        x = copy.deepcopy(s); x.update(end=t0, dur=round(t0 - s["start"], 4)); out.append(x)
    if s["end"] > t1:
        x = copy.deepcopy(s); x.update(start=t1, dur=round(s["end"] - t1, 4)); out.append(x)
out.append(new); out.sort(key=lambda s: s["start"])
for i, s in enumerate(out):
    s["i"] = i
for x, y in zip(out, out[1:]):
    assert abs(x["end"] - y["start"]) < 1e-6, (x["i"], x["end"], y["start"])
plan["shots"] = out; plan["n_shots"] = len(out)
json.dump(plan, open(a.out, "w", encoding="utf-8"), indent=1)
print(f"inserted {a.camera} {a.framing} {t0:.2f}-{t1:.2f} (snapped: {not a.no_snap and bool(a.dynamics)}); {len(S)} -> {len(out)} shots -> {a.out}")
