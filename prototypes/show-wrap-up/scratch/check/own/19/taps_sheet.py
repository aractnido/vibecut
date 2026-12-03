"""taps-sheet: real frames of the lyrics video for every block of layer_19 (all its words up) and both sides of each cut
the text crosses; labelled in SONG time (video = song - start_at). Writes taps-sheet.jpg and taps-sheet_N.jpg (18 each)."""
import importlib.util, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; O = R + r"\_derived\check\own\19"; V = R + r"\_derived\ReviewCine\19-Home Sweet Home.lyrics.mp4"
sp = importlib.util.spec_from_file_location("layer_19", R + r"\setup\layers\layer_19.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("19"); T = []
for b in L.blocks:
    end = min(b["out"], b["s1"]) - 0.1
    t = min(max(max(w["t0"] for w in b["words"]) + 0.45, b["s0"] + 0.05), end)
    T.append((t, f"L{'+'.join(map(str, b['lines']))} " + ("band" + b["band"] if b["band"] else "")))
    if b["cut"] and b["s1"] < 239:
        T.append((b["s1"] - 0.07, "before cut")); T.append((b["s1"] + 0.07, "after cut"))
T = sorted(set(T))
f = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 22); tw, th = 640, 360; tiles = []
for t, note in T:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t - L.S0:.3f}", "-i", V, "-frames:v", "1", "-vf", f"scale={tw}:{th}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(th, tw, 3).copy()); d = ImageDraw.Draw(im)
    d.rectangle([0, th - 30, 300, th], fill=(0, 0, 0)); d.text((6, th - 27), f"{t:.2f}  {note}", font=f, fill=(255, 255, 0)); tiles.append(im)
def sheet(ts, path, c=3):
    rows = (len(ts) + c - 1) // c; s = Image.new("RGB", (c * tw, rows * th))
    for i, im in enumerate(ts):
        s.paste(im, ((i % c) * tw, (i // c) * th))
    s.save(path, quality=86)
sheet(tiles, O + r"\taps-sheet.jpg", 6)
for k in range(0, len(tiles), 18):
    sheet(tiles[k:k + 18], O + rf"\taps-sheet_{k // 18 + 1}.jpg")
print("ok", len(tiles))
