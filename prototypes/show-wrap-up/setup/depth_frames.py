"""Relative depth for ONE moment on GoPro1, GoPro2 and the Nikon (Video Depth Anything vits, GPU). Each camera gets a 32-frame
window around the same song moment (the model is temporal); the middle frame's depth is kept.
Out: _derived\\check\\depth\\<cam>.png (frame | depth, brighter = closer) + depth_sheet.jpg. Higher value = CLOSER."""
import json, os, subprocess, sys
import numpy as np

VDA = r"$VIBECUT_LIBRARY\.agents\stage-movement-analysis\assets\video-depth-anything"
sys.path.insert(0, VDA)
import torch  # noqa: E402
from video_depth_anything.video_depth import VideoDepthAnything  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = r"$VIBECUT_SHOW_ROOT"
OUT = os.path.join(ROOT, "_derived", "check", "depth")
os.makedirs(OUT, exist_ok=True)
SONG, AT = "12", 60.0            # anchor (GoPro1 original) time
t = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))
cams = {"GoPro1": next(c for c in t["cameras"]["anchor"] if c["song_num"] == SONG)}
for cam in ("GoPro2", "Nikon"):
    cams[cam] = next(c for c in t["cameras"][cam] if c["song_num"] == SONG and c["verified"])
W = 960


def frames(path, at):
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(0, at - 0.5):.3f}", "-i", path, "-frames:v", "32",
                        "-vf", f"scale={W}:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    h = len(r.stdout) // (32 * W * 3)
    return np.frombuffer(r.stdout, np.uint8).reshape(32, h, W, 3)


model = VideoDepthAnything(encoder="vits", features=64, out_channels=[48, 96, 192, 384])
model.load_state_dict(torch.load(os.path.join(VDA, "checkpoints", "video_depth_anything_vits.pth"), map_location="cpu"), strict=True)
model = model.to("cuda").eval()
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 26)
rows = []
for cam, c in cams.items():
    local = AT - c["offset_in_song"]          # this camera's own time for the anchor moment
    fr = frames(c["file"], local)
    d, _ = model.infer_video_depth(fr, 30, input_size=518, device="cuda")
    mid = d[len(d) // 2]
    np.save(os.path.join(OUT, f"{cam}.npy"), mid)
    lo, hi = np.percentile(mid, [2, 98])
    g = np.clip((mid - lo) / (hi - lo + 1e-9), 0, 1)
    import matplotlib.cm as cm
    col = (__import__("matplotlib").colormaps["inferno"](g)[..., :3] * 255).astype(np.uint8)
    a, b = Image.fromarray(fr[16]), Image.fromarray(col).resize((fr.shape[2], fr.shape[1]))
    row = Image.new("RGB", (a.width * 2 + 10, a.height), (0, 0, 0))
    row.paste(a, (0, 0)); row.paste(b, (a.width + 10, 0))
    ImageDraw.Draw(row).text((10, 8), f"{cam}  song {SONG} @ {AT:.0f}s (own {local:.2f}s)   right: depth, brighter = closer",
                             font=font, fill=(255, 230, 120))
    row.save(os.path.join(OUT, f"{cam}.png"))
    rows.append(row)
    print(cam, "done", mid.shape)
sheet = Image.new("RGB", (max(r.width for r in rows), sum(r.height + 10 for r in rows)))
y = 0
for r in rows:
    sheet.paste(r, (0, y)); y += r.height + 10
sheet.save(os.path.join(OUT, "depth_sheet.jpg"), quality=88)
print("sheet:", os.path.join(OUT, "depth_sheet.jpg"))
