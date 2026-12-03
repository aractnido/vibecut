"""lyric-qa round 1 (2026-11-28) on the Creep lyrics draft: word times moved onto the voice (vocal-stem onsets + pitch
steps, cross-checked with whisper), lines no longer held after the voice stops."""
import json
p = "$VIBECUT_SHOW_ROOT/metadata/lyricist/15.json"; L = json.load(open(p, encoding="utf-8"))
E = {round(e["t"], 2): e for e in L}
def setp(t, **kw): E[t].update(kw); E[t]["_qa1"] = "times/end from lyric-qa round 1 (vocal stem)"
setp(24.92, times=[27.45, 28.1, 29.36])
setp(48.79, times=[49.03, 50.0])
setp(70.97, times=[70.45], end=73.4)
setp(72.19, times=[74.30, 74.55, 75.0, 75.6, 75.8, 75.85, 76.3])
setp(117.06, end=120.0)
setp(122.16, times=[121.95, 123.10], end=125.6)
setp(134.51, times=[133.45], end=137.0)
# bridge: whisper hears only vowels at 147-158 and the "running out" line at 161.9-165; short "run"s at 165.9, 167.1,
# 168.3; the long note 169.2-176.8. OPEN QUESTION for the band leader: what he sings at 147-158.
setp(149.9, times=[160.4, 161.9], end=165.5)
setp(160.31, times=[165.9], end=166.9)
setp(167.51, times=[167.1], end=168.2)
setp(167.75, show="keywords", words=["Run\u2026"], key="Run", display={"Run\u2026": "run"}, times=[168.3], end=176.8, why="the last short one, then the long held note (169.2-176.8)")
setp(168.11, times=[189.2, 189.2, 189.2, 189.2], end=193.6)
setp(189.77, times=[194.1, 195.1, 195.7], end=197.6)
setp(210.18, times=[211.0], end=213.0)
setp(215.77, times=[216.1])
setp(222.19, end=229.3)
json.dump(L, open(p, "w", encoding="utf-8"), indent=0, ensure_ascii=False); print("ok")
