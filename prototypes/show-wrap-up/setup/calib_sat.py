"""Layer 1b: saturation match to the Nikon AFTER the per-light colour/contrast match (calib_15.json). Same subject and
moments (the band leader's upper body), 36 seconds spread over 52-236 s. Per camera: median ratio of the Nikon's mean HSV
saturation (lit pixels of the box) to the camera's, after layer-1 correction. Writes "sat" into calib_15.json["sat"].
GPU decode + torch."""
import json, subprocess
import numpy as np, torch
D = r"$VIBECUT_SHOW_ROOT/_derived"; CJ = r"$VIBECUT_SHOW_ROOT/metadata/cameras/calib_15.json"
C = json.load(open(CJ))
CAMS = {"Nikon": (D + "/media/Nikon/15-Creep.mp4", 1.106, D + "/head/Nikon/15-Creep.json"),
        "GoPro1": (D + "/corrected/GoPro1/15-Creep.mp4", 0.0, D + "/head/GoPro1/15-Creep.json"),
        "GoPro2": (D + "/corrected/GoPro2/15-Creep.mp4", 1.12, D + "/head/GoPro2/15-Creep.json"),
        "Phone1-02": (D + "/stabilized/Phone1/15-Creep-02.MOV", 48.942, D + "/head/Phone1/15-Creep-02.json")}
LS = {s["t"]: s for s in json.load(open(D + "/check/calib/light_states.json"))["per_second"]}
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
def correct(x, cam, cls):
    if cam == "Nikon": return x
    p = (C[cls] if cls in C and cam in C[cls] else C["all"])[cam]
    l = lin(((x - p["floor"]) / (1 - p["floor"])).clamp(0, 1)) * torch.tensor(p["gains"], device="cuda").view(3, 1, 1)
    return enc((0.08 ** (1 - p["gamma"])) * l.clamp(min=0) ** p["gamma"])
res = {c: [] for c in CAMS}
for t in np.linspace(53, 235, 36):
    cls = LS.get(int(t), {}).get("dominant", "all"); row = {}
    for c, (path, off, _) in CAMS.items():
        h = heads[c]; f = str(int(round((t - off) * h["fps"])))
        if f not in h["frames"]: row = None; break
        x0, y0, x1, y1 = [int(v) for v in h["frames"][f][5:9]]
        b = correct(grab(c, t - off), c, cls)[:, max(y0, 0):int(y0 + 0.55 * (y1 - y0)), max(x0, 0):x1]
        mx = b.max(0).values; mn = b.min(0).values; s = (mx - mn) / mx.clamp(min=1e-4); m = mx > 0.15
        if int(m.sum()) < 300: row = None; break
        row[c] = float(s[m].mean())
    if row:
        for c in CAMS: res[c].append(row[c])
ref = np.array(res["Nikon"]); C["sat"] = {}
for c in CAMS:
    r = float(np.median(ref / np.maximum(np.array(res[c]), 1e-3))); C["sat"][c] = round(min(max(r, 0.4), 1.6), 3)
json.dump(C, open(CJ, "w"), indent=1)
print("samples", len(ref), "saturation factor vs Nikon (after layer-1):", C["sat"])
