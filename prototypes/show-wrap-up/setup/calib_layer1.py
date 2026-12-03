"""Calibration layer 1: each camera's SOURCE matched to the Nikon, per stage light (the band leader 2026-11-28: "calibration by
layers for all 4 cameras ... the lighting changes, so we will do that for lights that are magenta, blue, yellow").
Samples: every second of 52-236 s where the band leader's head track exists on all four cameras; the light class of that second
from the Nikon (light_states.json). Subject: the band leader's upper body (top 55 % of his tracked box), same moment on every
camera. Per sample and camera: black floor (p0.5 of frame luma), mean LINEAR RGB of the box after floor removal, box
luma p90/p10 (contrast). Per light class and camera (vs Nikon): median RGB gains (colour balance + exposure), median
floor, contrast gamma g = log(con_nikon) / log(con_cam) (applied in linear light keeping 0.08 in place, as in ref_look).
GPU: NVDEC single-frame decodes, torch math.
Out: metadata/cameras/calib_15.json (per class + 'all')"""
import json, subprocess, sys
import numpy as np, torch
D = r"$VIBECUT_SHOW_ROOT/_derived"
CAMS = {"Nikon": (D + "/media/Nikon/15-Creep.mp4", 1.106, D + "/head/Nikon/15-Creep.json"),
        "GoPro1": (D + "/corrected/GoPro1/15-Creep.mp4", 0.0, D + "/head/GoPro1/15-Creep.json"),
        "GoPro2": (D + "/corrected/GoPro2/15-Creep.mp4", 1.12, D + "/head/GoPro2/15-Creep.json"),
        "Phone1-02": (D + "/stabilized/Phone1/15-Creep-02.MOV", 48.942, D + "/head/Phone1/15-Creep-02.json")}
LS = {s["t"]: s for s in json.load(open(D + "/check/calib/light_states.json"))["per_second"]}
heads = {c: json.load(open(v[2])) for c, v in CAMS.items()}
WH = {}
def grab(c, t):
    path = CAMS[c][0]
    if c not in WH:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                           capture_output=True, text=True).stdout.split()[0].strip(",").split(","); WH[c] = (int(r[0]), int(r[1]))
    W, H = WH[c]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-noautorotate", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1",
                          "-vf", "format=rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    return torch.frombuffer(bytearray(raw[:W * H * 3]), dtype=torch.uint8).cuda().view(H, W, 3).permute(2, 0, 1).float() / 255
lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
rows = []
for t in np.arange(52.5, 236, 1.0):
    cls = LS.get(int(t), {}).get("dominant")
    if not cls: continue
    row = {}
    for c, (path, off, _) in CAMS.items():
        h = heads[c]; f = str(int(round((t - off) * h["fps"])))
        if f not in h["frames"]: row = None; break
        x0, y0, x1, y1 = [int(v) for v in h["frames"][f][5:9]]
        img = grab(c, t - off)
        Y = 0.2126 * img[0] + 0.7152 * img[1] + 0.0722 * img[2]
        fl = float(torch.quantile(Y.flatten()[::37], 0.005))
        bx = img[:, max(y0, 0):int(y0 + 0.55 * (y1 - y0)), max(x0, 0):x1]
        if bx.numel() < 3 * 400: row = None; break
        L = lin(((bx - fl) / (1 - fl)).clamp(0, 1)); Yb = (0.2126 * L[0] + 0.7152 * L[1] + 0.0722 * L[2]).flatten()
        row[c] = dict(rgb=L.mean((1, 2)).cpu().numpy().tolist(), fl=fl,
                      con=float(torch.quantile(Yb, 0.9) / (torch.quantile(Yb, 0.1) + 1e-4)))
    if row:
        rows.append(dict(t=float(t), cls=cls, cams=row))
    if int(t) % 20 == 0: print(f"  {t:.0f}s  samples {len(rows)}", flush=True)
json.dump(rows, open(D + "/check/calib/layer1_samples.json", "w"))
out = {}
import collections
groups = collections.defaultdict(list)
for r in rows: groups[r["cls"]].append(r); groups["all"].append(r)
w = np.array([0.2126, 0.7152, 0.0722])
for cls, rr in groups.items():
    if len(rr) < 3: continue
    ref = np.array([r["cams"]["Nikon"]["rgb"] for r in rr]); rcon = np.array([r["cams"]["Nikon"]["con"] for r in rr])
    out[cls] = {"samples": len(rr)}
    for c in CAMS:
        rgb = np.array([r["cams"][c]["rgb"] for r in rr]); con = np.array([r["cams"][c]["con"] for r in rr])
        g = np.median(ref / np.maximum(rgb, 1e-5), 0)
        gam = float(np.median(np.log(np.maximum(rcon, 1.01)) / np.log(np.maximum(con, 1.01))))
        out[cls][c] = dict(floor=round(float(np.median([r["cams"][c]["fl"] for r in rr])), 4), gains=[round(float(v), 3) for v in g],
                           stops=round(float(np.log2(np.median((ref @ w) / np.maximum(rgb @ w, 1e-5)))), 2), gamma=round(min(max(gam, 0.6), 1.4), 3),
                           contrast=round(float(np.median(con)), 1))
json.dump(out, open(r"$VIBECUT_SHOW_ROOT/metadata/cameras/calib_15.json", "w"), indent=1)
for cls in sorted(out, key=lambda k: -out[k]["samples"]):
    print(f"{cls:8s} n={out[cls]['samples']:3d}  " + "  ".join(f"{c}: g={out[cls][c]['gains']} st={out[cls][c]['stops']:+.2f} gam={out[cls][c]['gamma']}" for c in ("GoPro1", "GoPro2", "Phone1-02")))
