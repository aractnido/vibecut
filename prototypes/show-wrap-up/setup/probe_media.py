"""Probe every clip in _derived\\media: duration, creation time, size, rotation, fps (declared vs average: VFR check),
transfer (HLG/PQ = HDR), codec. Writes setup\\media_probe.csv and prints a per-camera summary."""
import csv, json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

MEDIA = r"$VIBECUT_SHOW_ROOT\_derived\media"
OUT = r"$VIBECUT_SHOW_ROOT\setup\media_probe.csv"


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:format_tags=creation_time,com.apple.quicktime.creationdate:"
                        "stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,color_transfer:"
                        "stream_side_data=rotation", "-of", "json", p], capture_output=True, text=True)
    j = json.loads(r.stdout or "{}")
    fmt = j.get("format", {})
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), {})
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    fr = lambda x: round(eval(x), 3) if x and x != "0/0" else 0  # noqa: E731
    w, h = v.get("width", 0), v.get("height", 0)
    if abs(rot) % 180 == 90:
        w, h = h, w
    tags = fmt.get("tags", {})
    return {"camera": os.path.basename(os.path.dirname(p)), "file": os.path.basename(p),
            "duration": round(float(fmt.get("duration", 0) or 0), 2), "creation_time": tags.get("creation_time", ""),
            "apple_creationdate": tags.get("com.apple.quicktime.creationdate", ""), "codec": v.get("codec_name", ""),
            "w": w, "h": h, "rotation": rot, "r_fps": fr(v.get("r_frame_rate")), "avg_fps": fr(v.get("avg_frame_rate")),
            "transfer": v.get("color_transfer", ""), "audio": a.get("codec_name", "")}


files = [os.path.join(MEDIA, c, f) for c in sorted(os.listdir(MEDIA)) for f in sorted(os.listdir(os.path.join(MEDIA, c)))
         if not f.endswith(".part")]
with ThreadPoolExecutor(16) as pool:
    rows = list(pool.map(probe, files))
with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, rows[0].keys())
    w.writeheader()
    w.writerows(rows)
cams = {}
for r in rows:
    cams.setdefault(r["camera"], []).append(r)
for c, rs in cams.items():
    vids = [r for r in rs if r["codec"]]
    shapes = sorted({f"{r['w']}x{r['h']}" for r in vids})
    vfr = sum(1 for r in vids if r["r_fps"] and abs(r["r_fps"] - r["avg_fps"]) > 0.05)
    tr = sorted({r["transfer"] for r in vids if r["transfer"]})
    cts = sorted(r["creation_time"] for r in rs if r["creation_time"])
    print(f"{c:11s} {len(rs):3d} files {sum(r['duration'] for r in rs) / 60:6.1f} min  shapes {shapes}  "
          f"fps {sorted({r['r_fps'] for r in vids})} VFR {vfr}  transfer {tr}  "
          f"time {cts[0][:19] if cts else '-'} .. {cts[-1][:19] if cts else '-'}")
