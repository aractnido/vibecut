"""Zoom picker for 03 (the band director picks how far each shot can zoom): builds _derived/check/zoomtool/ with three
frames per shot (start / middle / end, from the 4K sources; GoPro2 lens-corrected exactly like render_03.py) and an
data.json for the desktop picker setup/zoom_picker.py (wheel = zoom where the mouse is, drag = pan, 16:9 / 4:3, live zoom
factor vs the 0:22 keys reference 4.0x, start/end framing; picks -> zoomtool/03-zoom-picks.json). Picks are in the frames' coordinates = 4K source pixels
(GoPro2: lens-corrected 4K), fed back with plan_03_v3.py.
Usage: python zoom_tool_03.py [--plan 03-plan.v2.json]"""
import argparse, json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, torch, torch.nn.functional as F
from PIL import Image
ROOT = r"$VIBECUT_SHOW_ROOT"; OUT = ROOT + r"\_derived\check\zoomtool"
ap = argparse.ArgumentParser(); ap.add_argument("--plan", default=ROOT + r"\_derived\check\director\03-plan.v2.json"); a = ap.parse_args()
src = open(ROOT + r"\setup\render_03.py", encoding="utf-8").read()
i0, i1 = src.index("LENS = {"), src.index("def crop_lens")
ns = {"math": math, "np": np}; exec(src[i0:i1], ns)                  # the renderer's own lens model (one source of truth)
LENS, fwd, r2c = ns["LENS"], ns["_lens_fwd"], ns["rect_to_corrected"]
CAMS = {"GoPro1": (ROOT + r"\_derived\media\GoPro1\03-Just Like Heaven.mp4", 0.0),
        "GoPro2": (ROOT + r"\_derived\media\GoPro2\03-Just Like Heaven.mp4", 0.3)}
W, H, OW, OH = 3840, 2160, 3840, 2160                                # full 4K: softness must be judged at full detail
os.makedirs(OUT + r"\f", exist_ok=True)
P = json.load(open(a.plan, encoding="utf-8")); shots = P["shots"]
_grid = {}


def lens_grid(cam):
    if cam not in _grid:
        gy, gx = torch.meshgrid(torch.linspace(0, H - 1, OH, device="cuda"), torch.linspace(0, W - 1, OW, device="cuda"), indexing="ij")
        sx, sy = fwd(LENS[cam], W, H, gx, gy)
        _grid[cam] = torch.stack([sx / (W - 1) * 2 - 1, sy / (H - 1) * 2 - 1], -1)[None]
    return _grid[cam]


def grab(job):
    s, k, t = job
    path, off = CAMS[s["camera"]]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(0, t - off):.3f}", "-i", path, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return s["i"], k, raw


jobs = []
for s in shots:
    d = s["end"] - s["start"]
    for k, t in (("s", s["start"] + min(0.15, d * 0.1)), ("m", s["start"] + d / 2), ("e", s["end"] - min(0.15, d * 0.1))):
        jobs.append((s, k, t))
with ThreadPoolExecutor(8) as ex:
    for n, (i, k, raw) in enumerate(ex.map(grab, jobs)):
        cam = shots[i]["camera"]
        x = torch.frombuffer(bytearray(raw[:W * H * 3]), dtype=torch.uint8).cuda().view(H, W, 3).permute(2, 0, 1).float() / 255
        if cam in LENS:
            x = F.grid_sample(x[None], lens_grid(cam), mode="bilinear", padding_mode="border", align_corners=True)[0]
        else:
            x = F.interpolate(x[None], size=(OH, OW), mode="area")[0]
        Image.fromarray((x.clamp(0, 1) * 255).byte().permute(1, 2, 0).cpu().numpy()).save(OUT + rf"\f\{i:02d}{k}.jpg", quality=90)
        if n % 30 == 0:
            print(f"{n}/{len(jobs)} frames", flush=True)
data = []
for s in shots:
    r0, r1 = s["rect_start_px"], s["rect_end_px"]
    if s["camera"] in LENS:
        r0, r1 = [round(v) for v in r2c(LENS[s["camera"]], W, H, r0)], [round(v) for v in r2c(LENS[s["camera"]], W, H, r1)]
    data.append(dict(i=s["i"], start=round(s["start"], 2), end=round(s["end"], 2), camera=s["camera"], subject=s.get("subject", ""),
                     framing=s.get("framing", ""), aspect=s.get("aspect", "16:9"), r0=r0, r1=r1, why=s.get("why", "")[:200]))
json.dump(data, open(OUT + r"\data.json", "w", encoding="utf-8"), indent=1)
print("ok", OUT + r"\data.json")
