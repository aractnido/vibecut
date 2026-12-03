"""Song 23: card lifetimes (as the layer will draw them, 12-02b rules) vs the plan's cuts (CPU).
A card lives from t0 (first word - 0.06) through condense, hold to the sung end (vocal envelope), then lifts/thins for D.
A cut is CLEAN if it lands before a card starts (u <= t0 - 0.05) or after it has thinned away (u >= tg - 0.08) for every card.
Usage: py sim23.py [plan.json] [timing.json]"""
import json, sys, importlib.util
R = "$VIBECUT_SHOW_ROOT"
plan_p = sys.argv[1] if len(sys.argv) > 1 else f"{R}/_derived/check/director/23-plan.json"
tim_p = sys.argv[2] if len(sys.argv) > 2 else f"{R}/metadata/timing/23.json"
src = open(f"{R}/setup/layers/layer_23.py", encoding="utf-8").read()
cards_src = src[src.index("CARDS = ["):src.index("CARDS.sort")]
ns = {}; exec(cards_src, ns); CARDS = sorted(ns["CARDS"], key=lambda c: c["row"])
rows = json.load(open(tim_p, encoding="utf-8"))["lines"]
shots = json.load(open(plan_p, encoding="utf-8"))["shots"]


def cards():
    out = []
    for c in CARDS:
        rs = [c["row"]] + ([c["echo"]] if c.get("echo") is not None else [])
        ts = []
        for r in rs:
            rw = rows[r]
            if c.get("whole") or rw.get("words_spread"):
                ts.append(rw["start"])
            else:
                ts += [rw["words"][i]["start"] for ln in c["lines"] for i in ln if i < len(rw["words"])]
        t0 = min(ts) - 0.06; last_w = max(ts)
        end = max(rows[r].get("sung_end", rows[r]["end"]) for r in rs)
        out.append(dict(row=c["row"], spec=c, t0=t0, last_w=last_w, end=end))
    out.sort(key=lambda c: c["t0"])
    for i, c in enumerate(out):
        sp = c["spec"]
        if sp.get("blow"):
            c["te"], c["D"] = sp["blow"], 0.75
        else:
            c["te"] = c["end"] + (0.35 if sp.get("prayer") else 0.5); c["D"] = 1.6 if sp.get("away") else 1.0
        nxt = out[i + 1]["t0"] if i + 1 < len(out) else 1e9
        if c["te"] + c["D"] > nxt - 0.12:
            c["D"] = max(0.45, nxt - 0.12 - c["te"])
            if c["te"] + c["D"] > nxt - 0.12:
                c["te"] = max(c["last_w"] + 0.3, nxt - 0.12 - c["D"])
        c["tg"] = c["te"] + c["D"]
    return out


def conflicts(cs, cut):
    return [c for c in cs if c["t0"] - 0.05 < cut < c["tg"] - 0.08]


if __name__ == "__main__":
    cs = cards()
    for c in cs:
        print(f"row {c['row']:2d}  t0 {c['t0']:7.2f}  last {c['last_w']:7.2f}  end {c['end']:7.2f}  te {c['te']:7.2f}  tg {c['tg']:7.2f}")
    print("--- cuts inside a card's life")
    nb = 0
    for s in shots[1:]:
        u = s["start"]; k = conflicts(cs, u)
        if k:
            nb += 1
            print(f"cut {u:7.2f} (shot {s['i']} {s['camera']} {s.get('aspect')})  in rows " + ", ".join(f"{c['row']} [{c['t0']:.2f}-{c['tg']:.2f}]" for c in k))
    print(nb, "bad cuts of", len(shots) - 1)
