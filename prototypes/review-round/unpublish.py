"""Take videos back out of the archive (published folders or Pending) into the local review folders, SHA-1 checked.
If the local file already exists and is byte-identical, the archive copy is just removed; if it differs, the local one is
kept as *.before-unpublish and the archive copy is moved in. Metadata sidecars go to _derived/unpublished_meta.
Usage: py setup/unpublish.py "why" NN:where[:kind] ...   where = published|pending, kind = nolyrics|lyrics|both (default both)"""
import glob, hashlib, json, os, shutil, sys, time

R = os.environ.get("VIBECUT_SHOW_ROOT", "."); A = r"$VIBECUT_ARCHIVE"


def sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


why = sys.argv[1]; log = open(os.path.join(R, "_derived", "check", "night", "delivered.log"), "a", encoding="utf-8")
os.makedirs(os.path.join(R, "_derived", "unpublished_meta"), exist_ok=True)
for spec in sys.argv[2:]:
    n, where, *k = spec.split(":"); kinds = ["nolyrics", "lyrics"] if not k or k[0] == "both" else [k[0]]
    for kind in kinds:
        folder = os.path.join(A, "Videos" if kind == "nolyrics" else "Videos.WithLyrics", *(["Pending"] if where == "pending" else []))
        for src in glob.glob(os.path.join(folder, f"{n}-*.mp4")):
            name = os.path.basename(src)[:-4]
            local = os.path.join(R, "_derived", "ReviewCine-nolyrics" if kind == "nolyrics" else "ReviewCine", name + (".mp4" if kind == "nolyrics" else ".lyrics.mp4"))
            s1 = sha(src)
            if os.path.exists(local) and sha(local) == s1:
                os.remove(src); how = "local copy identical, archive copy removed"
            else:
                if os.path.exists(local):
                    os.replace(local, local + ".before-unpublish")
                shutil.copyfile(src, local)
                if sha(local) != s1:
                    os.remove(local); print("SHA MISMATCH", src); continue
                os.remove(src); how = "moved to local"
            m = os.path.join(folder, "Metadata", os.path.basename(src) + ".json")
            if os.path.exists(m):
                shutil.move(m, os.path.join(R, "_derived", "unpublished_meta", f"{where}-{kind}-{os.path.basename(src)}.json"))
            msg = f"{time.strftime('%m-%d %H:%M')} UNPUBLISHED {n} {kind} from {where}: {how} ({why}) sha1 {s1[:12]}"
            log.write(msg + "\n"); print(msg)
