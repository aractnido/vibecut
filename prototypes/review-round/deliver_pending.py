"""Deliver one finished video to the archive's Pending folder (band leader, 2026-11-30: "Publish the finished songs in the
Pending folder in OneDrive (one in Videos and another one in Videos.WithLyrics) ... as soon as possible so i can see the
work in my phone"). The file is COPIED, checked by SHA-1 and size, and only then the local copy is removed (the archive is
the copy of record); a metadata file goes to Pending\\Metadata. Pending = not approved; nothing here publishes to the
approved folders.
Usage: py setup/deliver_pending.py NN lyrics|nolyrics [--src file] [--note "text"] [--keep]"""
import argparse, hashlib, json, os, shutil, time

ap = argparse.ArgumentParser(); ap.add_argument("song"); ap.add_argument("kind", choices=["lyrics", "nolyrics"]); ap.add_argument("--src"); ap.add_argument("--note", default=""); ap.add_argument("--keep", action="store_true")
a = ap.parse_args(); n = a.song
R = os.environ.get("VIBECUT_SHOW_ROOT", "."); A = r"$VIBECUT_ARCHIVE"
_cp = os.path.join(R, "_derived", "overnight", f"cams_{n}.json")
if os.path.exists(_cp):
    title = os.path.basename(json.load(open(_cp, encoding="utf-8"))["audio"])[3:].rsplit(".", 1)[0]
else:                                                  # songs cut by the old pipeline (e.g. 09) have no cams file: take the title from the local video
    import glob as _g
    title = os.path.basename([f for f in _g.glob(os.path.join(R, "_derived", "ReviewCine-nolyrics", f"{n}-*.mp4")) if f.count(".") == 1][0])[3:-4]
src = a.src or (os.path.join(R, "_derived", "ReviewCine", f"{n}-{title}.lyrics.mp4") if a.kind == "lyrics" else os.path.join(R, "_derived", "ReviewCine-nolyrics", f"{n}-{title}.mp4"))
folder = os.path.join(A, "Videos.WithLyrics" if a.kind == "lyrics" else "Videos", "Pending"); os.makedirs(os.path.join(folder, "Metadata"), exist_ok=True)
dst = os.path.join(folder, f"{n}-{title}.mp4")


def sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


s1 = sha(src); size = os.path.getsize(src); shutil.copyfile(src, dst)
if sha(dst) != s1 or os.path.getsize(dst) != size:
    os.remove(dst); raise SystemExit(f"{n} {a.kind}: SHA MISMATCH, nothing delivered, local file kept")
meta = dict(song_num=n, title=title, version="with lyrics" if a.kind == "lyrics" else "no lyrics", status="PENDING review", delivered=time.strftime("%Y-%m-%d %H:%M"), sha1=s1, size=size, note=a.note)
tp = os.path.join(R, "metadata", "timing", n + ".json")
if a.kind == "lyrics" and os.path.exists(tp):
    T = json.load(open(tp, encoding="utf-8")); meta["lyric_timing"] = dict(source=T["source"], **T["counts"])
lp = os.path.join(R, "setup", "layers", f"layer_{n}.py")
if a.kind == "lyrics":
    meta["layer"] = f"setup/layers/layer_{n}.py" if os.path.exists(lp) else {"05": "setup/tilt_layer.py", "06": "setup/made_layer.py", "04": "setup/napkin_layer.py"}.get(n, "?")
json.dump(meta, open(os.path.join(folder, "Metadata", os.path.basename(dst) + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
if not a.keep:
    os.remove(src)
open(os.path.join(R, "_derived", "check", "night", "delivered.log"), "a", encoding="utf-8").write(f"{time.strftime('%m-%d %H:%M')} {n} {a.kind} -> {dst} {size / 1e6:.0f} MB {s1[:12]} {a.note}\n")
print(f"DELIVERED {n} {a.kind}: {dst}  {size / 1e6:.0f} MB  sha1 {s1[:12]}")
