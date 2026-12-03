"""Out-of-focus finder for a song's plan (redo 2026-12-02, song 14: "out of focus", the Nikon sometimes focuses on the audience).
Decodes the Nikon file at 4 fps on the GPU (NVDEC), and for every Nikon rect used in the plan (single shots and panels) measures
the sharpness of the subject crop = variance of the Laplacian of the grey crop resized to 640 px wide (GPU), over the WHOLE song.
A shot is flagged when its median sharpness is below FRAC x the same rect's 90th percentile over the song (the same framing
when the camera was sharp). Writes _derived/check/focus/NN.json and prints the flagged shots.
Usage: <gpu python> setup/focus_scan.py NN [--frac 0.55] [--cam Nikon]"""
import argparse, json, os, subprocess
import numpy as np, torch, torch.nn.functional as F

R = os.environ.get("VIBECUT_SHOW_ROOT", ".")
ap = argparse.ArgumentParser(); ap.add_argument("song"); ap.add_argument("--frac", type=float, default=0.55); ap.add_argument("--cam", default="Nikon")
ap.add_argument("--plan", default=None); ap.add_argument("--job", default=""); a = ap.parse_args(); n = a.song   # --job: a tag for the shared GPU-busy check
plan = json.load(open(a.plan or R + f"/_derived/check/director/{n}-plan.json", encoding="utf-8"))
C = json.load(open(R + f"/_derived/overnight/cams_{n}.json", encoding="utf-8"))
path, off, _, _ = C["cams"][a.cam][0]
W, H = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout.strip().split(",")[:2])
uses = []                                                            # (shot i, start, end, rect, label)
for s in plan["shots"]:
    if s.get("panels"):
        for j, p in enumerate(s["panels"]):
            if p["camera"] == a.cam:
                uses.append((s["i"], s["start"], s["end"], [int(v) for v in p["rect"]], f"panel{j}"))
    elif s["camera"] == a.cam:
        r0, r1 = s["rect_start_px"], s["rect_end_px"]
        uses.append((s["i"], s["start"], s["end"], [int(min(r0[0], r1[0])), int(min(r0[1], r1[1])), int(max(r0[2], r1[2])), int(max(r0[3], r1[3]))], s.get("subject", "")))
rects = sorted({tuple(u[3]) for u in uses})
FPS = 4; fs = W * H
p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", path, "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE, bufsize=fs * 4)
lap = torch.tensor([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=torch.float32, device="cuda").view(1, 1, 3, 3)
ser = {r: [] for r in rects}; ts = []; k = 0
while True:
    b = p.stdout.read(fs)
    if len(b) < fs:
        break
    g = torch.frombuffer(bytearray(b), dtype=torch.uint8).cuda().view(1, 1, H, W).float() / 255
    for r in rects:
        x0, y0, x1, y1 = max(0, r[0]), max(0, r[1]), min(W, r[2]), min(H, r[3])
        c = g[:, :, y0:y1, x0:x1]; hh = max(8, round(640 * (y1 - y0) / (x1 - x0)))
        c = F.interpolate(c, size=(hh, 640), mode="area")
        ser[r].append(float(F.conv2d(c, lap).var()))
    ts.append(k / FPS - off); k += 1                                 # song time = file time + offset (cams: file t = song - off)
p.wait(); ts = np.array(ts)
ref = {r: float(np.percentile(v, 90)) for r, v in ser.items()}
out = []
for i, s0, s1, r, lab in uses:
    v = np.array(ser[tuple(r)]); m = (ts >= s0) & (ts < s1)
    med = float(np.median(v[m])) if m.any() else float("nan"); q = med / ref[tuple(r)]
    out.append(dict(i=i, start=s0, end=s1, rect=r, label=lab, sharp=round(med * 1e4, 3), ref=round(ref[tuple(r)] * 1e4, 3), ratio=round(q, 3), soft=bool(q < a.frac)))
os.makedirs(R + "/_derived/check/focus", exist_ok=True)
json.dump(dict(song=n, cam=a.cam, frac=a.frac, shots=out, series={str(list(r)): [round(x * 1e4, 3) for x in v] for r, v in ser.items()}, t=[round(x, 2) for x in ts]),
          open(R + f"/_derived/check/focus/{n}.json", "w", encoding="utf-8"))
for o in out:
    print(f"{'SOFT' if o['soft'] else '    '} shot {o['i']:3d} {o['start']:7.2f}-{o['end']:7.2f} {o['label']:10s} ratio {o['ratio']:.2f}")
