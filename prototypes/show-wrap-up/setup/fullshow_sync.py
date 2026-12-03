"""Full show of the venue: make sure every PUBLISHED song has a local copy that setup/full_show_show.py will accept (same size as the
published file). Where it finds none: a local file of the same size under another name is copied into _derived/fullshow/src/<folder>/
(local to local), else the published file is copied from The archive, checked by SHA-1 against it, and the The archive file is released again
(attrib +U -P). Usage: py setup/fullshow_sync.py"""
import glob, hashlib, os, shutil, subprocess
R = r"$VIBECUT_SHOW_ROOT"; D = os.path.join(R, "_derived"); FS = os.path.join(D, "fullshow"); B = r"$VIBECUT_ARCHIVE"
KINDS = {"nolyrics": ("Videos", "ReviewCine-nolyrics", ".mp4"), "lyrics": ("Videos.WithLyrics", "ReviewCine", ".lyrics.mp4")}


def sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


for kind, (sub, loc, suf) in KINDS.items():
    for f in sorted(g for g in glob.glob(os.path.join(B, sub, "[0-2][0-9]-*.mp4")) if not os.path.basename(g).startswith("00-")):
        n = os.path.basename(f)[:2]; sz = os.path.getsize(f); dst = os.path.join(FS, "src", sub, os.path.basename(f))
        ok = [p for p in glob.glob(os.path.join(D, loc, n + "-*" + suf)) if os.path.getsize(p) == sz and (kind == "lyrics" or p.count(".") == 1)]
        ok += [p for p in [dst, os.path.join(FS, "8bit", sub, os.path.basename(f))] if os.path.exists(p) and os.path.getsize(p) == sz]
        if ok:
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True); other = [p for p in glob.glob(os.path.join(D, loc, n + "-*")) if os.path.getsize(p) == sz]
        if other:
            shutil.copyfile(other[0], dst); print(kind, n, "copied from the local", os.path.basename(other[0]), flush=True)
        else:
            shutil.copyfile(f, dst); a, b = sha(f), sha(dst); assert a == b, (kind, n, "SHA mismatch"); subprocess.run(["attrib", "+U", "-P", f]); print(kind, n, "copied from The archive, sha1", a[:12], "ok; The archive file released", flush=True)
print("sync done")
