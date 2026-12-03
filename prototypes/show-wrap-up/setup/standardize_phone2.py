"""Phone2 (Samsung, 60 fps declared, VFR ~58.6 fps): constant 30 fps from the real frame timestamps, horizontal clips at 2K (2560 wide), vertical clips kept at 4K for zooming (the band leader 2026-11-25), HLG 10-bit kept
(the renderer tone-maps to SDR once), audio copied, capture time kept. GPU decode + NVENC, all clips in parallel."""
import glob, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

SRC = r"$VIBECUT_SHOW_ROOT\_derived\media\Phone2"
DST = r"$VIBECUT_SHOW_ROOT\_derived\standard\Phone2"
os.makedirs(DST, exist_ok=True)


VF = {False: "fps=30:start_time=0,scale_cuda=w=2560:h=-2:format=p010le",   # horizontal -> 2K
      True: "fps=30:start_time=0,scale_cuda=format=p010le"}                 # vertical: keep 4K (zoom room)


def vertical(f):
    import json as _j
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_side_data=rotation", "-of", "json", f], capture_output=True, text=True)
    st = _j.loads(r.stdout)["streams"][0]
    rot = next((int(d.get("rotation", 0)) for d in st.get("side_data_list", []) or [] if "rotation" in d), 0)
    w, h = (st["height"], st["width"]) if abs(rot) % 180 == 90 else (st["width"], st["height"])
    return h > w


def one(f):
    out = os.path.join(DST, os.path.basename(f))
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-noautorotate", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", f, "-map", "0:v:0", "-map", "0:a:0",
                        "-map_metadata", "0", "-vf", VF[vertical(f)], "-c:v", "hevc_nvenc", "-preset", "p6",
                        "-rc", "vbr", "-cq", "18", "-b:v", "0", "-color_primaries", "bt2020",
                        "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc", "-c:a", "copy", out],
                       capture_output=True, text=True)
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate,avg_frame_rate,width,height,color_transfer,nb_frames", "-of", "csv=p=0", out],
                       capture_output=True, text=True).stdout.strip()
    return os.path.basename(f), r.returncode, r.stderr[-200:], p


with ThreadPoolExecutor(1) as pool:
    for name, rc, err, p in pool.map(one, sorted(glob.glob(os.path.join(SRC, sys.argv[1] if len(sys.argv) > 1 else "*.mp4")))):
        print(f"{'OK ' if rc == 0 else 'ERR'} {name[:52]:52s} {p} {err if rc else ''}")
