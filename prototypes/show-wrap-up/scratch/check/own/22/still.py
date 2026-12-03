# render single frames of the layer over the no-lyrics video (for quick looks); usage: still.py t1,t2,... out_prefix
import sys, subprocess, importlib.util, numpy as np, torch
from PIL import Image
sys.path[:0] = [r"$VIBECUT_SHOW_ROOT\setup"]
src = r"$VIBECUT_SHOW_ROOT/_derived/ReviewCine-nolyrics/22-Sweet Child O' Mine.mp4"
sp = importlib.util.spec_from_file_location("l22", r"$VIBECUT_SHOW_ROOT/setup/layers/layer_22.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("22")
for t in [float(v) for v in sys.argv[1].split(",")]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.from_numpy(np.frombuffer(raw, np.uint8).reshape(1440, 2560, 3).copy()).cuda().permute(2, 0, 1).float() / 255
    y = L.apply(x, t).clamp(0, 1)
    Image.fromarray((y.permute(1, 2, 0).cpu().numpy() * 255).astype(np.uint8)).save(f"{sys.argv[2]}_{t:.2f}.jpg", quality=90)
print("ok")
