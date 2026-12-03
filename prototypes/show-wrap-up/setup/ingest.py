"""Phase 1 ingest for the venue: copy the camera/audio sources from The archive into _derived\\media (regenerable: the
originals stay on The archive), snapshot which The archive files were online-only first, and re-dehydrate those afterwards.
Usage: py ingest.py [--go]"""
import csv, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = r"$VIBECUT_SHOW_ROOT"
SRC = r"$VIBECUT_SOURCE"
ARC = r"$VIBECUT_ARCHIVE"
MEDIA = os.path.join(ROOT, "_derived", "media")
VIDEO = (".mp4", ".mov")
GO = "--go" in sys.argv

# camera folder -> (source folder, filter)
PLAN = {
    "GoPro1": (os.path.join(ARC, "GoPro1"), VIDEO),           # straightened 7 deg CCW copy (archive)
    "GoPro1src": (os.path.join(SRC, "GoPro1"), VIDEO),        # originals: real clock + original audio (anchor)
    "GoPro2": (os.path.join(SRC, "GoPro2"), VIDEO),
    "Nikon": (os.path.join(ARC, "Videos"), VIDEO),            # per-song Nikon 12-23 (00-FullShow skipped below)
    "Phone1": (os.path.join(SRC, "Phone1"), VIDEO),
    "Phone2": (os.path.join(SRC, "Phone2"), VIDEO),
    "Phone3": (os.path.join(SRC, "Phone3"), VIDEO),
    "NikonAudio": (os.path.join(ARC, "Audio"), (".flac",)),   # Nikon's Rode stereo mic, per song 12-23
    "GuitarMix": (os.path.join(SRC, "Audio Mixed"), (".mp3",)),
}

jobs = []
for cam, (d, ext) in PLAN.items():
    for f in sorted(os.listdir(d)):
        if not f.lower().endswith(ext) or f.startswith("00-FullShow") or f.startswith("~"):
            continue
        jobs.append((cam, os.path.join(d, f), os.path.join(MEDIA, cam, f)))

OFFLINE = 0x400000  # FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS (online-only placeholder)
state_csv = os.path.join(ROOT, "setup", "the archive_state_before_ingest2.csv")
if not os.path.exists(state_csv):
    import ctypes
    with open(state_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["path", "online_only"])
        for _, s, _ in jobs:
            a = ctypes.windll.kernel32.GetFileAttributesW(s)
            w.writerow([s, int(bool(a & OFFLINE))])
print(f"{len(jobs)} files, {sum(os.path.getsize(s) for _, s, _ in jobs) / 1e9:.1f} GB; state snapshot: {state_csv}")
for cam in PLAN:
    n = [j for j in jobs if j[0] == cam]
    print(f"  {cam:11s} {len(n):3d} files {sum(os.path.getsize(s) for _, s, _ in n) / 1e9:6.1f} GB")
if not GO:
    sys.exit()


def cp(job):
    cam, s, d = job
    os.makedirs(os.path.dirname(d), exist_ok=True)
    if os.path.exists(d) and os.path.getsize(d) == os.path.getsize(s):
        return "skip"
    shutil.copy2(s, d + ".part")
    if os.path.getsize(d + ".part") != os.path.getsize(s):
        raise RuntimeError("size mismatch " + d)
    os.replace(d + ".part", d)
    return "ok"


done = 0
with ThreadPoolExecutor(8) as pool:
    for r in pool.map(cp, jobs):
        done += 1
        if done % 20 == 0 or done == len(jobs):
            print(f"  copied {done}/{len(jobs)}", flush=True)
# re-dehydrate what was online-only before (attrib +U -P = free up space, keep online-only)
back = [r["path"] for r in csv.DictReader(open(state_csv, encoding="utf-8")) if r["online_only"] == "1"]
for p in back:
    subprocess.run(["attrib", "+U", "-P", p], capture_output=True)
print(f"re-dehydrated {len(back)} The archive files that were online-only before")
