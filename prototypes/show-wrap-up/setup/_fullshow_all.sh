cd $VIBECUT_SHOW_ROOT
py setup/fullshow_sync.py | tail -4
py setup/full_show_show.py probe | cut -c1-70
py setup/full_show_show.py build nolyrics 2>&1 | tail -1
py setup/full_show_show.py build lyrics_creepnl 2>&1 | tail -1
$WORK/band-analysis/.venv/Scripts/python.exe - <<'PY'
import json, subprocess, sys
FS = "$VIBECUT_SHOW_ROOT/_derived/fullshow/"; ok = True
for kind, name in (("nolyrics", "00-Full Show.mp4"), ("lyrics_creepnl", "00-Full Show (Creep no-lyrics).mp4")):
    J = json.load(open(FS + kind + "/fullshow.json", encoding="utf-8")); fr = sum(p["frames"] for p in J["parts"])
    got = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", FS + kind + "/" + name], capture_output=True, text=True).stdout.strip() or 0)
    s = {p["n"]: p["src"] for p in J["parts"]}; good = len(J["parts"]) == 25 and fr == got and [p["n"] for p in J["parts"]][1:-1] == [f"{k:02d}" for k in range(1, 24)]
    print(kind, "parts", len(J["parts"]), "frames", fr, "file", got, "min", round(fr / 30 / 60, 2), "OK" if good else "PROBLEM", "| 03 <-", s["03"][-40:], "| 06 <-", s["06"][-45:], "| 15 <-", s["15"][-30:]); ok = ok and good
sys.exit(0 if ok else 1)
PY
if [ $? -eq 0 ]; then py setup/publish_fullshow.py; py setup/edit_stats_show.py 2>&1 | grep -E "^Videos" | cut -c1-200; for sub in Videos Videos.WithLyrics; do for f in STATS.html STATS.md stats.csv; do cp "_derived/stats/$sub/$f" "$CLOUD the venue/$sub/Metadata/$f"; done; done; echo "stats copied"; else echo "CHECK FAILED: nothing published"; fi
