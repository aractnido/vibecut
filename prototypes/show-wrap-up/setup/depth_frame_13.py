"""Song 13: a relative depth map of one Nikon frame (band leader 12-02, to share with an outside model). Video Depth Anything (vits),
the copy vendored in the stage-movement-analysis skill; the frame is repeated to fill the model's temporal window. GPU.
Out: _derived/check/own/13/depth_nikon.jpg (frame | depth, brighter = closer) + depth_nikon.npy. Usage: <gpu python> depth_frame_13.py"""
import sys
import numpy as np, torch
from PIL import Image
VDA = r"$VIBECUT_LIBRARY\.agents\stage-movement-analysis\assets\video-depth-anything"; sys.path.insert(0, VDA)
from video_depth_anything.video_depth import VideoDepthAnything
O = r"$VIBECUT_SHOW_ROOT\_derived\check\own\13"; im = Image.open(O + r"\st\at_nikon.png").convert("RGB"); small = im.resize((1280, 720), Image.LANCZOS)
m = VideoDepthAnything(encoder="vits", features=64, out_channels=[48, 96, 192, 384])
m.load_state_dict(torch.load(VDA + r"\checkpoints\video_depth_anything_vits.pth", map_location="cpu"), strict=True); m = m.to("cuda").eval()
fr = np.stack([np.asarray(small)] * 32); d, _ = m.infer_video_depth(fr, 30, input_size=518, device="cuda", fp32=False)
d = np.asarray(d[16], np.float32); np.save(O + r"\depth_nikon.npy", d); n = (d - d.min()) / (d.max() - d.min() + 1e-9)
import matplotlib
cm = (matplotlib.colormaps["inferno"](n)[..., :3] * 255).astype(np.uint8); g = (n * 255).astype(np.uint8)
out = Image.new("RGB", (1280 * 2, 720 * 2)); out.paste(small, (0, 0)); out.paste(Image.fromarray(g).convert("RGB").resize((1280, 720)), (1280, 0)); out.paste(Image.fromarray(cm).resize((1280, 720)), (0, 720))
out.paste(Image.blend(small, Image.fromarray(cm).resize((1280, 720)), 0.55), (1280, 720)); out.save(O + r"\depth_nikon.jpg", quality=92); print("ok", d.shape, float(d.min()), float(d.max()))
