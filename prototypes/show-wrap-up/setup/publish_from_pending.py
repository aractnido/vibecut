"""Publish ONE video from the archive's Pending folder to the approved folder, on the band leader's explicit word only ("publish NN").
The file is copied next to its destination, checked by SHA-1 and size against the Pending file, swapped in (replacing the published
version, which is looked at and logged first), and only then removed from Pending; its metadata json moves too, marked PUBLISHED with the
approval text. Usage: py setup/publish_from_pending.py NN lyrics|nolyrics --word "the band leader's words"""
import argparse, hashlib, json, os, shutil, time
ap = argparse.ArgumentParser(); ap.add_argument("song"); ap.add_argument("kind", choices=["lyrics", "nolyrics"]); ap.add_argument("--word", required=True); a = ap.parse_args()
R = r"$VIBECUT_SHOW_ROOT"; A = r"$VIBECUT_ARCHIVE"; F = os.path.join(A, "Videos.WithLyrics" if a.kind == "lyrics" else "Videos"); P = os.path.join(F, "Pending")
names = [f for f in os.listdir(P) if f.startswith(a.song + "-") and f.endswith(".mp4")]; assert len(names) == 1, names; nm = names[0]; src = os.path.join(P, nm); dst = os.path.join(F, nm); tmp = dst + ".incoming"


def sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


s1 = sha(src); size = os.path.getsize(src); old = (os.path.getsize(dst), time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(dst)))) if os.path.exists(dst) else None
shutil.copyfile(src, tmp)
if sha(tmp) != s1 or os.path.getsize(tmp) != size:
    os.remove(tmp); raise SystemExit(f"{a.song} {a.kind}: SHA MISMATCH, nothing published, Pending kept")
os.replace(tmp, dst); os.remove(src); mj = os.path.join(P, "Metadata", nm + ".json"); os.makedirs(os.path.join(F, "Metadata"), exist_ok=True)
meta = json.load(open(mj, encoding="utf-8")) if os.path.exists(mj) else dict(song_num=a.song, sha1=s1, size=size)
meta.update(status="PUBLISHED", published=time.strftime("%Y-%m-%d %H:%M"), approval=a.word, replaced=(dict(size=old[0], modified=old[1]) if old else None))
json.dump(meta, open(os.path.join(F, "Metadata", nm + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
if os.path.exists(mj):
    os.remove(mj)
open(os.path.join(R, "_derived", "check", "night", "delivered.log"), "a", encoding="utf-8").write(f"{time.strftime('%m-%d %H:%M')} {a.song} {a.kind} PUBLISHED -> {dst} {size / 1e6:.0f} MB {s1[:12]} replaced {old} word: {a.word}\n")
print(f"PUBLISHED {a.song} {a.kind}: {dst}  {size / 1e6:.0f} MB  sha1 {s1[:12]}  replaced {old}")
