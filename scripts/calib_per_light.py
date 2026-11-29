"""Calibration layer 1: each camera's SOURCE matched to the reference camera, PER STAGE LIGHT (the lighting changes and a
camera renders magenta, blue, green... differently; one set of numbers for a whole song does not hold).
Samples: every --step seconds where the lead's head track exists on all cameras; the light class of that second from
light_states.py. Subject: the lead's upper body (top 55 % of the tracked box), same moment on every camera.
Per sample and camera: black floor (p0.5 of frame luma), mean LINEAR RGB of the box after floor removal, box luma p90/p10.
Per light class (+ "all") and camera vs the reference: median RGB gains (colour balance + exposure), median floor,
contrast gamma g = log(con_ref) / log(con_cam) (applied in linear light keeping 0.08 in place).
Then a saturation factor per camera, measured on the same subject AFTER that match (median ratio of mean HSV saturation).
Note: a camera that looks "hot" may only be seeing different lights (a side camera catching back/side spots); its factor
on the subject tells the difference.
GPU: NVDEC single-frame decodes, torch math.
Config (.json): {"reference": "Main", "times": [start, end], "step": 1.0, "light_states": ".../light_states.json",
                 "out": ".../calib.json", "cameras": {"Main": {"path", "offset", "head_track"}, ...}}
Usage: python calib_per_light.py config.json   (paths relative to VIBECUT_SHOW_ROOT or the current directory)"""
import collections, json, os, subprocess, sys
import numpy as np, torch
ROOT = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd())
P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
C = json.load(open(sys.argv[1], encoding="utf-8"))
CAMS = {k: (P(v["path"]), float(v["offset"]), P(v["head_track"])) for k, v in C["cameras"].items()}
REF = C["reference"]
LS = {s["t"]: s for s in json.load(open(P(C["light_states"])))["per_second"]}
heads = {c: json.load(open(v[2])) for c, v in CAMS.items()}
lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
enc = lambda l: torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)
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


def box(c, t):
    h = heads[c]; f = str(int(round((t - CAMS[c][1]) * h["fps"])))
    if f not in h["frames"]:
        return None
    x0, y0, x1, y1 = [int(v) for v in h["frames"][f][5:9]]
    return max(x0, 0), max(y0, 0), x1, int(y0 + 0.55 * (y1 - y0))


rows = []
for t in np.arange(C["times"][0] + 0.5, C["times"][1], float(C.get("step", 1.0))):
    cls = LS.get(int(t), {}).get("dominant")
    if not cls:
        continue
    row = {}
    for c in CAMS:
        b = box(c, t)
        if b is None:
            row = None; break
        img = grab(c, t - CAMS[c][1]); Y = 0.2126 * img[0] + 0.7152 * img[1] + 0.0722 * img[2]
        fl = float(torch.quantile(Y.flatten()[::37], 0.005)); bx = img[:, b[1]:b[3], b[0]:b[2]]
        if bx.numel() < 3 * 400:
            row = None; break
        L = lin(((bx - fl) / (1 - fl)).clamp(0, 1)); Yb = (0.2126 * L[0] + 0.7152 * L[1] + 0.0722 * L[2]).flatten()
        row[c] = dict(rgb=L.mean((1, 2)).cpu().numpy().tolist(), fl=fl, con=float(torch.quantile(Yb, 0.9) / (torch.quantile(Yb, 0.1) + 1e-4)))
    if row:
        rows.append(dict(t=float(t), cls=cls, cams=row))
out = {}
groups = collections.defaultdict(list)
for r in rows:
    groups[r["cls"]].append(r); groups["all"].append(r)
w = np.array([0.2126, 0.7152, 0.0722])
for cls, rr in groups.items():
    if len(rr) < 3:
        continue
    ref = np.array([r["cams"][REF]["rgb"] for r in rr]); rcon = np.array([r["cams"][REF]["con"] for r in rr]); out[cls] = {"samples": len(rr)}
    for c in CAMS:
        rgb = np.array([r["cams"][c]["rgb"] for r in rr]); con = np.array([r["cams"][c]["con"] for r in rr])
        gam = float(np.median(np.log(np.maximum(rcon, 1.01)) / np.log(np.maximum(con, 1.01))))
        out[cls][c] = dict(floor=round(float(np.median([r["cams"][c]["fl"] for r in rr])), 4), gains=[round(float(v), 3) for v in np.median(ref / np.maximum(rgb, 1e-5), 0)],
                           stops=round(float(np.log2(np.median((ref @ w) / np.maximum(rgb @ w, 1e-5)))), 2), gamma=round(min(max(gam, 0.6), 1.4), 3),
                           contrast=round(float(np.median(con)), 1))


def correct(x, cam, cls):
    p = (out[cls] if cls in out and cam in out[cls] else out["all"])[cam]
    l = lin(((x - p["floor"]) / (1 - p["floor"])).clamp(0, 1)) * torch.tensor(p["gains"], device="cuda").view(3, 1, 1)
    return enc((0.08 ** (1 - p["gamma"])) * l.clamp(min=0) ** p["gamma"])


sat = {c: [] for c in CAMS}
for t in np.linspace(C["times"][0] + 1, C["times"][1] - 1, 36):
    cls = LS.get(int(t), {}).get("dominant", "all"); row = {}
    for c in CAMS:
        b = box(c, t)
        if b is None:
            row = None; break
        x = grab(c, t - CAMS[c][1]); x = x if c == REF else correct(x, c, cls)
        bb = x[:, b[1]:b[3], b[0]:b[2]]; mx = bb.max(0).values; mn = bb.min(0).values; s = (mx - mn) / mx.clamp(min=1e-4); m = mx > 0.15
        if int(m.sum()) < 300:
            row = None; break
        row[c] = float(s[m].mean())
    if row:
        for c in CAMS:
            sat[c].append(row[c])
ref = np.array(sat[REF]); out["sat"] = {c: round(min(max(float(np.median(ref / np.maximum(np.array(sat[c]), 1e-3))), 0.4), 1.6), 3) for c in CAMS}
out["reference"] = REF; out["samples"] = len(rows)
o = P(C["out"]); os.makedirs(os.path.dirname(o), exist_ok=True); json.dump(out, open(o, "w"), indent=1)
for cls in sorted([k for k in out if isinstance(out[k], dict) and "samples" in out[k]], key=lambda k: -out[k]["samples"]):
    print(f"{cls:8s} n={out[cls]['samples']:3d}  " + "  ".join(f"{c}: g={out[cls][c]['gains']} st={out[cls][c]['stops']:+.2f} gam={out[cls][c]['gamma']}" for c in CAMS if c != REF))
print("saturation factor after the match:", out["sat"])
