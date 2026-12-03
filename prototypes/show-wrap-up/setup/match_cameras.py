"""Match the cameras to each other by measurement (the band leader 2026-11-28: "all cameras must match so it feels like the same
set of cameras"). Same subject, same light, same moments: the band leader's tracked body box on every camera at the same song
times. Per camera: black floor (p0.5 of frame luma), then mean LINEAR RGB inside his box after floor removal; the gains
that bring each camera's box to the reference camera's (Nikon), median over the sample times; plus the same for
saturation and for local contrast (box luma p90/p10). GPU decode (NVDEC), torch.
Out: metadata/cameras/match_15.json. Usage: python setup/match_cameras.py"""
import json, os, subprocess, sys
import numpy as np, torch
D = r"$VIBECUT_SHOW_ROOT\_derived"
CAMS = {"nikon": (D + r"\media\Nikon\15-Creep.mp4", 1.106, D + r"\head\Nikon\15-Creep.json"),
        "gopro1": (D + r"\corrected\GoPro1\15-Creep.mp4", 0.0, D + r"\head\GoPro1\15-Creep.json"),
        "gopro2": (D + r"\corrected\GoPro2\15-Creep.mp4", 1.12, D + r"\head\GoPro2\15-Creep.json"),
        "phone1": (D + r"\stabilized\Phone1\15-Creep-02.MOV", 48.942, D + r"\head\Phone1\15-Creep-02.json")}
T = np.arange(52, 236, 4.0)                       # song times where all four cameras run
def grab(path, t):
    r = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,color_range","-of","csv=p=0",path],capture_output=True,text=True).stdout.split()[0].strip(",").split(",")
    W, H, full = int(r[0]), int(r[1]), (len(r) > 2 and r[2] in ("pc","full"))
    raw = subprocess.run(["ffmpeg","-v","error","-hwaccel","cuda","-noautorotate","-ss",f"{t:.3f}","-i",path,"-frames:v","1","-vf","format=rgb24","-f","rawvideo","-"],capture_output=True).stdout
    a = torch.frombuffer(bytearray(raw[:W*H*3]), dtype=torch.uint8).cuda().view(H, W, 3).permute(2, 0, 1).float() / 255
    return a
lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
res = {c: [] for c in CAMS}; floors = {c: [] for c in CAMS}
heads = {c: json.load(open(CAMS[c][2])) for c in CAMS}
for t in T:
    row = {}
    for c, (path, off, _) in CAMS.items():
        h = heads[c]; f = str(int(round((t - off) * h["fps"])))
        if f not in h["frames"]: row = None; break
        x0, y0, x1, y1 = [int(v) for v in h["frames"][f][5:9]]
        img = grab(path, t - off)
        Y = 0.2126 * img[0] + 0.7152 * img[1] + 0.0722 * img[2]
        fl = float(torch.quantile(Y.flatten()[::37], 0.005))
        # upper body only (head to hips): the top 55 % of his box
        bx = img[:, y0:int(y0 + 0.55 * (y1 - y0)), x0:x1]
        if bx.numel() < 3 * 400: row = None; break
        b = ((bx - fl) / (1 - fl)).clamp(0, 1); L = lin(b)
        Yb = 0.2126 * L[0] + 0.7152 * L[1] + 0.0722 * L[2]
        mx, _ = b.max(0); mn, _ = b.min(0)
        row[c] = dict(rgb=L.mean((1, 2)).cpu().numpy(), fl=fl, sat=float(((mx - mn) / (mx + 1e-4))[mx > 0.08].mean()),
                      con=float(torch.quantile(Yb.flatten(), 0.9) / (torch.quantile(Yb.flatten(), 0.1) + 1e-4)))
    if row:
        for c in CAMS: res[c].append(row[c])
n = len(res["nikon"]); print("sample times with the band leader on all four cameras:", n)
out = {}
ref = np.array([r["rgb"] for r in res["nikon"]])
for c in CAMS:
    rgb = np.array([r["rgb"] for r in res[c]])
    g = np.median(ref / np.maximum(rgb, 1e-5), 0)
    out[c] = dict(black_floor=round(float(np.median([r["fl"] for r in res[c]])), 4), gains=[round(float(v), 3) for v in g],
                  exposure_stops_vs_nikon=round(float(np.log2(np.median((ref @ [0.2126, 0.7152, 0.0722]) / np.maximum(rgb @ [0.2126, 0.7152, 0.0722], 1e-5)))), 2),
                  sat=round(float(np.median([r["sat"] for r in res[c]])), 3), contrast_p90_p10=round(float(np.median([r["con"] for r in res[c]])), 1))
    print(c, out[c])
os.makedirs(r"$VIBECUT_SHOW_ROOT\metadata\cameras", exist_ok=True)
json.dump({"song": "15", "reference": "nikon", "samples": n, "method": "the band leader's upper-body box, same song times, linear RGB after black floor", "cameras": out},
          open(r"$VIBECUT_SHOW_ROOT\metadata\cameras\match_15.json", "w"), indent=1)
