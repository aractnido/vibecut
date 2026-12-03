"""Builds metadata/lyric_annotations/12.json from the render spec (metadata/specs/12.md, cfg block incl. OVERRIDES),
the lyricist picks (metadata/lyricist/12.json) and the aligned words (lyrics/12.json, lyrics_fix/12.json).
- Line texts are copied from the source files by time (off-screen lines are never written: "none" lines are skipped).
- Every token's landing is written into cfg "at": the spec's value, else the aligned word, else the chorus-1 template;
  then the vocal-stem check (spec: "a word never lands before the voice"; QA 2: snap to the voice) moves landings that
  sit in stem silence to the voice onset (STEM_SNAP, measured in onsets.py on _derived/scratch/stems/12/vocals.flac).
- Top-level "at" pins each event's first word 2 frames before its first drawn frame so the renderer's frame gating
  (lyric_layer._chunk: start - 0.1 .. end + 1.0) never skips a drawn frame; "exit" = the spec's cut_at.
Run from $VIBECUT_SHOW_ROOT with the show python."""
import json, os, re, sys, unicodedata
import numpy as np

ROOT = r"$VIBECUT_SHOW_ROOT"
FPS = 30
FIX_RANGES = [(106, 118), (121, 158), (203, 219), (221, 256.1)]


def n(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if not unicodedata.combining(c)))


spec = open(os.path.join(ROOT, "metadata", "specs", "12.md"), encoding="utf-8").read()
block = spec.split("```")[1]
CFG = {}
for ln in block.strip().splitlines():
    t, js = ln.strip().split(" ", 1)
    CFG[float(t)] = json.loads(js)
LC = {a["t"]: a for a in json.load(open(os.path.join(ROOT, "metadata", "lyricist", "12.json"), encoding="utf-8"))}
LYR = [l for b in json.load(open(os.path.join(ROOT, "metadata", "lyrics", "12.json"), encoding="utf-8"))["blocks"]
       for l in b["lines"]]
FIX = json.load(open(os.path.join(ROOT, "metadata", "lyrics_fix", "12.json"), encoding="utf-8"))["lines"]

# chorus-1 template (spec "Timing")
TEMPLATE = {"here": 0.0, "i": 0.48, "am": 0.68, "rock": 0.0, "you": 0.34, "like": 0.54, "a": 0.90, "hurricane": 1.02}

# Vocal-stem snaps (measured 2026-11-27 on the vocal stem; the stem matches the aligned starts within 0.03 s at 73.98,
# 78.94, 81.79, 88.64, 103.91, 114.85, 188.25). Each entry: line t -> {word: new landing}. Reasons in the report.
STEM_SNAP = {
    37.59: {"early": 37.97},                               # voice onset 37.96 (aligned 37.89 sits before it)
    71.19: {"Here": 71.38},                                # QA r1 (coordinator, stem)
    95.62: {"Lust": 96.15},                                # stem silent until 96.15
    113.2: {"ready": 113.48},                              # QA r1 item 12: stem dip 113.32-113.46, rise at 113.48
    121.8: {"Here": 122.08, "I": 122.56, "am": 122.76},    # silent until 122.08; I/am by the template from the onset
    124.8: {"Rock": 124.70, "hurricane": 125.72},          # +36 dB rise at 124.70; hurricane rise at 125.72
    127.8: {"Are": 127.92},                                # +26 dB rise at 127.92 (silence before)
    129.5: {"Here": 129.80, "I": 130.28, "am": 130.48},    # QA r1 item 5
    139.8: {"Rock": 140.04, "you": 140.29, "like": 140.59},  # silent until 140.04; you/like from fix + rise at 140.59
    144.8: {"Here": 145.14},                               # silent until 145.14
    214.2: {"hunt": 215.45},                               # rise at 215.45 after a dip
    # Final chorus = chorus 2 shifted by +100.31 s (QA r1, stem match); kept on the stem where its onset is strong.
    221.8: {"Here": 222.32, "I": 222.87, "am": 223.07},    # Here: silent until the +31 dB rise at 222.32; I/am = chorus 2 + 100.31
    224.2: {"Rock": 225.01, "you": 225.35, "like": 225.55, "a": 225.91, "hurricane": 226.03},  # QA r1 item 8
    226.1: {"ready,": 228.61, "baby?": 229.21},            # QA r1 item 1 (= chorus 2 + 100.31)
    229.1: {"Here": 230.20, "I": 230.68, "am": 230.88},    # QA r1 item 1
    236.3: {"I": 237.75, "am": 237.95},                    # +30 dB rise at 237.75 after silence (chorus 2 + 100.31 = 238.09: the stem wins)
    239.0: {"Rock": 240.35, "you": 240.60, "like": 240.90, "a": 241.01, "hurricane": 241.13},  # chorus 2 + 100.31 (voice from 240.2)
    243.8: {"Here": 245.34},                               # silent until 245.34
    247.0: {"hurricane": 248.00},                          # stem silent 247.3-247.96: the voice returns at 248.00
}
# cut_at changes from QA r1 (the spec's other cut_at values stand)
CUT_AT = {66.46: 71.38, 129.5: 131.33, 226.1: 229.88, 229.1: 231.45}
BURNED = {253.2}      # the band leader 2026-11-27: the last HERE I AM lives on the Nikon stage plane (setup/burn_plane_12.py)


def in_fix(t):
    return any(a <= t <= b for a, b in FIX_RANGES)


def src_line(t, text):
    if in_fix(t):
        c = [x for x in FIX if n(text) in n(x["text"])]
    else:
        c = [x for x in LYR if n(text) in n(x["text"]) or n(x["text"]) in n(text)]
    return min(c, key=lambda x: abs(x["start"] - t)) if c else None


def tokens(c):
    out = []
    for r in c.get("rows") or []:
        out += list(r["w"])
    return out


lines = []
report = []
for t, c in sorted(CFG.items()):
    if c.get("merged_into"):
        report.append(f"{t}: merged into {c['merged_into']} (draws nothing, not written)")
        continue
    lc = LC[t]
    assert lc["show"] != "none"
    sl = src_line(t, lc["text"])
    assert sl is not None, t
    text = sl["text"]
    c = json.loads(json.dumps(c))
    if t in BURNED:
        c["burned"] = True
    if t in CUT_AT:
        report.append(f"{t}: cut_at {c['cut_at']} -> {CUT_AT[t]} (QA r1)")
        c['cut_at'] = CUT_AT[t]
    toks = tokens(c)
    at = dict(c.get("at") or {})
    words = [(w["w"].strip("()"), w["start"]) for w in sl["words"]]
    prev = -1e9
    first_t = None
    for w in toks:
        if w in at:
            prev = at[w]
            continue
        m = [ts for ww, ts in words if n(ww) == n(w) and ts >= prev - 1e-6]
        if m:
            at[w] = round(m[0], 3)
        else:                                              # template from the line's first known word
            base = min(list(at.values()) or [words[0][1]])
            at[w] = round(base + TEMPLATE.get(n(w), 0.3), 3)
            report.append(f"{t}: {w} from template")
        prev = at[w]
    for w, v in STEM_SNAP.get(t, {}).items():
        if w in at and abs(at[w] - v) > 1e-3:
            report.append(f"{t}: {w} {at[w]:.3f} -> {v:.3f} (stem)")
        at[w] = v
    if toks:
        c["at"] = {w: round(at[w], 3) for w in toks}
    first = min(c["at"].values()) if toks else c["hanger"]["drop"]
    if c.get("moment") == "show_hanger":
        first = c["hanger"]["drop"]
    # gating pin: the event's first kept word 2 frames before the first drawn frame
    keep = {n(w) for w in (toks or lc["words"])}
    kept = [ts for ww, ts in words if n(ww) in keep] if c.get("moment") != "show_hanger" else [words[0][1]]
    want = first - 2.0 / FPS
    pin = round(sl["start"] + (want - (min(kept) if kept else sl["start"])), 3)
    a = {"t": t, "text": text, "show": lc["show"] if c.get("moment") != "show_hanger" else "line",
         "words": toks or lc["words"], "key": [w for w in re.split(r"\s+", lc["key"]) if w],
         "at": pin, "exit": c["cut_at"], "cfg": c}
    if in_fix(t):
        a["fix"] = True
    lines.append(a)

ann = {"song": "12", "title": "Rock You Like a Hurricane", "fx": "lyric_fx_12", "adaptive": False,
       "spec_source": "kinetic-typography spec metadata/specs/12.md 'Red Hot Chrome' (2026-11-27), incl. its OVERRIDES",
       "palette": {"ink": "#14141A", "lead": "#E9EDF5", "red": "#FF2E18", "ember": "#FF8C1E", "core": "#FFECBE",
                   "hot_stroke": "#460600", "underglow": "#FF5A1E"},
       "notes": ("cfg = the spec's per-line cfg verbatim plus cfg.at = every token's landing (spec value, else the "
                 "aligned word, else the chorus-1 template; then snapped to the vocal stem where the landing sat in "
                 "stem silence: see the module docstring). Top-level 'at' only pins the event start for the "
                 "renderer's frame gating; 'exit' = cut_at. Zones are per shot (measured on the cine-3 cut), "
                 "not the spec's coordinates: see lyric_fx_12.ZONES. Off-screen lines are not in this file."),
       "lines": lines}
out = os.path.join(ROOT, "metadata", "lyric_annotations", "12.json")
json.dump(ann, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(lines), "lines ->", out)
print("\n".join(report))
