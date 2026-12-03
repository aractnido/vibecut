"""the venue's director run: staging build_edl_circle.py with this show's settings, one or more songs, merged into
highlights_edl.json (the staging script rewrites the file with only the songs it ran).
- Song time = the anchor per-song file time (the published FLAC, the lyrics and the song map all start there), so
  the window opens at 0 (no onset trim at the start); the end still trims dead air.
- soundtrack\\NN.wav = the published mix (the director's beat/onset analysis reads it).
- Priority by show.json director.variety: Phone1 first on 01-11 (no Nikon), Nikon first on 12-23.
Usage: run_director.py NN [NN ...]"""
import glob, json, os, subprocess, sys

ROOT = r"$VIBECUT_SHOW_ROOT"
os.environ["VIBECUT_SHOW_ROOT"] = ROOT
nums = sys.argv[1:]
os.environ["ONLY_SONGS"] = ",".join(nums)
sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
import build_edl_circle as E  # noqa: E402

AUDIO = r"$VIBECUT_ARCHIVE\Audio"
os.makedirs(E.SOUNDTRACK, exist_ok=True)
for n in nums:
    wav = os.path.join(E.SOUNDTRACK, n + ".wav")
    if not os.path.exists(wav):
        flac = glob.glob(os.path.join(AUDIO, n + "-*.flac"))[0]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", flac, "-c:a", "pcm_s16le", wav], check=True)
E.ONSET_OVERRIDE_SEC = {n: -E.LEAD_IN_SEC for n in nums}     # window opens at file time 0
E.OTHER_CAMS = tuple(c for c in ("gopro2", "phone1", "phone2", "nikon")
                     if c not in os.environ.get("EXCLUDE_CAMS", "").split(","))   # e.g. a camera blocked all song
E.ORIENTATION.update({"nikon": "landscape"})
var = json.load(open(os.path.join(ROOT, "show.json"), encoding="utf-8"))["director"]["variety"]
late = [n for n in nums if n >= "12"]
early = [n for n in nums if n < "12"]
if late and early:
    sys.exit("run 01-11 and 12-23 separately (different primary camera)")
if late:
    E.PRIORITY = ("nikon", "phone1", "phone2")
    E.DWELL_BY_CAM = {"nikon": var["primary_max_phrases"]["harsh"], "phone1": 3, "phone2": 3}
else:
    E.PRIORITY = ("phone1", "phone2")
    E.DWELL_BY_CAM = {"phone1": 5, "phone2": 3}

prev = json.load(open(E.OUT, encoding="utf-8"))["songs"] if os.path.exists(E.OUT) else []
E.main()
new = json.load(open(E.OUT, encoding="utf-8"))["songs"]
ends = json.load(open(os.path.join(ROOT, "show.json"), encoding="utf-8")).get("song_end_s") or {}
for s in new:                                       # show.json song_end_s: where the song really ends (talk after it)
    e = ends.get(s["song_num"])
    if e is None or e >= s["highlight_local_end"]:
        continue
    cut = s["highlight_local_start"] + 0 + e - 0      # song time == local time here (window opens at 0)
    segs = []
    for g in s["segments"]:
        lo = g["local_start"] + (s["highlight_local_start"] - s["highlight_local_start"])
        span = g["local_end"] - g["local_start"]
        # segment song time = its abs offset from the window start
        from datetime import datetime as _D
        t0 = (_D.fromisoformat(g["abs_start"]) - _D.fromisoformat(s["highlight_abs_start"])).total_seconds()
        if t0 >= e:
            continue
        if t0 + span > e:
            g = dict(g, local_end=round(g["local_start"] + (e - t0), 3))
        segs.append(g)
    s["segments"], s["highlight_local_end"], s["kept_duration"] = segs, e, round(e - s["highlight_local_start"], 1)
keep = [s for s in prev if s["song_num"] not in {x["song_num"] for x in new}]
json.dump({"songs": sorted(keep + new, key=lambda s: s["song_num"])}, open(E.OUT, "w", encoding="utf-8"), indent=2)
for s in new:
    cams = {}
    for g in s["segments"]:
        cams[g["source"]] = cams.get(g["source"], 0) + g["local_end"] - g["local_start"]
    print(s["song_num"], s["title"], f"window {s['highlight_local_start']:.2f}-{s['highlight_local_end']:.2f}",
          len(s["segments"]), "shots", {k: round(v) for k, v in cams.items()})
