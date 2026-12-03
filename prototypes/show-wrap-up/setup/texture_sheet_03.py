"""Sheet: the same frame of 03 at 100 % crop as plain / grain / dust / grain + dust / old dusk grade (for comparison)."""
import subprocess, sys, numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
sys.argv = ["x", "in", "out"]; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\setup")
import importlib.util
spec = importlib.util.spec_from_file_location("L", r"$VIBECUT_SHOW_ROOT\setup\look_03.py")
src = open(r"$VIBECUT_SHOW_ROOT\setup\look_03.py", encoding="utf-8").read().split("ss_args = ")[0]
L = {}; exec(compile(src, "look_03", "exec"), L)
B = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\03-Just Like Heaven.mp4"; W, H = 2560, 1440; T = 60.0
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T), "-i", B, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
x = torch.frombuffer(bytearray(raw), dtype=torch.uint8).cuda().view(H, W, 3).permute(2, 0, 1).float() / 255
LK, dust_f = L["LK"], L["dust"]
def forced_dust(x):
    for seed in range(100000):
        if np.random.default_rng(seed).random() <= 0.015:
            r = np.random.default_rng(seed); r.random(); cx, cy = r.uniform(0.05, 0.95) * W, r.uniform(0.05, 0.95) * H
            if 900 < cx < 1700 and 500 < cy < 1000: return dust_f(x, seed)
    return x
cx0, cy0 = 900, 450
V = [("1 plain (as now)", x), ("2 grain", LK.grain(x, 7, 0.010)), ("3 dust speck", forced_dust(x)),
     ("4 grain + dust", forced_dust(LK.grain(x, 7, 0.010))), ("5 old dusk grade (dropped)", L["look"](x, T, 1.0))]
f = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 34); tiles = []
for name, im in V:
    a = (im.clamp(0, 1)[:, cy0:cy0 + 600, cx0:cx0 + 800] * 255).byte().permute(1, 2, 0).cpu().numpy()
    t = Image.fromarray(a); ImageDraw.Draw(t).text((14, 10), name, font=f, fill=(255, 230, 0), stroke_width=3, stroke_fill=(0, 0, 0)); tiles.append(t)
S = Image.new("RGB", (800 * 3, 600 * 2), (16, 16, 16))
for i, t in enumerate(tiles): S.paste(t, ((i % 3) * 800, (i // 3) * 600))
S.save(r"$VIBECUT_SHOW_ROOT\_derived\check\heaven_ref\texture_sheet_03.jpg", quality=95); print("ok")
