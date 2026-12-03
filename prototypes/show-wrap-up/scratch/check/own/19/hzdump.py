import sys, subprocess, importlib.util
import numpy as np, torch
from PIL import Image
R = r"$VIBECUT_SHOW_ROOT"; W, H = 2560, 1440
SRC = R + r"\_derived\ReviewCine-nolyrics\19-Home Sweet Home.mp4"
sp = importlib.util.spec_from_file_location("layer_19", R + r"\setup\layers\layer_19.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("19"); tiles = []
for t in [float(a) for a in sys.argv[1:]]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
    x = torch.from_numpy(a.copy()).cuda().permute(2, 0, 1).float() / 255
    L.hz = None; hz, _ = L.haze(x, t)
    h = (hz[0].cpu().numpy() * 255).astype(np.uint8)
    tiles.append(np.concatenate([np.asarray(Image.fromarray(a).resize((640, 360))), np.stack([h] * 3, -1)], 1))
Image.fromarray(np.concatenate(tiles, 0)).save("t/hz.jpg", quality=85)
