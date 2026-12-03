"""Checks for song 13's cut and lit words (band leader 12-02: "QA the process, minimize mistakes"). CPU only, seconds.
  1 cut rules   side camera (GoPro1) shots <= 3.25 s, with sway, never the wide framing while the bass is at his mic; GoPro2 only its
                room framing; no framing twice in a row; the bulbs' big moments are held on a wide.
  2 words seen  every lit word is on screen in a shot that shows its string, from its first letter until the voice ends + 0.6 s.
  3 word times  every lit word starts on a rise of the vocal stem (within 0.20 s); rows whose words were spread evenly are listed.
Usage: <gpu python> setup/qa13_plan.py     (prints PASS / FAIL lines; exit code 1 on a FAIL)"""
import importlib.util, json, sys
import numpy as np, soundfile as sf
R = "$VIBECUT_SHOW_ROOT"; P = json.load(open(R + "/_derived/check/director/13-plan.json", encoding="utf-8")); S = P["shots"]; bad = 0
sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); LY = m.Layer("13")
SEES = dict(N_WIDE_A="LR", N_WIDE_B="LR", N_WIDE_C="LR", N_LEFT="L", N_RIGHT="R", G1_43="L", G1_WIDE="L", G2_ROOM="LR")
away = [(o["t"], (o["x"] is None) or np.hypot(o["x"] - 2599, o["y"] - 974) > 200) for o in json.load(open(R + "/_derived/check/own/13/bass_head_gopro1.json"))]


def say(ok, msg):
    global bad
    bad += not ok; print(("PASS  " if ok else "FAIL  ") + msg)


g1 = [s for s in S if s["camera"] == "GoPro1"]; g2 = [s for s in S if s["camera"] == "GoPro2"]
say(all(s["dur"] <= 3.25 for s in g1), f"side camera: {len(g1)} shots, longest {max([s['dur'] for s in g1] + [0]):.2f} s (limit 3.25), total {sum(s['dur'] for s in g1):.0f} s")
say(all(s.get("sway", 0) > 0 for s in g1), "side camera: every shot has the handheld move")
say(all(s["framing"] != "G1_WIDE" or all(v for t, v in away if s["start"] - 0.3 <= t <= s["end"] + 0.3) for s in g1), "side camera: the bass is never shown at his mic (the 4:3 framing leaves him out)")
say(all(s["framing"] == "G2_ROOM" for s in g2), f"GoPro2: {len(g2)} shots, all the dance-floor framing, total {sum(s['dur'] for s in g2):.0f} s")
say(all(a["framing"] != b["framing"] for a, b in zip(S, S[1:])), "no framing twice in a row")
c2e, c3s = LY.chor[1][1], LY.chor[2][0]
for nm, t0, t1 in (("the bulbs blow and the flip", c2e - 1.2, LY.os0 + 1.0), ("the spark and the return", LY.os1 - 3.6, c3s + 0.8)):
    ss = [s for s in S if s["start"] < t1 and s["end"] > t0]; say(len(ss) == 1 and ss[0]["framing"].startswith("N_WIDE"), f"{nm} ({t0:.1f}-{t1:.1f}) held on one wide: {[s['framing'] for s in ss]}")
miss = []
for e in LY.ev:
    side = "L" if e["slots"][0] < 4 else "R"; a, b = e["on"][0], min(e["off"], e["te"] + 0.6); seen = 0.0
    for s in S:
        if side in SEES.get(s["framing"], ""):
            seen += max(0.0, min(b, s["end"]) - max(a, s["start"]))
    if seen < (b - a) - 0.04:
        miss.append((e["row"], e["chars"], round(a, 2), round(b - a - seen, 2)))
say(not miss, f"lit words seen in their shot: {len(LY.ev) - len(miss)} of {len(LY.ev)}" + (f"; NOT seen (row, letters, time, seconds missing): {miss}" if miss else ""))
# word times against the vocal stem
au, sr = sf.read(R + "/_derived/scratch/stems/13/vocals_roformer.flac"); au = au.mean(1) if au.ndim > 1 else au; h = sr // 100
env = np.sqrt((au[: len(au) // h * h].reshape(-1, h) ** 2).mean(1)); env = np.convolve(env, np.ones(3) / 3, "same"); late = []
T = json.load(open(R + "/metadata/timing/13.json", encoding="utf-8")); spread = {l["row"] for l in T["lines"] if l.get("words_spread")}
for e in LY.ev:
    t0 = e["on"][0]; i = int(t0 * 100); w = env[max(0, i - 45):i + 46]; d = np.diff(np.log(w + 1e-4)); k = int(np.argmax(np.convolve(d, np.ones(4), "same"))); off = (k - 45) / 100
    lvl = env[i + 5:i + 30].mean() / (np.percentile(env, 98) + 1e-9)
    if abs(off) > 0.20 or lvl < 0.05:
        late.append((e["row"], e["chars"], round(t0, 2), f"strongest rise {off:+.2f} s", f"voice level {lvl:.2f}", "spread row" if e["row"] in spread else ""))
say(not late, f"lit words on a vocal rise: {len(LY.ev) - len(late)} of {len(LY.ev)}" + ("".join("\n        " + str(x) for x in late) if late else ""))
print("shots", len(S), "| seconds per camera", {c: round(sum(s["dur"] for s in S if s["camera"] == c)) for c in ("Nikon", "GoPro1", "GoPro2")}, "| median shot", P.get("median_shot_s"))
sys.exit(1 if bad else 0)
