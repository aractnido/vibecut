"""Show-wide camera calibration (songs 12-23, where the Nikon exists): the cameras of each song exactly as the renderer
reads them (_derived/overnight/cams_NN.json: file, song->file offset, song range; GoPro1 = the lens-corrected
media/GoPro1, GoPro2 = media/GoPro2 (its lens fix is geometry only), Phone1 = stabilized SDR BT.709 files). Song 15 has
no cams json: render_creep.py's mapping. Phone2 (not in any render): timeline.json pinned offsets, stabilized HLG files
tone-mapped to SDR BT.709 with libplacebo hable (vibecut render_cached.py's hlg_to_sdr).
Frames: NVDEC -> scale_cuda 1920x1080 nv12 -> torch RGB (BT.709, the file's range, as the renderer); phones rotated by their
display rotation (as render_song.Src) to 1080x1920 = the people-data frame size.
Module: SONGS, cams(NN) -> [dict(cam, file, off, t0, t1, kind)], frames(entry, song_times) -> iterator of (t, rgb[3,H,W] cuda)."""
import json, os, subprocess, sys
import numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO/scripts")
import stage_text as STX

ROOT = "$VIBECUT_SHOW_ROOT"; D = ROOT + "/_derived"
SONGS = [f"{n:02d}" for n in range(12, 24)]
W, H = 1920, 1080


def _probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,color_range,color_transfer:stream_side_data=rotation", "-of", "default=nw=1", p],
                       capture_output=True, text=True).stdout
    d = {}
    for l in r.splitlines():
        if "=" in l:
            k, v = l.split("=", 1); d.setdefault(k, v)
    rot = int(float(d.get("rotation", 0) or 0))
    return d.get("color_range") in ("pc", "full"), d.get("color_transfer") == "arib-std-b67", rot, int(d["height"]) > int(d["width"])


def cams(n):
    out = []
    if n == "15":
        cfg = {"Nikon": [(D + "/media/Nikon/15-Creep.mp4", 1.106, 0, 1e9)], "GoPro1": [(D + "/media/GoPro1/15-Creep.mp4", 0.0, 0, 1e9)],
               "GoPro2": [(D + "/media/GoPro2/15-Creep.mp4", 1.12, 0, 1e9)],
               "Phone1": [(D + "/stabilized/Phone1/15-Creep-01 (the band leader).MOV", 1.656, 1.656, 47.12),
                           (D + "/stabilized/Phone1/15-Creep-02.MOV", 48.942, 48.942, 239.17)]}
    else:
        cfg = json.load(open(D + f"/overnight/cams_{n}.json", encoding="utf-8"))["cams"]
    for cam, segs in cfg.items():
        for p, off, t0, t1 in segs:
            p = p.replace("\\", "/")
            if cam == "Phone1" and "/stabilized/" not in p:
                continue
            out.append(dict(cam=cam, file=p, off=float(off), t0=float(t0), t1=float(t1)))
    tl = json.load(open(ROOT + "/timeline.json", encoding="utf-8"))
    for c in tl["cameras"]["Phone2"]:
        if c["song_num"] == n and c["verified"]:
            nm = os.path.basename(c["file"].replace("\\", "/")); p = D + "/stabilized/Phone2/" + nm
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                       capture_output=True, text=True).stdout.strip())
            out.append(dict(cam="Phone2", file=p, off=c["offset_in_song"], t0=c["offset_in_song"], t1=c["offset_in_song"] + dur))
    for e in out:
        e["full"], e["hlg"], e["rot"], e["portrait"] = _probe(e["file"])
        if e["cam"] in ("Nikon", "GoPro1", "GoPro2"):
            d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", e["file"]],
                                     capture_output=True, text=True).stdout.strip())
            e["t0"] = max(e["t0"], e["off"]); e["t1"] = min(e["t1"], e["off"] + d - 0.5)
        e["clip"] = os.path.splitext(os.path.basename(e["file"]))[0]
    return out


def frames(e, times):
    """RGB frames at song times `times` (sorted, inside [t0, t1)), one NVDEC stream per call: the file is decoded at 30 fps
    from the first time on and the frames nearest each time are kept. Yields (t, rgb cuda [3,H,W] or [3,W,H] portrait)."""
    times = [t for t in times if e["t0"] <= t < e["t1"]]
    if not times:
        return
    a0 = max(0.0, times[0] - e["off"] - 0.05); a1 = times[-1] - e["off"] + 0.1
    R = 30.0; fw, fh = (H, W) if e["portrait"] else (W, H)      # a physically portrait file (22-01) decodes portrait
    if e["hlg"]:      # libplacebo applies the display matrix itself (measured: upside down) -> portrait out, turned 180 below
        fw, fh = (H, W) if e["rot"] in (90, -90) else (W, H)
        cmd = ["ffmpeg", "-v", "error", "-init_hw_device", "vulkan", "-hwaccel", "cuda", "-noautorotate", "-ss", f"{a0:.3f}", "-t", f"{a1 - a0:.3f}",
               "-i", e["file"], "-vf", f"fps={R},libplacebo=w={fw}:h={fh}:tonemapping=hable:colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv:format=nv12",
               "-f", "rawvideo", "-pix_fmt", "nv12", "-"]
        full = False
    else:
        cmd = ["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-noautorotate", "-ss", f"{a0:.3f}", "-t", f"{a1 - a0:.3f}",
               "-i", e["file"], "-vf", f"fps={R},scale_cuda=w={fw}:h={fh}:format=nv12,hwdownload,format=nv12", "-f", "rawvideo", "-"]
        full = e["full"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=0)
    fs = fw * fh * 3 // 2; k = 0; want = list(times); j = 0
    try:
        while j < len(want):
            raw = bytearray()
            while len(raw) < fs:
                b = p.stdout.read(fs - len(raw))
                if not b:
                    break
                raw += b
            if len(raw) < fs:
                break
            tf = a0 + k / R + e["off"]; k += 1
            if tf + 0.5 / R < want[j]:
                continue
            img = STX.nv12_to_rgb(torch.frombuffer(bytearray(raw), dtype=torch.uint8).cuda().view(fh * 3 // 2, fw), fw, fh, full)
            if e["hlg"] and e["rot"] in (90, -90):
                img = torch.rot90(img, 2, dims=(1, 2))
            elif e["rot"] == -90:
                img = torch.rot90(img, -1, dims=(1, 2))
            elif e["rot"] == 90:
                img = torch.rot90(img, 1, dims=(1, 2))
            while j < len(want) and tf + 0.5 / R >= want[j]:
                yield want[j], img; j += 1
    finally:
        p.kill(); p.wait()


def people(e):
    """People data of the camera file (10 fps, boxes in 1920x1080 / 1080x1920) -> (frame_idx, track, box, kp) or None."""
    cam = e["cam"]; base = e["clip"]
    p = f"{D}/people/{cam}/{base}.npz"
    if not os.path.exists(p):
        return None
    z = np.load(p)
    return dict(fps=float(z["fps"]), f=z["frame_idx"], tid=z["track_id"], box=z["box"], kp=z["kp"], fw=int(z["frame_w"]), fh=int(z["frame_h"]))
