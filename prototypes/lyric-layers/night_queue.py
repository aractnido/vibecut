"""Overnight 2026-11-30: ONE queue for all heavy GPU work, so two GPU jobs never fight (the 2026-11-30 stall: a room map and
a render together sat for an hour). Tasks are lines in _derived/check/night/queue.txt, done in order when ready:
  nolyrics NN   render the no-lyrics video (render_song.py; the spec's title card, if any, goes into the plan first)
  lyrics NN     words = full lines -> lyric events -> free space (tilt_room.py) -> overlay -> frame sheet -> deliver both
A lyrics task waits (others go first) until its no-lyrics file exists, its spec validates (or the song has its own layer)
and its forced alignment has finished. Delivered files are MOVED to the archive's Pending folders with a SHA-1 check and a
metadata file (no-lyrics -> Videos\\Pending, lyrics -> Videos.WithLyrics\\Pending). The queue ends at a line "END".
Log: _derived/check/night/queue.log; frame sheets: _derived/check/night/sheets/NN.jpg.  Usage: py setup/night_queue.py"""
import glob, hashlib, json, os, shutil, subprocess, sys, time

R = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r""); N = os.path.join(R, "_derived", "check", "night"); Q = os.path.join(N, "queue.txt"); LOG = os.path.join(N, "queue.log")
A = os.environ["VIBECUT_ARCHIVE"]; VENV = os.environ.get("VIBECUT_GPU_PYTHON", sys.executable)
OWN_LAYER = {"06": os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"fonts\dienasty\Die Nasty.otf"), "05": r"C:\Windows\Fonts\BOOKOSB.TTF"}
os.makedirs(os.path.join(N, "sheets"), exist_ok=True)


def log(*a):
    open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M ") + " ".join(str(x) for x in a) + "\n")


def run(cmd, env=None):
    r = subprocess.run(cmd, cwd=R, capture_output=True, text=True, env=dict(os.environ, **(env or {})))
    tail = (r.stdout + r.stderr).strip().splitlines()[-2:]
    return r.returncode, " | ".join(t[:200] for t in tail)


def gpu_busy():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match 'render_song|overlay_lyrics|tilt_room|gopro1_correct' }).Count"],
                       capture_output=True, text=True)
    return (r.stdout.strip() or "0") not in ("0", "")


def title(n):
    cams = json.load(open(os.path.join(R, "_derived", "overnight", f"cams_{n}.json"), encoding="utf-8"))
    return os.path.basename(cams["audio"])[3:].rsplit(".", 1)[0]


PUBLISHED_NOLYRICS = {"07"}                 # its no-lyrics is already published: the lyrics go on top of the archive copy


def nolyrics_file(n):
    if n in PUBLISHED_NOLYRICS:                  # a local copy of the published file (reading it from the cloud-synced archive hung the GPU job)
        loc = os.path.join(N, f"{n}-published-nolyrics.mp4")
        if not os.path.exists(loc):
            shutil.copyfile(os.path.join(A, "Videos", f"{n}-{title(n)}.mp4"), loc)
        return loc
    return os.path.join(R, "_derived", "ReviewCine-nolyrics", f"{n}-{title(n)}.mp4")


def spec_ok(n):
    if n in OWN_LAYER:
        return True
    p = os.path.join(R, "metadata", "specs", f"{n}-fx.json")
    return os.path.exists(p) and run(["py", "setup/fx_validate.py", n])[0] == 0


def fa_done(n):
    if n in ("05", "06", "08"):
        return True
    lg = os.path.join(N, "fa.log")
    if not os.path.exists(lg):
        return False
    s = open(lg, encoding="utf-8").read(); i = s.find(f"== {n} ")
    return i >= 0 and ("== " in s[i + 4:] or "FA DONE" in s[i:])


def sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def deliver(src, folder, n, version, extra):
    dst = os.path.join(A, folder, "Pending", f"{n}-{title(n)}.mp4")
    s1 = sha(src); size = os.path.getsize(src); shutil.copyfile(src, dst)
    if sha(dst) != s1 or os.path.getsize(dst) != size:
        log(n, version, "SHA MISMATCH, kept local"); os.remove(dst); return False
    plan = json.load(open(os.path.join(R, "_derived", "check", "director", f"{n}-plan.json"), encoding="utf-8"))
    meta = dict(song_num=n, title=title(n), version=version, status="PENDING review (overnight 2026-11-30)", sha1=s1, fps=30,
                duration_s=round(plan["shots"][-1]["end"], 2), renderer="setup/render_song.py" + (" + setup/overlay_lyrics.py" if "lyrics" in version and version != "no lyrics" else ""),
                plan=f"_derived/check/director/{n}-plan.json", look="no grade, 30 fps, no camera sway, GoPro1 lens-corrected (calib/gopro1.json), GoPro2 lens-corrected at 4K", **extra)
    os.makedirs(os.path.join(A, folder, "Pending", "Metadata"), exist_ok=True)
    json.dump(meta, open(os.path.join(A, folder, "Pending", "Metadata", os.path.basename(dst) + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    os.remove(src); log(n, version, "DELIVERED", dst, f"{size / 1e6:.0f} MB", s1[:12]); return True


def sheet(video, n, times):
    from PIL import Image, ImageDraw, ImageFont
    ims = []
    for k, t in enumerate(times):
        o = os.path.join(N, "sheets", f"_{n}_{k}.jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=640:-1", o])
        if os.path.exists(o):
            im = Image.open(o).convert("RGB"); ImageDraw.Draw(im).text((6, 4), f"{k + 1}  {int(t // 60)}:{t % 60:04.1f}", fill=(255, 255, 0), font=ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 24)); ims.append(im); os.remove(o)
    if not ims:
        return None
    w, h = ims[0].size; cols = 4; S = Image.new("RGB", (w * cols, h * ((len(ims) + cols - 1) // cols)))
    for k, im in enumerate(ims):
        S.paste(im, ((k % cols) * w, (k // cols) * h))
    p = os.path.join(N, "sheets", f"{n}.jpg"); S.save(p, quality=85); return p


def task_nolyrics(n, keep_local):
    sp = os.path.join(R, "metadata", "specs", f"{n}-fx.json")
    if os.path.exists(sp):
        t = json.load(open(sp, encoding="utf-8")).get("title")
        if t and t.get("font"):
            pp = os.path.join(R, "_derived", "check", "director", f"{n}-plan.json"); P = json.load(open(pp, encoding="utf-8"))
            P["title_style"] = {k: t[k] for k in ("font", "color", "size", "why") if k in t}; P["title_style"].setdefault("year_font", t["font"])
            json.dump(P, open(pp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    rc, tail = run(["py", "setup/render_song.py", "--song", n]); log(n, "nolyrics render", rc, tail)
    return rc == 0


def task_lyrics(n):
    if n not in ("05", "06", "08") and not os.path.exists(os.path.join(R, "_derived", "check", "fa", f"{n}-fix.txt")):
        rc, tail = run(["py", "setup/fa_fix.py", n]); log(n, "fa_fix", rc, tail)      # second alignment pass (setup/fa_fix.py)
    # 1. full lines (the band leader's baseline) for every shown line
    lp = os.path.join(R, "metadata", "lyricist", f"{n}.json"); L = json.load(open(lp, encoding="utf-8"))
    for e in L:
        if e.get("show") != "none":
            e["words"] = e["text"].split()
    json.dump(L, open(lp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    rc, tail = run(["py", "setup/lyric_events.py", n]); log(n, "events", rc, tail)
    if rc: return False
    font = OWN_LAYER.get(n) or json.load(open(os.path.join(R, "metadata", "specs", f"{n}-fx.json"), encoding="utf-8"))["font"]
    vid = ["--video", nolyrics_file(n)] if n in PUBLISHED_NOLYRICS else []
    rc, tail = run([VENV, "setup/tilt_room.py", n] + vid, env={"LYRIC_FONT": font, "ROOM_PREFER_CLEAR": "0.6", "ROOM_LOW_PEN": "30"}); log(n, "room", rc, tail)
    if rc: return False
    rc, tail = run(["py", "setup/overlay_lyrics.py", "--song", n] + (["--src", nolyrics_file(n)] if n in PUBLISHED_NOLYRICS else [])); log(n, "overlay", rc, tail)
    if rc: return False
    out = os.path.join(R, "_derived", "ReviewCine", f"{n}-{title(n)}.lyrics.mp4")
    ev = json.load(open(os.path.join(R, "_derived", "overnight", f"lines_{n}.json"), encoding="utf-8"))
    ts = [e["t0"] + 0.4 for e in ev][:: max(1, len(ev) // 12)][:12]
    log(n, "sheet", sheet(out, n, ts))
    ok = deliver(out, "Videos.WithLyrics", n, "with lyrics", dict(lyrics=dict(events=f"_derived/overnight/lines_{n}.json", picks=f"metadata/lyricist/{n}.json",
                 spec=f"metadata/specs/{n}-fx.json", concept=f"metadata/specs/{n}-concept.md")))
    nf = nolyrics_file(n)
    if n in PUBLISHED_NOLYRICS and os.path.exists(nf):
        os.remove(nf)
    if ok and os.path.exists(nf) and n not in PUBLISHED_NOLYRICS and os.path.normcase(nf).startswith(os.path.normcase(R)):
        deliver(nf, "Videos", n, "no lyrics", {})
    return ok


def main():
    done = set(open(os.path.join(N, "done.txt"), encoding="utf-8").read().split("\n")) if os.path.exists(os.path.join(N, "done.txt")) else set()
    log("queue start")
    while True:
        tasks = [l.strip() for l in open(Q, encoding="utf-8") if l.strip()]
        pend = [t for t in tasks if t not in done and t != "END"]
        if not pend and "END" in tasks:
            log("queue END"); break
        pick = None
        for t in pend:
            kind, n = t.split()
            if kind == "nolyrics":
                pick = t; break
            if kind == "lyrics" and os.path.exists(nolyrics_file(n)) and spec_ok(n) and fa_done(n):
                pick = t; break
        if not pick or gpu_busy():
            time.sleep(60); continue
        kind, n = pick.split(); log("start", pick)
        try:
            ok = task_nolyrics(n, True) if kind == "nolyrics" else task_lyrics(n)
        except Exception as ex:
            ok = False; log(pick, "EXCEPTION", repr(ex)[:300])
        log("end", pick, "OK" if ok else "FAILED")
        done.add(pick); open(os.path.join(N, "done.txt"), "a", encoding="utf-8").write(pick + "\n")


if __name__ == "__main__":
    main()
