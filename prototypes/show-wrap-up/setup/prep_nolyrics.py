"""2026-11-30 goal run, preparation for the own-layer designers. After the stems + timing batch has finished: people maps
(setup/people_map.py) for the songs whose no-lyrics render is current, then the no-lyrics re-renders still owed (10: the
title card from its spec; 21-23: rendered before the GoPro1 correction), each followed by its people map.
One GPU job at a time from this script. Log: _derived/check/night/prep.log.  Usage: py setup/prep_nolyrics.py"""
import json, os, subprocess, time

R = r"$VIBECUT_SHOW_ROOT"; PY = r"$GPU_PYTHON"; LOG = os.path.join(R, "_derived", "check", "night", "prep.log")


def log(*a):
    open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M ") + " ".join(str(x) for x in a) + "\n")


def run(cmd):
    r = subprocess.run(cmd, cwd=R, capture_output=True, text=True)
    return r.returncode, ((r.stdout + r.stderr).strip().splitlines() or [""])[-1][:200]


while not os.path.exists(os.path.join(R, "metadata", "timing", "23.json")):
    time.sleep(30)
log("timing batch done")
for n in "06 08 11 13 14 16 17 18 19 20".split():
    log("people", n, *run([PY, "setup/people_map.py", n]))
for n in "10 21 22 23".split():
    sp = os.path.join(R, "metadata", "specs", f"{n}-fx.json")
    if os.path.exists(sp):
        t = json.load(open(sp, encoding="utf-8")).get("title")
        if t and t.get("font"):
            pp = os.path.join(R, "_derived", "check", "director", f"{n}-plan.json"); P = json.load(open(pp, encoding="utf-8"))
            P["title_style"] = {k: t[k] for k in ("font", "color", "size", "why") if k in t}; P["title_style"].setdefault("year_font", t["font"])
            json.dump(P, open(pp, "w", encoding="utf-8"), indent=1, ensure_ascii=False); log(n, "title style from the spec:", os.path.basename(t["font"]))
    log("render nolyrics", n, *run(["py", "setup/render_song.py", "--song", n]))
    log("people", n, *run([PY, "setup/people_map.py", n]))
log("PREP DONE")
