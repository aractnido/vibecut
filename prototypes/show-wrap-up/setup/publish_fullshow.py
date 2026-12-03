"""Publish the two full shows of the venue to the archive (band leader 12-03: "please publish full show", "create the full show (2 files,
never lyrics for creep)"): the no-lyrics show -> Videos\00-Full Show.mp4; the lyrics show, which carries Creep WITHOUT lyrics ->
Videos.WithLyrics\00-Full Show.mp4 (the only lyrics show). Each file is copied next to its destination, checked by SHA-1 and size, then
swapped in; its youtube.txt and fullshow.json go to that folder's Metadata. The local builds are kept (derived data). The published files
are left downloaded (he uploads them to YouTube). Usage: py setup/publish_fullshow.py"""
import hashlib, json, os, shutil, time
R = r"$VIBECUT_SHOW_ROOT"; FS = os.path.join(R, "_derived", "fullshow"); A = r"$VIBECUT_ARCHIVE"


def sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


for kind, name, sub, yt in (("nolyrics", "00-Full Show.mp4", "Videos", "youtube.txt"), ("lyrics_creepnl", "00-Full Show (Creep no-lyrics).mp4", "Videos.WithLyrics", "youtube.txt")):
    src = os.path.join(FS, kind, name); dst = os.path.join(A, sub, "00-Full Show.mp4"); tmp = dst + ".incoming"; s1 = sha(src); size = os.path.getsize(src)
    old = (os.path.getsize(dst), time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(dst)))) if os.path.exists(dst) else None
    shutil.copyfile(src, tmp)
    if sha(tmp) != s1 or os.path.getsize(tmp) != size:
        os.remove(tmp); raise SystemExit(f"{kind}: SHA MISMATCH, nothing published")
    os.replace(tmp, dst); M = os.path.join(A, sub, "Metadata"); os.makedirs(M, exist_ok=True); shutil.copyfile(os.path.join(FS, kind, yt), os.path.join(M, "youtube.txt"))
    J = json.load(open(os.path.join(FS, kind, "fullshow.json"), encoding="utf-8"))
    meta = dict(file="00-Full Show.mp4", version="no lyrics" if kind == "nolyrics" else "with lyrics; Creep (15) without lyrics, always", status="PUBLISHED", published=time.strftime("%Y-%m-%d %H:%M"), sha1=s1, size=size,
                total_s=J["total_s"], parts=[dict(n=p["n"], title=p["title"], frames=p["frames"], source=os.path.basename(p["src"])) for p in J["parts"]], chapter_starts_s=J.get("starts"),
                approval="band leader 2026-12-03: 'please publish full show'; 'create the full show (2 files, never lyrics for creep)'", built="setup/full_show_show.py build " + kind + " (picture joined by stream copy, sound re-encoded once)")
    json.dump(meta, open(os.path.join(M, "00-Full Show.mp4.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(os.path.join(R, "_derived", "check", "night", "delivered.log"), "a", encoding="utf-8").write(f"{time.strftime('%m-%d %H:%M')} FULL SHOW {kind} PUBLISHED -> {dst} {size / 1e9:.2f} GB {s1[:12]} replaced {old}\n")
    print(f"PUBLISHED {kind}: {dst}  {size / 1e9:.2f} GB  sha1 {s1[:12]}  replaced {old}", flush=True)
